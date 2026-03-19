import os
from dotenv import load_dotenv
import httpx
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Prefer local, untracked overrides (secrets) first, then fall back to .env.
# This prevents accidentally committing API keys while keeping backward compatibility.
load_dotenv(_PROJECT_ROOT / ".env.local", override=True)
load_dotenv(_PROJECT_ROOT / ".env", override=False)


def _looks_placeholder(value: str | None) -> bool:
    if value is None:
        return True
    normalized = str(value).strip()
    if not normalized:
        return True
    lowered = normalized.lower()
    return lowered in {
        "your_langchain_api_key",
        "your_langsmith_api_key",
        "changeme",
        "placeholder",
        "${langsmith_api_key}",
        "${langchain_api_key}",
    }


def _sanitize_langsmith_env() -> None:
    tracing_enabled = os.getenv("LANGSMITH_TRACING", "").strip().lower() == "true"
    if not tracing_enabled:
        return

    langsmith_api_key = os.getenv("LANGSMITH_API_KEY")
    langchain_api_key = os.getenv("LANGCHAIN_API_KEY")
    has_real_key = not _looks_placeholder(langsmith_api_key) or not _looks_placeholder(langchain_api_key)

    if has_real_key:
        return

    # Avoid noisy 401/403 upload attempts during tests and local runs when tracing
    # is enabled in `.env` but no real LangSmith credentials are configured.
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ.pop("LANGCHAIN_TRACING_V2", None)
    os.environ.pop("LANGSMITH_API_KEY", None)
    os.environ.pop("LANGCHAIN_API_KEY", None)


_sanitize_langsmith_env()

class OpenAIConfig:
    BASE_URL = os.getenv("OPENAI_BASE_URL")
    # Default to GPT unless the user overrides via OPENAI_MODEL.
    MODEL = os.getenv("OPENAI_MODEL", "gpt-5.2")
    TEMPERATURE = float(os.getenv("OPENAI_TEMPERATURE", "0"))
    PROXY = os.getenv("OPENAI_PROXY")
    API_KEY = os.getenv("OPENAI_API_KEY")
    # Some OpenAI-compatible providers expose only the Responses API.
    # langchain-openai supports this via `use_responses_api=True`.
    USE_RESPONSES_API = os.getenv("OPENAI_USE_RESPONSES_API")
    
    @property
    def http_client(self):
        if self.PROXY:
            return httpx.Client(proxy=self.PROXY)
        return None
    
    def get_model_kwargs(self):
        """获取模型初始化参数，避免重复设置代理参数"""
        kwargs = {
            "model": self.MODEL,
            "temperature": self.TEMPERATURE,
        }

        # Always pass api_key when available. This keeps behavior stable across
        # different OpenAI-compatible backends and avoids relying on implicit env loading.
        if self.API_KEY:
            kwargs["api_key"] = self.API_KEY
        
        if self.BASE_URL:
            kwargs["base_url"] = self.BASE_URL

        # Allow selecting Responses API explicitly for providers that do not implement
        # /chat/completions.
        if self.USE_RESPONSES_API is not None and self.USE_RESPONSES_API != "":
            v = str(self.USE_RESPONSES_API).strip().lower()
            if v in {"1", "true", "yes", "y", "on"}:
                kwargs["use_responses_api"] = True
                # Make it explicit to reduce ambiguity when upgrading dependencies.
                kwargs.setdefault("output_version", "responses/v1")
            elif v in {"0", "false", "no", "n", "off"}:
                kwargs["use_responses_api"] = False

        # 如果设置了代理，使用 http_client
        if self.PROXY:
            kwargs["http_client"] = self.http_client
        
        return kwargs

class NocoBaseConfig:
    BASE_URL = os.getenv("NOCOBASE_BASE_URL", "http://localhost:13000/api")
    TIMEOUT = int(os.getenv("NOCOBASE_TIMEOUT", "30000"))
    DEFAULT_AUTHENTICATOR = "password"
    STORAGE_PREFIX = "nocobase_"
    TOKEN = os.getenv("NOCOBASE_TOKEN")

class Config:
    openai = OpenAIConfig()
    nocobase = NocoBaseConfig()
    LANGGRAPH_PORT = int(os.getenv("LANGGRAPH_PORT", "8123"))

config = Config()
