import logging
import json
import traceback
from typing import Optional, Any
import httpx
from langchain_core.runnables import RunnableConfig
from src.config import config as app_config
import os
from .model_retry import is_retryable_model_error

logger = logging.getLogger("tools")

def get_token_from_config(config: RunnableConfig) -> Optional[str]:
    token = config.get("metadata", {}).get("token")
    if not token:
        token = app_config.nocobase.TOKEN
    logger.debug(f"Token retrieved: {'***' + token[-4:] if token and len(token) > 4 else 'None'}")
    return token

def get_project_id_from_config(config: RunnableConfig) -> Optional[str]:
    project_id = config.get("metadata", {}).get("project_id")
    if not project_id:
        # Allow project selection to be persisted in `.env` (via set_current_project/get_current_project)
        # so that callers don't have to pass project_id explicitly every time.
        project_id = os.getenv("CURRENT_PROJECT_ID")
    logger.debug(f"Project ID retrieved: {project_id}")
    return project_id

def handle_tool_error(error: Exception, tool_name: str) -> str:
    error_message = str(error)
    response_body = None
    status_code = None
    retryable = is_retryable_model_error(error)
    if isinstance(error, httpx.HTTPStatusError):
        status_code = error.response.status_code
        try:
            response_body = error.response.json()
        except Exception:
            response_body = error.response.text or None
        if response_body:
            error_message = f"{error_message} | response={json.dumps(response_body, ensure_ascii=False)}"
    error_traceback = traceback.format_exc()
    logger.error(f"Tool error in {tool_name}: {error_message}")
    logger.error(f"Traceback:\n{error_traceback}")
    payload = {"error": error_message, "operation": tool_name, "traceback": error_traceback}
    if retryable:
        payload["retryable"] = True
        payload["hint"] = "Transient model/API failure. Retry the same request."
    if status_code is not None:
        payload["status_code"] = status_code
    if response_body is not None:
        payload["response_body"] = response_body
    if (
        tool_name == "updateFlow"
        and isinstance(response_body, dict)
        and any(
            isinstance(item, dict) and item.get("message") == "config of executed workflow can not be updated"
            for item in response_body.get("errors", [])
        )
    ):
        payload["hint"] = (
            "This workflow has already executed, so NocoBase rejects config updates on the current revision. "
            "Create or switch to a new revision before updating the workflow config, or use executeFlow with "
            "autoRevision=true for the first manual run when appropriate."
        )
    if (
        tool_name == "executeFlow"
        and isinstance(response_body, dict)
        and any(
            isinstance(item, dict) and item.get("message") == "workflow not triggered"
            for item in response_body.get("errors", [])
        )
    ):
        payload["reason"] = "workflow_not_triggered"
        payload["hint"] = (
            "NocoBase accepted the execute request but did not start the workflow. This usually means the workflow "
            "is disabled, the trigger type is not manually executable, or the trigger conditions were not met. "
            "Check getFlow for the workflow's enabled status, type, and trigger config."
        )
    return json.dumps(payload, ensure_ascii=False)

def create_error_response(message: str, operation: str) -> str:
    logger.error(f"Error response for {operation}: {message}")
    return json.dumps({"error": message, "operation": operation})

def log_tool_call(tool_name: str, args: Any) -> None:
    logger.info(f"Tool called: {tool_name}")
    logger.debug(f"Tool call details: {args}")

def log_tool_result(tool_name: str, result: Any) -> None:
    logger.info(f"Tool result: {tool_name}")
    logger.debug(f"Tool result details: {result}")
