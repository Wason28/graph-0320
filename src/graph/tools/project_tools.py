from typing import Optional, Any, Union
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel, Field
from ..services.project_service import ProjectService
from ..utils.tool_utils import get_token_from_config, get_project_id_from_config, handle_tool_error, log_tool_call, log_tool_result, create_error_response
import json
import logging
import os
from pathlib import Path

logger = logging.getLogger("tools")

PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE_PATH = PROJECT_ROOT / ".env.local"

def update_env_project_id(project_id: str) -> bool:
    try:
        os.environ["CURRENT_PROJECT_ID"] = project_id

        if not os.path.exists(ENV_FILE_PATH):
            logger.warning(f".env.local file not found at {ENV_FILE_PATH}")
            return False
        
        with open(ENV_FILE_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        new_lines = []
        found = False
        
        for line in lines:
            if line.startswith("CURRENT_PROJECT_ID="):
                new_lines.append(f"CURRENT_PROJECT_ID={project_id}")
                found = True
            else:
                new_lines.append(line)
        
        if not found:
            if new_lines and new_lines[-1].strip():
                new_lines.append("")
            new_lines.append(f"CURRENT_PROJECT_ID={project_id}")
        
        with open(ENV_FILE_PATH, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
        
        logger.info(f"Updated CURRENT_PROJECT_ID to {project_id} in .env.local file")
        return True
    except Exception as e:
        logger.error(f"Failed to update .env.local file: {e}")
        return False

@tool
async def list_projects(config: RunnableConfig) -> str:
    """List all projects."""
    log_tool_call("listProjects", {})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found in config.metadata", "listProjects")
        
        service = ProjectService(token)
        result = await service.list_records()
        log_tool_result("listProjects", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "listProjects")

@tool
async def get_current_project(config: RunnableConfig) -> str:
    """Get current project info. If no project is selected, returns a message asking user to select one."""
    log_tool_call("getCurrentProject", {})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "getCurrentProject")
        
        env_project_id = os.getenv("CURRENT_PROJECT_ID")
        metadata_project_id = get_project_id_from_config(config)
        project_id = env_project_id or metadata_project_id
        
        if not project_id:
            result = {
                "success": False,
                "message": "No project selected. Please first list available projects and select or create one.",
                "hint": "Use list_projects to see available projects, then tell me which project to use."
            }
            log_tool_result("getCurrentProject", result)
            return json.dumps(result)
            
        service = ProjectService(token)
        result = await service.get_by_project_id(project_id)
        
        if result:
            persisted = update_env_project_id(project_id)
            response = {
                "success": True,
                "project_id": project_id,
                "project_name": result.get("project_name", ""),
                "project_description": result.get("project_description", ""),
                "message": (
                    f"Current project is '{project_id}' and was persisted to .env.local"
                    if persisted
                    else f"Current project is '{project_id}', but it could not be persisted to .env.local"
                ),
                "persisted": persisted
            }
        else:
            response = {
                "success": False,
                "message": f"Project '{project_id}' not found",
                "project_id": project_id
            }
        
        log_tool_result("getCurrentProject", response)
        return json.dumps(response)
    except Exception as e:
        return handle_tool_error(e, "getCurrentProject")

class SetCurrentProjectSchema(BaseModel):
    project_id: str = Field(description="Project ID to set as current project")

@tool(args_schema=SetCurrentProjectSchema)
async def set_current_project(project_id: str, config: RunnableConfig) -> str:
    """Set the current project by project_id. This will persist the project_id to `.env.local`."""
    log_tool_call("setCurrentProject", {"project_id": project_id})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "setCurrentProject")
            
        service = ProjectService(token)
        result = await service.get_by_project_id(project_id)
        
        if not result:
            return create_error_response(f"Project with project_id '{project_id}' not found", "setCurrentProject")
        
        persisted = update_env_project_id(project_id)
        
        response = {
            "success": True,
            "project_id": project_id,
            "project_name": result.get("project_name", ""),
            "message": (
                f"Current project set to '{project_id}' and persisted to .env.local"
                if persisted
                else f"Current project set to '{project_id}', but it could not be persisted to .env.local"
            ),
            "persisted": persisted
        }
        log_tool_result("setCurrentProject", response)
        return json.dumps(response)
    except Exception as e:
        return handle_tool_error(e, "setCurrentProject")

class CreateProjectSchema(BaseModel):
    values: dict = Field(description="Project data object, must include 'project_id' as primary key")

class UpdateProjectSchema(BaseModel):
    project_id: Union[str, int] = Field(description="Project ID to update (the primary key)")
    values: dict = Field(description="Project data to update")

class DeleteProjectSchema(BaseModel):
    project_id: Union[str, int] = Field(description="Project ID to delete (the primary key)")
    confirmToken: Optional[str] = Field(None, description="Confirmation token required to delete the project")

@tool(args_schema=CreateProjectSchema)
async def create_project(values: dict, config: RunnableConfig) -> str:
    """Create a new project. The 'project_id' field is required as the primary key."""
    log_tool_call("createProject", values)
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "createProject")
        
        if "project_id" not in values:
            return create_error_response("Field 'project_id' is required in values", "createProject")
            
        service = ProjectService(token)
        result = await service.create_record(values)
        log_tool_result("createProject", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "createProject")

@tool(args_schema=UpdateProjectSchema)
async def update_project(project_id: Union[str, int], values: dict, config: RunnableConfig) -> str:
    """Update a project by project_id (primary key)."""
    log_tool_call("updateProject", {"project_id": project_id, "values": values})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "updateProject")
            
        service = ProjectService(token)
        
        project = await service.get_by_project_id(project_id)
        if not project:
            return create_error_response(f"Project with project_id '{project_id}' not found", "updateProject")
        
        result = await service.update_by_project_id(project_id, values)
        log_tool_result("updateProject", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "updateProject")

@tool(args_schema=DeleteProjectSchema)
async def delete_project(project_id: Union[str, int], config: RunnableConfig, confirmToken: Optional[str] = None) -> str:
    """Delete a project by project_id (primary key). Requires user confirmation to prevent accidental deletion."""
    log_tool_call("deleteProject", {"project_id": project_id, "confirmToken": "***" if confirmToken else None})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "deleteProject")
        thread_id = config.get("configurable", {}).get("thread_id")
        if not thread_id:
            return create_error_response("thread_id missing in config", "deleteProject")
            
        service = ProjectService(token)
        
        project = await service.get_by_project_id(project_id)
        if not project:
            return create_error_response(f"Project with project_id '{project_id}' not found", "deleteProject")
        pid = str(project_id)

        from ..utils.confirmation_storage import issue_confirmation, verify_confirmation, clear_confirmation

        if not confirmToken:
            collections = await service.get_collections_by_project(pid)
            flows = await service.get_flows_by_project(pid)
            routes = await service.get_routes_by_project(pid)
            preview = {
                "collections": [c.get("name") for c in collections if isinstance(c, dict) and c.get("name")],
                "flows": [f.get("id") for f in flows if isinstance(f, dict) and f.get("id")],
                "routes": [r.get("id") for r in routes if isinstance(r, dict) and r.get("id")],
            }
            confirm_token = issue_confirmation(thread_id, "deleteProject", {"project_id": pid})
            response = {
                "success": False,
                "requiresConfirmation": True,
                "project_id": pid,
                "confirmToken": confirm_token,
                "preview": preview,
                "message": "删除项目将永久删除该项目及其关联资源。请将 confirmToken 复制粘贴给我以继续执行。",
            }
            log_tool_result("deleteProject", response)
            return json.dumps(response)

        payload = verify_confirmation(thread_id, "deleteProject", confirmToken)
        if payload is None or payload.get("project_id") != pid:
            return create_error_response("confirmToken 无效或已过期，请重新发起删除。", "deleteProject")
        
        result = await service.delete_project_cascade(pid)
        clear_confirmation(thread_id, "deleteProject")
        
        response = {
            "success": result["success"],
            "message": f"Project '{project_id}' and all associated resources deleted",
            "deletedProjectId": project_id,
            "deletedCollections": result["deleted_collections"],
            "deletedFlows": result["deleted_flows"],
            "deletedRoutes": result["deleted_routes"],
            "errors": result["errors"] if result["errors"] else None
        }
        log_tool_result("deleteProject", response)
        return json.dumps(response)
    except Exception as e:
        return handle_tool_error(e, "deleteProject")
