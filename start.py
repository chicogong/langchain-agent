#!/usr/bin/env python3
"""
智能销售助手 - 快速启动脚本
"""
import os
import sys
import subprocess
from pathlib import Path

def main():
    print("🛍️ 智能销售助手 - 快速启动")
    print("=" * 40)
    
    # 检查虚拟环境
    if not os.environ.get('VIRTUAL_ENV'):
        print("⚠️  建议在虚拟环境中运行")
        print("执行: source venv/bin/activate")
        print()
    
    print("请选择启动方式:")
    print("1. 🌐 启动Web应用 (推荐)")
    print("2. 🧪 测试LLM连接")
    print("3. 🔍 运行测试套件")
    print("4. 💬 交互式测试")
    print("5. 🖥️  启动LangGraph Studio")
    print("0. 退出")
    print()
    
    try:
        choice = input("请选择 (0-5): ").strip()
        
        if choice == "1":
            print("🌐 启动Web应用...")
            subprocess.run([sys.executable, "scripts/start_web.py"])
            
        elif choice == "2":
            print("🧪 测试LLM连接...")
            subprocess.run([sys.executable, "tests/test_custom_llm.py"])
            
        elif choice == "3":
            print("🔍 运行测试套件...")
            subprocess.run([sys.executable, "tests/test_agent.py", "--test"])
            
        elif choice == "4":
            print("💬 交互式测试...")
            subprocess.run([sys.executable, "tests/test_agent.py", "--interactive"])
            
        elif choice == "5":
            print("🖥️  启动LangGraph Studio...")
            print("配置文件位置: config/langgraph.json")
            os.chdir(Path(__file__).parent)
            subprocess.run(["langgraph", "dev", "--config", "config/langgraph.json"])
            
        elif choice == "0":
            print("👋 再见!")
            
        else:
            print("❌ 无效选择")
            
    except KeyboardInterrupt:
        print("\n👋 再见!")
    except Exception as e:
        print(f"❌ 启动失败: {e}")

if __name__ == "__main__":
    main() 