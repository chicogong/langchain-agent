"""
自定义LLM客户端
支持内部LLM代理服务，支持流式和非流式调用
"""
import json
import os
import httpx
import asyncio
import traceback  # 添加traceback用于详细错误信息
from typing import Dict, Any, List, Optional, AsyncGenerator, Callable
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()


class CustomLLMClient:
    """自定义LLM客户端，适配内部LLM代理服务，支持流式和非流式调用"""
    
    def __init__(
        self,
        token: str,
        base_url: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        timeout: int = 30
    ):
        self.token = token
        self.base_url = base_url
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        
        # 设置HTTP客户端
        self.client = httpx.AsyncClient(
            timeout=timeout,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
        )
    
    def _convert_messages_to_openai_format(self, messages: List[BaseMessage]) -> List[Dict[str, str]]:
        """转换消息格式为OpenAI API格式"""
        converted = []
        for message in messages:
            if isinstance(message, HumanMessage):
                converted.append({"role": "user", "content": message.content})
            elif isinstance(message, AIMessage):
                converted.append({"role": "assistant", "content": message.content})
            else:
                # 系统消息或其他类型
                converted.append({"role": "system", "content": message.content})
        return converted
    
    def _parse_sse_line(self, line: str) -> Optional[Dict[str, Any]]:
        """解析SSE格式的数据行"""
        line = line.strip()
        if not line:
            return None
        
        if line.startswith("data:"):
            data_part = line[5:]  # 移除"data:"前缀（修复：无空格）
            
            if data_part == "[DONE]":
                return {"done": True}
            
            try:
                return json.loads(data_part)
            except json.JSONDecodeError:
                return None
        
        return None
    
    async def _handle_stream_response(
        self, 
        response: httpx.Response,
        callback: Optional[Callable[[str], None]] = None
    ) -> str:
        """处理流式响应"""
        full_content = ""
        
        async for line in response.aiter_lines():
            chunk_data = self._parse_sse_line(line)
            if not chunk_data:
                continue
                
            if chunk_data.get("done"):
                break
            
            # 提取内容
            choices = chunk_data.get("choices", [])
            if choices:
                delta = choices[0].get("delta", {})
                content = delta.get("content", "")
                
                if content:
                    full_content += content
                    # 如果有回调函数，实时调用
                    if callback:
                        callback(content)
        
        return full_content
    
    async def ainvoke(
        self, 
        input_data, 
        stream_callback: Optional[Callable[[str], None]] = None,
        use_stream: bool = False,
        **kwargs
    ) -> AIMessage:
        """异步调用LLM"""
        try:
            # 处理不同类型的输入
            if isinstance(input_data, ChatPromptTemplate):
                # 如果是prompt模板，格式化它
                formatted_messages = input_data.format_messages(**kwargs)
            elif isinstance(input_data, list):
                # 如果是消息列表
                formatted_messages = input_data
            else:
                # 其他情况，假设是字符串
                from langchain_core.messages import HumanMessage
                formatted_messages = [HumanMessage(content=str(input_data))]
            
            # 转换为API格式
            api_messages = self._convert_messages_to_openai_format(formatted_messages)
            
            # 构建请求数据
            request_data = {
                "model": self.model,
                "messages": api_messages,
                "temperature": self.temperature,
                "max_tokens": self.max_tokens
            }
            
            if use_stream:
                request_data["stream"] = True
            
            # 发送请求
            response = await self.client.post(
                self.base_url,
                json=request_data
            )
            response.raise_for_status()
            
            if use_stream:
                # 处理流式响应
                content = await self._handle_stream_response(response, stream_callback)
            else:
                # 处理非流式响应
                result = response.json()
                content = result["choices"][0]["message"]["content"]
            
            return AIMessage(content=content)
            
        except Exception as e:
            error_msg = f"LLM调用失败: {str(e)}"
            print(f"❌ {error_msg}")
            print(f"📋 详细错误信息:")
            print(f"   - 异常类型: {type(e).__name__}")
            print(f"   - 异常消息: {str(e)}")
            print(f"   - 请求URL: {self.base_url}")
            print(f"   - 请求模型: {self.model}")
            print(f"   - 超时设置: {self.timeout}s")
            print(f"🔍 完整堆栈信息:")
            traceback.print_exc()
            return AIMessage(content="抱歉，我遇到了一些技术问题，请稍后再试。")
    
    async def astream(
        self, 
        input_data, 
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """异步流式生成器"""
        try:
            # 处理不同类型的输入
            if isinstance(input_data, ChatPromptTemplate):
                formatted_messages = input_data.format_messages(**kwargs)
            elif isinstance(input_data, list):
                formatted_messages = input_data
            else:
                from langchain_core.messages import HumanMessage
                formatted_messages = [HumanMessage(content=str(input_data))]
            
            # 转换为API格式
            api_messages = self._convert_messages_to_openai_format(formatted_messages)
            
            # 构建请求数据
            request_data = {
                "model": self.model,
                "messages": api_messages,
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
                "stream": True
            }
            
            # 发送流式请求 - 关键修复：使用stream方法
            async with self.client.stream(
                'POST',
                self.base_url,
                json=request_data
            ) as response:
                response.raise_for_status()
                
                # 处理流式响应
                async for line in response.aiter_lines():
                    chunk_data = self._parse_sse_line(line)
                    if not chunk_data:
                        continue
                        
                    if chunk_data.get("done"):
                        break
                    
                    # 提取内容
                    choices = chunk_data.get("choices", [])
                    if choices:
                        delta = choices[0].get("delta", {})
                        content = delta.get("content", "")
                        
                        # 确保content不为None
                        if content and content is not None:
                            yield content
                        
        except Exception as e:
            error_msg = f"LLM流式调用失败: {str(e)}"
            print(f"❌ {error_msg}")
            print(f"📋 详细错误信息:")
            print(f"   - 异常类型: {type(e).__name__}")
            print(f"   - 异常消息: {str(e)}")
            print(f"   - 请求URL: {self.base_url}")
            print(f"   - 请求模型: {self.model}")
            print(f"   - 超时设置: {self.timeout}s")
            print(f"🔍 完整堆栈信息:")
            traceback.print_exc()
            yield "抱歉，我遇到了一些技术问题，请稍后再试。"
    
    def invoke(self, input_data, **kwargs) -> AIMessage:
        """同步调用LLM"""
        try:
            # 处理不同类型的输入
            if isinstance(input_data, ChatPromptTemplate):
                formatted_messages = input_data.format_messages(**kwargs)
            elif isinstance(input_data, list):
                formatted_messages = input_data
            else:
                from langchain_core.messages import HumanMessage
                formatted_messages = [HumanMessage(content=str(input_data))]
            
            # 转换为API格式
            api_messages = self._convert_messages_to_openai_format(formatted_messages)
            
            # 构建请求数据
            request_data = {
                "model": self.model,
                "messages": api_messages,
                "temperature": self.temperature,
                "max_tokens": self.max_tokens
            }
            
            # 使用同步httpx客户端
            with httpx.Client(
                timeout=self.timeout,
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "Content-Type": "application/json"
                }
            ) as sync_client:
                response = sync_client.post(
                    self.base_url,
                    json=request_data
                )
                response.raise_for_status()
                
                # 处理非流式响应
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                
                return AIMessage(content=content)
                
        except Exception as e:
            error_msg = f"LLM调用失败: {str(e)}"
            print(f"❌ {error_msg}")
            print(f"📋 详细错误信息:")
            print(f"   - 异常类型: {type(e).__name__}")
            print(f"   - 异常消息: {str(e)}")
            print(f"   - 请求URL: {self.base_url}")
            print(f"   - 请求模型: {self.model}")
            print(f"   - 超时设置: {self.timeout}s")
            print(f"🔍 完整堆栈信息:")
            traceback.print_exc()
            return AIMessage(content="抱歉，我遇到了一些技术问题，请稍后再试。")
    
    async def aclose(self):
        """关闭HTTP客户端"""
        await self.client.aclose()


# 全局LLM实例创建函数
def create_custom_llm(
    temperature: float = 0.7, 
    max_tokens: int = 1000,
    timeout: int = 60
) -> CustomLLMClient:
    """创建自定义LLM实例"""
    # 从环境变量读取配置
    token = os.getenv("CUSTOM_LLM_TOKEN", "xxx")
    base_url = os.getenv("CUSTOM_LLM_BASE_URL", "http://api.xxx.com/v1/chat/completions")
    model = os.getenv("CUSTOM_LLM_MODEL", "xxx")
    
    return CustomLLMClient(
        token=token,
        base_url=base_url,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout
    ) 