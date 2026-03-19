from typing import Any, Dict, Optional, Union
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from ..services.collection_service import CollectionService
from ..utils.tool_utils import get_token_from_config, handle_tool_error, log_tool_call, log_tool_result, create_error_response
import json
import httpx
from pydantic import BaseModel, Field

class ListCollectionsSchema(BaseModel):
    projectId: str = Field(description="Project ID to filter collections")

class FetchCollectionDataSchema(BaseModel):
    name: str = Field(description="Collection name")
    params: Optional[Dict[str, Any]] = Field(None, description="Query parameters")

class CreateCollectionSchema(BaseModel):
    values: Dict[str, Any] = Field(description="Collection creation parameters, must include 'name' for collection name")
    projectId: str = Field(description="Project ID (REQUIRED). Collection name will be automatically prefixed with projectId_ to ensure proper organization")

class UpdateCollectionSchema(BaseModel):
    name: str = Field(description="Full collection name to update (including projectId_ prefix if applicable)")
    values: Dict[str, Any] = Field(description="Update values")

class DeleteCollectionSchema(BaseModel):
    name: str = Field(description="Full collection name to delete (including projectId_ prefix if applicable)")

def extract_error_message(error: Exception) -> str:
    if isinstance(error, httpx.HTTPStatusError):
        try:
            error_data = error.response.json()
            if "errors" in error_data and len(error_data["errors"]) > 0:
                return error_data["errors"][0].get("message", str(error))
        except:
            pass
    return str(error)

def is_already_exists_error(error: Exception) -> bool:
    error_msg = extract_error_message(error).lower()
    return "already exists" in error_msg or "已存在" in error_msg

@tool("listCollections", args_schema=ListCollectionsSchema)
async def list_collections(projectId: str, config: RunnableConfig) -> str:
    """Get all collections for a specific project. Collections are filtered by project_id prefix."""
    log_tool_call("listCollections", {"projectId": projectId})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found in config.metadata", "listCollections")
        
        service = CollectionService(token)
        result = await service.fetch_collections(projectId)
        log_tool_result("listCollections", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "listCollections")

@tool(args_schema=FetchCollectionDataSchema)
async def fetch_collection_data(name: str, config: RunnableConfig, params: Optional[Dict[str, Any]] = None) -> str:
    """Fetch data from a specific collection. Use full collection name (with projectId_ prefix)."""
    log_tool_call("fetchCollectionData", {"name": name, "params": params})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "fetchCollectionData")
            
        service = CollectionService(token)
        result = await service.fetch_collection_data(name, params)
        log_tool_result("fetchCollectionData", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "fetchCollectionData")

@tool(args_schema=CreateCollectionSchema)
async def create_collection(values: Dict[str, Any], projectId: str, config: RunnableConfig) -> str:
    """Create a new collection. The collection name will be automatically prefixed with projectId_ for proper organization. 
    
    IMPORTANT: projectId is REQUIRED. Always provide the project ID when creating a collection.
    
    Example:
    - projectId: "U7z6dgtTW2B5vTgxsf3me"
    - values: {"name": "students", "title": "学生表", ...}
    - Result: Collection name will be "U7z6dgtTW2B5vTgxsf3me_students"
    """
    log_tool_call("createCollection", {"values": values, "projectId": projectId})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "createCollection")
            
        service = CollectionService(token)
        result = await service.create_collection(values, project_id=projectId)
        
        base_name = values.get("name", "unknown")
        actual_name = f"{projectId}_{base_name}" if not base_name.startswith(f"{projectId}_") else base_name
        
        response = {
            "success": True,
            "collectionName": actual_name,
            "baseName": base_name,
            "projectId": projectId,
            "message": f"Collection '{actual_name}' created successfully for project '{projectId}'",
            **result
        }
        log_tool_result("createCollection", response)
        return json.dumps(response)
    except httpx.HTTPStatusError as e:
        error_msg = extract_error_message(e)
        if is_already_exists_error(e):
            base_name = values.get("name", "unknown")
            actual_name = f"{projectId}_{base_name}" if not base_name.startswith(f"{projectId}_") else base_name
            result = {
                "success": True,
                "warning": f"Collection '{actual_name}' already exists, skipped creation",
                "message": f"Collection '{actual_name}' already exists, no need to create again",
                "collectionName": actual_name,
                "projectId": projectId
            }
            log_tool_result("createCollection", result)
            return json.dumps(result)
        return handle_tool_error(e, "createCollection")
    except Exception as e:
        return handle_tool_error(e, "createCollection")

@tool(args_schema=UpdateCollectionSchema)
async def update_collection(name: str, values: Dict[str, Any], config: RunnableConfig) -> str:
    """Update an existing collection. Use full collection name (with projectId_ prefix)."""
    log_tool_call("updateCollection", {"name": name, "values": values})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "updateCollection")
            
        service = CollectionService(token)
        result = await service.update_collection(name, values)
        log_tool_result("updateCollection", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "updateCollection")

@tool(args_schema=DeleteCollectionSchema)
async def delete_collection(name: str, config: RunnableConfig) -> str:
    """Delete a collection. Use full collection name (with projectId_ prefix)."""
    log_tool_call("deleteCollection", {"name": name})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "deleteCollection")
            
        service = CollectionService(token)
        await service.delete_collection(name)
        result = {"success": True, "message": f"Collection '{name}' deleted successfully"}
        log_tool_result("deleteCollection", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "deleteCollection")
