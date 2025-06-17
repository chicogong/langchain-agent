# 🚀 智能销售助手 - 快速启动指南

## ✅ 系统已配置完成

您的自定义LLM配置已成功集成：
- **模型**: `xxx`
- **URL**: `http://api.xxx.com/v1/chat/completions`
- **TOKEN**: `xxx`
- **跨域**: ✅ 已解决

## 🌟 立即体验

### 1. Web界面（推荐）

```bash
# 启动Web服务
python start_web.py
```

**访问**: http://localhost:8000

**功能特性**:
- 🎨 现代化聊天界面
- 🔄 实时对话
- 🐛 调试信息显示
- 📱 响应式设计
- 🚀 支持多种查询类型

### 2. 测试验证

```bash
# 测试LLM连接
python test_custom_llm.py

# 命令行测试
python test_agent.py --interactive
```

### 3. LangGraph Studio

```bash
# 可视化调试界面
langgraph dev
```

## 📝 使用示例

在Web界面中尝试以下问题：

### 产品推荐
```
"我想买一台笔记本电脑，预算在15000左右，主要用于开发工作"
```

### 价格查询
```
"iPhone 15 Pro现在多少钱？有优惠吗？"
```

### 技术规格
```
"MacBook Pro的详细技术规格是什么？"
```

### 购买咨询
```
"我想购买一台iPad Pro，什么时候能到货？"
```

## 🏗️ 系统架构

```
用户输入 → 需求分析 → 意图分类 → 路由处理 → 数据库查询 → 回复生成 → 返回结果
```

### LLM调用点
1. **需求分析** (温度:0.2, 令牌:500)
2. **意图分类** (温度:0, 令牌:50)  
3. **回复生成** (温度:0.7, 令牌:1000)

## 🔧 API接口

### 聊天接口
```
POST /api/chat
{
  "message": "用户问题",
  "conversation_id": "对话ID"
}
```

### 健康检查
```
GET /api/health
```

### API文档
访问: http://localhost:8000/docs

## 🎯 支持的意图类型

- `PRODUCT_QUERY`: 产品推荐和查询
- `PRICE_INFO`: 价格信息咨询
- `TECH_SPECS`: 技术规格查询
- `PURCHASE_INTENT`: 购买意向处理
- `GENERAL_INQUIRY`: 一般性询问

## 📊 数据库

系统包含模拟数据库：
- **产品库**: MacBook Pro、iPhone、iPad、ThinkPad等
- **价格库**: 实时价格和优惠信息
- **规格库**: 详细技术参数
- **订单库**: 库存和发货信息

## 🛡️ 错误处理

- 网络连接错误自动重试
- LLM调用失败友好提示
- 跨域问题已配置解决
- 完整的错误日志记录

## 🚀 已准备就绪！

您的智能销售助手现在可以：
- ✅ 使用您的自定义LLM模型
- ✅ 处理各种销售咨询
- ✅ 提供个性化推荐
- ✅ 支持Web界面交互
- ✅ 解决跨域问题

立即访问 http://localhost:8000 开始体验吧！ 