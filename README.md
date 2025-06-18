# 🛍️ 智能销售助手

基于 LangGraph 构建的智能销售助手，提供产品推荐、价格查询、技术规格咨询和购买指导。

## ✨ 核心功能

- 🔍 **智能产品推荐** - 基于用户需求智能推荐合适产品
- 💰 **实时价格查询** - 提供最新价格和优惠信息
- 🔧 **技术规格说明** - 详细的产品技术参数
- 🛒 **购买指导** - 库存查询和订单处理

## 🚀 快速开始

### 1. 安装依赖

```bash
# 克隆项目
git clone <repository-url>
cd langchain-agent

# 安装依赖
pip install -r config/requirements.txt
```

### 2. 环境配置

复制环境变量模板：
```bash
cp config/env_example.txt .env
```

编辑 `.env` 文件，配置你的 LLM 服务：
```bash
# 自定义 LLM 配置
CUSTOM_LLM_TOKEN=your_token_here
CUSTOM_LLM_BASE_URL=http://api.xxx.com/v1/chat/completions
CUSTOM_LLM_MODEL=your_model_name
```

### 3. 启动服务

```bash
# 启动 Web 应用
python scripts/start_web.py

# 或使用快速启动脚本
python start.py
```

访问 http://localhost:8000 查看 Web 界面。

## 🏗️ 项目结构

```
langchain-agent/
├── src/                 # 核心业务逻辑
│   ├── sales_agent.py   # 主要图定义
│   ├── nodes.py         # LangGraph 节点
│   ├── state.py         # 状态管理
│   ├── database.py      # 数据库层
│   └── custom_llm.py    # 自定义 LLM
├── web/                 # Web 应用
│   ├── web_app.py       # FastAPI 应用
│   ├── templates/       # HTML 模板
│   └── static/          # 静态资源
├── tests/               # 测试文件
├── config/              # 配置文件
│   ├── requirements.txt
│   ├── env_example.txt
│   └── langgraph.json
└── scripts/             # 启动脚本
```

## 🧪 测试

```bash
# 测试 LLM 连接
python tests/test_custom_llm.py

# 测试销售助手
python tests/test_agent.py

# 交互式测试
python tests/test_agent.py --interactive
```

## 📚 使用示例

### 产品推荐
```
用户：我想买一台笔记本电脑，预算15000左右
助手：为您推荐以下适合的笔记本电脑...
```

### 价格查询
```
用户：iPhone 15 Pro现在多少钱？
助手：iPhone 15 Pro 目前售价7999元...
```

### 技术规格
```
用户：MacBook Pro的技术规格是什么？
助手：MacBook Pro 技术规格详情...
```

## 🔧 配置说明

### LLM 配置
系统支持自定义 LLM 服务，在 `.env` 文件中配置：
- `CUSTOM_LLM_TOKEN`: API 令牌
- `CUSTOM_LLM_BASE_URL`: 服务地址
- `CUSTOM_LLM_MODEL`: 模型名称

### LangGraph Studio
使用 LangGraph Studio 进行可视化调试：
```bash
langgraph dev --config config/langgraph.json
```

## 🐳 Docker 部署

### 使用 Docker

```bash
# 构建镜像
docker build -t sales-assistant .

# 运行容器
docker run -p 8000:8000 --env-file .env sales-assistant
```

### 使用 Docker Compose (推荐)

```bash
# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！ 