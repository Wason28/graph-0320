from typing import Any, Dict, Optional, Union, List
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from ..services.page_service import PageService
from ..utils.tool_utils import get_token_from_config, get_project_id_from_config, handle_tool_error, log_tool_call, log_tool_result, create_error_response
import json
from pydantic import BaseModel, ConfigDict, Field

class ListRoutesSchema(BaseModel):
    pass

class GetRouteSchema(BaseModel):
    route_id: Union[str, int] = Field(description="Route ID")

class CreateRouteSchema(BaseModel):
    values: Dict[str, Any] = Field(description="Route creation parameters")

class UpdateRouteSchema(BaseModel):
    route_id: Union[str, int] = Field(description="Route ID")
    values: Dict[str, Any] = Field(description="Route update parameters")

class DeleteRouteSchema(BaseModel):
    route_id: Union[str, int] = Field(description="Route ID")

class GetUiSchemaSchema(BaseModel):
    schema_uid: str = Field(description="UI Schema UID")
    include_async_node: bool = Field(default=False, description="Whether to include async child nodes")

class GetUiSchemaPropertiesSchema(BaseModel):
    schema_uid: str = Field(description="UI Schema UID")

class UpdateUiSchemaSchema(BaseModel):
    schema_uid: str = Field(description="UI Schema UID")
    schema_payload: Dict[str, Any] = Field(alias="schema", description="UI Schema content")
    model_config = ConfigDict(populate_by_name=True)

class InsertUiSchemaAdjacentSchema(BaseModel):
    schema_uid: str = Field(description="Target UI Schema UID")
    schema_payload: Dict[str, Any] = Field(alias="schema", description="Schema node to insert")
    position: str = Field(
        default="beforeEnd",
        description="Insertion position: beforeBegin, afterBegin, beforeEnd, afterEnd",
    )
    wrap: Optional[Dict[str, Any]] = Field(default=None, description="Optional wrap schema")
    model_config = ConfigDict(populate_by_name=True)

@tool("listPages", args_schema=ListRoutesSchema)
async def list_pages(config: RunnableConfig) -> str:
    """List all desktop routes (pages, groups, links)."""
    log_tool_call("listPages", {})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "listPages")
            
        service = PageService(token)
        result = await service.list_routes()
        log_tool_result("listPages", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "listPages")

@tool("getPage", args_schema=GetRouteSchema)
async def get_page(route_id: Union[str, int], config: RunnableConfig) -> str:
    """Get a specific route by ID using accessible-first route reads."""
    log_tool_call("getPage", {"route_id": route_id})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "getPage")
            
        service = PageService(token)
        result = await service.get_route_by_id(str(route_id))
        log_tool_result("getPage", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "getPage")

@tool("createPage", args_schema=CreateRouteSchema)
async def create_page(values: Dict[str, Any], config: RunnableConfig) -> str:
    """Create a new route (page, group, or link).
    
    For page type:
    - type: "page"
    - title: Page title
    - parentId: Optional parent group ID
    - icon: Optional icon name
    - hideInMenu: Whether to hide in menu (default: false)
    - officialTemplate: Optional official NocoBase page template descriptor. Prefer this over ad-hoc schema generation for business pages.
      Example:
      {
        "name": "basic_crud",
        "collectionName": "orders",
        "dataSource": "main",
        "fields": [{"name": "order_no", "title": "Order No"}, {"name": "status", "title": "Status"}]
      }
      Supported standalone page names in current runtime: basic_crud, table_list, filter_form, create_form, details_with_pagination
      details and edit_form are not stable standalone page templates in this repo.
      Auto-seeded fields are currently limited to scalar/non-association fields for stable rendering.
      Prefer basic_crud for a directly usable management page.
    - pageSchema: Optional page content schema with "properties" field
    
    For group type:
    - type: "group"
    - title: Group title
    - icon: Optional icon name
    
    For link type:
    - type: "link"
    - title: Link title
    - options: {"href": "https://example.com"}
    """
    log_tool_call("createPage", {"values": values})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "createPage")
        project_id = get_project_id_from_config(config)
        if project_id and "projectId" not in values:
            values["projectId"] = project_id
            
        service = PageService(token)
        result = await service.create_route(values)
        log_tool_result("createPage", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "createPage")

@tool("updatePage", args_schema=UpdateRouteSchema)
async def update_page(route_id: Union[str, int], values: Dict[str, Any], config: RunnableConfig) -> str:
    """Update an existing route."""
    log_tool_call("updatePage", {"route_id": route_id, "values": values})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "updatePage")
        project_id = get_project_id_from_config(config)
        if project_id:
            options = values.get("options")
            if not isinstance(options, dict):
                options = {}
            if "projectId" not in options:
                options["projectId"] = project_id
            values["options"] = options
            
        service = PageService(token)
        result = await service.update_route(str(route_id), values)
        log_tool_result("updatePage", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "updatePage")

@tool("deletePage", args_schema=DeleteRouteSchema)
async def delete_page(route_id: Union[str, int], config: RunnableConfig) -> str:
    """Delete a route."""
    log_tool_call("deletePage", {"route_id": route_id})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "deletePage")
            
        service = PageService(token)
        await service.delete_route(str(route_id))
        result = {"success": True, "message": f"Route {route_id} deleted"}
        log_tool_result("deletePage", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "deletePage")

@tool("getUiSchema", args_schema=GetUiSchemaSchema)
async def get_ui_schema(schema_uid: str, config: RunnableConfig, include_async_node: bool = False) -> str:
    """Get UI Schema by UID."""
    log_tool_call("getUiSchema", {"schema_uid": schema_uid, "include_async_node": include_async_node})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "getUiSchema")
            
        service = PageService(token)
        result = await service.get_ui_schema(schema_uid, include_async_node=include_async_node)
        log_tool_result("getUiSchema", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "getUiSchema")

@tool("getUiSchemaProperties", args_schema=GetUiSchemaPropertiesSchema)
async def get_ui_schema_properties(schema_uid: str, config: RunnableConfig) -> str:
    """Get UI Schema properties tree by UID."""
    log_tool_call("getUiSchemaProperties", {"schema_uid": schema_uid})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "getUiSchemaProperties")

        service = PageService(token)
        result = await service.get_ui_schema_properties(schema_uid)
        log_tool_result("getUiSchemaProperties", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "getUiSchemaProperties")

@tool("updateUiSchema", args_schema=UpdateUiSchemaSchema)
async def update_ui_schema(
    schema_uid: str,
    config: RunnableConfig,
    schema_payload: Optional[Dict[str, Any]] = None,
    schema: Optional[Dict[str, Any]] = None,
) -> str:
    """Update UI Schema content."""
    schema_data = schema if schema is not None else schema_payload
    if not isinstance(schema_data, dict):
        schema_data = {}
    log_tool_call("updateUiSchema", {"schema_uid": schema_uid, "schema": schema_data})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "updateUiSchema")
            
        service = PageService(token)
        result = await service.update_ui_schema(schema_uid, schema_data)
        log_tool_result("updateUiSchema", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "updateUiSchema")

@tool("insertUiSchemaAdjacent", args_schema=InsertUiSchemaAdjacentSchema)
async def insert_ui_schema_adjacent(
    schema_uid: str,
    config: RunnableConfig,
    schema_payload: Optional[Dict[str, Any]] = None,
    schema: Optional[Dict[str, Any]] = None,
    position: str = "beforeEnd",
    wrap: Optional[Dict[str, Any]] = None,
) -> str:
    """Insert a UI schema node adjacent to an existing node."""
    schema_data = schema if schema is not None else schema_payload
    if not isinstance(schema_data, dict):
        schema_data = {}
    log_tool_call(
        "insertUiSchemaAdjacent",
        {"schema_uid": schema_uid, "schema": schema_data, "position": position, "wrap": wrap},
    )
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "insertUiSchemaAdjacent")

        service = PageService(token)
        result = await service.insert_ui_schema_adjacent(
            schema_uid,
            schema_data,
            position=position,
            wrap=wrap,
        )
        log_tool_result("insertUiSchemaAdjacent", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "insertUiSchemaAdjacent")
