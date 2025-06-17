# 销售助手Agent - LangGraph Studio项目

这是一个基于LangGraph构建的智能销售助手，能够处理产品咨询、价格查询、技术规格和订单处理等多种客服场景。

## 🚀 项目特性

- **智能需求分析**: 自动分析用户输入，提取产品类别、预算、使用场景等关键信息
- **意图分类**: 精确识别用户意图（产品查询、价格咨询、技术规格、购买意向等）
- **个性化推荐**: 基于用户需求智能推荐合适的产品
- **实时价格查询**: 提供最新的产品价格和优惠信息
- **技术规格展示**: 详细的产品技术参数说明
- **订单处理支持**: 库存查询和订单预处理功能
- **LangGraph Studio集成**: 支持可视化调试和实时交互

## 🏗️ 架构设计

基于用户提供的流程图，系统包含以下核心节点：

### LLM配置详解

**🔧 自定义LLM服务配置:**
- **TOKEN**: `xxx`
- **URL**: `http://api.xxx.com/v1/chat/completions`
- **MODEL**: `xxx`

### LLM调用点详解

1. **需求分析节点** (LLM调用#1)
   - 模型: xxx (自定义模型)
   - 温度: 0.2 (确保结构化输出一致性)
   - 最大令牌: 500

2. **意图分类节点** (LLM调用#2)
   - 模型: xxx (自定义模型)
   - 温度: 0 (确保分类结果一致性)
   - 最大令牌: 50

3. **回复生成节点** (LLM调用#3)
   - 模型: xxx (自定义模型)
   - 温度: 0.7 (生成自然多样的回复)
   - 最大令牌: 1000

### 系统流程

```
用户输入 → 需求分析 → 意图分类 → 路由处理 → 数据库查询 → 回复生成 → 返回结果
```

## 🛠️ 安装和设置

### 1. 环境要求

- Python 3.11+
- 网络访问权限（访问自定义LLM服务）
- LangSmith API Key (可选，用于追踪)

### 2. 安装依赖

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 3. ⚡ 快速启动

**最简单的方式：**

```bash
# 1. 测试自定义LLM连接
python test_custom_llm.py

# 2. 启动Web界面
python start_web.py
```

**环境配置（可选）:**

```bash
cp env_example.txt .env
```

编辑 `.env` 文件：

```
# 可选配置
LANGSMITH_API_KEY=your_langsmith_api_key_here
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=sales-assistant
```

**注意**: 已内置自定义LLM配置，无需额外API密钥！

## 🚀 运行方式

### 方式1: Web界面 (推荐) 🌟

**使用自定义LLM服务，内置跨域支持**

```bash
# 测试连接
python test_custom_llm.py

# 启动Web应用
python start_web.py
```

访问: http://localhost:8000

**Web界面特性:**
- 🎨 现代化聊天界面
- 🔄 实时对话交互
- 🐛 调试信息显示
- 📱 响应式设计
- 🔗 自动处理跨域问题

### 方式2: LangGraph Studio

```bash
langgraph dev
```

访问: https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024

### 方式3: 命令行测试

```bash
# 运行测试套件
python test_agent.py

# 交互式测试  
python test_agent.py --interactive
```

## 📊 测试示例

系统支持以下类型的查询：

### 产品推荐
```
用户: "我想买一台笔记本电脑，预算在15000左右，主要用于开发工作"
助手: 为您推荐以下适合开发工作的笔记本电脑...
```

### 价格查询
```
用户: "iPhone 15 Pro现在多少钱？有优惠吗？"
助手: iPhone 15 Pro目前售价7999元，新品上市价...
```

### 技术规格
```
用户: "MacBook Pro的详细技术规格是什么？"
助手: MacBook Pro 14英寸详细规格如下：处理器：Apple M3 Pro...
```

### 购买咨询
```
用户: "我想购买一台iPad Pro，什么时候能到货？"
助手: iPad Pro 12.9英寸现有库存25台，预计3-5个工作日内发货...
```

## 🏗️ 项目结构

```
langchain-agent/
├── src/
│   ├── __init__.py          # 包初始化
│   ├── state.py             # 状态管理和数据模型
│   ├── database.py          # 数据库模拟层
│   ├── nodes.py             # LangGraph节点实现
│   └── sales_agent.py       # 主图定义和路由逻辑
├── requirements.txt         # 项目依赖
├── langgraph.json          # LangGraph配置
├── test_agent.py           # 测试脚本
├── env_example.txt         # 环境变量示例
└── README.md               # 项目文档
```

## 🔧 核心组件说明

### 状态管理 (`src/state.py`)
- 定义销售助手的状态结构
- 包含用户需求、产品信息、价格数据等模型

### 数据库层 (`src/database.py`)
- 模拟产品数据库、价格数据库、规格数据库
- 提供产品搜索、价格查询、库存管理功能

### 节点处理 (`src/nodes.py`)
- 实现所有LLM调用节点
- 包含需求分析、意图分类、数据查询、回复生成逻辑

### 图定义 (`src/sales_agent.py`)
- 定义LangGraph流程
- 实现路由逻辑和条件边

## 🎯 支持的意图类型

- `PRODUCT_QUERY`: 产品推荐和查询
- `PRICE_INFO`: 价格信息咨询
- `TECH_SPECS`: 技术规格查询
- `PURCHASE_INTENT`: 购买意向处理
- `GENERAL_INQUIRY`: 一般性询问

## 🤝 贡献

欢迎提交Issue和Pull Request来改进这个项目！

## 📄 许可证

MIT License

## 🙏 致谢

基于LangGraph和LangChain构建，感谢LangChain团队提供的优秀框架。
