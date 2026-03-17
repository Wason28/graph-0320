from typing import Any, Dict, Optional, Union
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from ..services.record_service import RecordService
from ..utils.tool_utils import get_token_from_config, handle_tool_error, log_tool_call, log_tool_result, create_error_response
import json
from pydantic import BaseModel, Field

class CreateRecordSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    values: dict = Field(description="Record data")

class UpdateRecordSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    recordId: Union[str, int] = Field(description="Record ID")
    values: dict = Field(description="Record data to update")

class DeleteRecordSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    filterByTk: Union[str, int] = Field(description="Record ID to delete")

class ListRecordsSchema(BaseModel):
    collectionName: str = Field(description="Collection name")
    values: dict = Field(description="Query parameters (filter, sort, page, pageSize, etc.)")

@tool(args_schema=CreateRecordSchema)
async def create_record(collectionName: str, values: dict, config: RunnableConfig) -> str:
    """Create a new record in a collection."""
    log_tool_call("createRecord", {"collectionName": collectionName, "values": values})
    try:
        token = get_token_from_config(config)
        service = RecordService(collectionName, token)
        result = await service.create_record(values)
        log_tool_result("createRecord", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "createRecord")

@tool(args_schema=UpdateRecordSchema)
async def update_record(collectionName: str, recordId: Union[str, int], values: dict, config: RunnableConfig) -> str:
    """Update a record."""
    log_tool_call("updateRecord", {"collectionName": collectionName, "recordId": recordId, "values": values})
    try:
        token = get_token_from_config(config)
        service = RecordService(collectionName, token)
        result = await service.update_record(recordId, values)
        log_tool_result("updateRecord", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "updateRecord")

@tool(args_schema=DeleteRecordSchema)
async def delete_record(collectionName: str, filterByTk: Union[str, int], config: RunnableConfig) -> str:
    """Delete a record."""
    log_tool_call("deleteRecord", {"collectionName": collectionName, "filterByTk": filterByTk})
    try:
        token = get_token_from_config(config)
        service = RecordService(collectionName, token)
        result = await service.delete_record(filterByTk)
        log_tool_result("deleteRecord", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "deleteRecord")

@tool(args_schema=ListRecordsSchema)
async def list_records(collectionName: str, values: dict, config: RunnableConfig) -> str:
    """List records from a collection."""
    log_tool_call("listRecords", {"collectionName": collectionName, "values": values})
    try:
        token = get_token_from_config(config)
        service = RecordService(collectionName, token)
        # values contains query params directly
        result = await service.list_records(values)
        log_tool_result("listRecords", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "listRecords")
