#!/usr/bin/env python3
"""
销售助手测试脚本
用于测试销售助手的各种功能
"""
import os
import sys
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 加载环境变量
load_dotenv()

# 确保有OpenAI API密钥
if not os.getenv("OPENAI_API_KEY"):
    print("请设置OPENAI_API_KEY环境变量")
    exit(1)

from src.sales_agent import graph


async def test_single_message(message: str):
    """测试单条消息"""
    print(f"\n{'='*60}")
    print(f"用户: {message}")
    print(f"{'='*60}")
    
    # 创建初始状态
    initial_state = {
        "messages": [HumanMessage(content=message)]
    }
    
    try:
        # 运行图
        result = await graph.ainvoke(initial_state)
        
        # 输出结果
        if result.get("messages"):
            last_message = result["messages"][-1]
            print(f"助手: {last_message.content}")
        
        if result.get("error_message"):
            print(f"错误: {result['error_message']}")
        
        # 输出调试信息
        print(f"\n调试信息:")
        print(f"- 意图: {result.get('current_intent', '未识别')}")
        print(f"- 步骤: {result.get('current_step', '未知')}")
        
        if result.get("user_needs"):
            print(f"- 用户需求: {result['user_needs']}")
        
        if result.get("recommended_products"):
            print(f"- 推荐产品数量: {len(result['recommended_products'])}")
            
    except Exception as e:
        print(f"测试失败: {str(e)}")


async def interactive_test():
    """交互式测试"""
    print("欢迎使用销售助手！输入 'quit' 退出")
    print("="*60)
    
    while True:
        try:
            message = input("\n您: ").strip()
            if message.lower() in ['quit', 'exit', '退出']:
                break
            
            if not message:
                continue
                
            await test_single_message(message)
            
        except KeyboardInterrupt:
            print("\n再见！")
            break
        except Exception as e:
            print(f"错误: {str(e)}")


async def run_test_suite():
    """运行测试套件"""
    test_messages = [
        "我想买一台笔记本电脑，预算在15000左右，主要用于开发工作",
        "iPhone 15 Pro现在多少钱？有优惠吗？",
        "MacBook Pro的详细技术规格是什么？",
        "我想购买一台iPad Pro，什么时候能到货？",
        "你好，我想了解一下你们的产品",
        "Apple的笔记本电脑有哪些型号？",
        "ThinkPad X1 Carbon怎么样？",
        "预算8000左右能买什么手机？"
    ]
    
    print("运行销售助手测试套件...")
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n测试 {i}/{len(test_messages)}")
        await test_single_message(message)
        
        # 添加延迟避免API限制
        await asyncio.sleep(1)
    
    print(f"\n{'='*60}")
    print("测试套件完成！")


def main():
    """主函数"""
    if len(sys.argv) > 1:
        if sys.argv[1] == "--interactive":
            asyncio.run(interactive_test())
        elif sys.argv[1] == "--test":
            asyncio.run(run_test_suite())
        else:
            print("用法: python test_agent.py [--interactive|--test]")
    else:
        # 默认运行测试套件
        asyncio.run(run_test_suite())


if __name__ == "__main__":
    main() 