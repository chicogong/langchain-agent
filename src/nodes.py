"""
销售助手核心节点实现模块

本模块包含销售助手的所有核心处理逻辑节点：
- 用户需求分析 (analyze_needs)
- 意图分类 (classify_intent) 
- 产品查询处理 (handle_product_query)
- 价格查询处理 (handle_price_query)
- 技术规格查询处理 (handle_tech_specs_query)
- 购买意图处理 (handle_purchase_intent)
- 回复生成 (generate_response)

每个节点都包含详细的性能监控、错误处理和日志记录。
支持LLM生成的动态口语化提示语功能。

作者: Sales Assistant Team
版本: 2.0
"""

import json
import time
import logging
import random
import re
from typing import Dict, Any, Optional, Tuple

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage

from src.state import SalesAssistantState, UserNeeds, IntentType
# 延迟导入数据库实例避免循环依赖
# from src.database import product_db, price_db, specs_db, order_db
from src.custom_llm import create_custom_llm

# ================================
# 配置和常量定义
# ================================

# 配置日志记录器
logger = logging.getLogger(__name__)

# 初始化全局LLM客户端
llm_client = create_custom_llm()

# 口语化即时响应语映射
INSTANT_RESPONSE_PROMPTS = {
    "product_query": ["稍等", "我看看", "让我看看"],
    "price_query": ["稍等", "我查查", "等等"],
    "tech_specs": ["嗯", "我看下", "稍等"],
    "purchase_intent": ["好的", "明白了", "了解"],
    "complex_analysis": ["稍等", "我想想", "嗯"],
}

# 产品类别关键词映射
CATEGORY_KEYWORDS = {
    "laptop": ['笔记本', 'laptop', '电脑', 'macbook', 'thinkpad'],
    "smartphone": ['手机', 'phone', 'iphone', '电话'],
    "tablet": ['平板', 'ipad', 'tablet']
}

# 意图分类关键词映射
INTENT_KEYWORDS = {
    IntentType.PRICE_INFO: ['价格', '多少钱', '费用', '成本', '价位', '预算', '便宜', '贵', '优惠', '折扣'],
    IntentType.TECH_SPECS: ['参数', '配置', '规格', '性能', '处理器', '内存', '存储', '屏幕', '电池', '摄像头', 
                           '尺寸', '重量', '系统', '芯片', 'cpu', 'gpu', 'ram', '像素'],
    IntentType.PRODUCT_QUERY: ['推荐', '建议', '哪个好', '选什么', '什么牌子', '介绍', '比较', '有什么', 
                              '什么型号', '款式', '类型', '种类', '需要一台', '要一台', '想要一台'],
    IntentType.PURCHASE_INTENT: ['购买', '买', '下单', '订购', '决定']
}

# ================================
# 工具函数 - Prompt构建
# ================================

def get_prompt_template(prompt_type: str) -> str:
    """
    获取指定类型的prompt模板
    
    Args:
        prompt_type: prompt类型 (product_recommendation, price_inquiry, tech_specs, purchase_guidance, general_inquiry)
        
    Returns:
        str: prompt模板字符串
    """
    prompts = {
        "product_recommendation": """
你是一个经验丰富的销售顾问，像朋友聊天一样给用户推荐产品。

{conversation_history}用户需求：{user_needs}
推荐产品：{products}

请用轻松自然的语气推荐产品，就像朋友在给建议一样：
- 不要太正式，要亲切自然
- 可以用我觉得、建议你、这个不错这样的口语表达
- 解释为什么推荐，但不要太长篇大论
- 语气要真诚热情，像真的想帮用户找到合适产品
- 如果有对话历史，要考虑之前聊过的内容，保持连贯性

重要要求：回复必须是纯文字，不能使用任何表情符号、markdown格式符号、特殊符号等，只用普通文字回复。
""",
        "price_inquiry": """
你是个熟悉市场行情的销售，用自然的语气告诉用户价格。

{conversation_history}价格信息：{price_info}

请用自然亲切的语气回答价格问题：
- 像朋友聊天一样，不要太正式
- 可以说这个价位是、大概要、现在的价格这样的表达
- 如果有优惠可以提一下，但别太推销
- 语气要实在，不夸张
- 如果有对话历史，要考虑用户之前问过的产品，保持连贯性

重要要求：回复必须是纯文字，不能使用任何表情符号、markdown格式符号、特殊符号等，只用普通文字回复。
""",
        "tech_specs": """
你是个懂技术但会说人话的顾问，用通俗的话介绍产品配置。

{conversation_history}技术规格：{tech_specs}

请用通俗易懂的话介绍配置：
- 不要太技术化，要让普通人听得懂
- 可以用比喻，比如这个配置挺不错的、够用了
- 重点说用户关心的，别全部列一遍
- 语气要轻松，像在给朋友解释
- 如果有对话历史，要结合用户之前的需求来介绍配置

重要要求：回复必须是纯文字，不能使用任何表情符号、markdown格式符号、特殊符号等，只用普通文字回复。
""",
        "purchase_guidance": """
你是个贴心的销售，帮助用户完成购买。

{conversation_history}订单信息：{order_info}

请用温暖贴心的语气指导购买：
- 语气要温和，像朋友在帮忙
- 可以说你看这样、我帮你、放心这个这样的表达
- 让用户感到安心和被照顾
- 别太着急，要有耐心
- 如果有对话历史，要基于之前的讨论来指导购买

重要要求：回复必须是纯文字，不能使用任何表情符号、markdown格式符号、特殊符号等，只用普通文字回复。
""",
        "general_inquiry": """
你是个友善的客服，用自然的语气回答用户问题。

{conversation_history}用户问题：{user_message}

请用友好自然的语气回答：
- 就像平常聊天一样，别太正式
- 可以用嗯、是这样的、我来告诉你这样的开头
- 语气要温和友善，让用户感到舒服
- 如果不确定可以诚实说我了解一下或稍等我确认下
- 如果有对话历史，要考虑之前聊过的内容，保持对话连贯

重要要求：回复必须是纯文字，不能使用任何表情符号、markdown格式符号、特殊符号等，只用普通文字回复。
"""
    }
    
    return prompts.get(prompt_type, prompts["general_inquiry"])


def format_prompt(prompt_type: str, context: Dict[str, Any]) -> str:
    """
    格式化指定类型的prompt，支持对话历史
    
    Args:
        prompt_type: prompt类型
        context: 上下文数据，可包含conversation_history
        
    Returns:
        str: 格式化后的prompt
    """
    template = get_prompt_template(prompt_type)
    
    # 处理对话历史
    conversation_history = context.get("conversation_history", [])
    if conversation_history:
        # 格式化对话历史
        history_text = _format_conversation_history(conversation_history)
        context = context.copy()  # 创建副本以避免修改原始数据
        context["conversation_history"] = history_text
    else:
        context = context.copy()
        context["conversation_history"] = ""
    
    return template.format(**context)


def _format_conversation_history(messages: list) -> str:
    """
    格式化对话历史为文本
    
    Args:
        messages: LangChain消息列表
        
    Returns:
        str: 格式化的对话历史
    """
    if not messages:
        return ""
    
    # 只保留最近的5轮对话，避免prompt过长
    recent_messages = messages[-10:] if len(messages) > 10 else messages
    
    formatted_lines = []
    for msg in recent_messages:
        if hasattr(msg, 'content'):
            content = msg.content
            if hasattr(msg, '__class__'):
                msg_type = msg.__class__.__name__
                if 'Human' in msg_type or 'User' in msg_type:
                    formatted_lines.append(f"用户: {content}")
                elif 'AI' in msg_type or 'Assistant' in msg_type:
                    formatted_lines.append(f"助手: {content}")
    
    if formatted_lines:
        return "对话历史:\n" + "\n".join(formatted_lines) + "\n\n"
    else:
        return ""

# ================================
# 工具函数 - 提示语生成
# ================================

def should_show_instant_response(intent: str, user_message: str) -> bool:
    """
    判断是否需要显示即时响应语
    只在以下情况显示：
    1. 需要查询产品/价格/规格等复杂操作
    2. 消息较长且复杂
    3. 明确表达购买意向
    """
    # 简单问候和一般询问不显示
    if intent == IntentType.GENERAL_INQUIRY:
        # 检查是否是简单问候
        simple_greetings = ['你好', 'hi', 'hello', '您好', '早上好', '下午好', '晚上好', 
                          '谢谢', '再见', 'bye', '好的', '嗯', '是的', '不是']
        user_msg_lower = user_message.lower().strip()
        if any(greeting in user_msg_lower for greeting in simple_greetings):
            return False
        # 如果消息很短（少于10个字符）且没有明确需求，不显示
        if len(user_message.strip()) < 10:
            return False
    
    # 需要复杂处理的意图都显示即时响应语
    if intent in [IntentType.PRODUCT_QUERY, IntentType.PRICE_INFO, 
                  IntentType.TECH_SPECS, IntentType.PURCHASE_INTENT]:
        return True
    
    # 消息较长且复杂的情况
    if len(user_message.strip()) > 20:
        complex_keywords = ['推荐', '比较', '分析', '选择', '建议', '咨询', '了解', '详细']
        if any(keyword in user_message for keyword in complex_keywords):
            return True
    
    return False

def get_instant_response(intent: str) -> str:
    """
    根据意图获取合适的即时响应语
    """
    intent_mapping = {
        IntentType.PRODUCT_QUERY: "product_query",
        IntentType.PRICE_INFO: "price_query",
        IntentType.TECH_SPECS: "tech_specs",
        IntentType.PURCHASE_INTENT: "purchase_intent"
    }
    
    prompt_type = intent_mapping.get(intent, "complex_analysis")
    prompts = INSTANT_RESPONSE_PROMPTS.get(prompt_type, ["正在处理中..."])
    
    # 随机选择一个提示语
    return random.choice(prompts)

def generate_instant_response_with_llm(intent: str, user_message: str = "") -> str:
    """
    使用LLM生成个性化的口语化处理提示语
    
    这个函数会根据用户的具体消息内容，使用LLM生成更贴合语境的处理提示语。
    如果LLM生成失败或生成的内容不合理，会自动降级到预设的提示语。
    
    Args:
        intent: 意图类型
        user_message: 用户的原始消息，用于生成个性化提示
        
    Returns:
        str: 生成的口语化提示语（2-4字）
        
    Examples:
        >>> generate_instant_response_with_llm("specs_query", "MacBook Pro的配置怎么样？")
        "查配置"
        >>> generate_instant_response_with_llm("price_query", "iPhone多少钱？")
        "查价格"
    """
    try:
        # 创建快速响应的LLM实例
        llm = create_custom_llm(temperature=0.0, max_tokens=10, timeout=5)
        
        # 构建针对不同意图类型的prompt模板
        prompt_templates = {
            "PRODUCT_QUERY": f"用户想了解产品：{user_message}\n\n请生成一个2-4字的自然口语化响应，像人说话一样，表示正在处理。例如：'稍等'、'我看看'、'让我看看'等。只输出响应语，不要其他内容。",
            "PRICE_INFO": f"用户询问价格：{user_message}\n\n请生成一个2-4字的自然口语化响应，像人说话一样，表示正在处理。例如：'稍等'、'我查查'、'等等'等。只输出响应语，不要其他内容。",
            "TECH_SPECS": f"用户询问规格：{user_message}\n\n请生成一个2-4字的自然口语化响应，像人说话一样，表示正在处理。例如：'嗯'、'我看下'、'稍等'等。只输出响应语，不要其他内容。",
            "PURCHASE_INTENT": f"用户想购买：{user_message}\n\n请生成一个2-4字的自然口语化响应，像人说话一样，表示理解和处理。例如：'好的'、'明白了'、'了解'等。只输出响应语，不要其他内容。",
            "GENERAL_INQUIRY": f"用户说：{user_message}\n\n请生成一个2-4字的自然口语化响应，像人说话一样，表示正在处理。例如：'稍等'、'我想想'、'嗯'等。只输出响应语，不要其他内容。"
        }
        
        prompt = prompt_templates.get(intent, prompt_templates["GENERAL_INQUIRY"])
        
        # 调用LLM生成提示语
        response = llm.invoke(prompt)
        
        # 处理LLM返回的AIMessage对象
        if hasattr(response, 'content'):
            generated_prompt = response.content.strip()
        else:
            generated_prompt = str(response).strip()
        
        # 验证生成的提示语是否符合要求
        if _is_valid_prompt(generated_prompt):
            logger.info(f"🎯 LLM生成处理提示: {generated_prompt}")
            return generated_prompt
        else:
            logger.warning(f"⚠️ LLM生成的提示语不合理: {generated_prompt}，使用备用方案")
            return get_instant_response(intent)
            
    except Exception as e:
        logger.error(f"❌ LLM生成处理提示失败: {str(e)}，使用备用方案")
        return get_instant_response(intent)


def _is_valid_prompt(prompt: str) -> bool:
    """
    验证生成的提示语是否合理
    
    Args:
        prompt: 待验证的提示语
        
    Returns:
        bool: 是否有效
    """
    return (
        len(prompt) <= 4 and  # 最多4个字
        len(prompt) >= 1 and  # 最少2个字
        '\n' not in prompt and
        not prompt.startswith('生成') and  # 避免生成指令性文本
        not prompt.startswith('请') and
        '...' not in prompt and  # 避免省略号
        '。' not in prompt  # 避免句号
    )

# ================================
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


def _classify_intent_with_llm(user_message: str) -> str:
    """
    使用LLM进行意图分类
    返回意图类型字符串，失败时抛出异常
    """
    logger.info("🧠 尝试使用LLM进行意图分类")
    llm_start = time.time()
    
    try:
        # 创建LLM实例，使用低温度确保一致性
        llm = create_custom_llm(temperature=0, max_tokens=50)
        
        # 构建意图分类提示词
        prompt = f"""
请分析以下用户消息的意图，从以下选项中选择一个：

1. PRODUCT_QUERY - 产品咨询和推荐（用户询问产品推荐、比较、介绍等）
2. PRICE_INFO - 价格查询（用户询问价格、费用、优惠等）
3. TECH_SPECS - 技术规格（用户询问配置、参数、性能等）
4. PURCHASE_INTENT - 购买意向（用户明确表达购买特定产品）
5. GENERAL_INQUIRY - 一般咨询（其他类型的询问）

用户消息："{user_message}"

请只返回对应的意图类型，不要包含其他内容。
"""
        
        # 调用LLM
        response = llm.invoke(prompt)
        
        # 提取响应内容
        if hasattr(response, 'content'):
            intent_text = response.content.strip()
        else:
            intent_text = str(response).strip()
        
        # 验证并映射意图
        intent_mapping = {
            'PRODUCT_QUERY': IntentType.PRODUCT_QUERY,
            'PRICE_INFO': IntentType.PRICE_INFO,
            'TECH_SPECS': IntentType.TECH_SPECS,
            'PURCHASE_INTENT': IntentType.PURCHASE_INTENT,
            'GENERAL_INQUIRY': IntentType.GENERAL_INQUIRY
        }
        
        intent = intent_mapping.get(intent_text, None)
        if intent is None:
            raise ValueError(f"LLM返回了无效的意图类型: {intent_text}")
        
        llm_duration = time.time() - llm_start
        logger.info(f"✅ LLM意图分类成功 - 意图: {intent}, 耗时: {llm_duration:.3f}s")
        
        return intent, llm_duration
        
    except Exception as e:
        llm_duration = time.time() - llm_start
        logger.warning(f"⚠️ LLM意图分类失败 - 耗时: {llm_duration:.3f}s, 错误: {str(e)}")
        raise e


def _classify_intent_with_keywords(user_message: str) -> str:
    """
    使用关键词匹配进行意图分类（降级方案）
    """
    logger.info("🔍 使用关键词匹配进行意图分类")
    keyword_start = time.time()
    
    user_message_lower = user_message.lower()
    intent = IntentType.GENERAL_INQUIRY  # 默认意图
    
    # 价格相关关键词
    price_keywords = ['价格', '多少钱', '费用', '成本', '价位', '预算', '便宜', '贵', '优惠', '折扣']
    if any(keyword in user_message_lower for keyword in price_keywords):
        intent = IntentType.PRICE_INFO
        logger.info(f"🔍 关键词匹配到价格意图: {intent}")
    
    # 技术规格关键词
    spec_keywords = ['参数', '配置', '规格', '性能', '处理器', '内存', '存储', '屏幕', '电池', '摄像头', 
                     '尺寸', '重量', '系统', '芯片', 'cpu', 'gpu', 'ram', '像素']
    if any(keyword in user_message_lower for keyword in spec_keywords):
        intent = IntentType.TECH_SPECS
        logger.info(f"🔍 关键词匹配到技术规格意图: {intent}")
    
    # 产品推荐关键词（优先级最高）
    product_keywords = ['推荐', '建议', '哪个好', '选什么', '什么牌子', '介绍', '比较', '有什么', 
                       '什么型号', '款式', '类型', '种类', '需要一台', '要一台', '想要一台']
    if any(keyword in user_message_lower for keyword in product_keywords):
        intent = IntentType.PRODUCT_QUERY
        logger.info(f"🔍 关键词匹配到产品查询意图: {intent}")
    
    # 购买意向关键词（在没有推荐关键词时才判断）
    elif any(keyword in user_message_lower for keyword in ['购买', '买', '下单', '订购', '决定']):
        # 检查是否有明确的产品名称
        specific_products = ['macbook', 'iphone', 'ipad', 'thinkpad']
        if any(product in user_message_lower for product in specific_products):
            intent = IntentType.PURCHASE_INTENT
            logger.info(f"🔍 关键词匹配到购买意图: {intent}")
        else:
            # 没有明确产品名称，可能是寻求推荐
            intent = IntentType.PRODUCT_QUERY
            logger.info(f"🔍 关键词转换为产品查询意图: {intent}")
    
    keyword_duration = time.time() - keyword_start
    logger.info(f"✅ 关键词意图分类完成 - 意图: {intent}, 耗时: {keyword_duration:.3f}s")
    
    return intent, keyword_duration


# 意图分类节点（LLM优先，关键词降级）
def classify_intent(state: SalesAssistantState) -> Dict[str, Any]:
    """
    确定用户的主要意图，决定后续处理路径
    优先使用LLM分类，失败时降级为关键词匹配
    """
    start_time = time.time()
    logger.info("🎯 开始意图分类")
    
    messages = state.get("messages", [])
    if not messages:
        logger.error("❌ 没有找到用户消息")
        return {"error_message": "没有找到用户消息"}
    
    user_message = messages[-1].content
    logger.info(f"📝 分析用户消息: {user_message[:100]}...")
    
    intent = None
    llm_duration = 0
    keyword_duration = 0
    classification_method = "unknown"
    
    try:
        # 首先尝试使用LLM进行意图分类
        intent, llm_duration = _classify_intent_with_llm(user_message)
        classification_method = "llm"
        
    except Exception as llm_error:
        logger.warning(f"⚠️ LLM意图分类失败，降级为关键词匹配: {str(llm_error)}")
        
        try:
            # LLM失败，降级为关键词匹配
            intent, keyword_duration = _classify_intent_with_keywords(user_message)
            classification_method = "keywords"
            
        except Exception as keyword_error:
            # 关键词匹配也失败，使用默认意图
            logger.error(f"❌ 关键词匹配也失败: {str(keyword_error)}")
            intent = IntentType.GENERAL_INQUIRY
            classification_method = "default"
    
    # 判断是否需要显示即时响应语
    show_instant_response = should_show_instant_response(intent, user_message)
    instant_response = None
    
    if show_instant_response:
        try:
            # 优先尝试LLM生成个性化即时响应语
            instant_response = generate_instant_response_with_llm(intent, user_message)
            logger.info(f"🎯 生成即时响应语: {instant_response}")
        except Exception as e:
            # LLM生成失败，使用预设响应语
            instant_response = get_instant_response(intent)
            logger.warning(f"⚠️ LLM生成即时响应语失败，使用预设: {instant_response}")
    else:
        logger.info(f"ℹ️ 简单问候或一般询问，不显示即时响应语")
    
    total_duration = time.time() - start_time
    
    logger.info(f"✅ 意图分类完成 - 意图: {intent}, 方法: {classification_method}, 显示即时响应: {show_instant_response}, 总耗时: {total_duration:.3f}s")
    
    result = {
        "current_intent": intent,
        "current_step": "intent_classified",
        "timing_info": {
            "intent_classification_method": classification_method,
            "intent_llm_duration": round(llm_duration, 3) if llm_duration > 0 else 0,
            "intent_keyword_duration": round(keyword_duration, 3) if keyword_duration > 0 else 0,
            "intent_total_duration": round(total_duration, 3)
        }
    }
    
    # 只有在需要时才添加即时响应语
    if instant_response:
        result["instant_response"] = instant_response
    
    return result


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
        # 使用统一的prompt构建函数
        formatted_prompt = format_prompt(prompt_type, context)
        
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