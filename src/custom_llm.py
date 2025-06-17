"""
自定义LLM客户端
支持内部LLM代理服务
"""
import json
import os
import httpx
from typing import Dict, Any, List, Optional
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()


class CustomLLMClient:
    """自定义LLM客户端，适配内部LLM代理服务"""
    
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
    
    async def ainvoke(self, input_data, **kwargs) -> AIMessage:
        """异步调用LLM"""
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
        
        try:
            # 发送请求
            response = await self.client.post(
                self.base_url,
                json=request_data
            )
            response.raise_for_status()
            
            # 解析响应
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            
            return AIMessage(content=content)
            
        except Exception as e:
            error_msg = f"LLM调用失败: {str(e)}"
            print(error_msg)
            return AIMessage(content="抱歉，我遇到了一些技术问题，请稍后再试。")
    
    def invoke(self, input_data, **kwargs) -> AIMessage:
        """同步调用LLM"""
        import asyncio
        return asyncio.run(self.ainvoke(input_data, **kwargs))
    
    async def aclose(self):
        """关闭HTTP客户端"""
        await self.client.aclose()


# 全局LLM实例创建函数
def create_custom_llm(temperature: float = 0.7, max_tokens: int = 1000) -> CustomLLMClient:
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
        max_tokens=max_tokens
    ) 