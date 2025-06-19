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

// 流程步骤映射
const FLOW_STEPS = {
    'initialized': { id: 'step-input', name: '1. 用户输入', desc: '接收用户问题' },
    'needs_analyzed': { id: 'step-analyze', name: '2. 需求分析', desc: '提取关键信息' },
    'intent_classified': { id: 'step-classify', name: '3. 意图分类', desc: '识别用户意图' },
    'routed': { id: 'step-route', name: '4. 路由处理', desc: '选择处理路径' },
    'data_queried': { id: 'step-database', name: '5. 数据库查询', desc: '获取相关信息' },
    'response_generating': { id: 'step-generate', name: '6. 回复生成', desc: '生成个性化回复' },
    'completed': { id: 'step-result', name: '7. 返回结果', desc: '完成处理' }
};

function addProcessFlow(debugInfo) {
    if (!debugInfo) return '';
    
    const intent = debugInfo.intent || '未识别';
    const step = debugInfo.step || '未知';
    
    // 统计完成的处理步骤
    const completedSteps = [];
    if (debugInfo.has_user_needs) completedSteps.push('🔍 需求分析');
    if (debugInfo.has_products) completedSteps.push('🛍️ 产品推荐');
    if (debugInfo.has_price_info) completedSteps.push('💰 价格信息');
    if (debugInfo.has_tech_specs) completedSteps.push('🔧 技术规格');
    if (debugInfo.has_order_info) completedSteps.push('📦 订单信息');
    
    return `
        <div class="process-flow">
            <div class="process-header">🔄 处理流程</div>
            <div class="process-steps">
                <div class="process-step">📝 步骤: ${step}</div>
                <div class="process-step">🎯 意图: ${intent}</div>
                ${completedSteps.length > 0 ? 
                    `<div class="process-step">✅ 完成: ${completedSteps.join(', ')}</div>` : 
                    '<div class="process-step">⏳ 处理中...</div>'
                }
            </div>
        </div>
    `;
}

function addTimingInfo(timingData) {
    if (!timingData || Object.keys(timingData).length === 0) return '';
    
    // 只显示关键的性能指标，避免信息过多
    const keyMetrics = [];
    
    if (timingData.llm_duration) {
        keyMetrics.push(`🧠 LLM: ${timingData.llm_duration}s`);
    }
    
    if (timingData.first_chunk_time) {
        keyMetrics.push(`⚡ 首响应: ${timingData.first_chunk_time}s`);
    }
    
    if (timingData.total_duration) {
        keyMetrics.push(`🌐 总计: ${timingData.total_duration}s`);
    } else if (timingData.total_request_time) {
        keyMetrics.push(`🌐 总计: ${(timingData.total_request_time / 1000).toFixed(3)}s`);
    }
    
    if (timingData.total_chunks) {
        keyMetrics.push(`📦 ${timingData.total_chunks}个chunks`);
    }
    
    return `
        <div class="timing-info">
            <div class="timing-header">⏱️ 性能统计</div>
            <div class="timing-details">
                <div class="process-step">${keyMetrics.join(' | ')}</div>
            </div>
        </div>
    `;
}

function formatTime() {
    return new Date().toLocaleTimeString('zh-CN', { 
        hour: '2-digit', 
        minute: '2-digit' 
    });
}

function addMessage(content, isUser = false, debugInfo = null, timingInfo = null) {
    const messagesContainer = document.getElementById('messages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isUser ? 'user' : 'assistant'}`;
    
    let debugHtml = debugInfo ? addProcessFlow(debugInfo) : '';
    let timingHtml = timingInfo ? addTimingInfo(timingInfo) : '';
    
    messageDiv.innerHTML = `
        <div class="message-content">
            ${content}
            ${debugHtml}
            ${timingHtml}
            <div class="message-time">${formatTime()}</div>
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    return messageDiv;
}

function createStreamingMessage() {
    const messagesContainer = document.getElementById('messages');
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

function updateStreamingMessage(messageDiv, content, isComplete = false, debugInfo = null, timingInfo = null) {
    const contentDiv = messageDiv.querySelector('.streaming-content');
    contentDiv.textContent = content;
    
    if (!isComplete) {
        // 添加打字光标效果
        contentDiv.innerHTML = content + '<span class="typing-cursor">|</span>';
    } else {
        // 移除光标，添加调试和性能信息
        contentDiv.innerHTML = content;
        
        if (debugInfo || timingInfo) {
            const messageContentDiv = messageDiv.querySelector('.message-content');
            
            if (debugInfo) {
                const processFlowHtml = addProcessFlow(debugInfo);
                messageContentDiv.innerHTML += processFlowHtml;
            }
            
            if (timingInfo) {
                const timingHtml = addTimingInfo(timingInfo);
                messageContentDiv.innerHTML += timingHtml;
            }
        }
    }
    
    const messagesContainer = document.getElementById('messages');
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function showTypingIndicator() {
    const messagesContainer = document.getElementById('messages');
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

// 处理实时调试信息
function handleRealtimeDebugInfo(debugInfo) {
    if (!debugInfo) return;
    
    console.log('📊 收到实时调试信息:', debugInfo);
    
    // 根据不同的步骤更新UI
    switch (debugInfo.step) {
        case 'input_received':
            updateFlowStep('step-input', true);
            break;
            
        case 'instant_response_started':
            updateFlowStep('step-analyze', true);
            updateStepInfo('step-analyze', `开始生成即时响应语 (${debugInfo.intent})`);
            break;
            
        case 'instant_response_completed':
            // 显示即时响应语生成结果和耗时
            const instantInfo = `即时响应语: "${debugInfo.instant_response}" (${debugInfo.method}, ${debugInfo.timing?.instant_llm_duration || 0}ms)`;
            updateStepInfo('step-analyze', instantInfo);
            break;
            
        case 'intent_classification_started':
            updateFlowStep('step-classify', true);
            updateStepInfo('step-classify', '开始LLM意图识别...');
            break;
            
        case 'intent_fallback_started':
            updateStepInfo('step-classify', 'LLM失败，使用关键词匹配...');
            break;
            
        case 'intent_classified':
            // 显示意图识别结果和耗时
            const llmDuration = debugInfo.timing?.intent_llm_duration;
            const keywordDuration = debugInfo.timing?.intent_keyword_duration;
            const duration = llmDuration || keywordDuration || 0;
            const intentInfo = `${debugInfo.intent} (${debugInfo.method}, ${duration}ms)`;
            updateStepInfo('step-classify', intentInfo);
            break;
            
        case 'processing_completed':
            updateFlowStep('step-route', true);
            
            if (debugInfo.processing_method === 'full_graph') {
                // 完整模式显示数据库查询步骤
                if (debugInfo.has_products || debugInfo.has_price_info || debugInfo.has_tech_specs || debugInfo.has_order_info) {
                    setTimeout(() => updateFlowStep('step-database', true), 100);
                }
            }
            
            // 显示处理耗时
            const processingInfo = `${debugInfo.processing_method === 'fast_mode' ? '快速模式' : '完整模式'} (${debugInfo.timing?.pre_llm_duration || 0}ms)`;
            updateStepInfo('step-route', processingInfo);
            break;
            
        case 'llm_generation_started':
            updateFlowStep('step-generate', true);
            updateStepInfo('step-generate', '开始生成AI回复...');
            break;
    }
}

// 更新步骤信息显示
function updateStepInfo(stepId, info) {
    const stepEl = document.getElementById(stepId);
    if (stepEl) {
        // 如果步骤元素有信息显示区域，更新它
        let infoEl = stepEl.querySelector('.step-info');
        if (!infoEl) {
            infoEl = document.createElement('div');
            infoEl.className = 'step-info';
            stepEl.appendChild(infoEl);
        }
        infoEl.textContent = info;
        infoEl.style.fontSize = '0.8em';
        infoEl.style.color = '#666';
        infoEl.style.marginTop = '2px';
    }
}

// 更新流程面板中的步骤状态（最终完成时调用）
function updateFlowProgress(debugInfo) {
    if (!debugInfo) return;
    
    console.log('📊 最终调试信息:', debugInfo);
    
    // 最终完成，激活结果步骤
    setTimeout(() => {
        updateFlowStep('step-result', true);
        
        // 显示最终统计信息
        if (debugInfo.timing) {
            const totalTime = debugInfo.timing.total_duration || 0;
            const chunks = debugInfo.timing.total_chunks || 0;
            updateStepInfo('step-result', `完成 (${totalTime}s, ${chunks} chunks)`);
        }
        
        // 2秒后清除所有高亮
        setTimeout(() => {
            const steps = ['step-input', 'step-analyze', 'step-classify', 'step-route', 'step-database', 'step-generate', 'step-result'];
            steps.forEach(stepId => {
                const stepEl = document.getElementById(stepId);
                if (stepEl) {
                    stepEl.classList.remove('active');
                    // 清除步骤信息
                    const infoEl = stepEl.querySelector('.step-info');
                    if (infoEl) infoEl.remove();
                }
            });
        }, 3000);
    }, 200);
}

async function sendMessageStream(messageText) {
    // 显示用户消息
    addMessage(messageText, true);
    
    // 更新流程状态
    updateFlowStep('step-input', true);
    
    // 创建流式消息容器
    const streamingDiv = createStreamingMessage();
    
    try {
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
        let timingInfo = null;
        let buffer = '';
        let isFirstContentChunk = true;
        let processingPrompt = '';
        
        try {
            while (true) {
                const { done, value } = await reader.read();
                
                if (done) {
                    break;
                }
                
                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                buffer = lines.pop();
                
                for (const line of lines) {
                    if (line.trim() === '') continue;
                    
                    if (line.startsWith('data: ')) {
                        const dataStr = line.slice(6);
                        
                        if (dataStr === '[DONE]') {
                            // 流式输出完成
                            return;
                        }
                        
                        try {
                            const data = JSON.parse(dataStr);
                            
                            // 检查是否是OpenAI兼容格式
                            if (data.object === 'chat.completion.chunk' && data.choices) {
                                const choice = data.choices[0];
                                const delta = choice.delta;
                                
                                // 处理实时调试信息
                                if (data.system_fingerprint && data.system_fingerprint.startsWith('debug-') && data.x_debug_info) {
                                    handleRealtimeDebugInfo(data.x_debug_info);
                                    continue; // 跳过内容处理，继续下一个chunk
                                }
                                
                                if (delta.content) {
                                    const content = delta.content;
                                    
                                    // 检查是否是即时响应语（通过system_fingerprint判断）
                                    if (data.system_fingerprint && data.system_fingerprint.startsWith('sales-') && isFirstContentChunk) {
                                        // 这是即时响应语
                                        processingPrompt = content;
                                        updateStreamingMessage(streamingDiv, processingPrompt, false);
                                        streamingDiv.dataset.processingPrompt = processingPrompt;
                                        streamingDiv.dataset.isProcessingPrompt = 'true';
                                        console.log('📤 收到即时响应语:', processingPrompt);
                                    } else {
                                        // 这是正常的内容流
                                        fullContent += content;
                                        
                                        // 如果有处理提示语，保持它并追加新内容
                                        if (streamingDiv.dataset.isProcessingPrompt === 'true') {
                                            const savedPrompt = streamingDiv.dataset.processingPrompt || '';
                                            const displayContent = savedPrompt + '\n\n' + fullContent;
                                            updateStreamingMessage(streamingDiv, displayContent, false);
                                        } else {
                                            updateStreamingMessage(streamingDiv, fullContent, false);
                                        }
                                    }
                                    
                                    isFirstContentChunk = false;
                                }
                                
                                // 检查是否完成
                                if (choice.finish_reason === 'stop') {
                                    // 提取调试信息
                                    if (data.x_debug_info) {
                                        debugInfo = {
                                            intent: data.x_debug_info.intent,
                                            processing_method: data.x_debug_info.processing_method,
                                            has_user_needs: data.x_debug_info.has_user_needs,
                                            has_products: data.x_debug_info.has_products,
                                            has_price_info: data.x_debug_info.has_price_info,
                                            has_tech_specs: data.x_debug_info.has_tech_specs,
                                            has_order_info: data.x_debug_info.has_order_info
                                        };
                                        timingInfo = data.x_debug_info.timing;
                                    }
                                    
                                    // 最终显示
                                    let finalContent = fullContent;
                                    if (streamingDiv.dataset.processingPrompt) {
                                        finalContent = streamingDiv.dataset.processingPrompt + '\n\n' + fullContent;
                                    }
                                    
                                    // 添加调试和性能信息
                                    updateStreamingMessage(streamingDiv, finalContent, true, debugInfo, timingInfo);
                                    updateFlowProgress(debugInfo);
                                    
                                    console.log('✅ 流式响应完成');
                                    console.log('📊 调试信息:', debugInfo);
                                    console.log('⏱️ 性能信息:', timingInfo);
                                }
                            }
                            
                        } catch (e) {
                            console.error('解析SSE数据失败:', e, '原始数据:', dataStr);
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

async function sendMessageNonStream(messageText) {
    // 显示用户消息
    addMessage(messageText, true);
    
    // 更新流程状态
    updateFlowStep('step-input', true);
    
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
       
       // 更新流程面板
       updateFlowProgress(data.debug_info);
       
       // 隐藏输入指示器
       hideTypingIndicator();
       
       // 显示回复消息，包含流程和性能信息
       addMessage(data.response, false, data.debug_info, data.timing_info);
       
   } catch (error) {
       hideTypingIndicator();
       addMessage(`抱歉，遇到了网络问题：${error.message}`, false);
       console.error('Chat error:', error);
   }
}

async function sendMessage(message = null) {
    if (isWaiting) return;
    
    const input = document.getElementById('message-input');
    const sendButton = document.getElementById('send-button');
    const streamToggle = document.getElementById('stream-toggle');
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
        // 根据流式开关决定使用哪种方式
        const useStream = streamToggle ? streamToggle.checked : true;
        
        if (useStream) {
            await sendMessageStream(messageText);
        } else {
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

function sendSuggestion(text) {
    const input = document.getElementById('message-input');
    if (input) {
        input.value = text;
        sendMessage();
    }
}

function handleKeyPress(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

// 清理聊天功能
async function clearChat() {
    const messagesContainer = document.getElementById('messages');
    
    // 清空消息容器，但保留欢迎消息
    messagesContainer.innerHTML = `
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
    `;
    
    // 重置流程面板
    document.querySelectorAll('.flow-step').forEach(el => {
        el.classList.remove('active');
    });
    
    try {
        // 调用后端清理对话历史
        await fetch('/api/conversations/web_session', {
            method: 'DELETE'
        });
    } catch (error) {
        console.error('清理对话历史失败:', error);
    }
}

// 初始化页面
document.addEventListener('DOMContentLoaded', function() {
    console.log('销售助手前端已加载');
    
    // 绑定清理按钮
    const clearButton = document.getElementById('clear-chat');
    if (clearButton) {
        clearButton.addEventListener('click', clearChat);
    }
    
    // 绑定输入框回车事件
    const messageInput = document.getElementById('message-input');
    if (messageInput) {
        messageInput.addEventListener('keypress', handleKeyPress);
        messageInput.focus();
    }
    
    // 绑定发送按钮
        const sendButton = document.getElementById('send-button');
    if (sendButton) {
        sendButton.addEventListener('click', () => sendMessage());
    }
});

 