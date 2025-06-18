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
    return messageDiv;
}

function createStreamingMessage() {
    const messagesContainer = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message assistant';
    messageDiv.id = 'streamingMessage';
    
    messageDiv.innerHTML = `
        <div class="message-content">
            <div class="streaming-content"></div>
            <div class="message-time">${formatTime()}</div>
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    return messageDiv;
}

function updateStreamingMessage(messageDiv, content, isComplete = false) {
    const contentDiv = messageDiv.querySelector('.streaming-content');
    contentDiv.textContent = content;
    
    if (!isComplete) {
        // 添加打字光标效果
        contentDiv.innerHTML = content + '<span class="typing-cursor">|</span>';
    } else {
        // 移除光标，添加调试信息
        contentDiv.innerHTML = content;
    }
    
    const messagesContainer = document.getElementById('chatMessages');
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

function removeStreamingMessage() {
    const streamingMessage = document.getElementById('streamingMessage');
    if (streamingMessage) {
        streamingMessage.remove();
    }
}

async function sendMessageStream(messageText) {
    // 显示用户消息
    addMessage(messageText, true);
    
    // 更新流程状态
    updateFlowStep('step-input', true);
    setTimeout(() => updateFlowStep('step-analyze', true), 500);
    
    // 创建流式消息容器
    const streamingDiv = createStreamingMessage();
    
    try {
        // 使用fetch处理SSE流
        const response = await fetch('/api/chat/stream', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: messageText,
                conversation_id: 'web_session',
                stream: true
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        
        let fullContent = '';
        let debugInfo = null;
        let buffer = '';
        
        try {
            while (true) {
                const { done, value } = await reader.read();
                
                if (done) {
                    break;
                }
                
                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                buffer = lines.pop(); // 保留最后一个可能不完整的行
                
                for (const line of lines) {
                    if (line.trim() === '') continue;
                    
                    if (line.startsWith('data: ')) {
                        const dataStr = line.slice(6); // 移除 "data: "
                        
                        if (dataStr === '[DONE]') {
                            // 完成流式输出，添加调试信息
                            if (debugInfo) {
                                const contentDiv = streamingDiv.querySelector('.message-content');
                                const debugHtml = `<div class="debug-info">调试信息: ${JSON.stringify(debugInfo, null, 2)}</div>`;
                                contentDiv.innerHTML += debugHtml;
                            }
                            
                            // 清除流程高亮
                            setTimeout(() => updateFlowStep(null, false), 1000);
                            return;
                        }
                        
                        try {
                            const data = JSON.parse(dataStr);
                            
                            if (data.type === 'debug') {
                                // 处理调试信息
                                debugInfo = data.data.debug_info;
                                
                                // 更新流程状态
                                setTimeout(() => updateFlowStep('step-classify', true), 500);
                                setTimeout(() => updateFlowStep('step-route', true), 1000);
                                setTimeout(() => updateFlowStep('step-database', true), 1500);
                                setTimeout(() => updateFlowStep('step-generate', true), 2000);
                                setTimeout(() => updateFlowStep('step-result', true), 2500);
                                
                            } else if (data.type === 'content') {
                                // 处理内容流
                                fullContent = data.data.full_content;
                                updateStreamingMessage(streamingDiv, fullContent, data.data.is_complete);
                                
                            } else if (data.type === 'complete') {
                                // 处理完成信号
                                fullContent = data.data.full_response;
                                debugInfo = data.data.debug_info;
                                updateStreamingMessage(streamingDiv, fullContent, true);
                                
                            } else if (data.type === 'error') {
                                // 处理错误
                                updateStreamingMessage(streamingDiv, `错误: ${data.data.error}`, true);
                            }
                            
                        } catch (e) {
                            console.error('解析SSE数据失败:', e);
                        }
                    }
                }
            }
        } finally {
            reader.releaseLock();
        }
        
    } catch (error) {
        console.error('流式请求失败:', error);
        updateStreamingMessage(streamingDiv, `连接失败: ${error.message}`, true);
    }
}

async function sendMessage(message = null) {
    if (isWaiting) return;
    
    const input = document.getElementById('messageInput');
    const sendButton = document.getElementById('sendButton');
    const messageText = message || input.value.trim();
    
    if (!messageText) return;
    
    // 清空输入框
    if (!message) {
        input.value = '';
    }
    
    // 设置等待状态
    isWaiting = true;
    sendButton.disabled = true;
    sendButton.textContent = '发送中...';
    
    try {
        // 根据消息内容决定是否使用流式
        const shouldUseStream = messageText.length > 20 || 
            !messageText.includes('价格') && !messageText.includes('多少钱');
        
        if (shouldUseStream) {
            await sendMessageStream(messageText);
        } else {
            // 使用传统的非流式请求
            await sendMessageNonStream(messageText);
        }
        
    } catch (error) {
        console.error('发送消息失败:', error);
        addMessage(`发送失败: ${error.message}`, false);
    } finally {
        // 恢复按钮状态
        isWaiting = false;
        sendButton.disabled = false;
        sendButton.textContent = '发送';
        input.focus();
    }
}

async function sendMessageNonStream(messageText) {
    // 显示用户消息
    addMessage(messageText, true);
    
    // 更新流程状态
    updateFlowStep('step-input', true);
    setTimeout(() => updateFlowStep('step-analyze', true), 500);
    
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
   }
}

function sendSuggestion(text) {
    const messageInput = document.getElementById('message-input');
    if (messageInput && window.salesAssistant) {
        messageInput.value = text;
        window.salesAssistant.sendMessage();
    }
}

function handleKeyPress(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

// 页面加载完成后初始化销售助手
document.addEventListener('DOMContentLoaded', function() {
    console.log('销售助手前端已加载');
    window.salesAssistant = new SalesAssistant();
    
    // 聚焦输入框
    const messageInput = document.getElementById('message-input');
    if (messageInput) {
        messageInput.focus();
    }
});

// 销售助手前端JavaScript代码
class SalesAssistant {
    constructor() {
        this.conversationId = this.generateConversationId();
        this.isStreaming = false;
        this.currentStreamingMessage = null;
        this.setupEventListeners();
        this.addWelcomeMessage();
    }

    generateConversationId() {
        return 'conv_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }

    setupEventListeners() {
        const sendButton = document.getElementById('send-button');
        const messageInput = document.getElementById('message-input');
        const streamToggle = document.getElementById('stream-toggle');
        const clearButton = document.getElementById('clear-chat');

        // 检查元素是否存在
        if (!sendButton) {
            console.error('Send button not found');
            return;
        }
        if (!messageInput) {
            console.error('Message input not found');
            return;
        }
        if (!streamToggle) {
            console.error('Stream toggle not found');
            return;
        }
        if (!clearButton) {
            console.error('Clear button not found');
            return;
        }

        // 发送按钮点击事件
        sendButton.addEventListener('click', () => this.sendMessage());
        
        // 输入框回车事件
        messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // 流式开关事件
        streamToggle.addEventListener('change', (e) => {
            console.log('Stream mode:', e.target.checked ? 'enabled' : 'disabled');
        });

        // 清除聊天记录
        clearButton.addEventListener('click', () => this.clearChat());
    }

    addWelcomeMessage() {
        const welcomeMessage = `
            👋 欢迎使用智能销售助手！
            
            我可以帮助您：
            • 📱 推荐合适的电子产品
            • 💰 查询产品价格和优惠信息  
            • 🔧 了解产品技术规格
            • 🛒 协助完成购买流程
            
            请告诉我您需要什么帮助？
        `;
        this.addMessage('assistant', welcomeMessage.trim());
    }

    async sendMessage() {
        const messageInput = document.getElementById('message-input');
        const message = messageInput.value.trim();
        
        if (!message || this.isStreaming) return;

        // 添加用户消息到界面
        this.addMessage('user', message);
        messageInput.value = '';
        
        // 显示加载状态
        this.showTypingIndicator();

        const streamMode = document.getElementById('stream-toggle').checked;
        
        try {
            if (streamMode) {
                await this.sendStreamMessage(message);
            } else {
                await this.sendNormalMessage(message);
            }
        } catch (error) {
            console.error('发送消息错误:', error);
            this.addMessage('assistant', '抱歉，发生了错误，请稍后重试。');
        } finally {
            this.hideTypingIndicator();
        }
    }

    async sendNormalMessage(message) {
        const startTime = Date.now();
        
        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    conversation_id: this.conversationId,
                    stream: false
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const data = await response.json();
            const totalTime = Date.now() - startTime;
            
            // 添加助手回复
            this.addMessage('assistant', data.response);
            
            // 显示调试信息和耗时
            this.addTimingInfo({
                mode: '非流式',
                total_request_time: totalTime,
                ...data.timing_info
            }, data.debug_info);

        } catch (error) {
            console.error('非流式请求错误:', error);
            throw error;
        }
    }

    async sendStreamMessage(message) {
        const startTime = Date.now();
        this.isStreaming = true;
        
        try {
            const response = await fetch('/api/chat/stream', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    conversation_id: this.conversationId,
                    stream: true
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            
            let streamingMessageElement = null;
            let fullContent = '';
            let debugInfo = null;
            let timingInfo = null;
            
            while (true) {
                const { done, value } = await reader.read();
                
                if (done) break;
                
                const chunk = decoder.decode(value, { stream: true });
                const lines = chunk.split('\n');
                
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const dataStr = line.slice(6);
                        
                        if (dataStr === '[DONE]') {
                            this.isStreaming = false;
                            
                            // 显示最终的耗时信息
                            if (timingInfo) {
                                const totalTime = Date.now() - startTime;
                                this.addTimingInfo({
                                    mode: '流式',
                                    total_request_time: totalTime,
                                    ...timingInfo
                                }, debugInfo);
                            }
                            return;
                        }
                        
                        try {
                            const eventData = JSON.parse(dataStr);
                            
                            if (eventData.type === 'debug') {
                                debugInfo = eventData.data.debug_info;
                                timingInfo = eventData.data.timing_info;
                            } else if (eventData.type === 'content') {
                                if (!streamingMessageElement) {
                                    streamingMessageElement = this.addStreamingMessage();
                                }
                                
                                // 使用增量内容而不是完整内容
                                const incrementalContent = eventData.data.content;
                                fullContent += incrementalContent;
                                this.updateStreamingMessage(streamingMessageElement, fullContent);
                                
                            } else if (eventData.type === 'complete') {
                                if (streamingMessageElement) {
                                    this.finalizeStreamingMessage(streamingMessageElement, eventData.data.full_response);
                                }
                                
                                // 更新时间信息
                                timingInfo = eventData.data.timing_info;
                                debugInfo = eventData.data.debug_info;
                                
                            } else if (eventData.type === 'error') {
                                console.error('流式响应错误:', eventData.data.error);
                                if (streamingMessageElement) {
                                    this.updateStreamingMessage(streamingMessageElement, '抱歉，处理您的请求时出现了错误。');
                                    this.finalizeStreamingMessage(streamingMessageElement, '抱歉，处理您的请求时出现了错误。');
                                }
                            }
                        } catch (parseError) {
                            console.error('解析SSE数据错误:', parseError, dataStr);
                        }
                    }
                }
            }
            
        } catch (error) {
            console.error('流式请求错误:', error);
            this.isStreaming = false;
            throw error;
        }
    }

    addMessage(sender, content, isStreaming = false) {
        const messagesContainer = document.getElementById('messages');
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}-message`;
        
        if (isStreaming) {
            messageDiv.classList.add('streaming');
        }
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.textContent = content;
        
        const timeDiv = document.createElement('div');
        timeDiv.className = 'message-time';
        timeDiv.textContent = new Date().toLocaleTimeString();
        
        messageDiv.appendChild(contentDiv);
        messageDiv.appendChild(timeDiv);
        
        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
        
        return messageDiv;
    }

    addStreamingMessage() {
        const messagesContainer = document.getElementById('messages');
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message assistant-message streaming';
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.innerHTML = '<span class="typing-cursor">|</span>';
        
        const timeDiv = document.createElement('div');
        timeDiv.className = 'message-time';
        timeDiv.textContent = new Date().toLocaleTimeString();
        
        messageDiv.appendChild(contentDiv);
        messageDiv.appendChild(timeDiv);
        
        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
        
        return messageDiv;
    }

    updateStreamingMessage(messageElement, content) {
        const contentDiv = messageElement.querySelector('.message-content');
        contentDiv.innerHTML = content + '<span class="typing-cursor">|</span>';
        
        const messagesContainer = document.getElementById('messages');
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    finalizeStreamingMessage(messageElement, finalContent) {
        const contentDiv = messageElement.querySelector('.message-content');
        contentDiv.textContent = finalContent;
        messageElement.classList.remove('streaming');
        
        const messagesContainer = document.getElementById('messages');
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    addTimingInfo(timingData, debugInfo) {
        const messagesContainer = document.getElementById('messages');
        const timingDiv = document.createElement('div');
        timingDiv.className = 'timing-info';
        
        let timingHtml = `
            <div class="timing-header">⏱️ 性能统计 (${timingData.mode})</div>
            <div class="timing-details">
        `;
        
        // 显示各个阶段的耗时
        if (timingData.graph_execution) {
            timingHtml += `<div class="timing-item">🧠 LLM处理: <span class="timing-value">${timingData.graph_execution}s</span></div>`;
        }
        
        if (timingData.stream_duration) {
            timingHtml += `<div class="timing-item">📤 流式输出: <span class="timing-value">${timingData.stream_duration}s</span></div>`;
        }
        
        if (timingData.first_chunk_time) {
            timingHtml += `<div class="timing-item">⚡ 首个chunk: <span class="timing-value">${timingData.first_chunk_time}s</span></div>`;
        }
        
        if (timingData.total_duration) {
            timingHtml += `<div class="timing-item">⚙️ 后端总耗时: <span class="timing-value">${timingData.total_duration}s</span></div>`;
        }
        
        if (timingData.total_request_time) {
            timingHtml += `<div class="timing-item">🌐 请求总耗时: <span class="timing-value">${(timingData.total_request_time / 1000).toFixed(3)}s</span></div>`;
        }
        
        timingHtml += '</div>';
        
        // 添加调试信息
        if (debugInfo) {
            timingHtml += `
                <div class="debug-info">
                    <div class="debug-header">🔍 调试信息</div>
                    <div class="debug-details">
                        <div class="debug-item">意图识别: <span class="debug-value">${debugInfo.intent || '未知'}</span></div>
                        <div class="debug-item">处理步骤: <span class="debug-value">${debugInfo.step || '未知'}</span></div>
            `;
            
            if (debugInfo.has_user_needs) {
                timingHtml += '<div class="debug-item">✅ 已识别用户需求</div>';
            }
            if (debugInfo.has_products) {
                timingHtml += '<div class="debug-item">✅ 已获取产品推荐</div>';
            }
            if (debugInfo.has_price_info) {
                timingHtml += '<div class="debug-item">✅ 已获取价格信息</div>';
            }
            if (debugInfo.has_tech_specs) {
                timingHtml += '<div class="debug-item">✅ 已获取技术规格</div>';
            }
            
            timingHtml += '</div></div>';
        }
        
        timingDiv.innerHTML = timingHtml;
        messagesContainer.appendChild(timingDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    showTypingIndicator() {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) {
            indicator.style.display = 'block';
        }
    }

    hideTypingIndicator() {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) {
            indicator.style.display = 'none';
        }
    }

    async clearChat() {
        try {
            await fetch(`/api/conversations/${this.conversationId}`, {
                method: 'DELETE'
            });
            
            // 清除界面上的消息
            const messagesContainer = document.getElementById('messages');
            messagesContainer.innerHTML = '';
            
            // 重新生成会话ID
            this.conversationId = this.generateConversationId();
            
            // 重新添加欢迎消息
            this.addWelcomeMessage();
            
            console.log('聊天记录已清除');
        } catch (error) {
            console.error('清除聊天记录失败:', error);
        }
    }
}

 