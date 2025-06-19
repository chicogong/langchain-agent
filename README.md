# 🛍️ 智能销售助手 (Sales Assistant)

基于 LangGraph 构建的智能销售助手，提供产品推荐、价格查询、技术规格咨询和购买指导。支持流式响应、对话上下文记忆和动态口语化提示语生成。

## ✨ 核心特性

### 🎯 智能功能
- **🔍 产品推荐** - 根据用户需求智能推荐合适产品
- **💰 价格查询** - 实时查询产品价格和优惠信息
- **🔧 技术规格说明** - 详细的产品技术参数介绍
- **📦 购买指导** - 完整的购买流程和订单处理
- **🤖 意图识别** - LLM + 关键词双重意图分类机制
- **💬 对话上下文** - 记忆对话历史，支持连续对话

### 💬 用户体验
- **⚡ 流式响应** - 实时流式输出，首token响应毫秒级
- **🎙️ 口语化交互** - 自然的对话风格，像朋友聊天
- **📱 现代UI** - 美观的Web界面，支持移动端
- **🔄 流程可视化** - 实时显示处理流程和性能信息
- **🚀 双模式系统** - 快速模式(毫秒响应) + 完整模式(精确分析)

### 🏗️ 技术架构
- **LangGraph** - 基于图的工作流编排
- **自定义LLM** - 支持多种LLM服务接入
- **SSE流式传输** - 服务器推送事件实现实时响应
- **对话持久化** - 自动保存和恢复对话历史
- **OpenAI兼容协议** - 标准化的流式响应格式

## 📁 项目结构

```
langchain-agent/
├── 📂 src/                    # 核心业务逻辑
│   ├── 🧠 sales_agent.py      # 主要的销售助手图定义
│   ├── 🔧 nodes.py            # 核心处理节点实现
│   ├── 📊 state.py            # 状态管理和数据模型
│   ├── 🗄️ database.py         # 数据库模拟层
│   └── 🤖 custom_llm.py       # 自定义LLM客户端
├── 📂 web/                    # Web前端应用
│   ├── 🌐 web_app.py          # FastAPI后端服务
│   ├── 📂 templates/index.html # HTML模板
│   └── 📂 static/             # 静态资源(CSS/JS)
├── 📂 config/                 # 配置文件
│   ├── ⚙️ langgraph.json      # LangGraph配置
│   ├── 📝 requirements.txt    # Python依赖
│   └── 🔒 env_example.txt     # 环境变量示例
├── 📂 scripts/                # 工具脚本
│   ├── 🚀 start_web.py        # 启动脚本
│   └── 🧪 test_api.sh         # API测试脚本
├── 📂 tests/                  # 测试文件
├── 🐳 Dockerfile & docker-compose.yml # Docker部署
└── 🚀 start.py               # 主启动脚本
```

## 🚀 快速开始

### 📋 环境要求
- Python 3.8+
- pip 或 conda
- (可选) Docker & Docker Compose

### 🔧 安装步骤

1. **克隆项目**
   ```bash
   git clone <repository-url>
   cd langchain-agent
   ```

2. **创建虚拟环境**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # 或 venv\Scripts\activate  # Windows
   ```

3. **安装依赖**
   ```bash
   pip install -r config/requirements.txt
   ```

4. **配置环境变量**
   ```bash
   cp config/env_example.txt .env
   # 编辑 .env 文件，填入你的LLM配置
   ```

5. **启动服务**
   ```bash
   # 推荐：使用启动脚本
   python scripts/start_web.py normal    # 生产模式
   python scripts/start_web.py debug     # 调试模式
   
   # 或直接启动
   python -m web.web_app
   ```

6. **访问应用**
   - 🌐 Web界面: http://localhost:8000
   - 📡 API文档: http://localhost:8000/docs

## 🐳 Docker 部署

```bash
# 使用 Docker Compose (推荐)
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## 💡 核心实现特性

### 🎯 双模式响应系统
- **快速模式**（默认）: 跳过复杂图执行，首token响应毫秒级，适合实时交互
- **完整模式**: 完整LangGraph图执行，适合需要精确数据查询的场景
- 通过环境变量 `ENABLE_FAST_MODE=true/false` 控制

### 🧠 智能意图识别
1. **LLM意图识别**（主要）- 使用大模型精确理解用户意图
2. **关键词匹配**（备用）- 基于关键词的快速分类
3. **自动降级机制** - LLM失败时自动使用关键词匹配

### 💬 对话上下文管理
- **内存存储**: 使用LangChain消息对象管理对话状态
- **持久化**: 自动保存到 `data/conversation_history.json`
- **自动恢复**: 重启后自动加载历史对话
- **API支持**: 提供对话历史查询和清除接口
- **灵活ID支持**: 支持请求体`conversation_id`和Header`x-task-id`两种方式传递会话ID

### 🎙️ 口语化提示语系统
- **即时响应语**: "稍等"、"我看看"、"查价格" 等2-4字自然表达
- **LLM动态生成**: 根据用户具体消息生成个性化提示
- **预设备用**: 确保系统稳定性的预定义提示语库

### ⚡ 流式响应优化
- **OpenAI兼容协议**: 标准化的 `chat.completion.chunk` 格式
- **实时调试信息**: 显示每个LLM调用的详细耗时
- **流程可视化**: 前端实时显示处理进度

## ⚙️ 配置说明

### 🔐 关键环境变量
```bash
# LLM 配置
CUSTOM_LLM_TOKEN=your_api_token
CUSTOM_LLM_BASE_URL=https://api.your-llm-service.com
CUSTOM_LLM_MODEL=your_model_name

# 系统配置
ENABLE_FAST_MODE=true          # 启用快速模式
LOG_LEVEL=INFO                 # 日志级别
HOST=0.0.0.0                   # 服务主机
PORT=8000                      # 服务端口
```

### 🆔 会话ID获取优先级
1. **请求体中的conversation_id**（优先级最高）
2. **请求头中的x-task-id**（备选方案）
3. **默认值"default"**（兜底方案）

## 📡 主要API接口

### 聊天接口（OpenAI兼容协议）

#### 非流式聊天
**接口**: `POST /api/chat`

**请求格式**:
```json
{
  "message": "用户消息内容",
  "conversation_id": "会话ID (可选)"
}
```

**请求头支持**:
- `x-task-id`: 任务ID，当conversation_id为空时作为会话ID使用
- `Content-Type: application/json`

**响应格式**:
```json
{
  "response": "助手回复内容",
  "intent": "识别的用户意图",
  "debug_info": {
    "intent": "PRODUCT_QUERY",
    "step": "completed",
    "has_user_needs": true,
    "has_products": false,
    "has_price_info": false,
    "has_tech_specs": false,
    "has_order_info": false
  },
  "timing_info": {
    "graph_execution": 2.56,
    "total_duration": 2.561
  }
}
```

**示例**:
```bash
# 通过请求体传递会话ID
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "我想买一台笔记本电脑", "conversation_id": "user_123"}'

# 通过Header传递任务ID
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -H "x-task-id: task_456" \
  -d '{"message": "我想买一台笔记本电脑"}'
```

#### 流式聊天（OpenAI兼容协议）
**接口**: `POST /api/chat/stream`

**请求格式**: 同非流式接口

**响应格式**: Server-Sent Events (SSE)，遵循OpenAI `chat.completion.chunk` 格式

```javascript
// 即时响应语（带特殊标识）
data: {
  "id": "chatcmpl-abc123",
  "object": "chat.completion.chunk",
  "created": 1234567890,
  "model": "sales-assistant",
  "choices": [{
    "index": 0,
    "delta": {
      "content": "稍等",
      "role": "assistant"
    },
    "finish_reason": null
  }],
  "usage": null,
  "system_fingerprint": "sales-product_query"
}

// 实时调试信息
data: {
  "id": "chatcmpl-abc123",
  "object": "chat.completion.chunk",
  "created": 1234567890,
  "model": "sales-assistant",
  "choices": [{
    "index": 0,
    "delta": {},
    "finish_reason": null
  }],
  "usage": null,
  "system_fingerprint": "debug-intent-start",
  "x_debug_info": {
    "step": "intent_classification_started",
    "message": "开始LLM意图识别",
    "timing": {"intent_start_time": 0.123}
  }
}

// 内容流式输出
data: {
  "id": "chatcmpl-abc123",
  "object": "chat.completion.chunk",
  "created": 1234567890,
  "model": "sales-assistant",
  "choices": [{
    "index": 0,
    "delta": {
      "content": "根据您的需求"
    },
    "finish_reason": null
  }],
  "usage": {
    "prompt_tokens": 68,
    "completion_tokens": 45,
    "total_tokens": 113
  }
}

// 完成标识
data: {
  "id": "chatcmpl-abc123",
  "object": "chat.completion.chunk",
  "created": 1234567890,
  "model": "sales-assistant",
  "choices": [{
    "index": 0,
    "delta": {},
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 68,
    "completion_tokens": 156,
    "total_tokens": 224
  },
  "x_debug_info": {
    "step": "completed",
    "intent": "PRODUCT_QUERY",
    "has_user_needs": true,
    "has_products": true,
    "timing": {
      "instant_response_duration": 0.526,
      "intent_classification_duration": 0.487,
      "llm_generation_duration": 2.341,
      "total_duration": 3.354
    }
  }
}

data: [DONE]
```

**示例**:
```bash
# 流式聊天
curl -X POST "http://localhost:8000/api/chat/stream" \
  -H "Content-Type: application/json" \
  -H "x-task-id: stream_task_789" \
  -d '{"message": "iPhone 15多少钱？"}' \
  -N --no-buffer
```

### 对话管理
```bash
# 获取对话历史
curl -X GET "http://localhost:8000/api/conversations/user_123"

# 清除对话历史
curl -X DELETE "http://localhost:8000/api/conversations/user_123"

# 通过x-task-id管理对话
curl -X GET "http://localhost:8000/api/conversations/task_456"
curl -X DELETE "http://localhost:8000/api/conversations/task_456"
```

### 调试接口
```bash
# 意图分类测试
curl -X POST "http://localhost:8000/api/debug/intent-classify" \
  -H "Content-Type: application/json" \
  -d '{"message": "我想买iPhone", "method": "auto"}'

# 系统状态检查
curl -X GET "http://localhost:8000/api/debug/status"
```

## 🧪 测试

```bash
# 运行所有测试
python -m pytest tests/

# API功能测试
./scripts/test_api.sh
```

## 🏗️ 系统架构

### 📊 处理流程
```
用户输入 → 即时响应语(LLM#1) → 意图识别(LLM#2) → 路由处理 → 最终回复(LLM#3) → 流式输出
```

### 🧩 核心组件
- **nodes.py** - 处理节点：需求分析、意图分类、各类查询处理
- **state.py** - 状态管理：用户需求、产品信息、价格信息等数据模型
- **database.py** - 数据层：产品、价格、规格、订单数据管理
- **custom_llm.py** - LLM集成：统一的LLM调用接口

### 🎯 意图类型
- `PRODUCT_QUERY` - 产品推荐和查询
- `PRICE_INFO` - 价格查询
- `TECH_SPECS` - 技术规格查询
- `PURCHASE_INTENT` - 购买意向和订单
- `GENERAL_INQUIRY` - 一般咨询和问候

## 📈 性能特点

- **首token响应**: 快速模式下毫秒级响应
- **对话记忆**: 支持连续对话上下文
- **流式输出**: 实时内容生成，提升用户体验
- **调试信息**: 详细的性能监控和调试数据
- **容错机制**: 多层次的降级和错误处理

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📄 许可证

本项目基于 MIT 许可证开源

---

**⭐ 如果这个项目对您有帮助，请给我们一个星标！** 