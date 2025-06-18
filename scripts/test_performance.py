#!/usr/bin/env python3
"""
销售助手性能测试脚本
测试响应时间、并发性能等
"""
import asyncio
import time
import statistics
import sys
from pathlib import Path
from typing import List, Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from langchain_core.messages import HumanMessage
from src.sales_agent import graph


class PerformanceTester:
    """性能测试类"""
    
    def __init__(self):
        self.test_messages = [
            "我想买一台笔记本电脑",
            "iPhone 15 Pro多少钱？",
            "MacBook Pro规格如何？",
            "我要购买iPad Pro",
            "你们有什么服务？"
        ]
    
    async def single_request_test(self, message: str) -> Dict[str, Any]:
        """单次请求性能测试"""
        start_time = time.time()
        
        try:
            initial_state = {"messages": [HumanMessage(content=message)]}
            result = await graph.ainvoke(initial_state)
            
            end_time = time.time()
            response_time = end_time - start_time
            
            return {
                "success": True,
                "response_time": response_time,
                "message": message,
                "result": result
            }
        except Exception as e:
            end_time = time.time()
            return {
                "success": False,
                "response_time": end_time - start_time,
                "message": message,
                "error": str(e)
            }
    
    async def response_time_test(self, iterations: int = 10):
        """响应时间测试"""
        print(f"🚀 响应时间测试 ({iterations} 次)")
        print("=" * 50)
        
        results = []
        for i in range(iterations):
            message = self.test_messages[i % len(self.test_messages)]
            print(f"测试 {i+1}/{iterations}: {message[:30]}...")
            
            result = await self.single_request_test(message)
            results.append(result)
            
            status = "✅" if result["success"] else "❌"
            print(f"  {status} {result['response_time']:.2f}秒")
        
        self._print_response_time_stats(results)
        return results
    
    def _print_response_time_stats(self, results: List[Dict[str, Any]]):
        """打印响应时间统计"""
        successful = [r for r in results if r["success"]]
        failed = [r for r in results if not r["success"]]
        
        if successful:
            times = [r["response_time"] for r in successful]
            print(f"\n📊 响应时间统计:")
            print(f"  成功请求: {len(successful)}/{len(results)}")
            print(f"  平均响应: {statistics.mean(times):.2f}秒")
            print(f"  中位数: {statistics.median(times):.2f}秒")
            print(f"  最快响应: {min(times):.2f}秒")
            print(f"  最慢响应: {max(times):.2f}秒")
            if len(times) > 1:
                print(f"  标准差: {statistics.stdev(times):.2f}秒")
        
        if failed:
            print(f"\n❌ 失败请求: {len(failed)}")
            for r in failed:
                print(f"  - {r['message'][:30]}: {r['error']}")
    
    async def concurrent_test(self, concurrent_requests: int = 5, total_requests: int = 20):
        """并发性能测试"""
        print(f"⚡ 并发测试 ({concurrent_requests} 并发, {total_requests} 总请求)")
        print("=" * 50)
        
        semaphore = asyncio.Semaphore(concurrent_requests)
        
        async def limited_request(message: str) -> Dict[str, Any]:
            async with semaphore:
                return await self.single_request_test(message)
        
        # 创建任务列表
        tasks = []
        for i in range(total_requests):
            message = self.test_messages[i % len(self.test_messages)]
            task = limited_request(message)
            tasks.append(task)
        
        # 执行并发测试
        start_time = time.time()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.time()
        
        # 处理结果
        successful_results = []
        failed_results = []
        
        for result in results:
            if isinstance(result, Exception):
                failed_results.append({"error": str(result)})
            elif result.get("success"):
                successful_results.append(result)
            else:
                failed_results.append(result)
        
        # 打印统计
        total_time = end_time - start_time
        print(f"\n📊 并发测试结果:")
        print(f"  总耗时: {total_time:.2f}秒")
        print(f"  成功请求: {len(successful_results)}")
        print(f"  失败请求: {len(failed_results)}")
        print(f"  平均QPS: {len(successful_results) / total_time:.2f}")
        
        if successful_results:
            times = [r["response_time"] for r in successful_results]
            print(f"  平均响应时间: {statistics.mean(times):.2f}秒")
            print(f"  响应时间中位数: {statistics.median(times):.2f}秒")
        
        return {
            "successful": successful_results,
            "failed": failed_results,
            "total_time": total_time,
            "qps": len(successful_results) / total_time if total_time > 0 else 0
        }
    
    async def memory_test(self, iterations: int = 50):
        """内存使用测试"""
        print(f"🧠 内存使用测试 ({iterations} 次)")
        print("=" * 50)
        
        try:
            import psutil
            process = psutil.Process()
        except ImportError:
            print("❌ 需要安装psutil: pip install psutil")
            return
        
        memory_usage = []
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        print(f"初始内存: {initial_memory:.1f}MB")
        
        for i in range(iterations):
            message = self.test_messages[i % len(self.test_messages)]
            
            # 执行请求
            await self.single_request_test(message)
            
            # 记录内存使用
            current_memory = process.memory_info().rss / 1024 / 1024
            memory_usage.append(current_memory)
            
            if (i + 1) % 10 == 0:
                print(f"完成 {i+1}/{iterations}, 当前内存: {current_memory:.1f}MB")
        
        # 统计内存使用
        final_memory = memory_usage[-1]
        max_memory = max(memory_usage)
        avg_memory = statistics.mean(memory_usage)
        
        print(f"\n📊 内存使用统计:")
        print(f"  初始内存: {initial_memory:.1f}MB")
        print(f"  最终内存: {final_memory:.1f}MB")
        print(f"  最大内存: {max_memory:.1f}MB")
        print(f"  平均内存: {avg_memory:.1f}MB")
        print(f"  内存增长: {final_memory - initial_memory:.1f}MB")
        
        return {
            "initial_memory": initial_memory,
            "final_memory": final_memory,
            "max_memory": max_memory,
            "avg_memory": avg_memory,
            "memory_growth": final_memory - initial_memory
        }
    
    async def run_all_tests(self):
        """运行所有性能测试"""
        print("🎯 销售助手性能测试套件")
        print("=" * 60)
        
        # 响应时间测试
        print("\n1. 响应时间测试")
        await self.response_time_test(10)
        
        # 并发测试
        print("\n2. 并发性能测试")
        await self.concurrent_test(3, 15)
        
        # 内存测试
        print("\n3. 内存使用测试")
        await self.memory_test(20)
        
        print("\n🎉 所有测试完成!")


async def main():
    """主函数"""
    tester = PerformanceTester()
    
    if len(sys.argv) > 1:
        test_type = sys.argv[1]
        
        if test_type == "response":
            iterations = int(sys.argv[2]) if len(sys.argv) > 2 else 10
            await tester.response_time_test(iterations)
        elif test_type == "concurrent":
            concurrent = int(sys.argv[2]) if len(sys.argv) > 2 else 5
            total = int(sys.argv[3]) if len(sys.argv) > 3 else 20
            await tester.concurrent_test(concurrent, total)
        elif test_type == "memory":
            iterations = int(sys.argv[2]) if len(sys.argv) > 2 else 50
            await tester.memory_test(iterations)
        else:
            print("用法:")
            print("  python scripts/test_performance.py                    # 运行所有测试")
            print("  python scripts/test_performance.py response [次数]    # 响应时间测试")
            print("  python scripts/test_performance.py concurrent [并发] [总数] # 并发测试")
            print("  python scripts/test_performance.py memory [次数]      # 内存测试")
    else:
        await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main()) 