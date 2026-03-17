import logging
import json
import traceback
from typing import Optional, Any
from langchain_core.runnables import RunnableConfig
from src.config import config as app_config
import os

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
    error_traceback = traceback.format_exc()
    logger.error(f"Tool error in {tool_name}: {error_message}")
    logger.error(f"Traceback:\n{error_traceback}")
    return json.dumps({"error": error_message, "operation": tool_name, "traceback": error_traceback})

def create_error_response(message: str, operation: str) -> str:
    logger.error(f"Error response for {operation}: {message}")
    return json.dumps({"error": message, "operation": operation})

def log_tool_call(tool_name: str, args: Any) -> None:
    logger.info(f"Tool called: {tool_name}")
    logger.debug(f"Tool call details: {args}")

def log_tool_result(tool_name: str, result: Any) -> None:
    logger.info(f"Tool result: {tool_name}")
    logger.debug(f"Tool result details: {result}")
