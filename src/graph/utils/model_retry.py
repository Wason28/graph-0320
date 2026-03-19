import asyncio
import logging
from typing import Any, Iterable

try:
    import httpx
except Exception:  # pragma: no cover - optional in lightweight test envs
    httpx = None


logger = logging.getLogger("model_retry")

_TRANSIENT_CLASS_NAMES = {
    "APIError",
    "APIConnectionError",
    "APITimeoutError",
    "RateLimitError",
    "InternalServerError",
    "TimeoutException",
    "ReadTimeout",
    "ConnectError",
    "ConnectTimeout",
    "RemoteProtocolError",
}

_NON_RETRYABLE_MESSAGE_MARKERS = {
    "invalid api key",
    "incorrect api key",
    "authentication",
    "unauthorized",
    "permission",
    "context length",
    "maximum context length",
    "invalid_request_error",
    "unsupported",
    "does not exist",
}

_TRANSIENT_MESSAGE_MARKERS = {
    "rate limit",
    "timed out",
    "timeout",
    "temporarily",
    "try again",
    "server error",
    "service unavailable",
    "bad gateway",
    "gateway timeout",
    "overloaded",
    "connection reset",
    "connection aborted",
    "request id",
    "processing your request",
}


def is_retryable_model_error(error: Exception) -> bool:
    if httpx is not None and isinstance(error, (httpx.TimeoutException, httpx.TransportError)):
        return True

    class_name = error.__class__.__name__
    if class_name in _TRANSIENT_CLASS_NAMES:
        return True

    message = str(error).lower()
    if any(marker in message for marker in _NON_RETRYABLE_MESSAGE_MARKERS):
        return False

    return any(marker in message for marker in _TRANSIENT_MESSAGE_MARKERS)


async def ainvoke_with_retry(
    runnable: Any,
    messages: Iterable[Any],
    *,
    operation: str,
    max_attempts: int = 3,
    base_delay_seconds: float = 1.0,
    **ainvoke_kwargs: Any,
) -> Any:
    last_error: Exception | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            return await runnable.ainvoke(list(messages), **ainvoke_kwargs)
        except Exception as error:
            last_error = error
            if attempt >= max_attempts or not is_retryable_model_error(error):
                raise
            delay = base_delay_seconds * (2 ** (attempt - 1))
            logger.warning(
                "%s failed with retryable model error on attempt %s/%s: %s; retrying in %.1fs",
                operation,
                attempt,
                max_attempts,
                error,
                delay,
            )
            await asyncio.sleep(delay)

    if last_error is not None:
        raise last_error
