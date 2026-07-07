"""LLM settings 持久化测试"""
import pytest
from llm.settings import (
    LLMSettings, get_settings, set_settings,
    load_settings_from_disk, save_settings_to_disk, reset_settings,
)


@pytest.fixture(autouse=True)
def reset_state(tmp_path, monkeypatch):
    """每个测试用独立 settings 文件 + 重置全局状态"""
    test_file = tmp_path / "settings.json"
    monkeypatch.setattr("llm.settings._SETTINGS_FILE", test_file)
    reset_settings()
    yield
    reset_settings()


def test_default_settings_is_empty():
    s = LLMSettings()
    assert s.api_key == ""
    assert s.base_url == "https://api.deepseek.com/v1"
    assert s.model == "deepseek-chat"
    assert s.is_configured() is False


def test_settings_is_configured_when_key_set():
    s = LLMSettings(api_key="sk-real-key")
    assert s.is_configured() is True


def test_load_returns_default_when_file_missing(tmp_path, monkeypatch):
    from llm.settings import load_settings_from_disk
    missing = tmp_path / "no-such-file.json"
    monkeypatch.setattr("llm.settings._SETTINGS_FILE", missing)
    loaded = load_settings_from_disk()
    assert loaded.api_key == ""
    assert loaded.base_url == "https://api.deepseek.com/v1"


def test_save_and_load_roundtrip():
    s = LLMSettings(api_key="sk-test", base_url="https://custom.example.com/v1", model="gpt-4o")
    save_settings_to_disk(s)
    loaded = load_settings_from_disk()
    assert loaded.api_key == "sk-test"
    assert loaded.base_url == "https://custom.example.com/v1"
    assert loaded.model == "gpt-4o"


def test_get_set_global():
    s = LLMSettings(api_key="sk-global")
    set_settings(s)
    assert get_settings().api_key == "sk-global"


def test_mask_api_key():
    s = LLMSettings(api_key="sk-abcdefghijklmnop")
    masked = s.masked_api_key()
    assert masked.startswith("sk-")
    assert masked.endswith("mnop")
    assert "*" in masked
    assert "abcdefghijkl" not in masked


def test_mask_api_key_short():
    s = LLMSettings(api_key="sk-abc")
    masked = s.masked_api_key()
    assert masked == "****"


def test_to_dict_for_api():
    s = LLMSettings(api_key="sk-1234567890", base_url="https://x", model="m")
    d = s.to_dict()
    assert d["api_key_masked"].startswith("sk-")
    assert "*" in d["api_key_masked"]
    assert d["base_url"] == "https://x"
    assert d["model"] == "m"
    assert d["configured"] is True
    assert "api_key" not in d
    assert "sk-1234567890" not in str(d)