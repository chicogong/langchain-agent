#!/usr/bin/env python3
"""
销售助手Web服务启动脚本
提供不同的启动选项和日志级别控制
"""

import subprocess
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent  # 从scripts目录回到项目根目录
sys.path.insert(0, str(project_root))

# 加载环境变量
load_dotenv()

def main():
    # 确保在项目根目录
    project_root = Path(__file__).parent.parent
    os.chdir(project_root)
    
    if len(sys.argv) < 2:
        print("🚀 销售助手Web服务启动脚本")
        print("\n可用的启动选项:")
        print("  python scripts/start_web.py normal     # 正常模式 (INFO级别日志)")
        print("  python scripts/start_web.py debug      # 调试模式 (DEBUG级别，不含chunk详情)")
        print("  python scripts/start_web.py verbose    # 详细模式 (DEBUG级别 + chunk详情)")
        print("  python scripts/start_web.py quiet      # 安静模式 (WARNING级别)")
        print("  python scripts/start_web.py custom     # 自定义模式 (显示完整命令行选项)")
        print("\n环境变量选项:")
        print("  LOG_LEVEL=INFO|DEBUG|WARNING|ERROR")
        print("  CHUNK_DEBUG=true|false")
        return
    
    mode = sys.argv[1].lower()
    
    if mode == "custom":
        print("🔧 自定义启动模式 - 可用的命令行参数:")
        print("  --debug                启用DEBUG级别日志")
        print("  --log-level LEVEL      设置日志级别 (DEBUG|INFO|WARNING|ERROR)")
        print("  --chunk-debug          启用chunk级别的详细日志")
        print("  --host HOST           设置主机地址 (默认: 0.0.0.0)")
        print("  --port PORT           设置端口 (默认: 8000)")
        print("\n示例:")
        print("  python -m web.web_app --log-level INFO --host 127.0.0.1 --port 8080")
        print("  python -m web.web_app --debug --chunk-debug")
        return
    
    # 根据模式构建启动命令
    base_cmd = [sys.executable, "-m", "web.web_app"]
    
    if mode == "normal":
        cmd = base_cmd + ["--log-level", "INFO"]
        print("🟢 启动正常模式 - INFO级别日志")
    elif mode == "debug":
        cmd = base_cmd + ["--debug"]
        print("🟡 启动调试模式 - DEBUG级别日志 (不含chunk详情)")
    elif mode == "verbose":
        cmd = base_cmd + ["--debug", "--chunk-debug"]
        print("🔴 启动详细模式 - DEBUG级别日志 + chunk详情 (会产生大量日志)")
    elif mode == "quiet":
        cmd = base_cmd + ["--log-level", "WARNING"]
        print("🟤 启动安静模式 - WARNING级别日志")
    else:
        print(f"❌ 未知模式: {mode}")
        print("请使用: normal, debug, verbose, quiet, custom")
        return
    
    print(f"📋 执行命令: {' '.join(cmd)}")
    print("="*50)
    
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\n👋 服务已停止")
    except Exception as e:
        print(f"❌ 启动失败: {str(e)}")

if __name__ == "__main__":
    main() 