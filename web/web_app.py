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

# 禁用LangSmith追踪避免错误日志
os.environ["LANGSMITH_TRACING"] = "false"

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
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
                     模型: xxx<br>
                     服务: api.xxx.com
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
                <div class="suggestion-chip" onclick="sendSuggestion('我想买一台笔记本电脑，预算在15000左右')">推荐笔记本电脑</div>
                <div class="suggestion-chip" onclick="sendSuggestion('iPhone 15 Pro现在多少钱？')">查询手机价格</div>
                <div class="suggestion-chip" onclick="sendSuggestion('MacBook Pro的详细规格是什么？')">了解产品规格</div>
                <div class="suggestion-chip" onclick="sendSuggestion('我想购买一台iPad Pro')">购买咨询</div>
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
                const response = await fetch('/api/chat', {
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
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }
                
                                 const data = await response.json();
                 
                 // 更新流程状态基于调试信息
                 if (data.debug_info) {
                     setTimeout(() => updateFlowStep('step-classify', true), 1000);
                     setTimeout(() => updateFlowStep('step-route', true), 1500);
                     setTimeout(() => updateFlowStep('step-database', true), 2000);
                     setTimeout(() => updateFlowStep('step-generate', true), 2500);
                     setTimeout(() => updateFlowStep('step-result', true), 3000);
                     setTimeout(() => updateFlowStep(null, false), 4000); // 清除高亮
                 }
                 
                 // 隐藏输入指示器
                 hideTypingIndicator();
                 
                 // 显示助手回复
                 addMessage(data.response, false, data.debug_info);
                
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
    """聊天API接口"""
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
        
        if not assistant_message:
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