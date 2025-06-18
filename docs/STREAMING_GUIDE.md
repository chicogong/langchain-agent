# 🌊 流式功能使用指南

## 📋 功能概述

智能销售助手现已支持**流式和非流式**两种LLM调用模式，能够根据不同的使用场景自动选择最优的调用方式，提供更好的用户体验。

## 🔧 核心特性

### 1. 智能路由模式选择
- **温度阈值**: 默认0.3作为分界线
- **低温度(≤0.3)**: 自动使用非流式，适合分类、判断类任务
- **高温度(>0.3)**: 自动使用流式，适合生成、创作类任务

### 2. SSE流式响应
- **协议**: Server-Sent Events (SSE)
- **格式**: `data: {...}` 逐块传输
- **结束**: `data: [DONE]` 标记完成
- **实时性**: 边生成边显示，提升用户体验

### 3. 多种调用方式
- `ainvoke()` - 普通异步调用，自动选择模式
- `astream()` - 强制流式生成器
- `force_stream` - 手动指定流式/非流式
- `stream_callback` - 实时回调处理

## 🎯 使用场景

### 非流式模式 (温度 ≤ 0.3)
```python
# 意图分类 - 需要准确、一致的结果
llm = create_custom_llm(temperature=0, max_tokens=50)
response = await llm.ainvoke("我想买手机")

# 需求分析 - 结构化输出
llm = create_custom_llm(temperature=0.2, max_tokens=500)
response = await llm.ainvoke(prompt_template)
```

**适用场景:**
- 🎯 意图分类
- 📊 数据解析
- ✅ 是非判断
- 🔍 关键词提取

### 流式模式 (温度 > 0.3)
```python
# 回复生成 - 提供打字机效果
llm = create_custom_llm(temperature=0.7, max_tokens=1000)

# 方式1: 自动流式调用
response = await llm.ainvoke("介绍一下人工智能")

# 方式2: 回调处理
def on_chunk(chunk):
    print(chunk, end="", flush=True)

response = await llm.ainvoke(message, stream_callback=on_chunk)

# 方式3: 流式生成器
async for chunk in llm.astream("讲个故事"):
    print(chunk, end="", flush=True)
```

**适用场景:**
- 💬 对话回复
- 📝 内容生成
- 🎨 创意写作
- 📖 故事叙述

## 🌐 Web接口使用

### 非流式接口
```javascript
const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
        message: "iPhone多少钱？",
        conversation_id: "session_1"
    })
});
const data = await response.json();
```

### 流式接口
```javascript
const response = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
        message: "介绍一下苹果公司的历史",
        conversation_id: "session_1",
        stream: true
    })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    
    const chunk = decoder.decode(value);
    // 处理SSE数据...
}
```

## 📊 SSE数据格式

### 调试信息
```json
data: {
    "type": "debug",
    "data": {
        "intent": "PRODUCT_QUERY",
        "debug_info": {
            "step": "intent_classified",
            "has_user_needs": true
        }
    }
}
```

### 内容流
```json
data: {
    "type": "content", 
    "data": {
        "content": "苹果",
        "full_content": "苹果公司成立于1976年，由史蒂夫·乔布斯",
        "is_complete": false
    }
}
```

### 完成信号
```json
data: {
    "type": "complete",
    "data": {
        "full_response": "完整的回复内容...",
        "intent": "GENERAL_INQUIRY",
        "debug_info": {...}
    }
}
```

### 结束标记
```
data: [DONE]
```

## ⚙️ 配置参数

### CustomLLMClient 参数
```python
llm = CustomLLMClient(
    token="your_token",
    base_url="http://api.example.com/v1/chat/completions",
    model="your_model",
    temperature=0.7,           # 温度值
    max_tokens=1000,          # 最大令牌数
    timeout=30,               # 请求超时
    stream_threshold=0.3      # 流式阈值
)
```

### 环境变量配置
```bash
# .env 文件
CUSTOM_LLM_TOKEN=your_api_token
CUSTOM_LLM_BASE_URL=http://api.example.com/v1/chat/completions
CUSTOM_LLM_MODEL=your_model_name
```

## 🎨 前端特效

### CSS样式
```css
/* 打字光标效果 */
.typing-cursor {
    animation: blink 1s infinite;
}

@keyframes blink {
    0%, 50% { opacity: 1; }
    51%, 100% { opacity: 0; }
}

/* 流式消息样式 */
#streamingMessage .message-content {
    border-left: 3px solid #4CAF50;
    background: linear-gradient(90deg, #f0f8ff 0%, #ffffff 100%);
}
```

### JavaScript处理
```javascript
function updateStreamingMessage(messageDiv, content, isComplete = false) {
    const contentDiv = messageDiv.querySelector('.streaming-content');
    
    if (!isComplete) {
        // 添加光标效果
        contentDiv.innerHTML = content + '<span class="typing-cursor">|</span>';
    } else {
        // 移除光标
        contentDiv.innerHTML = content;
    }
}
```

## 🧪 测试使用

### 功能测试
```bash
# 基本功能测试
python scripts/test_chat.py

# 流式功能测试  
python scripts/test_stream.py

# 性能测试
python scripts/test_performance.py
```

### 交互测试
```bash
# 交互式对话测试
python scripts/test_chat.py -i

# 单条消息测试
python scripts/test_chat.py -s "我想买一台笔记本电脑"
```

## 📈 性能优化

### 调用策略
1. **意图分类**: 温度0，非流式，快速响应
2. **需求分析**: 温度0.2，非流式，结构化准确
3. **回复生成**: 温度0.7，流式，用户体验优先

### 前端优化
1. **自动选择**: 短消息/价格查询使用非流式
2. **长内容**: 复杂问题自动使用流式
3. **实时反馈**: 流程状态可视化
4. **错误处理**: 超时和异常恢复

## 🔍 调试技巧

### 查看LLM配置
```python
llm = create_custom_llm(temperature=0.5)
print(f"Temperature: {llm.temperature}")
print(f"Will use stream: {llm._should_use_stream()}")
print(f"Stream threshold: {llm.stream_threshold}")
```

### 测试SSE解析
```python
test_data = 'data: {"choices":[{"delta":{"content":"Hello"}}]}'
result = llm._parse_sse_line(test_data)
print(f"Parsed: {result}")
```

### 监控流式输出
```python
chunks = []
def debug_callback(chunk):
    chunks.append(chunk)
    print(f"Chunk {len(chunks)}: '{chunk}'")

await llm.ainvoke(message, stream_callback=debug_callback)
print(f"Total chunks: {len(chunks)}")
```

## 🚀 最佳实践

### 1. 合理设置温度
- **分类任务**: 0 - 0.2
- **分析任务**: 0.2 - 0.4  
- **生成任务**: 0.6 - 0.8
- **创意任务**: 0.8 - 1.0

### 2. 错误处理
```python
try:
    response = await llm.ainvoke(message)
except Exception as e:
    # 降级到默认回复
    response = AIMessage(content="抱歉，服务暂时不可用")
```

### 3. 超时设置
```python
# 短任务
llm_fast = create_custom_llm(temperature=0, timeout=10)

# 长任务  
llm_slow = create_custom_llm(temperature=0.7, timeout=60)
```

### 4. 缓存策略
```python
# 对常见查询进行缓存
cache = {}
cache_key = f"{message}_{temperature}"
if cache_key in cache:
    return cache[cache_key]
```

## 📚 相关文档

- [系统流程分析](FLOW_ANALYSIS.md)
- [快速启动指南](QUICKSTART.md)
- [API接口文档](/docs)

## 🆘 常见问题

### Q: 如何强制使用非流式模式？
```python
response = await llm.ainvoke(message, force_stream=False)
```

### Q: 流式模式没有实时效果？
检查前端是否正确处理SSE数据流，确保`stream: true`参数已传递。

### Q: 如何调整流式阈值？
```python
llm = create_custom_llm(stream_threshold=0.5)  # 更高的阈值
```

### Q: 响应太慢怎么办？
- 降低`max_tokens`参数
- 增加并发数量
- 使用缓存策略
- 考虑模型优化

---

🎉 **恭喜！** 你现在已经掌握了智能销售助手的流式功能。开始构建更好的用户体验吧！ 