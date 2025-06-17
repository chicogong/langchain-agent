#!/usr/bin/env python3
"""
简化的服务器启动脚本
"""
import os
import sys

if __name__ == "__main__":
    print("🚀 启动销售助手Web服务器...")
    print("📱 访问地址: http://localhost:8000")
    print("🔧 使用您的自定义LLM配置")
    print("=" * 50)
    
    # 切换到项目根目录
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.chdir(project_root)
    
    # 直接使用uvicorn命令行启动
    os.system("uvicorn web.web_app:app --host 0.0.0.0 --port 8000 --reload") 