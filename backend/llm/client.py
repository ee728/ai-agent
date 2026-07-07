"""统一LLM客户端 - 支持运行时注入 API key / base_url / model"""
from typing import AsyncGenerator, Optional
from openai import AsyncOpenAI

from config import DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS


class LLMClient:
    """按 api_key 隔离的 OpenAI 兼容 LLM 客户端"""

    def __init__(
        self,
        api_key: str,
        base_url: str = DEEPSEEK_BASE_URL,
        model: str = DEEPSEEK_MODEL,
    ):
        if not api_key:
            raise ValueError("api_key is required")
        self.api_key = api_key
        self.base_url = base_url
        self.default_model = model
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=60.0,
            max_retries=1,
        )

    async def chat(
        self,
        messages: list[dict],
        model: Optional[str] = None,
        temperature: float = LLM_TEMPERATURE,
        max_tokens: int = LLM_MAX_TOKENS,
        stream: bool = False,
    ) -> str:
        """非流式对话"""
        response = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=False,
        )
        return response.choices[0].message.content or ""

    async def chat_stream(
        self,
        messages: list[dict],
        model: Optional[str] = None,
        temperature: float = LLM_TEMPERATURE,
        max_tokens: int = LLM_MAX_TOKENS,
    ) -> AsyncGenerator[str, None]:
        """流式对话，逐token产出"""
        stream = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content

    async def chat_with_system(
        self,
        system_prompt: str,
        user_message: str,
        model: Optional[str] = None,
        stream: bool = False,
    ) -> str | AsyncGenerator[str, None]:
        """快捷方法：system + user 消息"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
        if stream:
            return self.chat_stream(messages, model=model)
        return await self.chat(messages, model=model)


_cache: dict[tuple, LLMClient] = {}


def get_llm_client(
    api_key: str,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
) -> LLMClient:
    """按 (api_key, base_url, model) 元组缓存并返回 LLMClient"""
    if not api_key:
        raise ValueError("api_key is required")
    key = (api_key, base_url or DEEPSEEK_BASE_URL, model or DEEPSEEK_MODEL)
    if key not in _cache:
        _cache[key] = LLMClient(api_key=key[0], base_url=key[1], model=key[2])
    return _cache[key]


def clear_llm_client_cache() -> None:
    """清空缓存（测试用 + 管理员重置用）"""
    _cache.clear()