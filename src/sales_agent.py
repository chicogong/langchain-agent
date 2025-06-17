"""
销售助手主图定义
连接所有节点，定义流程路由逻辑
"""
from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage

from src.state import SalesAssistantState, IntentType
from src.nodes import (
    analyze_needs,
    classify_intent,
    handle_product_query,
    handle_price_query,
    handle_tech_specs_query,
    handle_purchase_intent,
    generate_response
)


def route_intent(state: SalesAssistantState) -> Literal["product_query", "price_query", "tech_specs_query", "purchase_intent", "generate_response"]:
    """
    根据意图分类结果路由到相应的处理节点
    """
    intent = state.get("current_intent")
    
    if intent == IntentType.PRODUCT_QUERY:
        return "product_query"
    elif intent == IntentType.PRICE_INFO:
        return "price_query"
    elif intent == IntentType.TECH_SPECS:
        return "tech_specs_query"
    elif intent == IntentType.PURCHASE_INTENT:
        return "purchase_intent"
    else:
        # 对于一般询问，直接生成回复
        return "generate_response"


def should_continue(state: SalesAssistantState) -> Literal["END"]:
    """
    检查是否应该继续处理或结束
    """
    # 简化逻辑：generate_response节点执行后直接结束
    return "END"


# 创建销售助手图
def create_sales_assistant_graph() -> StateGraph:
    """创建并配置销售助手图"""
    
    # 初始化状态图
    graph = StateGraph(SalesAssistantState)
    
    # 添加节点
    graph.add_node("analyze_needs", analyze_needs)
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("product_query", handle_product_query)
    graph.add_node("price_query", handle_price_query)
    graph.add_node("tech_specs_query", handle_tech_specs_query)
    graph.add_node("purchase_intent", handle_purchase_intent)
    graph.add_node("generate_response", generate_response)
    
    # 设置入口点
    graph.set_entry_point("analyze_needs")
    
    # 添加边连接
    # 需求分析 -> 意图分类
    graph.add_edge("analyze_needs", "classify_intent")
    
    # 意图分类 -> 根据意图路由
    graph.add_conditional_edges(
        "classify_intent",
        route_intent,
        {
            "product_query": "product_query",
            "price_query": "price_query", 
            "tech_specs_query": "tech_specs_query",
            "purchase_intent": "purchase_intent",
            "generate_response": "generate_response"
        }
    )
    
    # 各处理节点 -> 生成回复
    graph.add_edge("product_query", "generate_response")
    graph.add_edge("price_query", "generate_response")
    graph.add_edge("tech_specs_query", "generate_response")
    graph.add_edge("purchase_intent", "generate_response")
    
    # 生成回复 -> 结束
    graph.add_conditional_edges(
        "generate_response",
        should_continue,
        {
            "END": END
        }
    )
    
    return graph


# 编译图
graph = create_sales_assistant_graph().compile()


# 测试函数
async def test_sales_assistant():
    """测试销售助手功能"""
    test_messages = [
        "我想买一台笔记本电脑，预算在15000左右，主要用于开发工作",
        "iPhone 15 Pro现在多少钱？",
        "MacBook Pro的详细规格是什么？",
        "我想购买一台iPad Pro"
    ]
    
    for message in test_messages:
        print(f"\n用户: {message}")
        print("-" * 50)
        
        # 创建初始状态
        initial_state = {
            "messages": [HumanMessage(content=message)]
        }
        
        # 运行图
        result = await graph.ainvoke(initial_state)
        
        # 输出结果
        if result.get("messages"):
            last_message = result["messages"][-1]
            print(f"助手: {last_message.content}")
        
        if result.get("error_message"):
            print(f"错误: {result['error_message']}")
        
        print(f"最终状态: {result.get('current_step', 'unknown')}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_sales_assistant()) 