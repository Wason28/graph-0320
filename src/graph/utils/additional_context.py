from typing import Any, Dict


def get_parent_task_content(additional_context: Any) -> str:
    if not isinstance(additional_context, dict):
        return ""

    parent_task_info = additional_context.get("parentTaskInfo")
    if isinstance(parent_task_info, dict):
        content = parent_task_info.get("content")
        return content if isinstance(content, str) else ""
    if isinstance(parent_task_info, str):
        return parent_task_info
    return ""


def get_previous_results(additional_context: Any) -> Dict[str, Any]:
    if not isinstance(additional_context, dict):
        return {}

    previous_results = additional_context.get("previousResults", {})
    if isinstance(previous_results, list):
        merged: Dict[str, Any] = {}
        for item in previous_results:
            if isinstance(item, dict):
                merged.update(item)
        return merged
    if isinstance(previous_results, dict):
        return previous_results
    return {}
