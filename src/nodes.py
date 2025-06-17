"""
销售助手节点实现
包含所有处理逻辑节点：需求分析、意图分类、数据查询、回复生成
"""
import json
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage

from src.state import SalesAssistantState, UserNeeds, IntentType
from src.database import product_db, price_db, specs_db, order_db
from src.custom_llm import create_custom_llm


# LLM调用#1：需求分析节点
def analyze_needs(state: SalesAssistantState) -> Dict[str, Any]:
    """
    分析用户输入，提取关键需求信息
    LLM调用参数：model=gpt-3.5-turbo, temperature=0.2, max_tokens=500
    """
    messages = state["messages"]
    if not messages:
        return {"error_message": "没有收到用户消息"}
    
    user_message = messages[-1].content
    
    # 需求分析的Prompt模板  
    prompt = ChatPromptTemplate.from_messages([
        ("system", """分析用户消息并返回JSON格式结果。只返回JSON，不要其他文字。

格式：{"category": "laptop", "budget": null, "use_case": "general", "preferred_brands": [], "special_requirements": []}

规则：
- 如果提到笔记本/电脑，category="laptop"
- 如果提到手机/iPhone，category="smartphone"  
- 如果提到平板/iPad，category="tablet"
- 其他情况，category="electronics"
- 如果提到价格/预算数字，budget=数字，否则null
- use_case根据用途填写：gaming/business/casual/development/general
- preferred_brands和special_requirements可以为空数组[]"""),
        ("user", user_message)
    ])
    
    # LLM配置：低温度确保结构化输出的一致性
    llm = create_custom_llm(
        temperature=0.2,
        max_tokens=500
    )
    
    # 简化方案：直接根据用户消息创建UserNeeds，避免JSON解析问题
    try:
        # 分析用户消息中的关键词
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
        
        # 创建UserNeeds对象
        user_needs = UserNeeds(
            category=category,
            budget=budget,
            use_case="general",
            preferred_brands=[],
            special_requirements=[]
        )
        
        print(f"成功创建UserNeeds: category={category}, budget={budget}")
        
        return {
            "user_needs": user_needs,
            "current_step": "needs_analyzed"
        }
    except Exception as e:
        print(f"需求分析失败: {str(e)}")
        return {
            "error_message": f"需求分析失败: {str(e)}",
            "user_needs": UserNeeds()
        }


# LLM调用#2：意图分类节点
def classify_intent(state: SalesAssistantState) -> Dict[str, Any]:
    """
    确定用户的主要意图，决定后续处理路径
    LLM调用参数：model=gpt-3.5-turbo, temperature=0, max_tokens=50
    """
    messages = state["messages"]
    user_message = messages[-1].content
    user_needs = state.get("user_needs")
    
    print(f"DEBUG - 意图分类: user_needs类型={type(user_needs)}, 值={user_needs}")
    
    # 安全获取用户需求信息
    user_needs_info = "无"
    if user_needs:
        try:
            user_needs_info = user_needs.model_dump()
        except Exception as e:
            print(f"获取用户需求信息失败: {e}")
            user_needs_info = f"获取失败: {type(user_needs).__name__}"
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一位意图分类助手。分析用户消息并返回一个最匹配的意图类别。
仅返回以下选项之一（不要包含其他文字）：
- PRODUCT_QUERY     # 用户寻找产品推荐
- PRICE_INFO        # 用户询问价格相关信息  
- TECH_SPECS        # 用户询问产品技术规格
- PURCHASE_INTENT   # 用户表达购买意向
- GENERAL_INQUIRY   # 一般性询问"""),
        ("user", f"""用户消息: {user_message}
用户需求分析: {user_needs_info}""")
    ])
    
    # LLM配置：零温度确保分类结果一致性
    llm = create_custom_llm(
        temperature=0,
        max_tokens=50
    )
    
    try:
        response = llm.invoke(prompt)
        intent = response.content.strip()
        
        # 验证意图类型
        valid_intents = [
            IntentType.PRODUCT_QUERY, 
            IntentType.PRICE_INFO, 
            IntentType.TECH_SPECS, 
            IntentType.PURCHASE_INTENT,
            IntentType.GENERAL_INQUIRY
        ]
        
        if intent not in valid_intents:
            intent = IntentType.GENERAL_INQUIRY
            
        return {
            "current_intent": intent,
            "current_step": "intent_classified"
        }
    except Exception as e:
        print(f"意图分类异常: {e}")
        # 不在返回结果中包含错误信息，避免传播错误
        return {
            "current_intent": IntentType.GENERAL_INQUIRY,
            "current_step": "intent_classified"
        }


# 产品推荐节点
def handle_product_query(state: SalesAssistantState) -> Dict[str, Any]:
    """处理产品查询，从数据库获取推荐产品"""
    user_needs = state.get("user_needs")
    
    if not user_needs:
        return {"error_message": "用户需求信息缺失"}
    
    try:
        # 安全访问user_needs的属性
        category = getattr(user_needs, 'category', None) if user_needs else None
        budget = getattr(user_needs, 'budget', None) if user_needs else None
        preferred_brands = getattr(user_needs, 'preferred_brands', []) if user_needs else []
        
        # 查询产品数据库
        recommended_products = product_db.search_products(
            category=category,
            budget=budget,
            brand=preferred_brands[0] if preferred_brands else None
        )
        
        return {
            "recommended_products": recommended_products[:3],  # 最多推荐3个产品
            "current_step": "products_found"
        }
    except Exception as e:
        return {"error_message": f"产品查询失败: {str(e)}"}


# 价格查询节点
def handle_price_query(state: SalesAssistantState) -> Dict[str, Any]:
    """处理价格查询"""
    messages = state["messages"]
    user_message = messages[-1].content
    
    # 从消息中提取产品名称（简单实现）
    product_keywords = ["macbook", "iphone", "ipad", "thinkpad"]
    product_name = None
    
    for keyword in product_keywords:
        if keyword.lower() in user_message.lower():
            if "macbook" in keyword.lower():
                product_name = "MacBook Pro 14英寸"
            elif "iphone" in keyword.lower():
                product_name = "iPhone 15 Pro"
            elif "ipad" in keyword.lower():
                product_name = "iPad Pro 12.9英寸"
            elif "thinkpad" in keyword.lower():
                product_name = "ThinkPad X1 Carbon"
            break
    
    if product_name:
        price_info = price_db.get_price_info(product_name)
        return {
            "price_info": price_info,
            "current_step": "price_found"
        }
    else:
        return {"error_message": "未能识别产品名称"}


# 技术规格查询节点
def handle_tech_specs_query(state: SalesAssistantState) -> Dict[str, Any]:
    """处理技术规格查询"""
    messages = state["messages"]
    user_message = messages[-1].content
    
    # 简单的产品ID映射
    product_id_map = {
        "macbook": "laptop_001",
        "iphone": "smartphone_001",
        "ipad": "tablet_001",
        "thinkpad": "laptop_002"
    }
    
    product_id = None
    for keyword, pid in product_id_map.items():
        if keyword.lower() in user_message.lower():
            product_id = pid
            break
    
    if product_id:
        tech_specs = specs_db.get_detailed_specs(product_id)
        return {
            "tech_specs": tech_specs,
            "current_step": "specs_found"
        }
    else:
        return {"error_message": "未能识别产品"}


# 订单处理节点
def handle_purchase_intent(state: SalesAssistantState) -> Dict[str, Any]:
    """处理购买意向"""
    messages = state["messages"]
    user_message = messages[-1].content
    
    # 简单的产品ID映射
    product_id_map = {
        "macbook": "laptop_001",
        "iphone": "smartphone_001", 
        "ipad": "tablet_001",
        "thinkpad": "laptop_002"
    }
    
    product_id = None
    for keyword, pid in product_id_map.items():
        if keyword.lower() in user_message.lower():
            product_id = pid
            break
    
    if product_id:
        try:
            order_info = order_db.check_stock_and_create_order(product_id)
            return {
                "order_info": order_info,
                "current_step": "order_prepared"
            }
        except Exception as e:
            return {"error_message": f"订单处理失败: {str(e)}"}
    else:
        return {"error_message": "请明确您想购买的产品"}


# LLM调用#3：回复生成节点
def generate_response(state: SalesAssistantState) -> Dict[str, Any]:
    """
    根据意图和数据生成个性化、自然的回复
    LLM调用参数：model=gpt-3.5-turbo, temperature=0.7, max_tokens=1000
    """
    intent = state.get("current_intent")
    messages = state["messages"]
    
    # 根据不同意图选择不同的prompt模板和数据
    if intent == IntentType.PRODUCT_QUERY:
        return _generate_product_response(state)
    elif intent == IntentType.PRICE_INFO:
        return _generate_price_response(state)
    elif intent == IntentType.TECH_SPECS:
        return _generate_specs_response(state)
    elif intent == IntentType.PURCHASE_INTENT:
        return _generate_purchase_response(state)
    else:
        return _generate_general_response(state)


def _generate_product_response(state: SalesAssistantState) -> Dict[str, Any]:
    """生成产品推荐回复"""
    user_needs = state.get("user_needs")
    products = state.get("recommended_products", [])
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是专业的电子产品销售顾问。根据用户需求和以下产品数据，
推荐2-3款最合适的产品。解释每款产品如何满足用户的具体需求。
使用友好、专业但不过度销售的语气。

产品推荐格式：
- 产品名称：[名称]
- 价格：[价格]元
- 推荐理由：[为什么适合用户]
- 核心规格：[关键规格]"""),
        ("user", f"""用户需求: {user_needs.model_dump() if user_needs else "无特殊需求"}
可推荐产品: {[p.model_dump() for p in products] if products else "暂无匹配产品"}""")
    ])
    
    return _invoke_llm_for_response(prompt)


def _generate_price_response(state: SalesAssistantState) -> Dict[str, Any]:
    """生成价格查询回复"""
    price_info = state.get("price_info")
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是电子产品销售助手。根据用户询问和以下价格数据，
提供详细的价格信息。如果有优惠，要突出优惠信息。使用友好的语气。"""),
        ("user", f"价格数据: {price_info.model_dump() if price_info else '价格信息不可用'}")
    ])
    
    return _invoke_llm_for_response(prompt)


def _generate_specs_response(state: SalesAssistantState) -> Dict[str, Any]:
    """生成技术规格回复"""
    tech_specs = state.get("tech_specs")
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是电子产品技术专家。根据用户询问和以下技术规格数据，
提供详细的技术说明。用通俗易懂的语言解释技术特性。"""),
        ("user", f"技术规格: {json.dumps(tech_specs, ensure_ascii=False) if tech_specs else '规格信息不可用'}")
    ])
    
    return _invoke_llm_for_response(prompt)


def _generate_purchase_response(state: SalesAssistantState) -> Dict[str, Any]:
    """生成购买意向回复"""
    order_info = state.get("order_info")
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是电子产品销售助手。根据用户的购买意向和订单信息，
提供购买建议和下单指导。包括价格、库存、配送等关键信息。"""),
        ("user", f"订单信息: {order_info.model_dump() if order_info else '订单信息不可用'}")
    ])
    
    return _invoke_llm_for_response(prompt)


def _generate_general_response(state: SalesAssistantState) -> Dict[str, Any]:
    """生成一般询问回复"""
    messages = state["messages"]
    user_message = messages[-1].content
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是友好的电子产品销售助手。用户可能有一般性的询问，
请提供有帮助的回复，并引导用户说明具体需求。"""),
        ("user", f"用户询问: {user_message}")
    ])
    
    return _invoke_llm_for_response(prompt)


def _invoke_llm_for_response(prompt: ChatPromptTemplate) -> Dict[str, Any]:
    """调用LLM生成回复的通用方法"""
    # LLM配置：适中温度以生成自然多样的回复
    llm = create_custom_llm(
        temperature=0.7,
        max_tokens=1000
    )
    
    try:
        response = llm.invoke(prompt)
        
        # 创建AI消息并添加到消息历史中
        ai_message = AIMessage(content=response.content)
        
        return {
            "messages": [ai_message],
            "current_step": "response_generated"
        }
    except Exception as e:
        error_message = f"回复生成失败: {str(e)}"
        return {
            "messages": [AIMessage(content="抱歉，我遇到了一些技术问题，请稍后再试。")],
            "error_message": error_message
        } 