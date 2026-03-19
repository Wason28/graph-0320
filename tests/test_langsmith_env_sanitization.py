import importlib
import os


def test_langsmith_tracing_is_disabled_without_real_keys(monkeypatch):
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "your_langsmith_api_key")
    monkeypatch.setenv("LANGCHAIN_API_KEY", "your_langchain_api_key")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "true")

    import src.config as config_module

    importlib.reload(config_module)

    assert os.getenv("LANGSMITH_TRACING") == "false"
    assert os.getenv("LANGCHAIN_TRACING_V2") is None
    assert os.getenv("LANGSMITH_API_KEY") is None
    assert os.getenv("LANGCHAIN_API_KEY") is None
