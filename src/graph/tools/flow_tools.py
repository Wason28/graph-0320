from typing import Any, Dict, Optional, List, Union
import httpx
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from ..services.flow_service import FlowService
from ..utils.tool_utils import get_token_from_config, handle_tool_error, log_tool_call, log_tool_result, create_error_response
import json
from pydantic import BaseModel, Field
from copy import deepcopy

class CreateFlowSchema(BaseModel):
    values: Dict[str, Any] = Field(description="Flow creation parameters, must include 'title' for flow name")
    projectId: str = Field(description="Project ID (REQUIRED). Flow key will be automatically prefixed with projectId_")

class UpdateFlowSchema(BaseModel):
    flowId: int = Field(description="Flow ID")
    values: Dict[str, Any] = Field(description="Flow update parameters")

class GetFlowSchema(BaseModel):
    flowId: int = Field(description="Flow ID")

class CreateNodeSchema(BaseModel):
    flowId: int = Field(description="Flow ID")
    values: Dict[str, Any] = Field(description="Node creation parameters")

class UpdateNodeSchema(BaseModel):
    flowId: int = Field(description="Flow ID")
    nodeId: int = Field(description="Node ID")
    values: Dict[str, Any] = Field(description="Node update parameters")

class DeleteNodeSchema(BaseModel):
    flowId: int = Field(description="Flow ID")
    nodeId: int = Field(description="Node ID")

class ExecuteFlowSchema(BaseModel):
    flowId: int = Field(description="Flow ID")
    context: Optional[Union[Dict[str, Any], str]] = Field(None, description="Execution context data (can be dict or JSON string)")
    autoRevision: Optional[bool] = Field(
        None,
        description="Whether to auto-create a new revision after the first manual execution, matching NocoBase workflows:execute",
    )

class GetFlowExecutionsSchema(BaseModel):
    flowId: int = Field(description="Flow ID")
    limit: Optional[int] = Field(10, description="Limit")
    offset: Optional[int] = Field(0, description="Offset")

class ListFlowsSchema(BaseModel):
    projectId: str = Field(description="Project ID to filter flows")
    page: Optional[int] = Field(1, description="Page number")
    pageSize: Optional[int] = Field(50, description="Page size")

class DeleteFlowSchema(BaseModel):
    flowId: int = Field(description="Flow ID")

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

def normalize_flow_values(values: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(values)
    flow_type = normalized.get("type")
    config = normalized.get("config")
    if not isinstance(config, dict):
        config = {}
    if flow_type == "collection":
        mode = config.get("mode")
        if mode is None:
            mode = 1
        config["mode"] = mode
        if "appends" not in config or not isinstance(config.get("appends"), list):
            config["appends"] = []
        if "condition" not in config or not isinstance(config.get("condition"), dict):
            config["condition"] = {}
        if mode in (2, 3) and ("changed" not in config or not isinstance(config.get("changed"), list)):
            config["changed"] = []
    elif flow_type == "schedule":
        mode = config.get("mode")
        if mode is None:
            mode = 0
        config["mode"] = mode
        if "limit" not in config:
            config["limit"] = None
        if "endsOn" not in config:
            config["endsOn"] = None
    elif flow_type == "action":
        if "global" not in config:
            config["global"] = True
        if "actions" not in config or not isinstance(config.get("actions"), list):
            config["actions"] = ["create", "update"]
        if "appends" not in config or not isinstance(config.get("appends"), list):
            config["appends"] = []
    normalized["config"] = config
    return normalized

def normalize_basic_calculations(calculation: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(calculation) if isinstance(calculation, dict) else {}
    group = normalized.get("group")
    if not isinstance(group, dict):
        group = {"type": "and", "calculations": []}
    calculations = group.get("calculations")
    if not isinstance(calculations, list):
        calculations = []
    transformed = []
    for item in calculations:
        if not isinstance(item, dict):
            continue
        calculator = item.get("calculator") or item.get("operator")
        operands = item.get("operands")
        if not isinstance(operands, list):
            left = item.get("value1")
            right = item.get("value2")
            if left is not None or right is not None:
                operands = [left, right]
            else:
                operands = []
        if calculator:
            transformed.append(
                {
                    "calculator": calculator,
                    "operands": operands[:2] if len(operands) >= 2 else operands + [None] * (2 - len(operands)),
                }
            )
    group["calculations"] = transformed
    if group.get("type") not in ("and", "or"):
        group["type"] = "and"
    normalized["group"] = group
    return normalized

def normalize_create_node(config: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(config) if isinstance(config, dict) else {}
    if "usingAssignFormSchema" not in normalized:
        normalized["usingAssignFormSchema"] = False
    params = normalized.get("params")
    if not isinstance(params, dict):
        params = {}
    if "values" not in params or not isinstance(params.get("values"), dict):
        params["values"] = {}
    if "appends" not in params or not isinstance(params.get("appends"), list):
        params["appends"] = []
    normalized["params"] = params
    if normalized.get("usingAssignFormSchema") and "assignFormSchema" not in normalized:
        normalized["assignFormSchema"] = {}
    return normalized

def normalize_update_node(config: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(config) if isinstance(config, dict) else {}
    if "usingAssignFormSchema" not in normalized:
        normalized["usingAssignFormSchema"] = False
    params = normalized.get("params")
    if not isinstance(params, dict):
        params = {}
    if "filter" not in params or not isinstance(params.get("filter"), dict):
        params["filter"] = {}
    if "values" not in params or not isinstance(params.get("values"), dict):
        params["values"] = {}
    if "individualHooks" not in params:
        params["individualHooks"] = False
    normalized["params"] = params
    if normalized.get("usingAssignFormSchema") and "assignFormSchema" not in normalized:
        normalized["assignFormSchema"] = {}
    return normalized

def normalize_destroy_node(config: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(config) if isinstance(config, dict) else {}
    params = normalized.get("params")
    if not isinstance(params, dict):
        params = {}
    if "filter" not in params or not isinstance(params.get("filter"), dict):
        params["filter"] = {}
    normalized["params"] = params
    return normalized

def normalize_query_node(config: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(config) if isinstance(config, dict) else {}
    if "multiple" not in normalized:
        normalized["multiple"] = False
    if "failOnEmpty" not in normalized:
        normalized["failOnEmpty"] = False
    params = normalized.get("params")
    if not isinstance(params, dict):
        params = {}
    if "filter" not in params or not isinstance(params.get("filter"), dict):
        params["filter"] = {}
    if "sort" not in params or not isinstance(params.get("sort"), list):
        params["sort"] = []
    if "page" not in params:
        params["page"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    if "appends" not in params or not isinstance(params.get("appends"), list):
        params["appends"] = []
    normalized["params"] = params
    return normalized

def normalize_output_node(config: Dict[str, Any], values: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(config) if isinstance(config, dict) else {}
    if "value" not in normalized and "value" in values:
        normalized["value"] = deepcopy(values["value"])
    return normalized


def normalize_manual_node(config: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(config) if isinstance(config, dict) else {}
    assignees = normalized.get("assignees")
    if not isinstance(assignees, list):
        assignees = []
    normalized["assignees"] = assignees
    if "schema" not in normalized:
        normalized["schema"] = None
    forms = normalized.get("forms")
    if not isinstance(forms, dict):
        forms = {}
    normalized["forms"] = forms
    if len(assignees) > 1 and "mode" not in normalized:
        normalized["mode"] = 1
    return normalized

def normalize_node_values(values: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(values)
    node_type = normalized.get("type")
    config = normalized.get("config")
    if not isinstance(config, dict):
        config = {}
    if node_type == "create":
        config = normalize_create_node(config)
    elif node_type == "update":
        config = normalize_update_node(config)
    elif node_type == "destroy":
        config = normalize_destroy_node(config)
    elif node_type == "query":
        config = normalize_query_node(config)
    elif node_type == "output":
        config = normalize_output_node(config, normalized)
        normalized.pop("value", None)
    elif node_type == "manual":
        config = normalize_manual_node(config)
    elif node_type == "condition":
        if "rejectOnFalse" not in config:
            config["rejectOnFalse"] = False
        engine = config.get("engine")
        if not engine:
            engine = "basic"
            config["engine"] = engine
        if engine == "basic":
            config["calculation"] = normalize_basic_calculations(config.get("calculation"))
    normalized["config"] = config
    return normalized

@tool(args_schema=CreateFlowSchema)
async def create_flow(values: Dict[str, Any], projectId: str, config: RunnableConfig) -> str:
    """Create a new workflow. The flow key will be automatically prefixed with projectId_ for proper organization.
    
    IMPORTANT: projectId is REQUIRED. Always provide the project ID when creating a flow.
    
    Example:
    - projectId: "U7z6dgtTW2B5vTgxsf3me"
    - values: {"title": "用户注册流程", "enabled": true, "type": "collection", "config": {...}}
    - Result: Flow key will be "U7z6dgtTW2B5vTgxsf3me_user_register_flow"
    
    Note: 'enabled' defaults to false if not provided.
    """
    log_tool_call("createFlow", {"values": values, "projectId": projectId})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "createFlow")
            
        normalized_values = normalize_flow_values(values)
        service = FlowService(token)
        result = await service.create_flow(normalized_values, project_id=projectId)
        
        actual_key = (
            result.get("key")
            or normalized_values.get("key")
            or projectId
        )
        
        response = {
            "success": True,
            "flowId": result.get("id"),
            "flowKey": actual_key,
            "projectId": projectId,
            "message": f"Flow created successfully for project '{projectId}'",
            "normalizedValues": normalized_values,
            **result
        }
        log_tool_result("createFlow", response)
        return json.dumps(response)
    except Exception as e:
        return handle_tool_error(e, "createFlow")

@tool(args_schema=UpdateFlowSchema)
async def update_flow(flowId: int, values: Dict[str, Any], config: RunnableConfig) -> str:
    """Update an existing workflow."""
    log_tool_call("updateFlow", {"flowId": flowId, "values": values})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "updateFlow")
            
        normalized_values = normalize_flow_values(values)
        service = FlowService(token)
        result = await service.update_flow(flowId, normalized_values)
        log_tool_result("updateFlow", result)
        return json.dumps(result)
    except httpx.HTTPStatusError as e:
        response_body: Any = None
        try:
            response_body = e.response.json()
        except Exception:
            response_body = e.response.text or None

        errors = response_body.get("errors", []) if isinstance(response_body, dict) else []
        is_revision_locked = any(
            isinstance(item, dict) and item.get("message") == "config of executed workflow can not be updated"
            for item in errors
        )
        if is_revision_locked:
            payload = {
                "success": False,
                "operation": "updateFlow",
                "flowId": flowId,
                "status_code": e.response.status_code,
                "reason": "executed_workflow_revision_locked",
                "retryable": False,
                "message": (
                    "The workflow has already executed, so NocoBase does not allow updating "
                    "the current workflow revision config."
                ),
                "nextAction": "create_or_switch_revision",
                "response_body": response_body,
                "normalizedValues": normalized_values,
            }
            log_tool_result("updateFlow", payload)
            return json.dumps(payload, ensure_ascii=False)
        return handle_tool_error(e, "updateFlow")
    except Exception as e:
        return handle_tool_error(e, "updateFlow")

@tool(args_schema=GetFlowSchema)
async def get_flow(flowId: int, config: RunnableConfig) -> str:
    """Get workflow details."""
    log_tool_call("getFlow", {"flowId": flowId})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "getFlow")
            
        service = FlowService(token)
        result = await service.get_flow(flowId)
        log_tool_result("getFlow", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "getFlow")

@tool(args_schema=CreateNodeSchema)
async def create_node(flowId: int, values: Dict[str, Any], config: RunnableConfig) -> str:
    """Create a new node in a workflow."""
    log_tool_call("createNode", {"flowId": flowId, "values": values})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "createNode")
            
        normalized_values = normalize_node_values(values)
        service = FlowService(token)
        result = await service.create_node(flowId, normalized_values)
        response: Dict[str, Any] = {
            **result,
            "normalizedValues": normalized_values,
        }
        if normalized_values.get("type") == "condition" and not normalized_values.get("config", {}).get("rejectOnFalse"):
            response["nextSteps"] = [
                "Create downstream node for YES branch with branchIndex=1 and upstreamId=<conditionNodeId>",
                "Create downstream node for NO branch with branchIndex=0 and upstreamId=<conditionNodeId>",
                "Ensure each branch has at least one executable node",
            ]
        log_tool_result("createNode", response)
        return json.dumps(response)
    except Exception as e:
        return handle_tool_error(e, "createNode")

@tool(args_schema=UpdateNodeSchema)
async def update_node(flowId: int, nodeId: int, values: Dict[str, Any], config: RunnableConfig) -> str:
    """Update a node in a workflow."""
    log_tool_call("updateNode", {"flowId": flowId, "nodeId": nodeId, "values": values})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "updateNode")
            
        normalized_values = normalize_node_values(values)
        service = FlowService(token)
        result = await service.update_node(flowId, nodeId, normalized_values)
        log_tool_result("updateNode", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "updateNode")

@tool(args_schema=DeleteNodeSchema)
async def delete_node(flowId: int, nodeId: int, config: RunnableConfig) -> str:
    """Delete a node from a workflow."""
    log_tool_call("deleteNode", {"flowId": flowId, "nodeId": nodeId})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "deleteNode")
            
        service = FlowService(token)
        await service.delete_node(flowId, nodeId)
        result = {"success": True, "message": f"Node {nodeId} deleted successfully"}
        log_tool_result("deleteNode", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "deleteNode")

@tool("executeFlow", args_schema=ExecuteFlowSchema)
async def execute_flow(
    flowId: int,
    config: RunnableConfig,
    context: Optional[Union[Dict[str, Any], str]] = None,
    autoRevision: Optional[bool] = None,
) -> str:
    """Manually trigger a workflow execution."""
    log_tool_call("executeFlow", {"flowId": flowId, "context": context, "autoRevision": autoRevision})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "executeFlow")
        
        context_dict = parse_context(context)
            
        service = FlowService(token)
        flow_details = await service.get_flow(flowId)
        flow_payload = flow_details.get("data") if isinstance(flow_details, dict) and isinstance(flow_details.get("data"), dict) else flow_details
        flow_type = flow_payload.get("type") if isinstance(flow_payload, dict) else None
        if flow_type == "collection":
            result = {
                "success": False,
                "operation": "executeFlow",
                "flowId": flowId,
                "reason": "manual_execution_not_supported_for_collection_workflow",
                "message": "Collection workflows cannot be triggered through executeFlow.",
                "hint": (
                    "This workflow listens for collection events such as create/update/destroy. "
                    "Trigger the underlying record change that matches the workflow config instead."
                ),
                "flowType": flow_type,
                "enabled": flow_payload.get("enabled"),
                "collection": flow_payload.get("config", {}).get("collection") if isinstance(flow_payload.get("config"), dict) else None,
            }
            log_tool_result("executeFlow", result)
            return json.dumps(result, ensure_ascii=False)
        result = await service.execute_flow(flowId, context_dict, autoRevision)
        log_tool_result("executeFlow", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "executeFlow")

@tool("getFlowExecutions", args_schema=GetFlowExecutionsSchema)
async def get_flow_executions(flowId: int, config: RunnableConfig, limit: int = 10, offset: int = 0) -> str:
    """Get workflow execution history."""
    log_tool_call("getFlowExecutions", {"flowId": flowId, "limit": limit, "offset": offset})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "getFlowExecutions")
            
        service = FlowService(token)
        result = await service.get_flow_executions(flowId, limit, offset)
        log_tool_result("getFlowExecutions", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "getFlowExecutions")

@tool(args_schema=ListFlowsSchema)
async def list_flows(projectId: str, config: RunnableConfig, page: int = 1, pageSize: int = 50) -> str:
    """Get all workflows for a project. Flows are filtered by projectId_ prefix in key field."""
    log_tool_call("listFlows", {"projectId": projectId, "page": page, "pageSize": pageSize})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "listFlows")
            
        service = FlowService(token)
        result = await service.get_flows(projectId, page, pageSize)
        log_tool_result("listFlows", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "listFlows")

@tool(args_schema=DeleteFlowSchema)
async def delete_flow(flowId: int, config: RunnableConfig) -> str:
    """Delete a workflow."""
    log_tool_call("deleteFlow", {"flowId": flowId})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "deleteFlow")
            
        service = FlowService(token)
        await service.delete_flow(flowId)
        result = {"success": True, "message": f"Flow {flowId} deleted successfully"}
        log_tool_result("deleteFlow", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "deleteFlow")
