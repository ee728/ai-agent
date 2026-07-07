"""LLM 设置 API - 前后端解耦后的运行配置

GET  /api/v1/settings/llm        -> 返回 masked key + base_url + model
POST /api/v1/settings/llm        -> 持久化新设置（传空字符串可清空 key）
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from llm.client import LLMClient, get_llm_client as _get_cached_client, clear_llm_client_cache
from llm.settings import LLMSettings, get_settings, set_settings

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


class UpdateSettingsRequest(BaseModel):
    api_key: str | None = Field(default=None)
    base_url: str | None = Field(default=None)
    model: str | None = Field(default=None)


def get_current_llm() -> LLMClient:
    """FastAPI Depends：从 settings 拿 LLMClient；未配置时返 401"""
    s = get_settings()
    if not s.is_configured():
        raise HTTPException(
            status_code=401,
            detail={"error": "no_api_key", "hint": "请在设置面板配置 API key"},
        )
    return _get_cached_client(api_key=s.api_key, base_url=s.base_url, model=s.model)


@router.get("/llm")
async def get_llm_settings():
    """返回当前 LLM 设置（key 永远返回 masked 形式）"""
    return get_settings().to_dict()


@router.post("/llm")
async def update_llm_settings(req: UpdateSettingsRequest):
    """更新 LLM 设置；key 变更后清空 LLMClient 缓存以重建。

    注意：用 `is not None` 区分"未传"和"传空字符串"。
    传空字符串会真正清空对应字段；不传该字段则保持原值。
    """
    current = get_settings()
    new_settings = LLMSettings(
        api_key=req.api_key if req.api_key is not None else current.api_key,
        base_url=req.base_url if req.base_url is not None else current.base_url,
        model=req.model if req.model is not None else current.model,
    )
    set_settings(new_settings, persist=True)
    clear_llm_client_cache()  # 强制重建，下次请求按新 key 创建 LLMClient
    return new_settings.to_dict()