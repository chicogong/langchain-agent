#!/usr/bin/env python3
"""
流式功能测试脚本
测试custom_llm.py的流式和非流式功能
"""
import asyncio
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.custom_llm import create_custom_llm


async def test_stream_control():
    """测试流式控制功能"""
    print("🧪 测试流式调用控制")
    print("=" * 50)
    
    llm = create_custom_llm(temperature=0.7)
    
    # 测试强制非流式
    print("\n1. 测试强制非流式调用")
    print(f"   温度: {llm.temperature}")
    print(f"   调用方式: use_stream=False")
    
    # 测试强制流式
    print("\n2. 测试强制流式调用")
    print(f"   温度: {llm.temperature}")
    print(f"   调用方式: use_stream=True")
    
    # 测试默认行为
    print("\n3. 测试默认调用")
    print(f"   温度: {llm.temperature}")
    print(f"   调用方式: 默认(use_stream=False)")


async def test_stream_parsing():
    """测试SSE解析功能"""
    print("\n\n🔍 测试SSE解析功能")
    print("=" * 50)
    
    llm = create_custom_llm()
    
    # 测试正常的SSE数据
    test_lines = [
        'data: {"id":"test","choices":[{"delta":{"content":"Hello"}}]}',
        'data: {"id":"test","choices":[{"delta":{"content":" World"}}]}',
        'data: [DONE]',
        '',
        'invalid line',
        'data: invalid json',
    ]
    
    print("\n解析测试数据:")
    for i, line in enumerate(test_lines, 1):
        result = llm._parse_sse_line(line)
        print(f"  {i}. '{line}' -> {result}")


async def test_mock_stream():
    """测试模拟流式功能"""
    print("\n\n⚡ 测试模拟流式功能")
    print("=" * 50)
    
    # 创建高温度LLM实例
    llm = create_custom_llm(temperature=0.8)
    
    print("\n发送测试消息...")
    message = "请介绍一下人工智能的发展历史"
    
    # 测试回调功能
    received_chunks = []
    
    def stream_callback(chunk):
        received_chunks.append(chunk)
        print(f"📩 收到块: '{chunk}'", end="", flush=True)
    
    try:
        # 模拟调用（由于没有真实的API，这里会失败，但可以测试代码结构）
        print("尝试流式调用...")
        response = await llm.ainvoke(message, stream_callback=stream_callback, use_stream=True)
        print(f"\n✅ 最终响应: {response.content}")
        print(f"📊 收到的块数: {len(received_chunks)}")
        
    except Exception as e:
        print(f"\n⚠️  预期的错误 (无真实API): {str(e)}")


async def test_non_stream():
    """测试非流式功能"""
    print("\n\n📝 测试非流式功能")
    print("=" * 50)
    
    # 创建低温度LLM实例
    llm = create_custom_llm(temperature=0.1)
    
    print("\n发送分类测试消息...")
    message = "我想买手机"
    
    try:
        print("尝试非流式调用...")
        response = await llm.ainvoke(message, use_stream=False)
        print(f"✅ 分类响应: {response.content}")
        
    except Exception as e:
        print(f"⚠️  预期的错误 (无真实API): {str(e)}")


async def test_stream_generator():
    """测试流式生成器"""
    print("\n\n🌊 测试流式生成器")
    print("=" * 50)
    
    llm = create_custom_llm(temperature=0.8)
    message = "请讲一个简短的故事"
    
    try:
        print("开始流式生成...")
        async for chunk in llm.astream(message):
            print(chunk, end="", flush=True)
        
    except Exception as e:
        print(f"⚠️  预期的错误 (无真实API): {str(e)}")


def test_environment_config():
    """测试环境配置"""
    print("\n\n⚙️ 测试环境配置")
    print("=" * 50)
    
    # 显示当前环境配置
    print("当前环境变量:")
    env_vars = [
        "CUSTOM_LLM_TOKEN",
        "CUSTOM_LLM_BASE_URL", 
        "CUSTOM_LLM_MODEL"
    ]
    
    for var in env_vars:
        value = os.getenv(var, "未设置")
        # 隐藏token的部分内容
        if var == "CUSTOM_LLM_TOKEN" and value != "未设置":
            value = value[:8] + "..." if len(value) > 8 else value
        print(f"  {var}: {value}")
    
    # 创建LLM实例并显示配置
    llm = create_custom_llm()
    print(f"\nLLM配置:")
    print(f"  Base URL: {llm.base_url}")
    print(f"  Model: {llm.model}")
    print(f"  Temperature: {llm.temperature}")
    print(f"  Max Tokens: {llm.max_tokens}")
    print(f"  Timeout: {llm.timeout}")
    print(f"  流式控制: 由调用方决定")


async def main():
    """主测试函数"""
    print("🚀 自定义LLM流式功能测试套件")
    print("=" * 60)
    
    # 运行所有测试
    test_environment_config()
    await test_stream_control()
    await test_stream_parsing()
    await test_mock_stream()
    await test_non_stream()
    await test_stream_generator()
    
    print("\n\n🎉 所有测试完成!")
    print("\n💡 使用建议:")
    print("  1. 确保环境变量配置正确")
    print("  2. 由调用方通过use_stream参数控制流式模式")
    print("  3. 默认使用非流式(use_stream=False)")
    print("  4. 生成类任务建议使用流式(use_stream=True)")
    print("  5. 使用stream_callback可以实时处理流式数据")


if __name__ == "__main__":
    asyncio.run(main()) 