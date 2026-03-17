from typing import Any, Dict, List, Optional, Union
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from ..utils.tool_utils import get_token_from_config, handle_tool_error, log_tool_call, log_tool_result, create_error_response
from ..utils.todolist_storage import load_todolist, TodoItem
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
            additional_context_dict or {}
        )
        
        response = {
            "success": result["success"],
            "successCount": len(result["taskIds"]) if result["success"] else 0,
            "errorCount": 0 if result["success"] else len(result["taskIds"]),
            "results": [
                {
                    "todoId": task_id,
                    "success": result["success"],
                    "result": result["result"],
                    "error": result["error"]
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
            additional_context_dict or {}
        )
        
        response = {
            "success": result["success"],
            "successCount": len(result["taskIds"]) if result["success"] else 0,
            "errorCount": 0 if result["success"] else len(result["taskIds"]),
            "results": [
                {
                    "todoId": task_id,
                    "success": result["success"],
                    "result": result["result"],
                    "error": result["error"]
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
            additional_context_dict or {}
        )
        
        response = {
            "success": result["success"],
            "successCount": len(result["taskIds"]) if result["success"] else 0,
            "errorCount": 0 if result["success"] else len(result["taskIds"]),
            "results": [
                {
                    "todoId": task_id,
                    "success": result["success"],
                    "result": result["result"],
                    "error": result["error"]
                }
                for task_id in result["taskIds"]
            ]
        }
        
        log_tool_result("callDataPageManager", response)
        return json.dumps(response)
        
    except Exception as e:
        return handle_tool_error(e, "callDataPageManager")
