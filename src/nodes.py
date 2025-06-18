"""
销售助手节点实现
包含所有处理逻辑节点：需求分析、意图分类、数据查询、回复生成
每个节点都包含详细的性能监控和日志记录
"""
import json
import time
import logging
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage

from src.state import SalesAssistantState, UserNeeds, IntentType
# 延迟导入数据库实例避免循环依赖
# from src.database import product_db, price_db, specs_db, order_db
from src.custom_llm import create_custom_llm

# 配置日志
logger = logging.getLogger(__name__)

# 初始化LLM客户端
llm_client = create_custom_llm()

# LLM调用#1：需求分析节点
def analyze_needs(state: SalesAssistantState) -> Dict[str, Any]:
    """
    分析用户输入，提取关键需求信息
    """
    start_time = time.time()
    logger.info("📋 开始用户需求分析")
    
    messages = state.get("messages", [])
    if not messages:
        logger.warning("⚠️ 没有收到用户消息")
        return {"error_message": "没有收到用户消息"}
    
    user_message = messages[-1].content
    logger.info(f"📝 分析用户消息: {user_message[:100]}...")
    
    try:
        # 分析用户消息中的关键词
        analysis_start = time.time()
        user_message_lower = user_message.lower()
        
        # 确定产品类别
        if any(word in user_message_lower for word in ['笔记本', 'laptop', '电脑', 'macbook', 'thinkpad']):
            category = "laptop"
        elif any(word in user_message_lower for word in ['手机', 'phone', 'iphone', '电话']):
            category = "smartphone"
        elif any(word in user_message_lower for word in ['平板', 'ipad', 'tablet']):
            category = "tablet"
        else:
            category = "electronics"
        
        # 提取预算信息
        budget = None
        import re
        budget_match = re.search(r'(\d+).*?[元万千]', user_message)
        if budget_match:
            budget_num = int(budget_match.group(1))
            if '万' in user_message:
                budget = budget_num * 10000
            elif '千' in user_message:
                budget = budget_num * 1000
            else:
                budget = budget_num
        
        analysis_duration = time.time() - analysis_start
        
        # 创建UserNeeds对象
        user_needs = UserNeeds(
            category=category,
            budget=budget,
            use_case="general",
            preferred_brands=[],
            special_requirements=[]
        )
        
        total_duration = time.time() - start_time
        logger.info(f"✅ 用户需求分析完成 - 类别: {category}, 预算: {budget}, 分析耗时: {analysis_duration:.3f}s, 总耗时: {total_duration:.3f}s")
        
        return {
            "user_needs": user_needs,
            "current_step": "needs_analyzed",
            "timing_info": {
                "needs_analysis_duration": round(analysis_duration, 3),
                "needs_total_duration": round(total_duration, 3)
            }
        }
    except Exception as e:
        total_duration = time.time() - start_time
        logger.error(f"❌ 需求分析失败 - 耗时: {total_duration:.3f}s, 错误: {str(e)}")
        return {
            "error_message": f"需求分析失败: {str(e)}",
            "user_needs": UserNeeds()
        }


# 意图分类节点（基于关键词匹配）
def classify_intent(state: SalesAssistantState) -> Dict[str, Any]:
    """
    确定用户的主要意图，决定后续处理路径
    使用关键词匹配，避免LLM调用的复杂性和不稳定性
    """
    start_time = time.time()
    logger.info("🎯 开始意图分类")
    
    messages = state.get("messages", [])
    if not messages:
        logger.error("❌ 没有找到用户消息")
        return {"error_message": "没有找到用户消息"}
    user_message = messages[-1].content.lower()
    user_needs = state.get("user_needs")
    
    logger.info(f"DEBUG - 意图分类: 分析消息='{user_message[:50]}...'")
    
    # 基于关键词的意图分类
    classification_start = time.time()
    intent = IntentType.GENERAL_INQUIRY  # 默认意图
    
    # 价格相关关键词
    price_keywords = ['价格', '多少钱', '费用', '成本', '价位', '预算', '便宜', '贵', '优惠', '折扣']
    if any(keyword in user_message for keyword in price_keywords):
        intent = IntentType.PRICE_INFO
        logger.info(f"DEBUG - 匹配到价格意图: {intent}")
    
    # 技术规格关键词
    spec_keywords = ['参数', '配置', '规格', '性能', '处理器', '内存', '存储', '屏幕', '电池', '摄像头', 
                     '尺寸', '重量', '系统', '芯片', 'cpu', 'gpu', 'ram', '像素']
    if any(keyword in user_message for keyword in spec_keywords):
        intent = IntentType.TECH_SPECS
        logger.info(f"DEBUG - 匹配到技术规格意图: {intent}")
    
    # 产品推荐关键词（优先级最高）
    product_keywords = ['推荐', '建议', '哪个好', '选什么', '什么牌子', '介绍', '比较', '有什么', 
                       '什么型号', '款式', '类型', '种类', '需要一台', '要一台', '想要一台']
    if any(keyword in user_message for keyword in product_keywords):
        intent = IntentType.PRODUCT_QUERY
        logger.info(f"DEBUG - 匹配到产品查询意图: {intent}")
    
    # 购买意向关键词（在没有推荐关键词时才判断）
    elif any(keyword in user_message for keyword in ['购买', '买', '下单', '订购', '决定']):
        # 检查是否有明确的产品名称
        specific_products = ['macbook', 'iphone', 'ipad', 'thinkpad']
        if any(product in user_message for product in specific_products):
            intent = IntentType.PURCHASE_INTENT
            logger.info(f"DEBUG - 匹配到购买意图: {intent}")
        else:
            # 没有明确产品名称，可能是寻求推荐
            intent = IntentType.PRODUCT_QUERY
            logger.info(f"DEBUG - 转换为产品查询意图: {intent}")
    
    classification_duration = time.time() - classification_start
    total_duration = time.time() - start_time
    
    logger.info(f"DEBUG - 最终意图分类结果: {intent}")
    logger.info(f"✅ 意图分类完成 - 意图: {intent}, 分类耗时: {classification_duration:.3f}s, 总耗时: {total_duration:.3f}s")
    
    return {
        "current_intent": intent,
        "current_step": "intent_classified",
        "timing_info": {
            "intent_classification_duration": round(classification_duration, 3),
            "intent_total_duration": round(total_duration, 3)
        }
    }


# 产品推荐节点
def handle_product_query(state: SalesAssistantState) -> Dict[str, Any]:
    """处理产品查询，从数据库获取推荐产品"""
    start_time = time.time()
    logger.info("🛍️ 开始产品查询处理")
    
    user_needs = state.get("user_needs")
    
    if not user_needs:
        logger.warning("⚠️ 用户需求信息缺失")
        return {"error_message": "用户需求信息缺失"}
    
    try:
        # 数据库查询
        db_start = time.time()
        
        # 安全访问user_needs的属性
        category = getattr(user_needs, 'category', None) if user_needs else None
        budget = getattr(user_needs, 'budget', None) if user_needs else None
        preferred_brands = getattr(user_needs, 'preferred_brands', []) if user_needs else []
        
        # 查询产品数据库
        from src.database import product_db
        recommended_products = product_db.search_products(
            category=category,
            budget=budget,
            brand=preferred_brands[0] if preferred_brands else None
        )
        
        db_duration = time.time() - db_start
        total_duration = time.time() - start_time
        
        logger.info(f"✅ 产品查询完成 - 找到{len(recommended_products)}个产品, DB耗时: {db_duration:.3f}s, 总耗时: {total_duration:.3f}s")
        
        return {
            "recommended_products": recommended_products[:3],  # 最多推荐3个产品
            "current_step": "products_found",
            "timing_info": {
                "product_db_duration": round(db_duration, 3),
                "product_query_total_duration": round(total_duration, 3)
            }
        }
    except Exception as e:
        total_duration = time.time() - start_time
        logger.error(f"❌ 产品查询失败 - 耗时: {total_duration:.3f}s, 错误: {str(e)}")
        return {"error_message": f"产品查询失败: {str(e)}"}


# 价格查询节点
def handle_price_query(state: SalesAssistantState) -> Dict[str, Any]:
    """处理价格查询"""
    start_time = time.time()
    logger.info("💰 开始价格查询处理")
    
    messages = state.get("messages", [])
    if not messages:
        logger.error("❌ 没有找到用户消息")
        return {"error_message": "没有找到用户消息"}
    user_message = messages[-1].content
    
    try:
        # 从消息中提取产品名称
        extraction_start = time.time()
        product_name = None
        product_keywords = {
            'macbook': ['macbook', 'mac'],
            'iphone': ['iphone', '苹果手机'],
            'ipad': ['ipad', '平板'],
            'thinkpad': ['thinkpad', '联想']
        }
        
        user_message_lower = user_message.lower()
        for product, keywords in product_keywords.items():
            if any(keyword in user_message_lower for keyword in keywords):
                product_name = product
                break
        
        extraction_duration = time.time() - extraction_start
        
        # 数据库查询
        db_start = time.time()
        from src.database import price_db
        if product_name:
            price_info = price_db.get_price_info(product_name)
        else:
            # 没有找到具体产品，返回通用价格信息
            price_info = {"message": "请指定具体产品以获取价格信息"}
        
        db_duration = time.time() - db_start
        total_duration = time.time() - start_time
        
        logger.info(f"✅ 价格查询完成 - 产品: {product_name or '通用'}, 提取耗时: {extraction_duration:.3f}s, DB耗时: {db_duration:.3f}s, 总耗时: {total_duration:.3f}s")
        
        return {
            "price_info": price_info,
            "current_step": "price_found",
            "timing_info": {
                "price_extraction_duration": round(extraction_duration, 3),
                "price_db_duration": round(db_duration, 3),
                "price_query_total_duration": round(total_duration, 3)
            }
        }
    except Exception as e:
        total_duration = time.time() - start_time
        logger.error(f"❌ 价格查询失败 - 耗时: {total_duration:.3f}s, 错误: {str(e)}")
        return {"error_message": f"价格查询失败: {str(e)}"}


# 技术规格查询节点
def handle_tech_specs_query(state: SalesAssistantState) -> Dict[str, Any]:
    """处理技术规格查询"""
    start_time = time.time()
    logger.info("🔧 开始技术规格查询处理")
    
    messages = state.get("messages", [])
    if not messages:
        logger.error("❌ 没有找到用户消息")
        return {"error_message": "没有找到用户消息"}
    user_message = messages[-1].content
    
    try:
        # 从消息中提取产品名称
        extraction_start = time.time()
        product_name = None
        product_keywords = {
            'macbook': ['macbook', 'mac'],
            'iphone': ['iphone', '苹果手机'],
            'ipad': ['ipad', '平板'],
            'thinkpad': ['thinkpad', '联想']
        }
        
        user_message_lower = user_message.lower()
        for product, keywords in product_keywords.items():
            if any(keyword in user_message_lower for keyword in keywords):
                product_name = product
                break
        
        extraction_duration = time.time() - extraction_start
        
        # 数据库查询
        db_start = time.time()
        from src.database import specs_db
        if product_name:
            tech_specs = specs_db.get_detailed_specs(product_name)
        else:
            # 没有找到具体产品，返回通用规格信息
            tech_specs = {"message": "请指定具体产品以获取技术规格信息"}
        
        db_duration = time.time() - db_start
        total_duration = time.time() - start_time
        
        logger.info(f"✅ 技术规格查询完成 - 产品: {product_name or '通用'}, 提取耗时: {extraction_duration:.3f}s, DB耗时: {db_duration:.3f}s, 总耗时: {total_duration:.3f}s")
        
        return {
            "tech_specs": tech_specs,
            "current_step": "specs_found",
            "timing_info": {
                "specs_extraction_duration": round(extraction_duration, 3),
                "specs_db_duration": round(db_duration, 3),
                "specs_query_total_duration": round(total_duration, 3)
            }
        }
    except Exception as e:
        total_duration = time.time() - start_time
        logger.error(f"❌ 技术规格查询失败 - 耗时: {total_duration:.3f}s, 错误: {str(e)}")
        return {"error_message": f"技术规格查询失败: {str(e)}"}


# 订单处理节点
def handle_purchase_intent(state: SalesAssistantState) -> Dict[str, Any]:
    """处理购买意图"""
    start_time = time.time()
    logger.info("🛒 开始购买意图处理")
    
    user_needs = state.get("user_needs")
    recommended_products = state.get("recommended_products", [])
    
    try:
        # 创建订单处理
        order_start = time.time()
        from src.database import order_db
        
        # 如果有推荐产品，使用第一个产品创建订单
        if recommended_products:
            selected_product = recommended_products[0]
            order_info = order_db.create_order(
                product=selected_product,
                user_needs=user_needs
            )
        else:
            # 没有推荐产品，创建一般订单
            order_info = order_db.create_general_order(user_needs)
        
        order_duration = time.time() - order_start
        total_duration = time.time() - start_time
        
        logger.info(f"✅ 购买意图处理完成 - 订单ID: {order_info.get('order_id', 'N/A')}, 订单处理耗时: {order_duration:.3f}s, 总耗时: {total_duration:.3f}s")
        
        return {
            "order_info": order_info,
            "current_step": "order_created",
            "timing_info": {
                "order_creation_duration": round(order_duration, 3),
                "purchase_intent_total_duration": round(total_duration, 3)
            }
        }
    except Exception as e:
        total_duration = time.time() - start_time
        logger.error(f"❌ 购买意图处理失败 - 耗时: {total_duration:.3f}s, 错误: {str(e)}")
        return {"error_message": f"购买意图处理失败: {str(e)}"}


# LLM调用#3：回复生成节点
def generate_response(state: SalesAssistantState) -> Dict[str, Any]:
    """根据意图和收集的信息生成最终回复"""
    start_time = time.time()
    logger.info("💬 开始响应生成")
    
    intent = state.get("current_intent", IntentType.GENERAL_INQUIRY)
    
    try:
        # 根据意图选择不同的响应生成策略
        if intent == IntentType.PRODUCT_QUERY:
            result = _generate_product_response(state)
        elif intent == IntentType.PRICE_INFO:
            result = _generate_price_response(state)
        elif intent == IntentType.TECH_SPECS:
            result = _generate_specs_response(state)
        elif intent == IntentType.PURCHASE_INTENT:
            result = _generate_purchase_response(state)
        else:
            result = _generate_general_response(state)
        
        total_duration = time.time() - start_time
        logger.info(f"✅ 响应生成完成 - 意图: {intent}, 总耗时: {total_duration:.3f}s")
        
        # 合并时间信息
        if "timing_info" not in result:
            result["timing_info"] = {}
        result["timing_info"]["response_generation_total_duration"] = round(total_duration, 3)
        
        return result
        
    except Exception as e:
        total_duration = time.time() - start_time
        logger.error(f"❌ 响应生成失败 - 耗时: {total_duration:.3f}s, 错误: {str(e)}")
        return {
            "error_message": f"响应生成失败: {str(e)}",
            "messages": state.get("messages", []) + [AIMessage(content="抱歉，处理您的请求时出现了问题。")]
        }


def _generate_product_response(state: SalesAssistantState) -> Dict[str, Any]:
    """生成产品推荐回复"""
    start_time = time.time()
    logger.info("🛍️ 生成产品推荐回复")
    
    recommended_products = state.get("recommended_products", [])
    user_needs = state.get("user_needs")
    
    # 使用LLM生成个性化推荐回复
    llm_result = _invoke_llm_for_response(
        prompt_type="product_recommendation",
        context={
            "products": recommended_products,
            "user_needs": user_needs.__dict__ if user_needs else {}
        },
        use_stream=True  # 产品推荐也使用流式以获得更快的首个chunk
    )
    
    total_duration = time.time() - start_time
    logger.info(f"✅ 产品推荐回复生成完成 - 耗时: {total_duration:.3f}s")
    
    # 更新消息历史
    messages = state.get("messages", [])
    if "ai_message" in llm_result:
        messages.append(llm_result["ai_message"])
    
    return {
        "response": llm_result.get("response", ""),
        "messages": messages,
        "timing_info": {
            **llm_result.get("timing_info", {}),
            "product_response_duration": round(total_duration, 3)
        }
    }


def _generate_price_response(state: SalesAssistantState) -> Dict[str, Any]:
    """生成价格查询回复"""
    start_time = time.time()
    logger.info("💰 生成价格查询回复")
    
    price_info = state.get("price_info", {})
    
    # 使用LLM生成价格回复
    llm_result = _invoke_llm_for_response(
        prompt_type="price_inquiry",
        context={"price_info": price_info},
        use_stream=True  # 价格查询也使用流式以获得更快的首个chunk
    )
    
    total_duration = time.time() - start_time
    logger.info(f"✅ 价格查询回复生成完成 - 耗时: {total_duration:.3f}s")
    
    # 更新消息历史
    messages = state.get("messages", [])
    if "ai_message" in llm_result:
        messages.append(llm_result["ai_message"])
    
    return {
        "response": llm_result.get("response", ""),
        "messages": messages,
        "timing_info": {
            **llm_result.get("timing_info", {}),
            "price_response_duration": round(total_duration, 3)
        }
    }


def _generate_specs_response(state: SalesAssistantState) -> Dict[str, Any]:
    """生成技术规格回复"""
    start_time = time.time()
    logger.info("🔧 生成技术规格回复")
    
    tech_specs = state.get("tech_specs", {})
    
    # 使用LLM生成技术规格回复
    llm_result = _invoke_llm_for_response(
        prompt_type="tech_specs",
        context={"tech_specs": tech_specs},
        use_stream=True  # 技术规格使用流式以提供更好的用户体验
    )
    
    total_duration = time.time() - start_time
    logger.info(f"✅ 技术规格回复生成完成 - 耗时: {total_duration:.3f}s")
    
    # 更新消息历史
    messages = state.get("messages", [])
    if "ai_message" in llm_result:
        messages.append(llm_result["ai_message"])
    
    return {
        "response": llm_result.get("response", ""),
        "messages": messages,
        "timing_info": {
            **llm_result.get("timing_info", {}),
            "specs_response_duration": round(total_duration, 3)
        }
    }


def _generate_purchase_response(state: SalesAssistantState) -> Dict[str, Any]:
    """生成购买意图回复"""
    start_time = time.time()
    logger.info("🛒 生成购买意图回复")
    
    order_info = state.get("order_info", {})
    
    # 使用LLM生成购买指导回复
    llm_result = _invoke_llm_for_response(
        prompt_type="purchase_guidance",
        context={"order_info": order_info},
        use_stream=True  # 购买指导使用流式以提供更好的用户体验
    )
    
    total_duration = time.time() - start_time
    logger.info(f"✅ 购买意图回复生成完成 - 耗时: {total_duration:.3f}s")
    
    # 更新消息历史
    messages = state.get("messages", [])
    if "ai_message" in llm_result:
        messages.append(llm_result["ai_message"])
    
    return {
        "response": llm_result.get("response", ""),
        "messages": messages,
        "timing_info": {
            **llm_result.get("timing_info", {}),
            "purchase_response_duration": round(total_duration, 3)
        }
    }


def _generate_general_response(state: SalesAssistantState) -> Dict[str, Any]:
    """生成一般咨询回复"""
    start_time = time.time()
    logger.info("❓ 生成一般咨询回复")
    
    messages = state.get("messages", [])
    user_message = messages[-1].content if messages else ""
    
    # 使用LLM生成一般回复
    llm_result = _invoke_llm_for_response(
        prompt_type="general_inquiry",
        context={"user_message": user_message},
        use_stream=True  # 一般咨询使用流式以提供更好的用户体验
    )
    
    total_duration = time.time() - start_time
    logger.info(f"✅ 一般咨询回复生成完成 - 耗时: {total_duration:.3f}s")
    
    # 更新消息历史
    messages = state.get("messages", [])
    if "ai_message" in llm_result:
        messages.append(llm_result["ai_message"])
    
    return {
        "response": llm_result.get("response", ""),
        "messages": messages,
        "timing_info": {
            **llm_result.get("timing_info", {}),
            "general_response_duration": round(total_duration, 3)
        }
    }


def _invoke_llm_for_response(prompt_type: str, context: Dict[str, Any], use_stream: bool = True) -> Dict[str, Any]:
    """
    统一的LLM调用方法，包含详细的性能监控
    """
    start_time = time.time()
    logger.info(f"🧠 开始LLM调用 - 类型: {prompt_type}, 流式: {use_stream}")
    
    try:
        # 根据prompt类型构建不同的提示词
        prompts = {
            "product_recommendation": """
作为销售助手，基于用户需求推荐产品：

用户需求：{user_needs}
推荐产品：{products}

请简洁推荐，突出关键优势。
""",
            "price_inquiry": """
作为销售助手，提供简洁的价格信息：

价格信息：{price_info}

请简洁回复价格和购买建议。
""",
            "tech_specs": """
作为专业的销售助手，为用户详细介绍产品的技术规格：

技术规格：{tech_specs}

请用通俗易懂的语言解释技术参数，突出关键优势。回复要专业、易懂。
""",
            "purchase_guidance": """
作为专业的销售助手，为用户提供购买指导：

订单信息：{order_info}

请提供购买流程、付款方式、配送信息等详细指导。回复要详细、实用。
""",
            "general_inquiry": """
作为专业的销售助手，回答用户的一般咨询：

用户问题：{user_message}

请提供有帮助的、专业的回答。如果涉及产品推荐，可以引导用户提供更多需求信息。
"""
        }
        
        prompt_template = prompts.get(prompt_type, prompts["general_inquiry"])
        formatted_prompt = prompt_template.format(**context)
        
        # 创建LLM客户端
        llm_creation_start = time.time()
        llm = create_custom_llm(temperature=0.7, max_tokens=500)  # 减少token数量以加快生成
        llm_creation_duration = time.time() - llm_creation_start
        
        # 调用LLM
        llm_call_start = time.time()
        
        # 这里需要根据实际的LLM客户端接口调用
        # 由于使用的是自定义LLM，需要适配实际的调用方式
        response_obj = llm.invoke(formatted_prompt)
        # 提取实际的文本内容
        if hasattr(response_obj, 'content'):
            response = response_obj.content
        else:
            response = str(response_obj)
        
        llm_call_duration = time.time() - llm_call_start
        total_duration = time.time() - start_time
        
        logger.info(f"✅ LLM调用完成 - 类型: {prompt_type}, LLM创建: {llm_creation_duration:.3f}s, LLM调用: {llm_call_duration:.3f}s, 总耗时: {total_duration:.3f}s")
        
        # 创建回复消息
        ai_message = AIMessage(content=str(response))
        
        return {
            "response": str(response),  # 直接返回响应内容
            "ai_message": ai_message,
            "current_step": "response_generated",
            "timing_info": {
                "llm_creation_duration": round(llm_creation_duration, 3),
                "llm_call_duration": round(llm_call_duration, 3),
                "llm_total_duration": round(total_duration, 3)
            }
        }
        
    except Exception as e:
        total_duration = time.time() - start_time
        logger.error(f"❌ LLM调用失败 - 类型: {prompt_type}, 耗时: {total_duration:.3f}s, 错误: {str(e)}")
        
        # 返回错误回复
        error_response = "抱歉，我现在无法处理您的请求，请稍后再试。"
        error_message = AIMessage(content=error_response)
        
        return {
            "response": error_response,
            "ai_message": error_message,
            "error_message": f"LLM调用失败: {str(e)}",
            "timing_info": {
                "llm_error_duration": round(total_duration, 3)
            }
        } 