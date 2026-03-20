from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from ..utils.todolist_storage import (
    add_todo_items, complete_todo_items, remove_todo_item, 
    list_todo_items, clear_todo_items, get_todo_items_by_role
)
from ..utils.tool_utils import log_tool_call, log_tool_result, handle_tool_error
import json
from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Dict, Any, Union

class TodoItemInput(BaseModel):
    content: str = Field(description="Task content description")
    parentId: Optional[str] = Field(None, description="Parent task ID (optional)")
    role: Literal['coordinator', 'product_design', 'data_structure', 'data_flow', 'data_page'] = Field(description="Task role")

class AddTodoInput(BaseModel):
    items: List[TodoItemInput] = Field(description="List of items to add")

class AddTodoSchema(BaseModel):
    values: Union[AddTodoInput, Dict[str, Any], str] = Field(description="Values object containing items (can be dict, AddTodoInput, or JSON string)")

def parse_values(values: Any) -> Dict:
    if values is None:
        return {}
    if isinstance(values, dict):
        return values
    if isinstance(values, str):
        try:
            return json.loads(values)
        except json.JSONDecodeError:
            return {}
    if hasattr(values, 'model_dump'):
        return values.model_dump()
    if hasattr(values, 'dict'):
        return values.dict()
    return {}

def parse_items(items: Any) -> List[Dict]:
    if not items:
        return []
    if isinstance(items, list):
        result = []
        for item in items:
            if isinstance(item, dict):
                result.append(item)
            elif hasattr(item, 'model_dump'):
                result.append(item.model_dump())
            elif hasattr(item, 'dict'):
                result.append(item.dict())
            else:
                result.append(item)
        return result
    return []

@tool(args_schema=AddTodoSchema)
async def todolist_add(values: Any, config: RunnableConfig) -> str:
    """Batch add new tasks to the todo list."""
    log_tool_call("todolistAdd", values)
    try:
        values_dict = parse_values(values)
        
        items = values_dict.get("items", [])
        items_data = parse_items(items)
        
        thread_id = config.get("configurable", {}).get("thread_id")
        if not thread_id:
             return json.dumps({"error": "thread_id missing in config", "operation": "todolistAdd"})

        new_items = add_todo_items(thread_id, items_data)
        result = {
            "success": True,
            "items": new_items,
            "count": len(new_items),
            "message": f"Added {len(new_items)} tasks"
        }
        log_tool_result("todolistAdd", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "todolistAdd")

class CompleteTodoSchema(BaseModel):
    itemIds: List[str] = Field(description="Array of task IDs")
    callerRole: Literal['coordinator', 'product_design', 'data_structure', 'data_flow', 'data_page'] = Field(description="Caller's role")

@tool(args_schema=CompleteTodoSchema)
async def todolist_complete(itemIds: List[str], callerRole: str, config: RunnableConfig) -> str:
    """Batch mark tasks as completed."""
    log_tool_call("todolistComplete", {"itemIds": itemIds, "callerRole": callerRole})
    try:
        thread_id = config.get("configurable", {}).get("thread_id")
        result = complete_todo_items(thread_id, itemIds, callerRole)
        response = {
            "success": True,
            "successItems": result["success"],
            "failedItems": result["failed"],
            "successCount": len(result["success"]),
            "failedCount": len(result["failed"]),
            "message": f"Completed {len(result['success'])} tasks, failed {len(result['failed'])}"
        }
        log_tool_result("todolistComplete", response)
        return json.dumps(response)
    except Exception as e:
        return handle_tool_error(e, "todolistComplete")

class RemoveTodoSchema(BaseModel):
    itemId: str = Field(description="Task ID")
    callerRole: Literal['coordinator', 'product_design', 'data_structure', 'data_flow', 'data_page'] = Field(description="Caller's role")

@tool(args_schema=RemoveTodoSchema)
async def todolist_remove(itemId: str, callerRole: str, config: RunnableConfig) -> str:
    """Remove a task from the todo list."""
    log_tool_call("todolistRemove", {"itemId": itemId, "callerRole": callerRole})
    try:
        thread_id = config.get("configurable", {}).get("thread_id")
        item = remove_todo_item(thread_id, itemId, callerRole)
        if item:
            result = {
                "success": True,
                "item": item,
                "message": f"Removed task: {item['content']}"
            }
        else:
            result = {
                "success": False,
                "error": "Task not found, has subtasks, or no permission",
                "itemId": itemId
            }
        log_tool_result("todolistRemove", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "todolistRemove")

@tool
async def todolist_list(config: RunnableConfig) -> str:
    """Get all todo items for current session."""
    log_tool_call("todolistList", {})
    try:
        thread_id = config.get("configurable", {}).get("thread_id")
        items = list_todo_items(thread_id)
        result = {
            "success": True,
            "items": items,
            "count": len(items),
            "message": f"Total {len(items)} tasks"
        }
        log_tool_result("todolistList", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "todolistList")

class GetByRoleSchema(BaseModel):
    role: Literal['coordinator', 'product_design', 'data_structure', 'data_flow', 'data_page'] = Field(description="Role to filter by")

@tool(args_schema=GetByRoleSchema)
async def todolist_get_by_role(role: str, config: RunnableConfig) -> str:
    """Get todo items filtered by role. Returns all tasks assigned to a specific role."""
    log_tool_call("todolistGetByRole", {"role": role})
    try:
        thread_id = config.get("configurable", {}).get("thread_id")
        items = get_todo_items_by_role(thread_id, role)
        result = {
            "success": True,
            "items": items,
            "count": len(items),
            "role": role,
            "message": f"Found {len(items)} tasks for role '{role}'"
        }
        log_tool_result("todolistGetByRole", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "todolistGetByRole")

@tool
async def todolist_clear(config: RunnableConfig) -> str:
    """Clear all todo items for current session."""
    log_tool_call("todolistClear", {})
    try:
        thread_id = config.get("configurable", {}).get("thread_id")
        removed_items = clear_todo_items(thread_id)
        result = {
            "success": True,
            "removedCount": len(removed_items),
            "message": f"Cleared {len(removed_items)} tasks"
        }
        log_tool_result("todolistClear", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "todolistClear")
