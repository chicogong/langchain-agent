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
from langchain_core.messages import HumanMessage

# 延迟导入sales_agent避免启动时的依赖问题
# from src.sales_agent import graph

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/web_app.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# 确保日志目录存在
os.makedirs('logs', exist_ok=True)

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
        
        logger.info(f"🎯 请求处理完成 - 意图: {debug_info['intent']}, 总耗时: {total_duration:.3f}秒")
        logger.info(f"📤 助手回复长度: {len(assistant_message)}字符")
        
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
        logger.info(f"✅ 非流式请求完成 - 总耗时: {request_duration:.3f}秒")
        
        return response_data
        
    except HTTPException as e:
        request_duration = time.time() - request_start
        logger.error(f"❌ 非流式请求失败 - 耗时: {request_duration:.3f}秒, 错误: {e.detail}")
        raise e
    except Exception as e:
        request_duration = time.time() - request_start
        logger.error(f"💥 非流式请求异常 - 耗时: {request_duration:.3f}秒, 错误: {str(e)}")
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
            # 先进行意图识别和数据查询（非LLM部分）
            process_start = time.time()
            
            # 创建初始状态
            from src.state import SalesAssistantState
            from langchain_core.messages import HumanMessage
            
            initial_state = SalesAssistantState(
                messages=[HumanMessage(content=request.message)],
                conversation_id=request.conversation_id,
                current_step="initialized"
            )
            
            # 执行非LLM步骤：意图识别、数据查询等
            from src.nodes import classify_intent, analyze_needs, handle_product_query, handle_price_query, handle_tech_specs_query, handle_purchase_intent
            
            logger.info("🔍 开始意图识别")
            intent_result = classify_intent(initial_state)
            state = initial_state.copy()  # 保持原始状态
            state.update(intent_result)   # 只更新意图结果
            
            intent = state.get("current_intent", "general")
            logger.info(f"✅ 意图识别完成 - 意图: {intent}")
            
            # 根据意图执行相应的数据查询
            if intent == "PRODUCT_QUERY":
                logger.info("🛍️ 执行产品查询")
                needs_result = analyze_needs(state)
                state.update(needs_result)
                product_result = handle_product_query(state)
                state.update(product_result)
            elif intent == "PRICE_INFO":
                logger.info("💰 执行价格查询")
                price_result = handle_price_query(state)
                logger.info(f"DEBUG - 价格查询结果: {price_result}")
                if "error_message" not in price_result:
                    state.update(price_result)
                else:
                    logger.error(f"价格查询失败: {price_result['error_message']}")
                    # 设置默认价格信息以避免格式化错误
                    state["price_info"] = {"message": "价格查询失败，请稍后重试"}
            elif intent == "TECH_SPECS":
                logger.info("🔧 执行技术规格查询")
                specs_result = handle_tech_specs_query(state)
                state.update(specs_result)
            elif intent == "PURCHASE_INTENT":
                logger.info("🛒 执行购买意图处理")
                purchase_result = handle_purchase_intent(state)
                state.update(purchase_result)
            
            pre_llm_duration = time.time() - process_start
            logger.info(f"🔄 预处理完成 - 耗时: {pre_llm_duration:.3f}秒")
            
            # 发送调试信息
            debug_data = {
                "type": "debug",
                "data": {
                    "intent": intent,
                    "debug_info": {
                        "intent": intent,
                        "step": state.get("current_step", "未知"),
                        "has_user_needs": bool(state.get("user_needs")),
                        "has_products": len(state.get("recommended_products", [])) > 0,
                        "has_price_info": bool(state.get("price_info")),
                        "has_tech_specs": bool(state.get("tech_specs")),
                        "has_order_info": bool(state.get("order_info")),
                    },
                    "timing_info": {
                        "pre_llm_duration": round(pre_llm_duration, 3)
                    }
                }
            }
            yield f"data: {json.dumps(debug_data, ensure_ascii=False)}\n\n"
            
            # 现在开始真正的流式LLM调用
            logger.info("🧠 开始流式LLM调用")
            llm_start = time.time()
            
            # 准备LLM上下文
            context = {}
            prompt_type = "general_inquiry"
            
            if intent == "PRODUCT_QUERY":
                prompt_type = "product_recommendation"
                context = {
                    "products": state.get("recommended_products", []),
                    "user_needs": state.get("user_needs", {})
                }
            elif intent == "PRICE_INFO":
                prompt_type = "price_inquiry"
                price_info = state.get("price_info", {})
                logger.info(f"DEBUG - 从状态获取的price_info: {price_info}")
                
                # 如果price_info是PriceInfo对象，转换为字典
                if hasattr(price_info, '__dict__'):
                    price_info_dict = price_info.__dict__.copy()
                    # 处理None值
                    for key, value in price_info_dict.items():
                        if value is None:
                            price_info_dict[key] = "无"
                    price_info = price_info_dict
                elif price_info is None:
                    price_info = {"message": "价格信息暂时不可用"}
                    
                context = {"price_info": price_info}
                logger.info(f"DEBUG - 最终context: {context}")
            elif intent == "TECH_SPECS":
                prompt_type = "tech_specs"
                tech_specs = state.get("tech_specs", {})
                if tech_specs is None:
                    tech_specs = {"message": "技术规格信息暂时不可用"}
                context = {"tech_specs": tech_specs}
            elif intent == "PURCHASE_INTENT":
                prompt_type = "purchase_guidance"
                order_info = state.get("order_info", {})
                if order_info is None:
                    order_info = {"message": "订单信息暂时不可用"}
                context = {"order_info": order_info}
            else:
                context = {"user_message": request.message}
            
            # 使用优化的LLM调用（非流式但快速）
            from src.custom_llm import create_custom_llm
            llm = create_custom_llm(temperature=0.7, max_tokens=200, timeout=15)  # 优化参数：减少token，增加超时
            
            # 构建prompt
            prompts = {
                "product_recommendation": "作为销售助手，基于用户需求推荐产品：\n\n用户需求：{user_needs}\n推荐产品：{products}\n\n请简洁推荐，突出关键优势。",
                "price_inquiry": "作为销售助手，提供简洁的价格信息：\n\n价格信息：{price_info}\n\n请简洁回复价格和购买建议。",
                "tech_specs": "作为销售助手，介绍产品技术规格：\n\n技术规格：{tech_specs}\n\n请简洁介绍关键技术参数。",
                "purchase_guidance": "作为销售助手，提供购买指导：\n\n订单信息：{order_info}\n\n请提供购买流程指导。",
                "general_inquiry": "作为销售助手，回答用户咨询：\n\n用户问题：{user_message}\n\n请提供有帮助的回答。"
            }
            
            prompt_template = prompts.get(prompt_type, prompts["general_inquiry"])
            formatted_prompt = prompt_template.format(**context)
            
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
                    
                    logger.info(f"📦 发送真实chunk #{chunk_count} - 内容: '{content_chunk}', 累计长度: {len(response_text)}字符")
                    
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
            
            logger.info(f"✅ 真正流式请求完成 - 总耗时: {total_duration:.3f}秒, 共{chunk_count}个chunks")
            
        except Exception as e:
            error_duration = time.time() - request_start
            logger.error(f"💥 流式请求异常 - 耗时: {error_duration:.3f}秒, 错误: {str(e)}")
            logger.error(f"📋 详细错误信息:")
            logger.error(f"   - 异常类型: {type(e).__name__}")
            logger.error(f"   - 异常消息: {str(e)}")
            logger.error(f"   - 请求消息: {request.message}")
            logger.error(f"   - 会话ID: {request.conversation_id}")
            logger.error(f"🔍 完整堆栈信息:")
            logger.error(traceback.format_exc())
            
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
        host="0.0.0.0", 
        port=8000,
        reload=True,
        log_level="info"
    ) 