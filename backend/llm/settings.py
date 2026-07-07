"""LLM 设置持久化 - 后端 settings.json 读写 + 全局访问

设计：单进程单实例。设置改动后通过 set_settings() 同步到 _state + 写盘。
key 永远不返回前端（只返回 masked 形式）。
"""
import json
import threading
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

from config import DEEPSEEK_BASE_URL, DEEPSEEK_MODEL


# 持久化文件位置：backend/data/settings.json
_SETTINGS_FILE: Path = Path(__file__).parent.parent / "data" / "settings.json"
_PLACEHOLDER_KEYS = {"sk-replace-me-with-your-deepseek-key", "your-deepseek-api-key"}


@dataclass
class LLMSettings:
    api_key: str = ""
    base_url: str = DEEPSEEK_BASE_URL
    model: str = DEEPSEEK_MODEL

    def is_configured(self) -> bool:
        return bool(self.api_key) and self.api_key not in _PLACEHOLDER_KEYS

    def masked_api_key(self) -> str:
        """返回脱敏 key（前端展示用）。短 key 全遮。"""
        if not self.api_key:
            return ""
        if len(self.api_key) <= 8:
            return "****"
        prefix = self.api_key[:3]
        suffix = self.api_key[-4:]
        return f"{prefix}{'*' * 8}{suffix}"

    def to_dict(self) -> dict:
        """返回前端 API 响应（永远不返回明文 key）"""
        return {
            "api_key_masked": self.masked_api_key(),
            "base_url": self.base_url,
            "model": self.model,
            "configured": self.is_configured(),
        }


_state: Optional[LLMSettings] = None
_lock = threading.Lock()


def _default() -> LLMSettings:
    return LLMSettings()


def load_settings_from_disk() -> LLMSettings:
    """从 settings.json 加载；文件不存在则返回默认"""
    try:
        if not _SETTINGS_FILE.exists():
            return _default()
        with open(_SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return LLMSettings(
            api_key=str(data.get("api_key", "")),
            base_url=str(data.get("base_url", DEEPSEEK_BASE_URL)),
            model=str(data.get("model", DEEPSEEK_MODEL)),
        )
    except Exception:
        return _default()


def save_settings_to_disk(settings: LLMSettings) -> None:
    """写入 settings.json（原子写：先 .tmp 再 rename）"""
    _SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = _SETTINGS_FILE.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(asdict(settings), f, ensure_ascii=False, indent=2)
    tmp.replace(_SETTINGS_FILE)


def get_settings() -> LLMSettings:
    """获取当前全局设置（懒加载：首次访问从磁盘读）"""
    global _state
    with _lock:
        if _state is None:
            _state = load_settings_from_disk()
        return _state


def set_settings(settings: LLMSettings, persist: bool = True) -> None:
    """设置全局状态；可选同时写盘"""
    global _state
    with _lock:
        _state = settings
        if persist:
            save_settings_to_disk(settings)


def reset_settings() -> None:
    """测试用：清空全局状态"""
    global _state
    with _lock:
        _state = None