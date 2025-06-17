#!/usr/bin/env python3
"""
测试自定义LLM连接
"""
import asyncio
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent  # 从tests目录回到项目根目录
sys.path.insert(0, str(project_root))

# 加载环境变量
load_dotenv()

async def test_custom_llm():
    """测试自定义LLM连接"""
    print("🧪 测试自定义LLM连接...")
    print("=" * 50)
    
    try:
        from src.custom_llm import create_custom_llm
        from langchain_core.prompts import ChatPromptTemplate
        
        # 创建LLM实例
        llm = create_custom_llm(temperature=0.7, max_tokens=100)
        
        # 创建简单的测试prompt
        prompt = ChatPromptTemplate.from_messages([
            ("system", "你是一个友好的助手。"),
            ("user", "你好，请简单介绍一下自己。")
        ])
        
        # 从环境变量读取配置信息用于日志显示
        base_url = os.getenv("CUSTOM_LLM_BASE_URL", "未配置")
        model = os.getenv("CUSTOM_LLM_MODEL", "未配置")
        token_preview = os.getenv("CUSTOM_LLM_TOKEN", "未配置")
        if token_preview and token_preview != "未配置":
            token_preview = token_preview[:8] + "***"  # 只显示前8位，其余用***代替
        
        print("📡 正在连接自定义LLM服务...")
        print(f"   URL: {base_url}")
        print(f"   MODEL: {model}")
        print(f"   TOKEN: {token_preview}")
        print()
        
        # 调用LLM
        response = await llm.ainvoke(prompt)
        
        print("✅ LLM响应成功!")
        print(f"回复: {response.content}")
        
        # 关闭客户端
        await llm.aclose()
        
        return True
        
    except Exception as e:
        print(f"❌ LLM测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

async def test_sales_agent():
    """测试销售助手图"""
    print("\n🛍️ 测试销售助手图...")
    print("=" * 50)
    
    try:
        from src.sales_agent import graph
        from langchain_core.messages import HumanMessage
        
        # 测试消息
        test_message = "我想买一台笔记本电脑"
        
        # 创建初始状态
        initial_state = {
            "messages": [HumanMessage(content=test_message)]
        }
        
        print(f"📝 测试消息: {test_message}")
        print("🔄 运行销售助手图...")
        
        # 运行图
        result = await graph.ainvoke(initial_state)
        
        print("✅ 销售助手图运行成功!")
        print(f"意图: {result.get('current_intent', '未识别')}")
        print(f"步骤: {result.get('current_step', '未知')}")
        
        if result.get("messages"):
            last_message = result["messages"][-1]
            print(f"助手回复: {last_message.content[:100]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ 销售助手测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """主测试函数"""
    print("🚀 开始测试自定义LLM和销售助手...")
    print()
    
    # 测试自定义LLM
    llm_success = await test_custom_llm()
    
    if llm_success:
        # 测试销售助手图
        agent_success = await test_sales_agent()
        
        if agent_success:
            print("\n🎉 所有测试通过! 系统已准备就绪!")
            print("\n📱 启动Web应用:")
            print("   python start_web.py")
            print("\n🖥️ 启动LangGraph Studio:")
            print("   langgraph dev")
        else:
            print("\n⚠️ 销售助手测试失败，请检查配置")
    else:
        print("\n⚠️ 自定义LLM连接失败，请检查:")
        print("   1. 网络连接")
        print("   2. TOKEN是否正确") 
        print("   3. URL是否可访问")
        print("   4. MODEL ID是否正确")

if __name__ == "__main__":
    asyncio.run(main()) 