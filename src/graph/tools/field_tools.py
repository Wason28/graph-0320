from typing import Any, Dict, Optional
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from ..services.field_service import FieldService
from ..utils.tool_utils import get_token_from_config, handle_tool_error, log_tool_call, log_tool_result, create_error_response
import json
import httpx
from pydantic import BaseModel, ConfigDict, Field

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
    "url": "url",
}

UNSUPPORTED_TYPE_ALIASES = {
    "email": {"type": "string", "interface": "input"},
    "phone": {"type": "string", "interface": "input"},
}

ASSOCIATION_INTERFACE_BY_TYPE = {
    "belongsTo": "m2o",
    "hasMany": "o2m",
    "hasOne": "o2o",
    "belongsToMany": "m2m",
}

class ListFieldsSchema(BaseModel):
    collectionName: str = Field(description="Collection name")

class GetFieldSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    fieldName: str = Field(description="Field name")

class CreateFieldSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    name: str = Field(description="Field name")
    type: str = Field(description="Field type")
    interface: str = Field(description="Field interface. Required for complete field creation, e.g. input/number/datetime/m2o/o2m/o2o/m2m")
    uiSchema: Optional[Dict[str, Any]] = Field(None, description="UI schema. Recommended to include title, e.g. {'title': '标题'}")
    model_config = ConfigDict(extra="allow")

class UpdateFieldSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    fieldName: str = Field(description="Field name to update")
    # field data...
    model_config = ConfigDict(extra="allow")

class DeleteFieldSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    fieldName: str = Field(description="Field name to delete")


def extract_error_message(error: Exception) -> str:
    if isinstance(error, httpx.HTTPStatusError):
        try:
            error_data = error.response.json()
            if "errors" in error_data and len(error_data["errors"]) > 0:
                return error_data["errors"][0].get("message", str(error))
        except Exception:
            pass
    return str(error)


def is_already_exists_error(error: Exception) -> bool:
    error_msg = extract_error_message(error).lower()
    return "already exists" in error_msg or "已存在" in error_msg


def is_transaction_aborted_error(error: Exception) -> bool:
    error_msg = extract_error_message(error).lower()
    return "current transaction is aborted" in error_msg or "transaction is aborted" in error_msg


def find_field_by_name(fields: list[dict[str, Any]], field_name: str) -> Optional[dict[str, Any]]:
    for field in fields:
        if isinstance(field, dict) and field.get("name") == field_name:
            return field
    return None


def build_existing_field_result(collection_name: str, field_name: str, existing_field: dict[str, Any], *, source: str) -> dict[str, Any]:
    return {
        "success": True,
        "warning": f"Field '{field_name}' already exists, skipped creation",
        "message": f"Field '{field_name}' already exists in '{collection_name}', no need to create again",
        "collectionName": collection_name,
        "name": field_name,
        "alreadyExists": True,
        "verified": True,
        "source": source,
        "field": existing_field,
    }

def normalize_field_data(field_data: Dict[str, Any]) -> Dict[str, Any]:
    normalized = dict(field_data)
    if "ui_schema" in normalized and "uiSchema" not in normalized:
        normalized["uiSchema"] = normalized.get("ui_schema")

    field_type = normalized.get("type")
    alias = UNSUPPORTED_TYPE_ALIASES.get(field_type)
    if alias:
        normalized["type"] = alias["type"]
        if not normalized.get("interface") or normalized.get("interface") == field_type:
            normalized["interface"] = alias["interface"]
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
    alias = UNSUPPORTED_TYPE_ALIASES.get(field_type)
    if alias:
        normalized["type"] = alias["type"]
        if not normalized.get("interface") or normalized.get("interface") == field_type:
            normalized["interface"] = alias["interface"]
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

@tool("listFields", args_schema=ListFieldsSchema)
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

@tool("getField", args_schema=GetFieldSchema)
async def get_field(collectionName: str, fieldName: str, config: RunnableConfig) -> str:
    """Get a single field definition from a collection."""
    log_tool_call("getField", {"collectionName": collectionName, "fieldName": fieldName})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "getField")

        service = FieldService(token)
        result = await service.get_field(collectionName, fieldName)
        log_tool_result("getField", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "getField")

@tool("createField", args_schema=CreateFieldSchema)
async def create_field(collectionName: str, config: RunnableConfig, **field_data) -> str:
    """Create a new field in a collection."""
    log_tool_call("createField", {"collectionName": collectionName, "field_data": field_data})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "createField")
            
        normalized_data = normalize_field_data(field_data)
        field_name = str(normalized_data.get("name", "")).strip()
        service = FieldService(token)

        if field_name:
            try:
                existing_fields = await service.fetch_fields(collectionName)
            except Exception:
                existing_fields = []
            existing_field = find_field_by_name(existing_fields, field_name)
            if existing_field is not None:
                result = build_existing_field_result(
                    collectionName,
                    field_name,
                    existing_field,
                    source="preflight_listFields",
                )
                log_tool_result("createField", result)
                return json.dumps(result, ensure_ascii=False)

        result = await service.create_field(collectionName, normalized_data)
        log_tool_result("createField", result)
        return json.dumps(result)
    except httpx.HTTPStatusError as e:
        normalized_data = normalize_field_data(field_data)
        field_name = str(normalized_data.get("name", "")).strip()
        if is_already_exists_error(e) and field_name:
            try:
                existing_fields = await FieldService(token).fetch_fields(collectionName)
            except Exception:
                existing_fields = []

            existing_field = find_field_by_name(existing_fields, field_name)
            if existing_field is not None:
                result = build_existing_field_result(
                    collectionName,
                    field_name,
                    existing_field,
                    source="post_error_listFields",
                )
                log_tool_result("createField", result)
                return json.dumps(result, ensure_ascii=False)
            payload = {
                "error": (
                    f"Field '{field_name}' could not be created because the database column already exists, "
                    "but listFields could not verify matching field metadata."
                ),
                "operation": "createField",
                "status_code": e.response.status_code,
                "metadataDrift": True,
                "hint": (
                    "Stop further createField calls for this collection. Run listFields, then repair the drift "
                    "with updateField or manual metadata recovery before retrying."
                ),
                "collectionName": collectionName,
                "name": field_name,
            }
            return json.dumps(payload, ensure_ascii=False)
        if is_transaction_aborted_error(e):
            payload = {
                "error": extract_error_message(e),
                "operation": "createField",
                "status_code": e.response.status_code,
                "transactionAborted": True,
                "hint": (
                    "A previous schema mutation in the same batch failed and aborted the database transaction. "
                    "Stop issuing more createField calls for this collection and restart from listFields verification."
                ),
                "collectionName": collectionName,
                "name": field_name,
            }
            return json.dumps(payload, ensure_ascii=False)
        return handle_tool_error(e, "createField")
    except Exception as e:
        return handle_tool_error(e, "createField")

@tool("updateField", args_schema=UpdateFieldSchema)
async def update_field(collectionName: str, fieldName: str, config: RunnableConfig, **field_data) -> str:
    """Update a field in a collection."""
    log_tool_call("updateField", {"collectionName": collectionName, "fieldName": fieldName, "field_data": field_data})
    try:
        token = get_token_from_config(config)
        if not token:
            return create_error_response("Token not found", "updateField")
            
        service = FieldService(token)
        normalized_data = normalize_update_field_data(field_data)
        before = await service.get_field(collectionName, fieldName)
        result = await service.update_field(collectionName, fieldName, normalized_data)
        after = await service.get_field(collectionName, fieldName)
        log_tool_result("updateField", result)
        return json.dumps(
            {
                "result": result,
                "before": before,
                "after": after,
                "expectedChanges": normalized_data,
            },
            ensure_ascii=False,
        )
    except Exception as e:
        return handle_tool_error(e, "updateField")

@tool("deleteField", args_schema=DeleteFieldSchema)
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
