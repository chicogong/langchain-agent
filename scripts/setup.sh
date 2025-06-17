#!/bin/bash

# 切换到项目根目录
cd "$(dirname "$0")/.."

echo "🚀 销售助手Agent - 快速启动脚本"
echo "=================================="

# 检查是否在虚拟环境中
if [[ "$VIRTUAL_ENV" != "" ]]; then
    echo "✅ 虚拟环境已激活: $VIRTUAL_ENV"
else
    echo "❌ 请先激活虚拟环境:"
    echo "   source venv/bin/activate"
    exit 1
fi

# 检查.env文件是否存在
if [ ! -f ".env" ]; then
    echo "📝 创建.env文件..."
    cp config/env_example.txt .env
    echo "✅ .env文件已创建"
else
    echo "✅ .env文件已存在"
fi

# 检查OPENAI_API_KEY是否设置
if ! grep -q "OPENAI_API_KEY=sk-" .env; then
    echo ""
    echo "⚠️  请在.env文件中设置您的OpenAI API Key:"
    echo "   OPENAI_API_KEY=sk-your-api-key-here"
    echo ""
    echo "🔗 获取API Key: https://platform.openai.com/api-keys"
    echo ""
    read -p "按回车键继续(确保已设置API Key)..."
fi

echo ""
echo "🎯 选择启动方式:"
echo "1. 使用LangGraph Studio (推荐)"
echo "2. 直接测试"
echo "3. 交互式测试"
echo ""
read -p "请选择 (1-3): " choice

case $choice in
    1)
        echo "🚀 启动LangGraph Studio..."
        echo ""
        echo "📋 启动信息:"
        echo "   - API服务器: http://localhost:2024"
        echo "   - 文档: http://localhost:2024/docs"
        echo "   - Studio: https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024"
        echo ""
        echo "🔧 如果使用Safari浏览器，请使用 --tunnel 参数"
        echo ""
        langgraph dev
        ;;
    2)
        echo "🧪 运行测试套件..."
        python tests/test_agent.py --test
        ;;
    3)
        echo "💬 启动交互式测试..."
        python tests/test_agent.py --interactive
        ;;
    *)
        echo "❌ 无效选择"
        exit 1
        ;;
esac 