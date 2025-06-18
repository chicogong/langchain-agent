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