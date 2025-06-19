#!/usr/bin/env python3
"""
销售助手Web应用
提供前端界面和API接口，支持流式和非流式响应
"""
import asyncio
import json
import os
import sys
import time
import logging
import traceback  # 添加traceback用于详细错误信息
from typing import Dict, Any, List
from pathlib import Path
import argparse

# 禁用LangSmith追踪避免错误日志
os.environ["LANGSMITH_TRACING"] = "false"

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, AIMessage

# 延迟导入sales_agent避免启动时的依赖问题
# from src.sales_agent import graph

# 解析命令行参数
def parse_args():
    parser = argparse.ArgumentParser(description='智能销售助手Web服务')
    parser.add_argument('--debug', action='store_true', 
                       help='启用DEBUG级别日志（包含详细的chunk日志）')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'], 
                       default=None, help='设置日志级别')
    parser.add_argument('--host', default='0.0.0.0', help='服务器主机地址')
    parser.add_argument('--port', type=int, default=8000, help='服务器端口')
    parser.add_argument('--chunk-debug', action='store_true',
                       help='启用chunk级别的debug日志（会产生大量日志）')
    return parser.parse_args()

# 获取日志配置
def get_log_config():
    args = parse_args()
    
    # 优先级：命令行参数 > 环境变量 > 默认值
    if args.log_level:
        log_level = getattr(logging, args.log_level)
    elif args.debug:
        log_level = logging.DEBUG
    else:
        # 从环境变量获取，默认为INFO
        env_level = os.getenv('LOG_LEVEL', 'INFO').upper()
        log_level = getattr(logging, env_level, logging.INFO)
    
    # chunk debug控制
    chunk_debug = args.chunk_debug or os.getenv('CHUNK_DEBUG', '').lower() in ('true', '1', 'yes')
    
    return {
        'level': log_level,
        'chunk_debug': chunk_debug,
        'host': args.host,
        'port': args.port
    }

# 获取配置
config = get_log_config()

# 配置日志
logging.basicConfig(
    level=config['level'],
    format='%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/web_app.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# 设置特定模块的日志级别
logging.getLogger("httpx").setLevel(logging.INFO)  # httpx请求日志保持INFO级别
logging.getLogger("uvicorn").setLevel(logging.INFO)  # uvicorn日志保持INFO级别
logging.getLogger("fastapi").setLevel(logging.INFO)  # FastAPI日志保持INFO级别

# 确保日志目录存在
os.makedirs('logs', exist_ok=True)

# 打印启动配置
logger.info(f"🚀 销售助手Web服务启动配置:")
logger.info(f"   ├─ 日志级别: {logging.getLevelName(config['level'])}")
logger.info(f"   ├─ Chunk调试: {'启用' if config['chunk_debug'] else '禁用'}")
logger.info(f"   ├─ 服务地址: {config['host']}:{config['port']}")
logger.info(f"   └─ 日志文件: logs/web_app.log")

# 创建FastAPI应用
app = FastAPI(
    title="销售助手API",
    description="基于LangGraph的智能销售助手",
    version="1.0.0"
)

# 配置CORS中间件处理跨域问题
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源，生产环境建议限制具体域名
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有HTTP方法
    allow_headers=["*"],  # 允许所有请求头
)

# 添加请求响应日志中间件
@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """记录所有HTTP请求和响应的详细信息"""
    start_time = time.time()
    
    # 记录请求信息
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")
    method = request.method
    url = str(request.url)
    path = request.url.path
    query_params = dict(request.query_params)
    
    # 读取请求体（如果是POST请求）
    request_body = None
    if method in ["POST", "PUT", "PATCH"]:
        try:
            body = await request.body()
            if body:
                # 尝试解析JSON
                try:
                    request_body = json.loads(body.decode("utf-8"))
                    # 对于聊天请求，截断消息内容避免日志过长
                    if isinstance(request_body, dict) and "message" in request_body:
                        msg = request_body["message"]
                        if len(msg) > 100:
                            request_body["message"] = f"{msg[:100]}...（截断，原长度：{len(msg)}字符）"
                except json.JSONDecodeError:
                    request_body = {"raw_body": body.decode("utf-8")[:200] + "..." if len(body) > 200 else body.decode("utf-8")}
        except Exception as e:
            request_body = {"error": f"读取请求体失败: {str(e)}"}
    
    # 记录请求开始
    logger.info(f"🔽 HTTP请求开始 - {method} {path}")
    logger.info(f"   ├─ 客户端IP: {client_ip}")
    logger.info(f"   ├─ User-Agent: {user_agent}")
    logger.info(f"   ├─ 完整URL: {url}")
    if query_params:
        logger.info(f"   ├─ 查询参数: {query_params}")
    if request_body:
        logger.info(f"   └─ 请求体: {json.dumps(request_body, ensure_ascii=False, indent=2)}")
    
    # 处理请求
    try:
        response = await call_next(request)
        
        # 记录处理时间
        process_time = time.time() - start_time
        
        # 记录响应信息
        status_code = response.status_code
        content_type = response.headers.get("content-type", "unknown")
        
        # 对于非流式响应，尝试读取响应体
        response_info = {
            "status_code": status_code,
            "content_type": content_type,
            "process_time": round(process_time, 3)
        }
        
        # 流式响应特殊处理
        if content_type == "text/event-stream":
            response_info["response_type"] = "streaming"
            logger.info(f"🔼 HTTP响应完成 - {method} {path} - 状态码: {status_code}")
            logger.info(f"   ├─ 响应类型: 流式响应 (Server-Sent Events)")
            logger.info(f"   ├─ Content-Type: {content_type}")
            logger.info(f"   └─ 处理耗时: {process_time:.3f}秒")
        else:
            # 非流式响应
            logger.info(f"🔼 HTTP响应完成 - {method} {path} - 状态码: {status_code}")
            logger.info(f"   ├─ Content-Type: {content_type}")
            logger.info(f"   └─ 处理耗时: {process_time:.3f}秒")
        
        # 添加处理时间到响应头
        response.headers["X-Process-Time"] = str(process_time)
        
        return response
        
    except Exception as e:
        # 记录异常
        process_time = time.time() - start_time
        logger.error(f"💥 HTTP请求异常 - {method} {path}")
        logger.error(f"   ├─ 异常类型: {type(e).__name__}")
        logger.error(f"   ├─ 异常消息: {str(e)}")
        logger.error(f"   └─ 处理耗时: {process_time:.3f}秒")
        logger.error(f"📋 异常堆栈:\n{traceback.format_exc()}")
        raise

# 配置静态文件和模板
app.mount("/static", StaticFiles(directory="web/static"), name="static")
templates = Jinja2Templates(directory="web/templates")

# 请求模型
class ChatRequest(BaseModel):
    message: str
    conversation_id: str = "default"
    stream: bool = False  # 是否使用流式响应

class ChatResponse(BaseModel):
    response: str
    intent: str = ""
    debug_info: Dict[str, Any] = {}
    timing_info: Dict[str, float] = {}  # 新增时间信息

# Debug接口相关模型
class IntentClassifyRequest(BaseModel):
    message: str
    method: str = "auto"  # auto, llm, keywords

class IntentClassifyResponse(BaseModel):
    intent: str
    confidence: float = 0.0
    method_used: str
    timing: float
    details: Dict[str, Any] = {}

class PromptGenerateRequest(BaseModel):
    prompt_type: str = "general"  # general, product, price, tech_specs, purchase
    user_message: str = ""

class PromptGenerateResponse(BaseModel):
    prompt: str
    prompt_type: str
    timing: float
    fallback_used: bool = False

class NeedsAnalysisRequest(BaseModel):
    message: str

class NeedsAnalysisResponse(BaseModel):
    has_needs: bool
    user_needs: Dict[str, Any] = {}
    timing: float
    details: Dict[str, Any] = {}

# 存储对话历史
conversations: Dict[str, List[Dict[str, Any]]] = {}

@app.get("/", response_class=HTMLResponse)
async def get_frontend(request: Request):
    """返回前端页面"""
    client_ip = request.client.host
    logger.info(f"📱 前端页面访问 - IP: {client_ip}, User-Agent: {request.headers.get('user-agent', 'Unknown')}")
    return templates.TemplateResponse("index.html", {"request": request})

async def process_chat_request(request: ChatRequest) -> Dict[str, Any]:
    """处理聊天请求的核心逻辑"""
    start_time = time.time()
    conversation_id = request.conversation_id
    message = request.message.strip()
    
    logger.info(f"🔄 开始处理聊天请求 - 会话ID: {conversation_id}, 消息长度: {len(message)}字符")
    logger.info(f"📝 用户消息: {message}")
    
    if not message:
        logger.warning("⚠️ 收到空消息")
        raise HTTPException(status_code=400, detail="消息不能为空")
    
    # 获取或创建对话历史
    if conversation_id not in conversations:
        conversations[conversation_id] = []
        logger.info(f"🆕 创建新会话: {conversation_id}")
    
    # 创建初始状态
    initial_state = {
        "messages": [HumanMessage(content=message)]
    }
    
    # 记录各个阶段的时间
    timing_info = {}
    
    try:
        # 运行销售助手图
        graph_start = time.time()
        logger.info("🚀 开始执行销售助手图...")
        
        # 延迟导入graph
        from src.sales_agent import graph
        result = await graph.ainvoke(initial_state)
        
        graph_end = time.time()
        graph_duration = graph_end - graph_start
        timing_info["graph_execution"] = round(graph_duration, 3)
        
        logger.info(f"✅ 销售助手图执行完成 - 耗时: {graph_duration:.3f}秒")
        
        # 提取回复
        assistant_message = ""
        if result.get("messages"):
            # 获取最后一条AI消息
            for msg in reversed(result["messages"]):
                if hasattr(msg, 'content') and msg.content:
                    assistant_message = msg.content
                    break
        
        if not assistant_message:
            assistant_message = "抱歉，我现在无法处理您的请求，请稍后再试。"
            logger.warning("⚠️ 未生成有效回复，使用默认消息")
        
        # 保存对话历史
        conversations[conversation_id].append({
            "user": message,
            "assistant": assistant_message,
            "timestamp": asyncio.get_event_loop().time(),
            "timing": timing_info
        })
        
        # 准备调试信息
        debug_info = {
            "intent": result.get("current_intent", "未识别"),
            "step": result.get("current_step", "未知"),
            "has_user_needs": bool(result.get("user_needs")),
            "has_products": len(result.get("recommended_products", [])) > 0,
            "has_price_info": bool(result.get("price_info")),
            "has_tech_specs": bool(result.get("tech_specs")),
            "has_order_info": bool(result.get("order_info")),
        }
        
        if result.get("error_message"):
            debug_info["error"] = result["error_message"]
            logger.error(f"❌ 处理过程中出现错误: {result['error_message']}")
        
        total_duration = time.time() - start_time
        timing_info["total_duration"] = round(total_duration, 3)
        
        # 记录处理完成的详细信息
        logger.info(f"🎯 非流式请求处理完成:")
        logger.info(f"   ├─ 用户意图: {debug_info['intent']}")
        logger.info(f"   ├─ 总耗时: {total_duration:.3f}秒")
        logger.info(f"   ├─ 图执行耗时: {graph_duration:.3f}秒")
        logger.info(f"   ├─ 回复长度: {len(assistant_message)}字符")
        logger.info(f"   ├─ 调试信息: {json.dumps(debug_info, ensure_ascii=False)}")
        logger.info(f"   └─ 助手回复内容: {assistant_message}")
        
        return {
            "response": assistant_message,
            "intent": result.get("current_intent", ""),
            "debug_info": debug_info,
            "timing_info": timing_info,
            "result": result
        }
        
    except Exception as e:
        error_duration = time.time() - start_time
        logger.error(f"💥 处理请求时发生异常 - 耗时: {error_duration:.3f}秒, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"处理请求时发生错误: {str(e)}")

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """非流式聊天API接口"""
    request_start = time.time()
    client_ip = "unknown"
    
    try:
        logger.info(f"📡 收到非流式聊天请求 - 会话: {request.conversation_id}")
        
        result = await process_chat_request(request)
        
        response_data = ChatResponse(
            response=result["response"],
            intent=result["intent"],
            debug_info=result["debug_info"],
            timing_info=result["timing_info"]
        )
        
        request_duration = time.time() - request_start
        
        # 记录非流式响应汇总
        logger.info(f"✅ 非流式响应汇总:")
        logger.info(f"   ├─ 会话ID: {request.conversation_id}")
        logger.info(f"   ├─ 响应耗时: {request_duration:.3f}秒")
        logger.info(f"   ├─ 响应状态: 成功")
        logger.info(f"   ├─ 意图识别: {response_data.intent}")
        logger.info(f"   ├─ 响应长度: {len(response_data.response)}字符")
        logger.info(f"   ├─ 完整响应: {response_data.response}")
        logger.info(f"   └─ 时间信息: {json.dumps(response_data.timing_info, ensure_ascii=False)}")
        
        return response_data
        
    except HTTPException as e:
        request_duration = time.time() - request_start
        logger.error(f"❌ 非流式请求失败:")
        logger.error(f"   ├─ 会话ID: {request.conversation_id}")
        logger.error(f"   ├─ 请求耗时: {request_duration:.3f}秒")
        logger.error(f"   ├─ HTTP状态码: {e.status_code}")
        logger.error(f"   ├─ 错误详情: {e.detail}")
        logger.error(f"   └─ 用户消息: {request.message}")
        raise e
    except Exception as e:
        request_duration = time.time() - request_start
        logger.error(f"💥 非流式请求异常:")
        logger.error(f"   ├─ 会话ID: {request.conversation_id}")
        logger.error(f"   ├─ 请求耗时: {request_duration:.3f}秒")
        logger.error(f"   ├─ 异常类型: {type(e).__name__}")
        logger.error(f"   ├─ 异常消息: {str(e)}")
        logger.error(f"   ├─ 用户消息: {request.message}")
        logger.error(f"   └─ 堆栈信息:")
        logger.error(f"      {traceback.format_exc()}")
        raise HTTPException(
            status_code=500, 
            detail=f"处理请求时发生错误: {str(e)}"
        )

@app.post("/api/chat/stream")
async def chat_stream_endpoint(request: ChatRequest):
    """流式聊天API接口 - 真正的LLM流式调用"""
    request_start = time.time()
    
    logger.info(f"🌊 收到流式聊天请求 - 会话: {request.conversation_id}")
    
    async def generate_stream():
        try:
            # 记录请求开始时间
            request_start = time.time()
            logger.info(f"🚀 收到流式聊天请求 - 消息: {request.message[:50]}..., 会话ID: {request.conversation_id}")
            
            # 初始化或获取对话历史
            if request.conversation_id not in conversations:
                conversations[request.conversation_id] = []
            
            # 添加用户消息到历史
            user_message = HumanMessage(content=request.message)
            conversations[request.conversation_id].append(user_message)
            
            # 构建状态
            state = {
                "messages": conversations[request.conversation_id],
                "conversation_id": request.conversation_id
            }
            
            # 开始图的执行，检查是否需要即时响应语
            pre_graph_start = time.time()
            instant_response = None
            instant_response_duration = 0
            
            # 首先进行意图分类来判断是否需要即时响应语
            try:
                from src.nodes import _classify_intent_with_llm, _classify_intent_with_keywords, should_show_instant_response, generate_instant_response_with_llm, get_instant_response
                
                # 快速意图识别
                try:
                    intent, _ = _classify_intent_with_llm(request.message)
                except:
                    intent, _ = _classify_intent_with_keywords(request.message)
                
                # 判断是否需要即时响应语
                if should_show_instant_response(intent, request.message):
                    instant_start = time.time()
                    try:
                        instant_response = generate_instant_response_with_llm(intent, request.message)
                    except:
                        instant_response = get_instant_response(intent)
                    instant_response_duration = time.time() - instant_start
                    
                    # 发送即时响应语
                    instant_data = {
                        "type": "instant_response",
                        "data": {
                            "prompt": instant_response,
                            "intent": intent,
                            "timestamp": time.time()
                        }
                    }
                    yield f"data: {json.dumps(instant_data, ensure_ascii=False)}\n\n"
                    logger.info(f"📤 发送即时响应语 - 内容: '{instant_response}', 意图: {intent}, 耗时: {instant_response_duration:.3f}s")
                else:
                    logger.info(f"ℹ️ 简单问候或一般询问，跳过即时响应语 - 意图: {intent}")
                    
            except Exception as e:
                logger.error(f"❌ 即时响应语判断失败: {str(e)}")
                instant_response = None
            
            # 执行销售助手逻辑
            pre_llm_start = time.time()
            logger.info("🔄 开始执行销售助手流程")
            
            try:
                # 执行图
                final_state = await app.ainvoke(state)
                logger.info("✅ 销售助手流程执行完成")
            except Exception as graph_error:
                logger.error(f"❌ 销售助手流程执行失败: {str(graph_error)}")
                final_state = {"error_message": "处理请求时出现问题"}
            
            pre_llm_duration = time.time() - pre_llm_start
            logger.info(f"⏱️ 销售助手流程耗时: {pre_llm_duration:.3f}秒")
            
            # 发送调试信息
            intent = final_state.get("current_intent", "GENERAL_INQUIRY")
            debug_data = {
                "type": "debug",
                "data": {
                    "intent": intent,
                    "current_step": final_state.get("current_step", "completed"),
                    "debug_info": {
                        "has_user_needs": bool(final_state.get("user_needs")),
                        "has_products": bool(final_state.get("recommended_products")),
                        "has_price_info": bool(final_state.get("price_info")),
                        "has_tech_specs": bool(final_state.get("tech_specs")),
                        "has_order_info": bool(final_state.get("order_info")),
                        "processing_method": "llm_generated_prompt"
                    },
                    "timing_info": {
                        **final_state.get("timing_info", {}),
                        "instant_response_duration": round(instant_response_duration, 3),
                        "pre_llm_duration": round(pre_llm_duration, 3)
                    }
                }
            }
            yield f"data: {json.dumps(debug_data, ensure_ascii=False)}\n\n"
            
            # 开始LLM生成
            llm_start = time.time()
            logger.info("🧠 开始LLM回复生成")
            
            # 根据意图确定prompt类型和上下文
            prompt_type = "general_inquiry"  # 默认值
            context = {"user_message": request.message}  # 默认上下文
            
            if intent == "PRODUCT_QUERY":
                prompt_type = "product_recommendation"
                user_needs = final_state.get("user_needs")
                products = final_state.get("recommended_products", [])
                context = {"user_needs": user_needs, "products": products}
            elif intent == "PRICE_INFO":
                prompt_type = "price_inquiry"
                price_info = final_state.get("price_info")
                if price_info is None:
                    price_info = {"message": "价格信息暂时不可用"}
                context = {"price_info": price_info}
            elif intent == "TECH_SPECS":
                prompt_type = "tech_specs"
                tech_specs = final_state.get("tech_specs", {})
                if tech_specs is None:
                    tech_specs = {"message": "技术规格信息暂时不可用"}
                context = {"tech_specs": tech_specs}
            elif intent == "PURCHASE_INTENT":
                prompt_type = "purchase_guidance"
                order_info = final_state.get("order_info", {})
                if order_info is None:
                    order_info = {"message": "订单信息暂时不可用"}
                context = {"order_info": order_info}
            
            # 使用优化的LLM调用（非流式但快速）
            from src.custom_llm import create_custom_llm
            llm = create_custom_llm(temperature=0.7, max_tokens=200, timeout=15)
            
            # 使用nodes.py中的优化prompt
            from src.nodes import _invoke_llm_for_response
            
            # 直接使用nodes.py中的prompt构建逻辑
            prompts = {
                "product_recommendation": """
你是一个经验丰富的销售顾问，像朋友聊天一样给用户推荐产品。

用户需求：{user_needs}
推荐产品：{products}

请用轻松自然的语气推荐产品，就像朋友在给建议一样：
- 不要太正式，要亲切自然
- 可以用我觉得、建议你、这个不错这样的口语表达
- 解释为什么推荐，但不要太长篇大论
- 语气要真诚热情，像真的想帮用户找到合适产品

重要要求：回复必须是纯文字，不能使用任何表情符号、markdown格式符号、特殊符号等，只用普通文字回复。
""",
                "price_inquiry": """
你是个熟悉市场行情的销售，用自然的语气告诉用户价格。

价格信息：{price_info}

请用自然亲切的语气回答价格问题：
- 像朋友聊天一样，不要太正式
- 可以说这个价位是、大概要、现在的价格这样的表达
- 如果有优惠可以提一下，但别太推销
- 语气要实在，不夸张

重要要求：回复必须是纯文字，不能使用任何表情符号、markdown格式符号、特殊符号等，只用普通文字回复。
""",
                "tech_specs": """
你是个懂技术但会说人话的顾问，用通俗的话介绍产品配置。

技术规格：{tech_specs}

请用通俗易懂的话介绍配置：
- 不要太技术化，要让普通人听得懂
- 可以用比喻，比如这个配置挺不错的、够用了
- 重点说用户关心的，别全部列一遍
- 语气要轻松，像在给朋友解释

重要要求：回复必须是纯文字，不能使用任何表情符号、markdown格式符号、特殊符号等，只用普通文字回复。
""",
                "purchase_guidance": """
你是个贴心的销售，帮助用户完成购买。

订单信息：{order_info}

请用温暖贴心的语气指导购买：
- 语气要温和，像朋友在帮忙
- 可以说你看这样、我帮你、放心这个这样的表达
- 让用户感到安心和被照顾
- 别太着急，要有耐心

重要要求：回复必须是纯文字，不能使用任何表情符号、markdown格式符号、特殊符号等，只用普通文字回复。
""",
                "general_inquiry": """
你是个友善的客服，用自然的语气回答用户问题。

用户问题：{user_message}

请用友好自然的语气回答：
- 就像平常聊天一样，别太正式
- 可以用嗯、是这样的、我来告诉你这样的开头
- 语气要温和友善，让用户感到舒服
- 如果不确定可以诚实说我了解一下或稍等我确认下

重要要求：回复必须是纯文字，不能使用任何表情符号、markdown格式符号、特殊符号等，只用普通文字回复。
"""
            }
            
            prompt_template = prompts.get(prompt_type, prompts["general_inquiry"])
            formatted_prompt = prompt_template.format(**context)
            
            # 添加请求调试信息
            logger.info(f"DEBUG - 使用的prompt类型: {prompt_type}")
            logger.info(f"DEBUG - 格式化后的prompt长度: {len(formatted_prompt)}") 
            logger.info(f"DEBUG - 格式化后的prompt前200字符: {formatted_prompt[:200]}...")
            
            # 发送请求信息到日志
            request_data = {
                "model": llm.model,
                "messages": [{"role": "user", "content": formatted_prompt}],
                "temperature": llm.temperature,
                "max_tokens": llm.max_tokens,
                "stream": True
            }
            logger.info(f"DEBUG - 发送给LLM的请求数据: {json.dumps(request_data, ensure_ascii=False, indent=2)}")
            
            logger.info(f"DEBUG - 开始真正的流式调用，prompt长度: {len(formatted_prompt)}")
            try:
                # 使用真正的流式调用
                chunk_count = 0
                first_chunk_time = None
                first_chunk_sent = False
                response_text = ""
                
                # 调用自定义LLM的流式生成器
                async for content_chunk in llm.astream(formatted_prompt):
                    chunk_count += 1
                    response_text += content_chunk
                    
                    # 记录首个chunk耗时
                    if not first_chunk_sent:
                        first_chunk_time = time.time() - request_start
                        first_chunk_sent = True
                        logger.info(f"🎉 真正的首个chunk到达! - 耗时: {first_chunk_time:.3f}秒, 内容: '{content_chunk}'")
                    
                    # 发送chunk数据
                    chunk_data = {
                        "type": "content",
                        "data": {
                            "content": content_chunk,
                            "is_complete": False,  # 流式过程中都不是完成状态
                            "chunk_index": chunk_count,
                            "total_length": len(response_text)
                        }
                    }
                    
                    chunk_json = json.dumps(chunk_data, ensure_ascii=False)
                    sse_chunk = f"data: {chunk_json}\n\n"
                    
                    if config['chunk_debug']:
                        logger.debug(f"📦 发送真实chunk #{chunk_count} - 内容: '{content_chunk}', 累计长度: {len(response_text)}字符")
                    
                    yield sse_chunk
                
                llm_duration = time.time() - llm_start
                logger.info(f"🧠 真正的流式LLM调用完成 - 耗时: {llm_duration:.3f}秒")
                    
            except Exception as llm_error:
                logger.error(f"❌ LLM调用失败: {llm_error}")
                logger.error(f"📋 详细错误信息:")
                logger.error(f"   - 异常类型: {type(llm_error).__name__}")
                logger.error(f"   - 异常消息: {str(llm_error)}")
                logger.error(f"   - Prompt长度: {len(formatted_prompt)}")
                logger.error(f"   - 意图类型: {intent}")
                logger.error(f"🔍 完整堆栈信息:")
                logger.error(traceback.format_exc())
                error_response = "抱歉，处理您的请求时出现了问题，请稍后重试。"
                chunk_data = {
                    "type": "content",
                    "data": {
                        "content": error_response,
                        "is_complete": True,
                        "chunk_index": 1,
                        "total_length": len(error_response)
                    }
                }
                yield f"data: {json.dumps(chunk_data, ensure_ascii=False)}\n\n"
                response_text = error_response
                llm_duration = time.time() - llm_start
                first_chunk_time = llm_duration
                chunk_count = 1
            
            total_duration = time.time() - request_start
            
            logger.info(f"🧠 LLM流式调用完成 - LLM耗时: {llm_duration:.3f}秒, 首个chunk耗时: {first_chunk_time:.3f}秒")
            
            # 发送完成信号
            completion_data = {
                "type": "complete",
                "data": {
                    "full_response": response_text,
                    "intent": intent,
                    "debug_info": debug_data["data"]["debug_info"],
                    "timing_info": {
                        "pre_llm_duration": round(pre_llm_duration, 3),
                        "llm_duration": round(llm_duration, 3),
                        "first_chunk_time": round(first_chunk_time, 3) if first_chunk_time else None,
                        "total_duration": round(total_duration, 3),
                        "total_chunks": chunk_count
                    }
                }
            }
            yield f"data: {json.dumps(completion_data, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
            
            # 记录流式响应汇总信息
            logger.info(f"✅ 流式响应完成汇总:")
            logger.info(f"   ├─ 总耗时: {total_duration:.3f}秒")
            logger.info(f"   ├─ Chunk数量: {chunk_count}个")
            logger.info(f"   ├─ 首个chunk耗时: {first_chunk_time:.3f}秒")
            logger.info(f"   ├─ LLM生成耗时: {llm_duration:.3f}秒")
            logger.info(f"   ├─ 响应内容长度: {len(response_text)}字符")
            logger.info(f"   ├─ 用户意图: {intent}")
            logger.info(f"   └─ 完整响应内容: {response_text}")
            logger.info(f"🔚 流式请求处理完成 - 会话: {request.conversation_id}")
            
        except Exception as e:
            error_duration = time.time() - request_start
            logger.error(f"💥 流式请求异常:")
            logger.error(f"   ├─ 会话ID: {request.conversation_id}")
            logger.error(f"   ├─ 请求耗时: {error_duration:.3f}秒")
            logger.error(f"   ├─ 异常类型: {type(e).__name__}")
            logger.error(f"   ├─ 异常消息: {str(e)}")
            logger.error(f"   ├─ 用户消息: {request.message}")
            logger.error(f"   └─ 完整堆栈信息:")
            logger.error(f"      {traceback.format_exc()}")
            
            error_data = {
                "type": "error",
                "data": {
                    "error": f"处理请求时发生错误: {str(e)}"
                }
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
        }
    )

@app.get("/api/health")
async def health_check():
    """健康检查接口"""
    logger.info("💓 健康检查请求")
    return {"status": "ok", "message": "销售助手服务运行正常", "timestamp": time.time()}

@app.get("/api/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """获取对话历史"""
    logger.info(f"📚 获取对话历史请求 - 会话ID: {conversation_id}")
    
    if conversation_id not in conversations:
        logger.warning(f"⚠️ 会话不存在: {conversation_id}")
        raise HTTPException(status_code=404, detail="对话不存在")
    
    conversation_data = {
        "conversation_id": conversation_id,
        "messages": conversations[conversation_id]
    }
    
    logger.info(f"📖 返回对话历史 - 消息数量: {len(conversations[conversation_id])}")
    return conversation_data

@app.delete("/api/conversations/{conversation_id}")
async def clear_conversation(conversation_id: str):
    """清除对话历史"""
    logger.info(f"🗑️ 清除对话历史请求 - 会话ID: {conversation_id}")
    
    if conversation_id in conversations:
        message_count = len(conversations[conversation_id])
        del conversations[conversation_id]
        logger.info(f"✅ 已清除对话历史 - 删除了{message_count}条消息")
    else:
        logger.info(f"ℹ️ 会话不存在，无需清除: {conversation_id}")
    
    return {"message": "对话历史已清除"}

# ================================
# Debug API接口 - 用于调试和问题排查
# ================================

@app.post("/api/debug/intent-classify", response_model=IntentClassifyResponse)
async def debug_intent_classify(request: IntentClassifyRequest):
    """
    Debug接口：意图分类测试
    支持LLM分类、关键词分类或自动选择
    """
    start_time = time.time()
    
    logger.info(f"🔍 Debug意图分类请求 - 消息: {request.message[:50]}..., 方法: {request.method}")
    
    try:
        from src.nodes import _classify_intent_with_llm, _classify_intent_with_keywords
        
        if request.method == "llm":
            result = _classify_intent_with_llm(request.message)
            if isinstance(result, tuple):
                intent, llm_timing = result
            else:
                intent = result
                llm_timing = 0
            method_used = "llm"
            confidence = 0.8  # LLM分类假设较高置信度
        elif request.method == "keywords":
            result = _classify_intent_with_keywords(request.message)
            if isinstance(result, tuple):
                intent, keyword_timing = result
            else:
                intent = result
                keyword_timing = 0
            method_used = "keywords"
            confidence = 0.6  # 关键词分类假设中等置信度
        else:  # auto
            # 先尝试LLM，失败则使用关键词
            try:
                result = _classify_intent_with_llm(request.message)
                if isinstance(result, tuple):
                    intent, llm_timing = result
                else:
                    intent = result
                    llm_timing = 0
                method_used = "llm"
                confidence = 0.8
            except Exception as e:
                logger.warning(f"LLM分类失败，使用关键词分类: {str(e)}")
                result = _classify_intent_with_keywords(request.message)
                if isinstance(result, tuple):
                    intent, keyword_timing = result
                else:
                    intent = result
                    keyword_timing = 0
                method_used = "keywords_fallback"
                confidence = 0.6
        
        timing = time.time() - start_time
        
        # 确保intent是字符串类型
        intent_str = str(intent) if intent else "UNKNOWN"
        
        response = IntentClassifyResponse(
            intent=intent_str,
            confidence=confidence,
            method_used=method_used,
            timing=round(timing, 3),
            details={
                "message_length": len(request.message),
                "requested_method": request.method
            }
        )
        
        logger.info(f"✅ Debug意图分类完成 - 意图: {intent_str}, 方法: {method_used}, 耗时: {timing:.3f}秒")
        return response
        
    except Exception as e:
        timing = time.time() - start_time
        logger.error(f"❌ Debug意图分类失败 - 耗时: {timing:.3f}秒, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"意图分类失败: {str(e)}")

@app.post("/api/debug/generate-prompt", response_model=PromptGenerateResponse)
async def debug_generate_prompt(request: PromptGenerateRequest):
    """
    Debug接口：即时响应语生成测试
    支持不同类型的即时响应语生成
    """
    start_time = time.time()
    
    logger.info(f"🎯 Debug即时响应语生成请求 - 类型: {request.prompt_type}, 消息: {request.user_message[:50]}...")
    
    try:
        from src.nodes import generate_instant_response_with_llm, get_instant_response, should_show_instant_response
        
        # 将prompt_type映射到intent
        intent_mapping = {
            "general": "GENERAL_INQUIRY",
            "product": "PRODUCT_QUERY", 
            "price": "PRICE_INFO",
            "tech_specs": "TECH_SPECS",
            "purchase": "PURCHASE_INTENT"
        }
        intent = intent_mapping.get(request.prompt_type, "GENERAL_INQUIRY")
        
        # 首先检查是否应该显示即时响应语
        should_show = should_show_instant_response(intent, request.user_message)
        
        if not should_show:
            response = PromptGenerateResponse(
                prompt="[不需要显示即时响应语]",
                prompt_type=request.prompt_type,
                timing=round(time.time() - start_time, 3),
                fallback_used=False
            )
            logger.info(f"ℹ️ 简单问候或一般询问，不需要即时响应语")
            return response
        
        fallback_used = False
        try:
            # 尝试LLM生成
            prompt = generate_instant_response_with_llm(intent, request.user_message)
        except Exception as e:
            logger.warning(f"LLM生成即时响应语失败，使用预设: {str(e)}")
            # 使用预设即时响应语作为fallback
            prompt = get_instant_response(intent)
            fallback_used = True
        
        timing = time.time() - start_time
        
        response = PromptGenerateResponse(
            prompt=prompt,
            prompt_type=request.prompt_type,
            timing=round(timing, 3),
            fallback_used=fallback_used
        )
        
        logger.info(f"✅ Debug即时响应语生成完成 - 提示: '{prompt}', 耗时: {timing:.3f}秒, 使用fallback: {fallback_used}")
        return response
        
    except Exception as e:
        timing = time.time() - start_time
        logger.error(f"❌ Debug即时响应语生成失败 - 耗时: {timing:.3f}秒, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"即时响应语生成失败: {str(e)}")

@app.post("/api/debug/analyze-needs", response_model=NeedsAnalysisResponse)
async def debug_analyze_needs(request: NeedsAnalysisRequest):
    """
    Debug接口：用户需求分析测试
    分析用户消息中的具体需求
    """
    start_time = time.time()
    
    logger.info(f"📋 Debug需求分析请求 - 消息: {request.message[:50]}...")
    
    try:
        from src.nodes import analyze_needs
        from src.state import SalesAssistantState
        from langchain_core.messages import HumanMessage
        
        # 构建临时状态进行分析
        temp_state = SalesAssistantState(
            messages=[HumanMessage(content=request.message)]
        )
        
        # 执行需求分析
        result = analyze_needs(temp_state)
        
        timing = time.time() - start_time
        
        # 处理user_needs，确保是字典类型
        user_needs_dict = {}
        if result.get("user_needs"):
            user_needs = result["user_needs"]
            if hasattr(user_needs, 'dict'):
                # 如果是Pydantic模型，使用dict()方法
                user_needs_dict = user_needs.dict()
            elif hasattr(user_needs, '__dict__'):
                # 如果是普通对象，使用__dict__
                user_needs_dict = user_needs.__dict__
            elif isinstance(user_needs, dict):
                # 如果已经是字典
                user_needs_dict = user_needs
            else:
                # 其他情况，尝试转换为字典
                try:
                    user_needs_dict = dict(user_needs)
                except:
                    user_needs_dict = {"raw_data": str(user_needs)}
        
        response = NeedsAnalysisResponse(
            has_needs=bool(result.get("user_needs")),
            user_needs=user_needs_dict,
            timing=round(timing, 3),
            details={
                "message_length": len(request.message),
                "analysis_method": "llm_extraction"
            }
        )
        
        logger.info(f"✅ Debug需求分析完成 - 有需求: {response.has_needs}, 耗时: {timing:.3f}秒")
        return response
        
    except Exception as e:
        timing = time.time() - start_time
        logger.error(f"❌ Debug需求分析失败 - 耗时: {timing:.3f}秒, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"需求分析失败: {str(e)}")

@app.get("/api/debug/status")
async def debug_system_status():
    """
    Debug接口：系统状态检查
    返回系统各组件的状态信息
    """
    logger.info("🔧 Debug系统状态检查请求")
    
    try:
        status = {
            "timestamp": time.time(),
            "system": {
                "status": "running",
                "uptime": "N/A",  # 可以添加启动时间跟踪
                "memory_usage": "N/A"  # 可以添加内存监控
            },
            "components": {
                "sales_agent": "available",
                "custom_llm": "available",
                "database": "simulated",
                "web_interface": "running"
            },
            "conversations": {
                "active_sessions": len(conversations),
                "total_messages": sum(len(conv) for conv in conversations.values())
            },
            "api_endpoints": {
                "chat": "/api/chat",
                "chat_stream": "/api/chat/stream",
                "debug_intent": "/api/debug/intent-classify",
                "debug_prompt": "/api/debug/generate-prompt",
                "debug_needs": "/api/debug/analyze-needs",
                "debug_status": "/api/debug/status"
            }
        }
        
        logger.info(f"✅ Debug系统状态检查完成 - 活跃会话: {status['conversations']['active_sessions']}")
        return status
        
    except Exception as e:
        logger.error(f"❌ Debug系统状态检查失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"系统状态检查失败: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    
    logger.info("🚀 启动销售助手Web服务...")
    print("🚀 启动销售助手Web服务...")
    print("📱 前端界面: http://localhost:8000")
    print("📡 API文档: http://localhost:8000/docs")
    print("🔍 健康检查: http://localhost:8000/api/health")
    print("⚡ 流式接口: http://localhost:8000/api/chat/stream")
    print("📊 日志文件: logs/web_app.log")
    
    uvicorn.run(
        "web.web_app:app", 
        host=config['host'], 
        port=config['port'],
        reload=True,
        log_level="info"
    ) 