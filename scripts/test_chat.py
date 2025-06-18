#!/usr/bin/env python3
"""
销售助手对话测试脚本
提供多种测试场景和方式
"""
import asyncio
import json
import sys
from pathlib import Path
from typing import List, Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from langchain_core.messages import HumanMessage
from src.sales_agent import graph


class ChatTester:
    """聊天测试类"""
    
    def __init__(self):
        self.test_cases = [
            {
                "category": "产品推荐",
                "message": "我想买一台笔记本电脑，预算在15000左右，主要用于开发工作",
                "expected_intent": "PRODUCT_QUERY"
            },
            {
                "category": "价格查询", 
                "message": "iPhone 15 Pro现在多少钱？有优惠吗？",
                "expected_intent": "PRICE_INFO"
            },
            {
                "category": "技术规格",
                "message": "MacBook Pro M3芯片的详细规格是什么？内存和存储配置如何？",
                "expected_intent": "TECH_SPECS"
            },
            {
                "category": "购买意向",
                "message": "我想购买一台iPad Pro，什么时候有货？如何下单？",
                "expected_intent": "PURCHASE_INTENT"
            },
            {
                "category": "一般询问",
                "message": "你们是做什么的？能提供什么服务？",
                "expected_intent": "GENERAL_INQUIRY"
            },
            {
                "category": "复杂需求",
                "message": "我是一名视频编辑师，需要一台高性能笔记本，预算2万5，要求32GB内存，独立显卡，续航至少8小时",
                "expected_intent": "PRODUCT_QUERY"
            }
        ]
    
    async def test_single_message(self, message: str, show_debug: bool = True) -> Dict[str, Any]:
        """测试单条消息"""
        try:
            # 创建初始状态
            initial_state = {
                "messages": [HumanMessage(content=message)]
            }
            
            if show_debug:
                print(f"\n🔄 处理消息: {message}")
                print("=" * 80)
            
            # 运行图
            result = await graph.ainvoke(initial_state)
            
            # 提取响应
            response = ""
            if result.get("messages"):
                for msg in reversed(result["messages"]):
                    if hasattr(msg, 'content') and msg.content and msg.content != message:
                        response = msg.content
                        break
            
            if show_debug:
                self._print_debug_info(result, response)
            
            return {
                "success": True,
                "response": response,
                "result": result
            }
            
        except Exception as e:
            error_msg = f"测试失败: {str(e)}"
            if show_debug:
                print(f"❌ {error_msg}")
            return {
                "success": False,
                "error": error_msg,
                "result": {}
            }
    
    def _print_debug_info(self, result: Dict[str, Any], response: str):
        """打印调试信息"""
        print(f"📤 最终回复: {response}")
        print(f"🎯 检测意图: {result.get('current_intent', '未知')}")
        print(f"📍 当前步骤: {result.get('current_step', '未知')}")
        
        if result.get("user_needs"):
            needs = result["user_needs"]
            print(f"🔍 用户需求: 类别={getattr(needs, 'category', '未知')}, 预算={getattr(needs, 'budget', '未设置')}")
        
        if result.get("recommended_products"):
            print(f"📦 推荐产品数量: {len(result['recommended_products'])}")
        
        if result.get("price_info"):
            print(f"💰 价格信息: 已获取")
        
        if result.get("tech_specs"):
            print(f"🔧 技术规格: 已获取")
        
        if result.get("error_message"):
            print(f"⚠️ 错误信息: {result['error_message']}")
    
    async def run_test_cases(self):
        """运行所有测试用例"""
        print("🧪 销售助手对话测试")
        print("=" * 80)
        
        results = []
        for i, test_case in enumerate(self.test_cases, 1):
            print(f"\n📋 测试用例 {i}: {test_case['category']}")
            print("-" * 40)
            
            result = await self.test_single_message(test_case["message"])
            
            # 验证意图分类
            actual_intent = result.get("result", {}).get("current_intent", "未知")
            expected_intent = test_case["expected_intent"]
            
            intent_correct = actual_intent == expected_intent
            print(f"✅ 意图分类: {actual_intent} {'✓' if intent_correct else '✗ (预期: ' + expected_intent + ')'}")
            
            results.append({
                "test_case": test_case,
                "result": result,
                "intent_correct": intent_correct
            })
        
        # 汇总结果
        self._print_summary(results)
        return results
    
    def _print_summary(self, results: List[Dict[str, Any]]):
        """打印测试总结"""
        print("\n" + "=" * 80)
        print("📊 测试总结")
        print("=" * 80)
        
        total = len(results)
        success = len([r for r in results if r["result"]["success"]])
        intent_correct = len([r for r in results if r["intent_correct"]])
        
        print(f"总测试数: {total}")
        print(f"成功执行: {success}/{total} ({success/total*100:.1f}%)")
        print(f"意图正确: {intent_correct}/{total} ({intent_correct/total*100:.1f}%)")
        
        # 失败用例
        failed = [r for r in results if not r["result"]["success"]]
        if failed:
            print(f"\n❌ 失败用例:")
            for r in failed:
                print(f"  - {r['test_case']['category']}: {r['result']['error']}")
    
    async def interactive_mode(self):
        """交互式测试模式"""
        print("💬 交互式测试模式")
        print("输入 'quit' 或 'exit' 退出")
        print("=" * 40)
        
        while True:
            try:
                user_input = input("\n👤 您: ").strip()
                
                if user_input.lower() in ['quit', 'exit', '退出', 'q']:
                    print("👋 再见!")
                    break
                
                if not user_input:
                    continue
                
                await self.test_single_message(user_input)
                
            except KeyboardInterrupt:
                print("\n👋 再见!")
                break
            except Exception as e:
                print(f"❌ 错误: {str(e)}")


async def main():
    """主函数"""
    tester = ChatTester()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--interactive" or sys.argv[1] == "-i":
            await tester.interactive_mode()
        elif sys.argv[1] == "--single" or sys.argv[1] == "-s":
            if len(sys.argv) > 2:
                message = " ".join(sys.argv[2:])
                await tester.test_single_message(message)
            else:
                print("请提供要测试的消息")
        else:
            print("用法:")
            print("  python scripts/test_chat.py              # 运行所有测试用例")
            print("  python scripts/test_chat.py -i           # 交互式模式")
            print("  python scripts/test_chat.py -s <消息>    # 测试单条消息")
    else:
        # 默认运行所有测试用例
        await tester.run_test_cases()


if __name__ == "__main__":
    asyncio.run(main()) 