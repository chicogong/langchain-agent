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
   ```bash
   # 方式1: 使用主启动脚本
   python start.py
   
   # 方式2: 直接启动Web服务
   python web/web_app.py
   
   # 方式3: 使用LangGraph Studio (开发模式)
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

# 交互式测试
python tests/test_agent.py --interactive

# 单个组件测试
python tests/test_custom_llm.py
```

### 测试覆盖
- ✅ 核心节点功能测试
- ✅ LLM集成测试
- ✅ 状态管理测试
- ✅ 数据库操作测试

## 📈 性能监控

系统内置详细的性能监控：

- ⏱️ **节点执行时间** - 每个处理节点的耗时统计
- 🧠 **LLM调用性能** - 首个token时间、总生成时间
- 📊 **流式传输指标** - chunk数量、传输效率
- 🔍 **调试信息** - 完整的处理流程追踪

## 🔧 开发指南

### 📝 代码规范
- 使用类型提示 (Type Hints)
- 详细的文档字符串
- 统一的错误处理
- 完整的日志记录

### 🏗️ 扩展开发
1. **添加新的处理节点**
   - 在 `src/nodes.py` 中实现新函数
   - 更新 `src/sales_agent.py` 中的图定义
   - 添加相应的测试

2. **集成新的LLM服务**
   - 修改 `src/custom_llm.py`
   - 更新配置文件
   - 测试兼容性

3. **扩展数据源**
   - 修改 `src/database.py`
   - 添加新的数据模型
   - 更新相关处理逻辑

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