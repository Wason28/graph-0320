from typing import Any, Dict, List, Optional, Union
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from ..utils.tool_utils import get_token_from_config, handle_tool_error, log_tool_call, log_tool_result, create_error_response
from ..utils.todolist_storage import load_todolist, TodoItem
from ..subgraphs.product_design_subgraph import invoke_product_design
from ..utils.context_utils import build_context_with_collections
from ..subgraphs.data_structure_subgraph import invoke_data_structure
from ..subgraphs.data_flow_subgraph import invoke_data_flow
from ..subgraphs.data_page_subgraph import invoke_data_page
import json
from pydantic import BaseModel, Field
import os

class ManagerToolSchema(BaseModel):
    todoIds: List[str] = Field(description="Todo IDs to process")
    context: Optional[Union[Dict[str, Any], str]] = Field(None, description="User context with project_id (can be dict or JSON string)")
    additionalContext: Optional[Union[Dict[str, Any], str]] = Field(None, description="Additional context with parentTaskInfo and previousResults (can be dict or JSON string)")

def parse_context(context: Optional[Union[Dict, str, Any]]) -> Optional[Dict]:
    if context is None:
        return None
    if isinstance(context, dict):
        return context
    if isinstance(context, str):
        try:
            return json.loads(context)
        except json.JSONDecodeError:
            return None
    if hasattr(context, 'model_dump'):
        return context.model_dump()
    if hasattr(context, 'dict'):
        return context.dict()
    return None


def _manager_result_message(
    domain_label: str,
    result_text: str,
    success: bool,
    error: Optional[str],
    verification: Optional[Dict[str, Any]] = None,
) -> str:
    if success:
        return result_text

    verification = verification or {}
    status = verification.get("status")
    parts: List[str] = [f"{domain_label} task did not complete successfully."]
    if status and status != "not_verified":
        parts.append(f"verification={status}")
    if error:
        parts.append(f"error={error}")
    if result_text:
        parts.append(f"model_summary={result_text}")
    return " ".join(parts)


def _apply_verification_gate(result: Dict[str, Any]) -> tuple[bool, Optional[str]]:
    verification = result.get("verification") or {}
    status = verification.get("status")
    if status in {"failed", "partial"}:
        return False, result.get("error") or f"Deterministic verification {status} after manager execution"
    return bool(result.get("success")), result.get("error")


@tool(args_schema=ManagerToolSchema)
async def call_product_design_manager(todoIds: List[str], config: RunnableConfig, context: Optional[Union[Dict, str, Any]] = None, additionalContext: Optional[Union[Dict, str, Any]] = None) -> str:
    """Call product design manager to handle product requirement and scope design tasks."""
    context_dict = parse_context(context)
    additional_context_dict = parse_context(additionalContext)

    args = {"todoIds": todoIds, "context": context_dict, "additionalContext": additional_context_dict}
    log_tool_call("callProductDesignManager", args)

    try:
        thread_id = config.get("configurable", {}).get("thread_id")
        project_id = (
            (context_dict.get("project_id") if context_dict else None)
            or config.get("metadata", {}).get("project_id")
            or os.getenv("CURRENT_PROJECT_ID")
        )

        if not project_id:
            return create_error_response("Project ID not found in context. Please provide project_id in context parameter.", "callProductDesignManager")

        if not todoIds:
            return create_error_response("At least one todoId is required", "callProductDesignManager")

        todo_list = load_todolist(thread_id)
        current_todos = [
            item for item in todo_list['items']
            if item['id'] in todoIds
        ]

        if not current_todos:
            return create_error_response("No valid todos found", "callProductDesignManager")

        full_context: Dict[str, Any] = dict(context_dict or {})
        full_context.setdefault("project_id", project_id)

        token = get_token_from_config(config)
        if token:
            try:
                full_context = await build_context_with_collections(
                    token,
                    project_id,
                    thread_id,
                    context_dict,
                )
            except Exception:
                # Product design can still run without collection hydration.
                pass

        results = []
        success_count = 0
        for todo in current_todos:
            try:
                result = await invoke_product_design(
                    todo,
                    full_context,
                    additional_context_dict or {},
                )
                results.append(
                    {
                        "todoId": todo["id"],
                        "success": True,
                        "result": result.get("result", ""),
                        "error": None,
                    }
                )
                success_count += 1
            except Exception as exc:
                results.append(
                    {
                        "todoId": todo["id"],
                        "success": False,
                        "result": "",
                        "error": str(exc),
                    }
                )

        response = {
            "success": success_count == len(current_todos),
            "successCount": success_count,
            "errorCount": len(current_todos) - success_count,
            "results": results,
        }

        log_tool_result("callProductDesignManager", response)
        return json.dumps(response)

    except Exception as e:
        return handle_tool_error(e, "callProductDesignManager")

@tool(args_schema=ManagerToolSchema)
async def call_data_structure_manager(todoIds: List[str], config: RunnableConfig, context: Optional[Union[Dict, str, Any]] = None, additionalContext: Optional[Union[Dict, str, Any]] = None) -> str:
    """Call data structure manager to handle data structure design tasks."""
    context_dict = parse_context(context)
    additional_context_dict = parse_context(additionalContext)
    
    args = {"todoIds": todoIds, "context": context_dict, "additionalContext": additional_context_dict}
    log_tool_call("callDataStructureManager", args)
    
    try:
        thread_id = config.get("configurable", {}).get("thread_id")
        token = get_token_from_config(config)
        project_id = (
            (context_dict.get("project_id") if context_dict else None)
            or config.get("metadata", {}).get("project_id")
            or os.getenv("CURRENT_PROJECT_ID")
        )
        
        if not project_id:
            return create_error_response("Project ID not found in context. Please provide project_id in context parameter.", "callDataStructureManager")
            
        if not todoIds:
            return create_error_response("At least one todoId is required", "callDataStructureManager")

        if not token:
             return create_error_response("Token not found", "callDataStructureManager")

        todo_list = load_todolist(thread_id)
        
        full_context = await build_context_with_collections(
            token, 
            project_id, 
            thread_id, 
            context_dict
        )
        
        current_todos = [
            item for item in todo_list['items'] 
            if item['id'] in todoIds
        ]
        
        if not current_todos:
            return create_error_response("No valid todos found", "callDataStructureManager")
            
        result = await invoke_data_structure(
            current_todos,
            full_context,
            additional_context_dict or {},
            runtime_config=config,
        )
        
        effective_success, effective_error = _apply_verification_gate(result)
        response = {
            "success": effective_success,
            "successCount": len(result["taskIds"]) if effective_success else 0,
            "errorCount": 0 if effective_success else len(result["taskIds"]),
            "verification": result.get("verification", {"performed": False, "status": "not_verified", "checks": [], "targets": []}),
            "results": [
                {
                    "todoId": task_id,
                    "success": effective_success,
                    "result": _manager_result_message(
                        "Data structure",
                        result["result"],
                        effective_success,
                        effective_error,
                        result.get("verification"),
                    ),
                    "error": effective_error,
                    "verification": result.get("verification", {"performed": False, "status": "not_verified", "checks": [], "targets": []}),
                }
                for task_id in result["taskIds"]
            ]
        }
        
        log_tool_result("callDataStructureManager", response)
        return json.dumps(response)
        
    except Exception as e:
        return handle_tool_error(e, "callDataStructureManager")

@tool(args_schema=ManagerToolSchema)
async def call_data_flow_manager(todoIds: List[str], config: RunnableConfig, context: Optional[Union[Dict, str, Any]] = None, additionalContext: Optional[Union[Dict, str, Any]] = None) -> str:
    """Call data flow manager to handle data flow design tasks."""
    context_dict = parse_context(context)
    additional_context_dict = parse_context(additionalContext)
    
    args = {"todoIds": todoIds, "context": context_dict, "additionalContext": additional_context_dict}
    log_tool_call("callDataFlowManager", args)
    
    try:
        thread_id = config.get("configurable", {}).get("thread_id")
        token = get_token_from_config(config)
        project_id = (
            (context_dict.get("project_id") if context_dict else None)
            or config.get("metadata", {}).get("project_id")
            or os.getenv("CURRENT_PROJECT_ID")
        )
        
        if not project_id:
            return create_error_response("Project ID not found in context. Please provide project_id in context parameter.", "callDataFlowManager")
            
        if not todoIds:
            return create_error_response("At least one todoId is required", "callDataFlowManager")

        if not token:
             return create_error_response("Token not found", "callDataFlowManager")

        todo_list = load_todolist(thread_id)
        full_context = await build_context_with_collections(
            token, 
            project_id, 
            thread_id, 
            context_dict
        )
        
        if not full_context.get("collections"):
             return create_error_response("No collections found in project", "callDataFlowManager")

        current_todos = [
            item for item in todo_list['items'] 
            if item['id'] in todoIds
        ]
        
        if not current_todos:
            return create_error_response("No valid todos found", "callDataFlowManager")
            
        result = await invoke_data_flow(
            current_todos,
            full_context,
            additional_context_dict or {},
            runtime_config=config,
        )
        
        effective_success, effective_error = _apply_verification_gate(result)
        response = {
            "success": effective_success,
            "successCount": len(result["taskIds"]) if effective_success else 0,
            "errorCount": 0 if effective_success else len(result["taskIds"]),
            "verification": result.get("verification", {"performed": False, "status": "not_verified", "checks": [], "targets": []}),
            "results": [
                {
                    "todoId": task_id,
                    "success": effective_success,
                    "result": _manager_result_message(
                        "Data flow",
                        result["result"],
                        effective_success,
                        effective_error,
                        result.get("verification"),
                    ),
                    "error": effective_error,
                    "verification": result.get("verification", {"performed": False, "status": "not_verified", "checks": [], "targets": []}),
                }
                for task_id in result["taskIds"]
            ]
        }
        
        log_tool_result("callDataFlowManager", response)
        return json.dumps(response)
        
    except Exception as e:
        return handle_tool_error(e, "callDataFlowManager")

@tool(args_schema=ManagerToolSchema)
async def call_data_page_manager(todoIds: List[str], config: RunnableConfig, context: Optional[Union[Dict, str, Any]] = None, additionalContext: Optional[Union[Dict, str, Any]] = None) -> str:
    """Call data page manager to handle data page design tasks."""
    context_dict = parse_context(context)
    additional_context_dict = parse_context(additionalContext)
    
    args = {"todoIds": todoIds, "context": context_dict, "additionalContext": additional_context_dict}
    log_tool_call("callDataPageManager", args)
    
    try:
        thread_id = config.get("configurable", {}).get("thread_id")
        token = get_token_from_config(config)
        project_id = (
            (context_dict.get("project_id") if context_dict else None)
            or config.get("metadata", {}).get("project_id")
            or os.getenv("CURRENT_PROJECT_ID")
        )
        
        if not project_id:
            return create_error_response("Project ID not found in context. Please provide project_id in context parameter.", "callDataPageManager")
            
        if not todoIds:
            return create_error_response("At least one todoId is required", "callDataPageManager")

        if not token:
             return create_error_response("Token not found", "callDataPageManager")

        todo_list = load_todolist(thread_id)
        full_context = await build_context_with_collections(
            token, 
            project_id, 
            thread_id, 
            context_dict
        )
        
        if not full_context.get("collections"):
             return create_error_response("No collections found in project", "callDataPageManager")

        current_todos = [
            item for item in todo_list['items'] 
            if item['id'] in todoIds
        ]
        
        if not current_todos:
            return create_error_response("No valid todos found", "callDataPageManager")
            
        result = await invoke_data_page(
            current_todos,
            full_context,
            additional_context_dict or {},
            runtime_config=config,
        )
        
        effective_success, effective_error = _apply_verification_gate(result)
        response = {
            "success": effective_success,
            "successCount": len(result["taskIds"]) if effective_success else 0,
            "errorCount": 0 if effective_success else len(result["taskIds"]),
            "verification": result.get("verification", {"performed": False, "status": "not_verified", "checks": [], "targets": []}),
            "results": [
                {
                    "todoId": task_id,
                    "success": effective_success,
                    "result": _manager_result_message(
                        "Data page",
                        result["result"],
                        effective_success,
                        effective_error,
                        result.get("verification"),
                    ),
                    "error": effective_error,
                    "verification": result.get("verification", {"performed": False, "status": "not_verified", "checks": [], "targets": []}),
                }
                for task_id in result["taskIds"]
            ]
        }
        
        log_tool_result("callDataPageManager", response)
        return json.dumps(response)
        
    except Exception as e:
        return handle_tool_error(e, "callDataPageManager")
