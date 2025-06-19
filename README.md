# 🛍️ 智能销售助手 (Sales Assistant)

基于 LangGraph 构建的智能销售助手，提供产品推荐、价格查询、技术规格咨询和购买指导。支持流式响应和动态口语化提示语生成。

## ✨ 核心特性

### 🎯 智能功能
- **🔍 产品推荐** - 根据用户需求智能推荐合适产品
- **💰 价格查询** - 实时查询产品价格和优惠信息
- **🔧 技术规格说明** - 详细的产品技术参数介绍
- **📦 购买指导** - 完整的购买流程和订单处理
- **🤖 意图识别** - LLM + 关键词双重意图分类机制

### 💬 用户体验
- **⚡ 流式响应** - 实时流式输出，提升交互体验
- **🎙️ 口语化提示** - LLM动态生成的自然处理提示语
- **📱 现代UI** - 美观的Web界面，支持移动端
- **🔄 流程可视化** - 实时显示处理流程和性能信息

### 🏗️ 技术架构
- **LangGraph** - 基于图的工作流编排
- **自定义LLM** - 支持多种LLM服务接入
- **SSE流式传输** - 服务器推送事件实现实时响应
- **Docker部署** - 容器化部署，易于扩展

## 📁 项目结构

```
langchain-agent/
├── 📂 src/                    # 核心业务逻辑
│   ├── 🐍 __init__.py
│   ├── 🧠 sales_agent.py      # 主要的销售助手图定义
│   ├── 🔧 nodes.py            # 核心处理节点实现
│   ├── 📊 state.py            # 状态管理和数据模型
│   ├── 🗄️ database.py         # 数据库模拟层
│   └── 🤖 custom_llm.py       # 自定义LLM客户端
├── 📂 web/                    # Web前端应用
│   ├── 🌐 web_app.py          # FastAPI后端服务
│   ├── 📂 templates/          # HTML模板
│   │   └── 🏠 index.html
│   └── 📂 static/             # 静态资源
│       ├── 🎨 css/main.css
│       └── ⚡ js/main.js
├── 📂 config/                 # 配置文件
│   ├── ⚙️ langgraph.json      # LangGraph配置
│   ├── 📝 requirements.txt    # Python依赖
│   └── 🔒 env_example.txt     # 环境变量示例
├── 📂 scripts/                # 工具脚本
│   └── 🚀 start_web.py
├── 📂 tests/                  # 测试文件
│   ├── 🧪 test_agent.py
│   └── 🧪 test_custom_llm.py
├── 🐳 Dockerfile             # Docker镜像构建
├── 🐳 docker-compose.yml     # Docker编排
├── 🚀 start.py               # 主启动脚本
└── 📖 README.md              # 项目文档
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
   # 或
   venv\Scripts\activate     # Windows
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

   #### 🚀 使用启动脚本（推荐）
   ```bash
   # 正常模式 - INFO级别日志 (生产环境推荐)
   python scripts/start_web.py normal
   
   # 调试模式 - DEBUG级别日志，不含chunk详情 (开发调试)
   python scripts/start_web.py debug
   
   # 详细模式 - DEBUG级别 + chunk详情 (深度调试，会产生大量日志)
   python scripts/start_web.py verbose
   
   # 安静模式 - 只显示WARNING级别以上日志 (生产环境安静模式)
   python scripts/start_web.py quiet
   
   # 查看所有启动选项
   python scripts/start_web.py custom
   ```

   #### ⚙️ 直接启动（高级用户）
```bash
   # 基础启动
   python -m web.web_app
   
   # 自定义日志级别
   python -m web.web_app --log-level INFO
   python -m web.web_app --debug
   python -m web.web_app --debug --chunk-debug
   
   # 自定义主机和端口
   python -m web.web_app --host 127.0.0.1 --port 8080
   ```

   #### 🌍 环境变量控制
   ```bash
   # 通过环境变量控制日志
   export LOG_LEVEL=INFO
   export CHUNK_DEBUG=false
   python -m web.web_app
   
   # 一次性设置
   LOG_LEVEL=DEBUG CHUNK_DEBUG=true python -m web.web_app
   ```

   #### 🔧 其他启动方式
   ```bash
   # 方式1: 使用主启动脚本
   python start.py
   
   # 方式2: 使用LangGraph Studio (开发模式)
   langgraph dev --config config/langgraph.json
   ```

6. **访问应用**
   - 🌐 Web界面: http://localhost:8000
   - 📡 API文档: http://localhost:8000/docs
   - 🔍 健康检查: http://localhost:8000/api/health

## 🐳 Docker 部署

### 快速启动
```bash
# 使用 Docker Compose (推荐)
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 手动构建
```bash
# 构建镜像
docker build -t sales-assistant .

# 运行容器
docker run -p 8000:8000 --env-file .env sales-assistant
```

## 💡 使用示例

### 🔍 产品推荐
```
用户: 我想买一台笔记本电脑，预算15000左右，主要用于开发工作
助手: 稍等哈 (处理提示)
      
      好的，根据您的需求，我为您推荐以下几款适合开发工作的笔记本电脑...
```

### 💰 价格查询
```
用户: iPhone 15 Pro现在多少钱？
助手: 查价格 (处理提示)
      
      iPhone 15 Pro 目前售价7999元，正好是新品上市价...
```

### 🔧 技术规格
```
用户: MacBook Pro的详细规格是什么？
助手: 查配置 (处理提示)
      
      好的，我来给您介绍一下MacBook Pro的配置...
```

## 🏗️ 系统架构

### 📊 处理流程

```mermaid
graph TD
    A[用户输入] --> B[生成处理提示]
    B --> C[需求分析]
    C --> D[意图分类]
    D --> E{路由判断}
    E -->|产品查询| F[产品推荐]
    E -->|价格询问| G[价格查询]
    E -->|技术规格| H[规格查询]
    E -->|购买意向| I[购买处理]
    F --> J[LLM回复生成]
    G --> J
    H --> J
    I --> J
    J --> K[流式输出]
```

### 🧩 核心组件

#### 1. **处理节点 (nodes.py)**
- `analyze_needs()` - 用户需求分析
- `classify_intent()` - 意图分类 (LLM + 关键词)
- `handle_product_query()` - 产品查询处理
- `handle_price_query()` - 价格查询处理
- `handle_tech_specs_query()` - 技术规格查询
- `handle_purchase_intent()` - 购买意图处理
- `generate_response()` - 最终回复生成

#### 2. **状态管理 (state.py)**
- `SalesAssistantState` - 主状态类
- `UserNeeds` - 用户需求模型
- `Product` - 产品信息模型
- `PriceInfo` - 价格信息模型
- `OrderInfo` - 订单信息模型

#### 3. **数据层 (database.py)**
- `ProductDatabase` - 产品数据管理
- `PriceDatabase` - 价格数据管理
- `SpecsDatabase` - 技术规格数据管理
- `OrderDatabase` - 订单数据管理

#### 4. **LLM集成 (custom_llm.py)**
- 自定义LLM客户端封装
- 支持多种LLM服务
- 统一的调用接口

### 🎙️ 口语化提示语系统

系统支持两种提示语生成方式：

1. **LLM动态生成** (主要方式)
   - 根据用户具体消息内容生成个性化提示
   - 更贴合语境，自然度更高
   - 失败时自动降级到预设提示

2. **预设提示语** (备用方案)
   - 预定义的口语化提示语库
   - 确保系统稳定性
   - 按意图类型分类

## ⚙️ 配置说明

### 🔐 环境变量
```bash
# LLM 配置
CUSTOM_LLM_TOKEN=your_api_token
CUSTOM_LLM_BASE_URL=https://api.your-llm-service.com
CUSTOM_LLM_MODEL=your_model_name

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=logs/app.log

# 服务配置
HOST=0.0.0.0
PORT=8000
```

### 🎛️ LangGraph 配置
详见 `config/langgraph.json`

## 🧪 测试

### 运行测试
```bash
# 运行所有测试
python -m pytest tests/
```

# 📡 API 接口文档

## 🎯 主要接口

### 1. 聊天接口 (非流式)
**用途**: 后台服务调用，获取完整响应
**路径**: `POST /api/chat`

#### 请求格式
```json
{
  "message": "用户消息内容",
  "conversation_id": "会话ID (可选，默认default)",
  "stream": false
}
```

#### 响应格式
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

#### Curl 示例
```bash
# 基础聊天
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "我想买一台笔记本电脑",
    "conversation_id": "user_123"
  }'

# 价格查询
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "iPhone 15 Pro多少钱？",
    "conversation_id": "user_123"
  }'

# 技术规格查询
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "MacBook Pro的详细配置是什么？",
    "conversation_id": "user_123"
  }'
```

### 2. 流式聊天接口
**用途**: 实时流式响应，适合前端交互
**路径**: `POST /api/chat/stream`

#### 请求格式
```json
{
  "message": "用户消息内容",
  "conversation_id": "会话ID (可选，默认default)"
}
```

#### 响应格式 (Server-Sent Events)
```javascript
// 处理提示
data: {"type": "processing_prompt", "data": {"prompt": "正在为您查询...", "timestamp": 1234567890}}

// 调试信息
data: {"type": "debug", "data": {"intent": "PRODUCT_QUERY", "debug_info": {...}, "timing_info": {...}}}

// 内容块 (多个)
data: {"type": "content", "data": {"content": "iPhone", "is_complete": false, "chunk_index": 1, "total_length": 6}}
data: {"type": "content", "data": {"content": "有很多", "is_complete": false, "chunk_index": 2, "total_length": 9}}

// 完成信号
data: {"type": "complete", "data": {"full_response": "完整回复内容", "intent": "PRODUCT_QUERY", "timing_info": {...}}}
data: [DONE]
```

#### Curl 示例
```bash
# 流式聊天 (实时输出)
curl -X POST "http://localhost:8000/api/chat/stream" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "iPhone有什么特点？",
    "conversation_id": "stream_user_456"
  }' \
  -N --no-buffer

# 流式产品推荐
curl -X POST "http://localhost:8000/api/chat/stream" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "推荐一款15000左右的笔记本电脑，主要用于编程",
    "conversation_id": "stream_user_456"
  }' \
  -N --no-buffer
```

## 🔧 Debug 接口

### 1. 意图分类测试
**用途**: 测试用户消息的意图识别功能
**路径**: `POST /api/debug/intent-classify`

#### 请求格式
```json
{
  "message": "用户消息内容",
  "method": "auto"  // auto, llm, keywords
}
```

#### 响应格式
```json
{
  "intent": "PRODUCT_QUERY",
  "confidence": 0.8,
  "method_used": "llm",
  "timing": 0.523,
  "details": {
    "message_length": 25,
    "requested_method": "auto"
  }
}
```

#### Curl 示例
```bash
# 自动选择分类方法
curl -X POST "http://localhost:8000/api/debug/intent-classify" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "我想买一台MacBook Pro",
    "method": "auto"
  }'

# 强制使用LLM分类
curl -X POST "http://localhost:8000/api/debug/intent-classify" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "iPhone 15多少钱？",
    "method": "llm"
  }'

# 强制使用关键词分类
curl -X POST "http://localhost:8000/api/debug/intent-classify" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "价格 iPhone 15 Pro",
    "method": "keywords"
  }'
```

### 2. 提示语生成测试
**用途**: 测试动态提示语生成功能
**路径**: `POST /api/debug/generate-prompt`

#### 请求格式
```json
{
  "prompt_type": "general",  // general, product, price, tech_specs, purchase
  "user_message": "用户消息内容 (可选)"
}
```

#### 响应格式
```json
{
  "prompt": "正在为您查询产品信息...",
  "prompt_type": "product",
  "timing": 0.234,
  "fallback_used": false
}
```

#### Curl 示例
```bash
# 通用提示语生成
curl -X POST "http://localhost:8000/api/debug/generate-prompt" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt_type": "general",
    "user_message": "你好"
  }'

# 产品查询提示语
curl -X POST "http://localhost:8000/api/debug/generate-prompt" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt_type": "product",
    "user_message": "我想买一台笔记本电脑"
  }'

# 价格查询提示语
curl -X POST "http://localhost:8000/api/debug/generate-prompt" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt_type": "price",
    "user_message": "iPhone多少钱"
  }'

# 技术规格提示语
curl -X POST "http://localhost:8000/api/debug/generate-prompt" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt_type": "tech_specs",
    "user_message": "MacBook Pro的配置"
  }'
```

### 3. 需求分析测试
**用途**: 测试用户需求提取功能
**路径**: `POST /api/debug/analyze-needs`

#### 请求格式
```json
{
  "message": "用户消息内容"
}
```

#### 响应格式
```json
{
  "has_needs": true,
  "user_needs": {
    "product_type": "笔记本电脑",
    "budget": "15000左右",
    "usage": "编程开发",
    "brand_preference": "无特定偏好"
  },
  "timing": 0.856,
  "details": {
    "message_length": 45,
    "analysis_method": "llm_extraction"
  }
}
```

#### Curl 示例
```bash
# 简单需求分析
curl -X POST "http://localhost:8000/api/debug/analyze-needs" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "我想买一台笔记本电脑，预算15000，主要用于编程"
  }'

# 复杂需求分析
curl -X POST "http://localhost:8000/api/debug/analyze-needs" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "需要一台轻薄的笔记本，13-14寸，续航要好，主要办公用，预算1万以内，最好是苹果或者联想的"
  }'

# 无明确需求测试
curl -X POST "http://localhost:8000/api/debug/analyze-needs" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "你好，今天天气怎么样？"
  }'
```

### 4. 系统状态检查
**用途**: 检查系统各组件状态
**路径**: `GET /api/debug/status`

#### 响应格式
```json
{
  "timestamp": 1234567890,
  "system": {
    "status": "running",
    "uptime": "N/A",
    "memory_usage": "N/A"
  },
  "components": {
    "sales_agent": "available",
    "custom_llm": "available",
    "database": "simulated",
    "web_interface": "running"
  },
  "conversations": {
    "active_sessions": 3,
    "total_messages": 25
  },
  "api_endpoints": {
    "chat": "/api/chat",
    "chat_stream": "/api/chat/stream",
    "debug_intent": "/api/debug/intent-classify",
    "debug_prompt": "/api/debug/generate-prompt",
    "debug_needs": "/api/debug/analyze-needs",
    "debug_status": "/api/debug/status"
  }
}
```

#### Curl 示例
```bash
# 系统状态检查
curl -X GET "http://localhost:8000/api/debug/status"

# 格式化输出
curl -X GET "http://localhost:8000/api/debug/status" | jq .
```

## 🔍 其他接口

### 健康检查
```bash
curl -X GET "http://localhost:8000/api/health"
```

### 获取对话历史
```bash
curl -X GET "http://localhost:8000/api/conversations/user_123"
```

### 清除对话历史
```bash
curl -X DELETE "http://localhost:8000/api/conversations/user_123"
```

### API文档 (Swagger UI)
访问: http://localhost:8000/docs

## 🎯 意图类型说明

| 意图类型 | 说明 | 示例消息 |
|---------|------|----------|
| `PRODUCT_QUERY` | 产品推荐和查询 | "我想买一台笔记本电脑" |
| `PRICE_INFO` | 价格查询 | "iPhone 15多少钱？" |
| `TECH_SPECS` | 技术规格查询 | "MacBook Pro的配置是什么？" |
| `PURCHASE_INTENT` | 购买意向和订单 | "我要买这台电脑" |
| `GENERAL_INQUIRY` | 一般咨询和问候 | "你好"、"你能做什么？" |

## 🚨 错误处理

所有接口都遵循统一的错误响应格式：

```json
{
  "detail": "错误描述信息"
}
```

常见HTTP状态码：
- `200`: 成功
- `400`: 请求参数错误
- `404`: 资源不存在
- `500`: 服务器内部错误

## 📊 性能监控

每个接口都会返回详细的性能信息：
- `timing`: 接口处理耗时
- `timing_info`: 详细的各阶段耗时
- 日志中包含完整的请求响应链路追踪

## 🔒 安全说明

- 生产环境建议配置CORS白名单
- 建议添加API访问频率限制
- 敏感信息不应在日志中明文记录

## 🧪 接口测试

### 自动化测试脚本

项目提供了完整的API测试脚本，可以快速验证所有接口功能：

```bash
# 启动服务
python web/web_app.py

# 在另一个终端运行测试脚本
./scripts/test_api.sh
```

测试脚本包含：
- ✅ 主要聊天接口测试（产品查询、价格查询、技术规格）
- ✅ Debug接口测试（意图分类、提示语生成、需求分析）
- ✅ 系统状态和健康检查
- ✅ 对话历史管理
- ✅ 流式接口连接测试

### 手动测试示例

```bash
# 1. 快速健康检查
curl -X GET "http://localhost:8000/api/health"

# 2. 测试意图分类
curl -X POST "http://localhost:8000/api/debug/intent-classify" \
  -H "Content-Type: application/json" \
  -d '{"message": "我想买iPhone", "method": "auto"}'

# 3. 测试需求分析
curl -X POST "http://localhost:8000/api/debug/analyze-needs" \
  -H "Content-Type: application/json" \
  -d '{"message": "预算1万的游戏本推荐"}'

# 4. 测试提示语生成
curl -X POST "http://localhost:8000/api/debug/generate-prompt" \
  -H "Content-Type: application/json" \
  -d '{"prompt_type": "product", "user_message": "笔记本推荐"}'
```

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📄 许可证

本项目基于 MIT 许可证开源 - 查看 [LICENSE](LICENSE) 文件了解详情

## 🙏 致谢

- [LangGraph](https://github.com/langchain-ai/langgraph) - 强大的工作流编排框架
- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的Web框架
- [LangChain](https://langchain.com/) - LLM应用开发工具链

---

**📞 联系我们**
- 📧 Email: team@example.com
- 💬 微信: SalesAssistantBot
- 🐛 Issues: [GitHub Issues](https://github.com/your-repo/issues)

**⭐ 如果这个项目对您有帮助，请给我们一个星标！** 