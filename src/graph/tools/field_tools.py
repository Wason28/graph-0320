from typing import Any, Dict, Optional
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from ..services.field_service import FieldService
from ..utils.tool_utils import get_token_from_config, handle_tool_error, log_tool_call, log_tool_result, create_error_response
import json
from pydantic import BaseModel, Field

DEFAULT_INTERFACE_BY_TYPE = {
    "string": "input",
    "text": "textarea",
    "integer": "number",
    "bigInt": "number",
    "float": "number",
    "double": "number",
    "decimal": "number",
    "boolean": "checkbox",
    "date": "date",
    "datetime": "datetime",
    "datetimeNoTz": "datetime",
    "datetimeTz": "datetime",
    "time": "time",
    "json": "json",
    "password": "password",
    "attachment": "attachment",
    "email": "email",
    "phone": "phone",
    "url": "url",
}

ASSOCIATION_INTERFACE_BY_TYPE = {
    "belongsTo": "m2o",
    "hasMany": "o2m",
    "hasOne": "o2o",
    "belongsToMany": "m2m",
}

class ListFieldsSchema(BaseModel):
    collectionName: str = Field(description="Collection name")

class CreateFieldSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    name: str = Field(description="Field name")
    type: str = Field(description="Field type")
    interface: str = Field(description="Field interface. Required for complete field creation, e.g. input/number/datetime/m2o/o2m/o2o/m2m")
    uiSchema: Optional[Dict[str, Any]] = Field(None, description="UI schema. Recommended to include title, e.g. {'title': '标题'}")
    class Config:
        extra = 'allow'

class UpdateFieldSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    fieldName: str = Field(description="Field name to update")
    # field data...
    class Config:
        extra = 'allow'

class DeleteFieldSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    fieldName: str = Field(description="Field name to delete")

def normalize_field_data(field_data: Dict[str, Any]) -> Dict[str, Any]:
    normalized = dict(field_data)
    if "ui_schema" in normalized and "uiSchema" not in normalized:
        normalized["uiSchema"] = normalized.get("ui_schema")

    field_type = normalized.get("type")
    interface = normalized.get("interface")
    if not interface:
        if field_type in ASSOCIATION_INTERFACE_BY_TYPE:
            normalized["interface"] = ASSOCIATION_INTERFACE_BY_TYPE[field_type]
        else:
            normalized["interface"] = DEFAULT_INTERFACE_BY_TYPE.get(field_type, "input")

    ui_schema = normalized.get("uiSchema")
    if not isinstance(ui_schema, dict):
        ui_schema = {}
    if not ui_schema.get("title"):
        field_name = str(normalized.get("name", "")).strip()
        ui_schema["title"] = field_name or "字段"
    normalized["uiSchema"] = ui_schema
    return normalized


def strip_none_values(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: strip_none_values(item)
            for key, item in value.items()
            if item is not None
        }
    if isinstance(value, list):
        return [strip_none_values(item) for item in value if item is not None]
    return value


def normalize_update_field_data(field_data: Dict[str, Any]) -> Dict[str, Any]:
    normalized = strip_none_values(field_data)

    if "ui_schema" in normalized and "uiSchema" not in normalized:
        normalized["uiSchema"] = normalized.pop("ui_schema")

    field_type = normalized.get("type")
    interface = normalized.get("interface")
    if field_type and not interface:
        if field_type in ASSOCIATION_INTERFACE_BY_TYPE:
            normalized["interface"] = ASSOCIATION_INTERFACE_BY_TYPE[field_type]
        else:
            normalized["interface"] = DEFAULT_INTERFACE_BY_TYPE.get(field_type, "input")

    ui_schema = normalized.get("uiSchema")
    if isinstance(ui_schema, dict):
        normalized["uiSchema"] = strip_none_values(ui_schema)

    return normalized

@tool(args_schema=ListFieldsSchema)
async def list_fields(collectionName: str, config: RunnableConfig) -> str:
    """Get all fields in a collection."""
    log_tool_call("listFields", {"collectionName": collectionName})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "listFields")
            
        service = FieldService(token)
        result = await service.fetch_fields(collectionName)
        log_tool_result("listFields", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "listFields")

@tool(args_schema=CreateFieldSchema)
async def create_field(collectionName: str, config: RunnableConfig, **field_data) -> str:
    """Create a new field in a collection."""
    log_tool_call("createField", {"collectionName": collectionName, "field_data": field_data})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "createField")
            
        service = FieldService(token)
        normalized_data = normalize_field_data(field_data)
        result = await service.create_field(collectionName, normalized_data)
        log_tool_result("createField", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "createField")

@tool(args_schema=UpdateFieldSchema)
async def update_field(collectionName: str, fieldName: str, config: RunnableConfig, **field_data) -> str:
    """Update a field in a collection."""
    log_tool_call("updateField", {"collectionName": collectionName, "fieldName": fieldName, "field_data": field_data})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "updateField")
            
        service = FieldService(token)
        normalized_data = normalize_update_field_data(field_data)
        result = await service.update_field(collectionName, fieldName, normalized_data)
        log_tool_result("updateField", result)
        return json.dumps({"result": result})
    except Exception as e:
        return handle_tool_error(e, "updateField")

@tool(args_schema=DeleteFieldSchema)
async def delete_field(collectionName: str, fieldName: str, config: RunnableConfig) -> str:
    """Delete a field from a collection."""
    log_tool_call("deleteField", {"collectionName": collectionName, "fieldName": fieldName})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "deleteField")
            
        service = FieldService(token)
        result = await service.delete_field(collectionName, fieldName)
        log_tool_result("deleteField", result)
        return json.dumps({"result": result})
    except Exception as e:
        return handle_tool_error(e, "deleteField")
