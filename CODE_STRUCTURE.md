# 📋 代码结构说明文档

## 🏗️ 整体架构

本项目采用分层架构设计，将业务逻辑、数据处理、前端展示和系统配置进行了清晰的分离。

```
📦 智能销售助手系统
├── 🧠 业务逻辑层 (src/)
├── 🌐 表示层 (web/)
├── ⚙️ 配置层 (config/)
├── 🧪 测试层 (tests/)
├── 🚀 启动脚本 (scripts/)
└── 🐳 部署配置 (Docker相关)
```

## 📂 详细目录结构

### 🧠 核心业务逻辑 (`src/`)

#### 🎯 主要模块

| 文件 | 职责 | 核心功能 |
|------|------|----------|
| `sales_agent.py` | 🧠 主控制器 | LangGraph图定义、工作流编排 |
| `nodes.py` | 🔧 处理节点 | 各种业务处理节点实现 |
| `state.py` | 📊 状态管理 | 数据模型定义、状态传递 |
| `database.py` | 🗄️ 数据层 | 数据存储和查询模拟 |
| `custom_llm.py` | 🤖 LLM集成 | 自定义LLM客户端封装 |

#### 📋 `nodes.py` - 核心处理节点

```python
# 🔄 处理流程节点
├── analyze_needs()           # 用户需求分析
├── classify_intent()         # 意图分类 (LLM + 关键词双重机制)
├── handle_product_query()    # 产品查询处理
├── handle_price_query()      # 价格查询处理  
├── handle_tech_specs_query() # 技术规格查询
├── handle_purchase_intent()  # 购买意图处理
└── generate_response()       # 最终回复生成

# 🎙️ 口语化提示语系统
├── get_processing_prompt()              # 获取预设提示语
├── generate_processing_prompt_with_llm() # LLM动态生成提示语
└── _is_valid_prompt()                   # 提示语验证

# 🔧 工具函数
├── _extract_product_category()    # 产品类别提取
├── _extract_budget_info()         # 预算信息提取
├── _extract_brand_preferences()   # 品牌偏好提取
└── _extract_use_case()           # 使用场景提取
```

#### 📊 `state.py` - 数据模型

```python
# 🏗️ 核心数据模型
├── SalesAssistantState      # 主状态类 (继承MessagesState)
├── UserNeeds               # 用户需求模型
├── Product                 # 产品信息模型
├── PriceInfo              # 价格信息模型
├── OrderInfo              # 订单信息模型
└── IntentType             # 意图类型常量
```

#### 🗄️ `database.py` - 数据层

```python
# 📚 数据库模拟层
├── ProductDatabase         # 产品数据管理
│   ├── search_products()   # 产品搜索
│   └── get_product_by_id() # 根据ID获取产品
├── PriceDatabase          # 价格数据管理
│   └── get_price_info()   # 获取价格信息
├── SpecsDatabase          # 技术规格数据管理
│   └── get_detailed_specs() # 获取详细规格
└── OrderDatabase          # 订单数据管理
    ├── create_order()     # 创建订单
    └── check_stock()      # 库存检查
```

### 🌐 Web前端层 (`web/`)

#### 🖥️ 后端服务 (`web_app.py`)

```python
# 🚀 FastAPI应用
├── /                      # 主页面
├── /api/chat             # 非流式聊天接口
├── /api/chat/stream      # 流式聊天接口 (SSE)
├── /api/health           # 健康检查
├── /api/conversations/*  # 对话管理
└── 静态文件服务

# 🔄 核心处理流程
├── 接收用户消息
├── 生成处理提示语 (LLM动态生成)
├── 执行销售助手图 (LangGraph)
├── 流式返回结果 (SSE)
└── 性能监控和日志记录
```

#### 🎨 前端界面

```
📁 templates/
└── index.html              # 主页面模板

📁 static/
├── css/main.css            # 样式文件
└── js/main.js              # 交互逻辑
    ├── sendMessageStream() # 流式消息发送
    ├── updateFlowProgress() # 流程进度更新
    └── 消息展示和格式化
```

### ⚙️ 配置层 (`config/`)

| 文件 | 用途 | 说明 |
|------|------|------|
| `requirements.txt` | 📦 Python依赖 | 项目所需的Python包 |
| `langgraph.json` | 🔧 LangGraph配置 | 图执行和调试配置 |
| `env_example.txt` | 🔐 环境变量模板 | LLM配置等敏感信息模板 |

### 🧪 测试层 (`tests/`)

```python
# 🧪 测试覆盖
├── test_agent.py          # 销售助手核心功能测试
├── test_custom_llm.py     # LLM集成测试
└── 交互式测试模式
```

## 🔄 数据流转图

```mermaid
sequenceDiagram
    participant U as 用户
    participant W as Web前端
    participant A as FastAPI后端
    participant G as LangGraph
    participant N as 处理节点
    participant D as 数据层
    participant L as LLM服务

    U->>W: 发送消息
    W->>A: POST /api/chat/stream
    A->>L: 生成处理提示语
    L-->>A: 返回提示语
    A->>W: SSE: processing_prompt
    A->>G: 执行销售助手图
    G->>N: 需求分析
    N->>N: 提取关键信息
    G->>N: 意图分类
    N->>L: LLM意图分类
    L-->>N: 返回意图
    G->>N: 路由到处理节点
    N->>D: 查询数据
    D-->>N: 返回数据
    G->>N: 生成回复
    N->>L: LLM生成回复
    L-->>N: 流式返回内容
    N-->>A: 流式内容
    A->>W: SSE: content chunks
    A->>W: SSE: complete
    W->>U: 显示完整回复
```

## 🎙️ 口语化提示语系统架构

### 🧠 双重生成机制

```python
# 1. 主要方式：LLM动态生成
generate_processing_prompt_with_llm()
├── 根据用户消息构建个性化prompt
├── 调用LLM生成2-4字提示语
├── 验证生成结果的合理性
└── 失败时降级到预设提示语

# 2. 备用方案：预设提示语
get_processing_prompt()
├── 从PROCESSING_PROMPTS字典选择
├── 按意图类型分类
└── 随机选择确保多样性
```

### 📋 提示语分类

| 意图类型 | 预设提示语 | LLM生成示例 |
|----------|------------|-------------|
| 产品查询 | "我找找", "推荐几款" | "查产品", "找几款" |
| 价格查询 | "查下价格", "看看多少钱" | "查价格", "问报价" |
| 技术规格 | "查下配置", "看看参数" | "查配置", "看规格" |
| 购买意向 | "我安排下", "协助下单" | "办购买", "安排下" |

## 🔧 关键设计模式

### 1. 🎯 策略模式 - 意图分类
```python
# LLM分类 + 关键词分类双重策略
def classify_intent():
    try:
        return _classify_intent_with_llm()  # 主策略
    except:
        return _classify_intent_with_keywords()  # 备用策略
```

### 2. 🏭 工厂模式 - LLM客户端
```python
# 统一的LLM客户端创建
def create_custom_llm(temperature=0.7, max_tokens=1000, timeout=30):
    # 根据配置创建不同的LLM实例
```

### 3. 🔄 责任链模式 - 处理节点
```python
# LangGraph节点链式处理
用户输入 -> 需求分析 -> 意图分类 -> 路由处理 -> 数据查询 -> 回复生成
```

### 4. 🎭 装饰器模式 - 性能监控
```python
# 每个节点都包含性能监控
def node_function():
    start_time = time.time()
    # 业务逻辑
    duration = time.time() - start_time
    logger.info(f"节点执行耗时: {duration:.3f}s")
```

## 📈 性能优化策略

### 1. ⚡ 并发处理
- 处理提示语立即返回 (第一个SSE chunk)
- LLM调用与数据查询并行
- 流式输出减少感知延迟

### 2. 🧠 LLM调用优化
- 不同场景使用不同的温度参数
- 限制token数量提高响应速度
- 设置超时时间防止阻塞

### 3. 🔄 缓存策略
- 预设提示语缓存
- 常用查询结果缓存
- 静态资源缓存

### 4. 📊 错误处理
- 多层降级机制
- 详细的错误日志
- 用户友好的错误提示

## 🔐 安全考虑

### 1. 🛡️ 输入验证
- 用户消息长度限制
- 特殊字符过滤
- SQL注入防护

### 2. 🔒 配置安全
- 敏感信息环境变量化
- API密钥加密存储
- 访问权限控制

### 3. 📝 日志安全
- 敏感信息脱敏
- 日志级别控制
- 日志文件权限管理

## 🚀 扩展指南

### 1. 添加新的处理节点
```python
# 1. 在nodes.py中实现新函数
def handle_new_feature(state: SalesAssistantState) -> Dict[str, Any]:
    # 实现新功能逻辑
    pass

# 2. 在sales_agent.py中添加到图中
graph.add_node("new_feature", handle_new_feature)
graph.add_edge("classify_intent", "new_feature")
```

### 2. 集成新的数据源
```python
# 1. 在database.py中添加新的数据库类
class NewDataDatabase:
    def query_data(self, params):
        # 实现查询逻辑
        pass

# 2. 在相关节点中调用
from src.database import new_data_db
result = new_data_db.query_data(params)
```

### 3. 支持新的LLM服务
```python
# 在custom_llm.py中添加新的客户端实现
class NewLLMClient:
    def invoke(self, prompt):
        # 实现新LLM的调用逻辑
        pass
```

---

**📝 注意事项**
- 所有新增功能都应该包含相应的测试
- 遵循现有的代码规范和文档格式
- 性能敏感的操作需要添加监控
- 错误处理要考虑用户体验 