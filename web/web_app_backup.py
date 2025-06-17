#!/usr/bin/env python3
"""
销售助手Web应用
提供前端界面和API接口
"""
import asyncio
import json
import os
import sys
from typing import Dict, Any, List
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 禁用LangSmith追踪避免错误日志
os.environ["LANGSMITH_TRACING"] = "false"

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage

from src.sales_agent import graph

# 创建FastAPI应用
app = FastAPI(
    title="销售助手API",
    description="基于LangGraph的智能销售助手",
    version="1.0.0"
)

# 配置CORS中间件处理跨域问题
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源，生产环境建议限制具体域名
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有HTTP方法
    allow_headers=["*"],  # 允许所有请求头
)

# 请求模型
class ChatRequest(BaseModel):
    message: str
    conversation_id: str = "default"

class ChatResponse(BaseModel):
    response: str
    intent: str = ""
    debug_info: Dict[str, Any] = {}

# 存储对话历史
conversations: Dict[str, List[Dict[str, Any]]] = {}

@app.get("/", response_class=HTMLResponse)
async def get_frontend():
    """返回前端页面"""
    html_content = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>智能销售助手</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        
        .main-container {
            width: 100%;
            max-width: 1400px;
            height: 90vh;
            display: flex;
            gap: 20px;
        }
        
        .flowchart-panel {
            width: 350px;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            padding: 20px;
            overflow-y: auto;
        }
        
        .chat-container {
            flex: 1;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        
        .chat-header {
            background: linear-gradient(135deg, #2196F3, #21CBF3);
            color: white;
            padding: 20px;
            text-align: center;
        }
        
        .chat-header h1 {
            font-size: 24px;
            margin-bottom: 5px;
        }
        
        .chat-header p {
            opacity: 0.8;
            font-size: 14px;
        }
        
        .chat-messages {
            flex: 1;
            padding: 20px;
            overflow-y: auto;
            background: #f8f9fa;
        }
        
        .message {
            margin-bottom: 15px;
            display: flex;
            align-items: flex-start;
        }
        
        .message.user {
            justify-content: flex-end;
        }
        
        .message-content {
            max-width: 70%;
            padding: 12px 16px;
            border-radius: 18px;
            word-wrap: break-word;
        }
        
        .message.user .message-content {
            background: #2196F3;
            color: white;
            border-bottom-right-radius: 6px;
        }
        
        .message.assistant .message-content {
            background: white;
            color: #333;
            border: 1px solid #e0e0e0;
            border-bottom-left-radius: 6px;
        }
        
        .message-time {
            font-size: 11px;
            opacity: 0.6;
            margin-top: 5px;
        }
        
        .chat-input {
            padding: 20px;
            background: white;
            border-top: 1px solid #e0e0e0;
        }
        
        .input-group {
            display: flex;
            gap: 10px;
        }
        
        .input-group input {
            flex: 1;
            padding: 12px 16px;
            border: 2px solid #e0e0e0;
            border-radius: 25px;
            font-size: 14px;
            outline: none;
            transition: border-color 0.3s;
        }
        
        .input-group input:focus {
            border-color: #2196F3;
        }
        
        .input-group button {
            padding: 12px 24px;
            background: #2196F3;
            color: white;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-weight: 500;
            transition: background-color 0.3s;
        }
        
        .input-group button:hover {
            background: #1976D2;
        }
        
        .input-group button:disabled {
            background: #ccc;
            cursor: not-allowed;
        }
        
        .typing-indicator {
            display: none;
            padding: 12px 16px;
            background: white;
            border: 1px solid #e0e0e0;
            border-radius: 18px;
            border-bottom-left-radius: 6px;
            max-width: 70%;
        }
        
        .typing-dots {
            display: flex;
            gap: 4px;
        }
        
        .typing-dots span {
            width: 8px;
            height: 8px;
            background: #999;
            border-radius: 50%;
            animation: typing 1.4s infinite;
        }
        
        .typing-dots span:nth-child(2) {
            animation-delay: 0.2s;
        }
        
        .typing-dots span:nth-child(3) {
            animation-delay: 0.4s;
        }
        
        @keyframes typing {
            0%, 60%, 100% {
                transform: translateY(0);
            }
            30% {
                transform: translateY(-10px);
            }
        }
        
                 .debug-info {
             background: #f0f0f0;
             padding: 8px;
             border-radius: 8px;
             font-size: 12px;
             margin-top: 8px;
             color: #666;
         }
         
         .stream-content {
             display: inline;
         }
         
         .stream-content::after {
             content: '▌';
             animation: blink 1s infinite;
             color: #2196F3;
         }
         
         @keyframes blink {
             0%, 50% { opacity: 1; }
             51%, 100% { opacity: 0; }
         }
         
         .quick-response {
             background: #fff3cd !important;
             border-left: 4px solid #ffc107 !important;
         }
         
         .quick-response::before {
             content: '⚡ ';
             color: #ffc107;
         }
        
        .suggestions {
            padding: 10px 20px;
            background: #f8f9fa;
            border-top: 1px solid #e0e0e0;
        }
        
        .suggestions-title {
            font-size: 12px;
            color: #666;
            margin-bottom: 8px;
        }
        
        .suggestion-chips {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }
        
        .suggestion-chip {
            padding: 6px 12px;
            background: white;
            border: 1px solid #ddd;
            border-radius: 15px;
            font-size: 12px;
            cursor: pointer;
            transition: all 0.3s;
        }
        
                 .suggestion-chip:hover {
             background: #2196F3;
             color: white;
             border-color: #2196F3;
         }
         
         .flowchart-title {
             font-size: 18px;
             font-weight: 600;
             color: #333;
             margin-bottom: 15px;
             text-align: center;
         }
         
         .flow-step {
             margin-bottom: 15px;
             padding: 12px;
             border-radius: 12px;
             border-left: 4px solid #2196F3;
             transition: all 0.3s;
         }
         
         .flow-step.active {
             background: #e3f2fd;
             transform: translateX(5px);
         }
         
         .flow-step-title {
             font-weight: 600;
             color: #1976D2;
             margin-bottom: 5px;
             font-size: 14px;
         }
         
         .flow-step-desc {
             font-size: 12px;
             color: #666;
             line-height: 1.4;
         }
         
         .llm-indicator {
             display: inline-block;
             background: #FF9800;
             color: white;
             padding: 2px 6px;
             border-radius: 4px;
             font-size: 10px;
             margin-left: 5px;
         }
         
         .flow-arrow {
             text-align: center;
             color: #2196F3;
             font-size: 16px;
             margin: 5px 0;
         }
         
         @media (max-width: 1200px) {
             .main-container {
                 flex-direction: column;
                 height: auto;
             }
             
             .flowchart-panel {
                 width: 100%;
                 order: 2;
             }
             
             .chat-container {
                 height: 70vh;
                 order: 1;
             }
         }
    </style>
 </head>
 <body>
     <div class="main-container">
         <div class="flowchart-panel">
             <div class="flowchart-title">🔄 处理流程</div>
             
             <div class="flow-step" id="step-input">
                 <div class="flow-step-title">1. 用户输入</div>
                 <div class="flow-step-desc">接收用户的问题或需求</div>
             </div>
             
             <div class="flow-arrow">↓</div>
             
             <div class="flow-step" id="step-analyze">
                 <div class="flow-step-title">2. 需求分析 <span class="llm-indicator">LLM#1</span></div>
                 <div class="flow-step-desc">提取产品类别、预算、使用场景等关键信息<br>
                 <strong>温度:</strong> 0.2 | <strong>令牌:</strong> 500</div>
             </div>
             
             <div class="flow-arrow">↓</div>
             
             <div class="flow-step" id="step-classify">
                 <div class="flow-step-title">3. 意图分类 <span class="llm-indicator">LLM#2</span></div>
                 <div class="flow-step-desc">识别用户意图：产品查询、价格咨询、技术规格、购买意向<br>
                 <strong>温度:</strong> 0 | <strong>令牌:</strong> 50</div>
             </div>
             
             <div class="flow-arrow">↓</div>
             
             <div class="flow-step" id="step-route">
                 <div class="flow-step-title">4. 路由处理</div>
                 <div class="flow-step-desc">根据意图类型路由到相应的处理节点</div>
             </div>
             
             <div class="flow-arrow">↓</div>
             
             <div class="flow-step" id="step-database">
                 <div class="flow-step-title">5. 数据库查询</div>
                 <div class="flow-step-desc">从产品库、价格库、规格库、订单库获取相关信息</div>
             </div>
             
             <div class="flow-arrow">↓</div>
             
             <div class="flow-step" id="step-generate">
                 <div class="flow-step-title">6. 回复生成 <span class="llm-indicator">LLM#3</span></div>
                 <div class="flow-step-desc">生成个性化、自然的回复<br>
                 <strong>温度:</strong> 0.7 | <strong>令牌:</strong> 1000</div>
             </div>
             
             <div class="flow-arrow">↓</div>
             
             <div class="flow-step" id="step-result">
                 <div class="flow-step-title">7. 返回结果</div>
                 <div class="flow-step-desc">向用户展示最终回复和相关信息</div>
             </div>
             
             <div style="margin-top: 20px; padding: 15px; background: #f5f5f5; border-radius: 8px;">
                 <div style="font-size: 12px; color: #666; text-align: center;">
                     <strong>🔧 自定义LLM配置</strong><br>
                     模型: 从环境变量加载<br>
                     服务: 自定义LLM服务
                 </div>
             </div>
         </div>
         
         <div class="chat-container">
        <div class="chat-header">
            <h1>🛍️ 智能销售助手</h1>
            <p>为您提供专业的产品咨询和购买建议</p>
        </div>
        
        <div class="chat-messages" id="chatMessages">
            <div class="message assistant">
                <div class="message-content">
                    您好！我是您的专属销售助手，可以帮您：<br>
                    • 🔍 推荐合适的产品<br>
                    • 💰 查询最新价格和优惠<br>
                    • 🔧 了解详细技术规格<br>
                    • 📦 处理订单和发货咨询<br><br>
                    请告诉我您需要什么帮助？
                </div>
            </div>
        </div>
        
                 <div class="suggestions">
             <div class="suggestions-title">💡 您可以尝试问我：</div>
             <div class="suggestion-chips">
                 <!-- 产品推荐类 -->
                 <div class="suggestion-chip" onclick="sendSuggestion('我想买一台游戏笔记本，预算15000元')">🎮 游戏笔记本推荐</div>
                 <div class="suggestion-chip" onclick="sendSuggestion('推荐一台适合设计师用的MacBook')">🎨 设计师电脑推荐</div>
                 <div class="suggestion-chip" onclick="sendSuggestion('学生党需要什么样的平板电脑？')">📚 学生平板推荐</div>
                 
                 <!-- 价格查询类 -->
                 <div class="suggestion-chip" onclick="sendSuggestion('iPhone 15 Pro最新价格是多少？')">💰 iPhone价格查询</div>
                 <div class="suggestion-chip" onclick="sendSuggestion('ThinkPad X1 Carbon现在有优惠吗？')">🏷️ ThinkPad优惠价格</div>
                 <div class="suggestion-chip" onclick="sendSuggestion('iPad Pro各个版本的价格对比')">📊 iPad价格对比</div>
                 
                 <!-- 技术规格类 -->
                 <div class="suggestion-chip" onclick="sendSuggestion('MacBook Pro M3的详细技术规格')">🔧 MacBook技术规格</div>
                 <div class="suggestion-chip" onclick="sendSuggestion('iPhone 15 Pro的摄像头参数如何？')">📷 iPhone摄像参数</div>
                 <div class="suggestion-chip" onclick="sendSuggestion('这款笔记本的处理器性能怎么样？')">⚡ 处理器性能咨询</div>
                 
                 <!-- 购买意向类 -->
                 <div class="suggestion-chip" onclick="sendSuggestion('我要买一台iPad Pro，什么时候能发货？')">📦 iPad购买发货</div>
                 <div class="suggestion-chip" onclick="sendSuggestion('想现在下单MacBook，库存充足吗？')">📋 MacBook库存下单</div>
                 <div class="suggestion-chip" onclick="sendSuggestion('购买iPhone 15，有什么付款方式？')">💳 iPhone购买支付</div>
                 
                 <!-- 一般咨询类 -->
                 <div class="suggestion-chip" onclick="sendSuggestion('你们有什么产品推荐？')">🛍️ 产品总览</div>
                 <div class="suggestion-chip" onclick="sendSuggestion('最近有什么新品上市？')">🆕 新品咨询</div>
             </div>
         </div>
        
        <div class="chat-input">
            <div class="input-group">
                <input type="text" id="messageInput" placeholder="输入您的问题..." onkeypress="handleKeyPress(event)">
                <button onclick="sendMessage()" id="sendButton">发送</button>
            </div>
                 </div>
     </div>
     </div>

     <script>
         let isWaiting = false;
         
         // 流程步骤控制
         function updateFlowStep(step, active = false) {
             // 重置所有步骤
             document.querySelectorAll('.flow-step').forEach(el => {
                 el.classList.remove('active');
             });
             
             // 激活当前步骤
             if (active && step) {
                 const stepElement = document.getElementById(step);
                 if (stepElement) {
                     stepElement.classList.add('active');
                 }
             }
         }
         
         function formatTime() {
            return new Date().toLocaleTimeString('zh-CN', { 
                hour: '2-digit', 
                minute: '2-digit' 
            });
        }
        
        function addMessage(content, isUser = false, debugInfo = null) {
            const messagesContainer = document.getElementById('chatMessages');
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${isUser ? 'user' : 'assistant'}`;
            
            let debugHtml = '';
            if (debugInfo && Object.keys(debugInfo).length > 0) {
                debugHtml = `<div class="debug-info">调试信息: ${JSON.stringify(debugInfo, null, 2)}</div>`;
            }
            
            messageDiv.innerHTML = `
                <div class="message-content">
                    ${content}
                    ${debugHtml}
                    <div class="message-time">${formatTime()}</div>
                </div>
            `;
            
            messagesContainer.appendChild(messageDiv);
            messagesContainer.scrollTop = messagesContainer.scrollHeight;
        }
        
        function showTypingIndicator() {
            const messagesContainer = document.getElementById('chatMessages');
            const typingDiv = document.createElement('div');
            typingDiv.className = 'message assistant';
            typingDiv.id = 'typingIndicator';
            typingDiv.innerHTML = `
                <div class="typing-indicator" style="display: block;">
                    <div class="typing-dots">
                        <span></span>
                        <span></span>
                        <span></span>
                    </div>
                </div>
            `;
            messagesContainer.appendChild(typingDiv);
            messagesContainer.scrollTop = messagesContainer.scrollHeight;
        }
        
        function hideTypingIndicator() {
            const typingIndicator = document.getElementById('typingIndicator');
            if (typingIndicator) {
                typingIndicator.remove();
            }
        }
        
                 async function sendMessage(message = null) {
             if (isWaiting) return;
             
             const input = document.getElementById('messageInput');
             const sendButton = document.getElementById('sendButton');
             const messageText = message || input.value.trim();
             
             if (!messageText) return;
             
             // 显示用户消息
             addMessage(messageText, true);
             
             // 更新流程状态
             updateFlowStep('step-input', true);
             setTimeout(() => updateFlowStep('step-analyze', true), 500);
             
             // 清空输入框
             if (!message) {
                 input.value = '';
             }
             
             // 设置等待状态
             isWaiting = true;
             sendButton.disabled = true;
             sendButton.textContent = '发送中...';
             
             // 显示输入指示器
             showTypingIndicator();
             
             try {
                 // 首先尝试使用流式API，失败则使用普通API
                 let useStream = true;
                 const response = await fetch(useStream ? '/api/chat/stream' : '/api/chat', {
                     method: 'POST',
                     headers: {
                         'Content-Type': 'application/json',
                     },
                     body: JSON.stringify({
                         message: messageText,
                         conversation_id: 'web_session'
                     })
                 });
                 
                 if (!response.ok) {
                     // 如果流式API失败，尝试普通API
                     if (useStream) {
                         console.log('流式API失败，尝试普通API');
                         const fallbackResponse = await fetch('/api/chat', {
                             method: 'POST',
                             headers: {
                                 'Content-Type': 'application/json',
                             },
                             body: JSON.stringify({
                                 message: messageText,
                                 conversation_id: 'web_session'
                             })
                         });
                         
                         if (fallbackResponse.ok) {
                             const data = await fallbackResponse.json();
                             hideTypingIndicator();
                             addMessage(data.response, false, data.debug_info);
                             return;
                         }
                     }
                     throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                 }
                 
                 // 处理流式响应
                 const reader = response.body.getReader();
                 const decoder = new TextDecoder();
                 let buffer = '';
                 let currentMessage = '';
                 let messageDiv = null;
                 
                 // 隐藏输入指示器并创建消息容器
                 hideTypingIndicator();
                 
                 while (true) {
                     const { value, done } = await reader.read();
                     if (done) break;
                     
                     buffer += decoder.decode(value, { stream: true });
                     const lines = buffer.split('\n');
                     buffer = lines.pop(); // 保留不完整的行
                     
                     for (const line of lines) {
                         if (line.startsWith('data: ')) {
                             try {
                                 const data = JSON.parse(line.slice(6));
                                 
                                 if (data.type === 'start') {
                                     // 开始处理，更新流程状态
                                     setTimeout(() => updateFlowStep('step-classify', true), 500);
                                     setTimeout(() => updateFlowStep('step-route', true), 1000);
                                     setTimeout(() => updateFlowStep('step-database', true), 1500);
                                     setTimeout(() => updateFlowStep('step-generate', true), 2000);
                                     setTimeout(() => updateFlowStep('step-result', true), 2500);
                                     
                                 } else if (data.type === 'quick_response') {
                                     // 快速响应（数据库超时）
                                     addMessage(data.content, false, { quick_response: true });
                                     
                                 } else if (data.type === 'content') {
                                     // 流式内容
                                     if (!messageDiv) {
                                         // 创建新的消息容器
                                         const messagesContainer = document.getElementById('chatMessages');
                                         messageDiv = document.createElement('div');
                                         messageDiv.className = 'message assistant';
                                         messageDiv.innerHTML = `
                                             <div class="message-content">
                                                 <span class="stream-content"></span>
                                                 <div class="message-time">${formatTime()}</div>
                                             </div>
                                         `;
                                         messagesContainer.appendChild(messageDiv);
                                         messagesContainer.scrollTop = messagesContainer.scrollHeight;
                                     }
                                     
                                     currentMessage += data.content;
                                     const contentSpan = messageDiv.querySelector('.stream-content');
                                     contentSpan.textContent = currentMessage;
                                     
                                     // 滚动到底部
                                     const messagesContainer = document.getElementById('chatMessages');
                                     messagesContainer.scrollTop = messagesContainer.scrollHeight;
                                     
                                 } else if (data.type === 'debug') {
                                     // 添加调试信息
                                     if (messageDiv && data.debug_info) {
                                         const debugHtml = `<div class="debug-info">调试信息: ${JSON.stringify(data.debug_info, null, 2)}</div>`;
                                         messageDiv.querySelector('.message-content').insertAdjacentHTML('beforeend', debugHtml);
                                     }
                                     
                                 } else if (data.type === 'end') {
                                     // 流式响应结束
                                     setTimeout(() => updateFlowStep(null, false), 1000); // 清除高亮
                                     break;
                                     
                                 } else if (data.type === 'error') {
                                     addMessage(`错误：${data.message}`, false);
                                     break;
                                 }
                                 
                             } catch (e) {
                                 console.error('解析流式数据错误:', e);
                             }
                         }
                     }
                 }
                 
             } catch (error) {
                 hideTypingIndicator();
                 addMessage(`抱歉，遇到了网络问题：${error.message}`, false);
                 console.error('Chat error:', error);
             } finally {
                 // 恢复按钮状态
                 isWaiting = false;
                 sendButton.disabled = false;
                 sendButton.textContent = '发送';
                 input.focus();
             }
         }
        
        function sendSuggestion(text) {
            sendMessage(text);
        }
        
        function handleKeyPress(event) {
            if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                sendMessage();
            }
        }
        
        // 页面加载完成后聚焦输入框
        document.addEventListener('DOMContentLoaded', function() {
            document.getElementById('messageInput').focus();
        });
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """聊天API接口（非流式）"""
    try:
        conversation_id = request.conversation_id
        message = request.message.strip()
        
        if not message:
            raise HTTPException(status_code=400, detail="消息不能为空")
        
        # 获取或创建对话历史
        if conversation_id not in conversations:
            conversations[conversation_id] = []
        
        # 创建初始状态
        initial_state = {
            "messages": [HumanMessage(content=message)]
        }
        
        # 运行销售助手图
        result = await graph.ainvoke(initial_state)
        
        # 提取回复
        assistant_message = ""
        if result.get("messages"):
            # 获取最后一条AI消息
            for msg in reversed(result["messages"]):
                if hasattr(msg, 'content') and msg.content:
                    assistant_message = msg.content
                    break
        
        # 检查是否有快速响应
        if result.get("quick_response"):
            assistant_message = result["quick_response"]
        elif not assistant_message:
            assistant_message = "抱歉，我现在无法处理您的请求，请稍后再试。"
        
        # 保存对话历史
        conversations[conversation_id].append({
            "user": message,
            "assistant": assistant_message,
            "timestamp": asyncio.get_event_loop().time()
        })
        
        # 准备调试信息
        debug_info = {
            "intent": result.get("current_intent", "未识别"),
            "step": result.get("current_step", "未知"),
            "has_user_needs": bool(result.get("user_needs")),
            "has_products": len(result.get("recommended_products", [])) > 0,
            "has_price_info": bool(result.get("price_info")),
            "has_tech_specs": bool(result.get("tech_specs")),
            "has_order_info": bool(result.get("order_info")),
            "has_quick_response": bool(result.get("quick_response")),
        }
        
        if result.get("error_message"):
            debug_info["error"] = result["error_message"]
        
        return ChatResponse(
            response=assistant_message,
            intent=result.get("current_intent", ""),
            debug_info=debug_info
        )
        
    except Exception as e:
        print(f"Chat API error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"处理请求时发生错误: {str(e)}"
        )

@app.post("/api/chat/stream")
async def chat_stream_endpoint(request: ChatRequest):
    """流式聊天API接口"""
    async def generate():
        try:
            conversation_id = request.conversation_id
            message = request.message.strip()
            
            if not message:
                yield f"data: {json.dumps({'error': '消息不能为空'})}\n\n"
                return
            
            # 获取或创建对话历史
            if conversation_id not in conversations:
                conversations[conversation_id] = []
            
            # 创建初始状态
            initial_state = {
                "messages": [HumanMessage(content=message)]
            }
            
            # 发送开始信号
            yield f"data: {json.dumps({'type': 'start', 'message': '开始处理...'})}\n\n"
            
            # 运行销售助手图
            result = await graph.ainvoke(initial_state)
            
            # 检查是否有快速响应（数据库超时）
            if result.get("quick_response"):
                yield f"data: {json.dumps({'type': 'quick_response', 'content': result['quick_response']})}\n\n"
                yield f"data: {json.dumps({'type': 'end'})}\n\n"
                return
            
            # 流式生成最终回复
            from src.nodes import generate_response
            from src.custom_llm import create_custom_llm
            
            # 使用流式LLM生成回复
            llm = create_custom_llm(temperature=0.7, max_tokens=1000)
            
            # 模拟流式输出
            full_response = ""
            if result.get("messages"):
                for msg in reversed(result["messages"]):
                    if hasattr(msg, 'content') and msg.content:
                        full_response = msg.content
                        break
            
            if not full_response:
                full_response = "抱歉，我现在无法处理您的请求，请稍后再试。"
            
            # 模拟流式输出效果
            words = full_response.split()
            for i, word in enumerate(words):
                if i == 0:
                    content = word
                else:
                    content = " " + word
                
                yield f"data: {json.dumps({'type': 'content', 'content': content})}\n\n"
                await asyncio.sleep(0.05)  # 控制输出速度
            
            # 保存对话历史
            conversations[conversation_id].append({
                "user": message,
                "assistant": full_response,
                "timestamp": asyncio.get_event_loop().time()
            })
            
            # 发送结束信号
            debug_info = {
                "intent": result.get("current_intent", "未识别"),
                "step": result.get("current_step", "未知"),
                "has_user_needs": bool(result.get("user_needs")),
                "has_products": len(result.get("recommended_products", [])) > 0,
                "has_price_info": bool(result.get("price_info")),
                "has_tech_specs": bool(result.get("tech_specs")),
                "has_order_info": bool(result.get("order_info")),
            }
            
            yield f"data: {json.dumps({'type': 'debug', 'debug_info': debug_info})}\n\n"
            yield f"data: {json.dumps({'type': 'end'})}\n\n"
            
        except Exception as e:
            error_msg = f"处理请求时发生错误: {str(e)}"
            yield f"data: {json.dumps({'type': 'error', 'message': error_msg})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
        }
    )

@app.get("/api/health")
async def health_check():
    """健康检查接口"""
    return {"status": "ok", "message": "销售助手服务运行正常"}

@app.get("/api/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """获取对话历史"""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="对话不存在")
    
    return {
        "conversation_id": conversation_id,
        "messages": conversations[conversation_id]
    }

@app.delete("/api/conversations/{conversation_id}")
async def clear_conversation(conversation_id: str):
    """清除对话历史"""
    if conversation_id in conversations:
        del conversations[conversation_id]
    
    return {"message": "对话历史已清除"}

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 启动销售助手Web服务...")
    print("📱 前端界面: http://localhost:8000")
    print("📡 API文档: http://localhost:8000/docs")
    print("🔍 健康检查: http://localhost:8000/api/health")
    
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        reload=True,
        log_level="info"
    ) 