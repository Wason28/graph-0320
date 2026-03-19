import asyncio
from unittest.mock import AsyncMock

from src.graph.utils.model_retry import ainvoke_with_retry, is_retryable_model_error


class FakeAPIError(Exception):
    pass


def test_is_retryable_model_error_detects_transient_api_failures():
    error = FakeAPIError(
        "An error occurred while processing your request. Please include the request ID abc in your message."
    )
    assert is_retryable_model_error(error) is True


def test_is_retryable_model_error_rejects_invalid_request_style_failures():
    error = Exception("Invalid API key provided")
    assert is_retryable_model_error(error) is False


def test_ainvoke_with_retry_retries_then_succeeds():
    runnable = AsyncMock()
    runnable.ainvoke = AsyncMock(side_effect=[FakeAPIError("processing your request"), {"ok": True}])

    result = asyncio.run(
        ainvoke_with_retry(
            runnable,
            [{"role": "system", "content": "hi"}],
            operation="test_model",
            base_delay_seconds=0,
        )
    )

    assert result == {"ok": True}
    assert runnable.ainvoke.await_count == 2
