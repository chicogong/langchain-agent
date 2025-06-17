# 🛍️ 智能销售助手 - LangGraph Agent

基于LangGraph构建的智能销售助手，能够处理产品咨询、价格查询、技术规格和订单处理等多种客服场景。

## 🚀 快速启动

```bash
# 1. 激活虚拟环境
source venv/bin/activate

# 2. 安装依赖
pip install -r config/requirements.txt

# 3. 配置环境变量
cp config/env_example.txt .env
# 编辑 .env 文件，确保LLM配置正确

# 4. 启动Web应用
python scripts/start_web.py
```

访问: http://localhost:8000

## ⚙️ 环境配置

系统使用 `.env` 文件管理配置，包括：

```bash
# 自定义LLM配置
CUSTOM_LLM_TOKEN=your_token_here
CUSTOM_LLM_BASE_URL=http://api.xxx.com/v1/chat/completions  
CUSTOM_LLM_MODEL=your_model_name

# LangSmith配置 (可选)
LANGSMITH_TRACING=false
```

**注意**: 
- `.env` 文件包含敏感信息，已加入 `.gitignore`
- 示例配置位于 `config/env_example.txt`

## 📁 项目结构

```
langchain-agent/
├── src/          # 源代码
├── config/       # 配置文件
├── scripts/      # 启动脚本
├── tests/        # 测试文件
├── docs/         # 详细文档
├── web/          # Web应用
└── venv/         # 虚拟环境
```

## 📚 详细文档

- [完整README](docs/README.md) - 详细的项目说明
- [快速指南](docs/QUICKSTART.md) - 快速启动指南

## 🧪 测试

```bash
# 测试LLM连接
python tests/test_custom_llm.py

# 测试销售助手
python tests/test_agent.py --test

# 交互式测试
python tests/test_agent.py --interactive
```

## 🔧 配置

配置文件位于 `config/` 目录下，包括：
- `requirements.txt` - Python依赖
- `langgraph.json` - LangGraph配置
- `env_example.txt` - 环境变量示例

## �� 许可证

MIT License 