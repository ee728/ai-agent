"""LLMClient lazy + per-key 缓存测试"""
import pytest
from llm.client import LLMClient, get_llm_client, clear_llm_client_cache


@pytest.fixture(autouse=True)
def reset_cache():
    clear_llm_client_cache()
    yield
    clear_llm_client_cache()


def test_llm_client_constructs_with_key():
    """正常 key 可以构造（不实际连 API，只验证构造）"""
    client = LLMClient(api_key="sk-test", base_url="https://api.deepseek.com/v1", model="deepseek-chat")
    assert client.api_key == "sk-test"
    assert client.base_url == "https://api.deepseek.com/v1"
    assert client.default_model == "deepseek-chat"
    assert client.client is not None


def test_llm_client_raises_on_empty_key():
    """key 为空 / 假值时，构造应抛 ValueError"""
    with pytest.raises(ValueError, match="api_key is required"):
        LLMClient(api_key="", base_url="https://api.deepseek.com/v1", model="deepseek-chat")
    with pytest.raises(ValueError, match="api_key is required"):
        LLMClient(api_key=None, base_url="https://api.deepseek.com/v1", model="deepseek-chat")


def test_get_llm_client_caches_same_key():
    """相同 (api_key, base_url, model) 元组返回同一实例"""
    c1 = get_llm_client(api_key="sk-a")
    c2 = get_llm_client(api_key="sk-a")
    assert c1 is c2


def test_get_llm_client_different_key_creates_new():
    """不同 api_key 返回不同实例"""
    c1 = get_llm_client(api_key="sk-a")
    c2 = get_llm_client(api_key="sk-b")
    assert c1 is not c2
    assert c1.api_key == "sk-a"
    assert c2.api_key == "sk-b"


def test_get_llm_client_uses_defaults_when_omitted():
    """不传 base_url / model 时用 config 默认值"""
    from config import DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
    c = get_llm_client(api_key="sk-x")
    assert c.base_url == DEEPSEEK_BASE_URL
    assert c.default_model == DEEPSEEK_MODEL


def test_get_llm_client_raises_on_empty_key():
    """空 key 时 get_llm_client 也应抛 ValueError"""
    with pytest.raises(ValueError, match="api_key is required"):
        get_llm_client(api_key="")


def test_clear_llm_client_cache_resets():
    """清空缓存后，相同 key 也会返回新实例"""
    c1 = get_llm_client(api_key="sk-a")
    clear_llm_client_cache()
    c2 = get_llm_client(api_key="sk-a")
    assert c1 is not c2