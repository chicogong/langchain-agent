#!/usr/bin/env python3
"""
启动Web应用
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent  # 从scripts目录回到项目根目录
sys.path.insert(0, str(project_root))

# 加载环境变量
load_dotenv()

def main():
    print("🚀 启动销售助手Web应用...")
    print("=" * 50)
    
    # 检查环境
    try:
        import uvicorn
        from fastapi import FastAPI
        import httpx
        print("✅ 依赖检查通过")
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请运行: pip install -r config/requirements.txt")
        return
    
    # 检查自定义LLM模块
    try:
        from src.custom_llm import create_custom_llm
        print("✅ 自定义LLM模块加载成功")
    except ImportError as e:
        print(f"❌ LLM模块加载失败: {e}")
        return
    
    # 检查环境变量配置
    llm_url = os.getenv("CUSTOM_LLM_BASE_URL", "未配置")
    llm_model = os.getenv("CUSTOM_LLM_MODEL", "未配置")
    token_preview = os.getenv("CUSTOM_LLM_TOKEN", "未配置")
    if token_preview and token_preview != "未配置":
        token_preview = "已配置 ✅"
    
    # 启动Web应用
    print("\n📱 Web应用信息:")
    print("   前端界面: http://localhost:8000")
    print("   API文档: http://localhost:8000/docs")
    print("   健康检查: http://localhost:8000/api/health")
    print("\n🔗 自定义LLM配置状态:")
    print(f"   URL: {llm_url}")
    print(f"   MODEL: {llm_model}")
    print(f"   TOKEN: {token_preview}")
    print("\n⚠️  注意: 跨域问题已配置解决")
    print("\n" + "=" * 50)
    
    try:
        uvicorn.run(
            "web.web_app:app",  # 更新为新的模块路径
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 