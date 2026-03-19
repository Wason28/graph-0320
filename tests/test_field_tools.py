import json
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from src.graph.tools.field_tools import create_field, normalize_field_data, normalize_update_field_data


def test_normalize_update_field_data_strips_none_values():
    normalized = normalize_update_field_data(
        {
            "type": None,
            "interface": None,
            "description": "Employee ID",
            "ui_schema": {
                "title": "Employee ID",
                "description": None,
            },
            "options": {
                "required": True,
                "default": None,
            },
        }
    )

    assert "type" not in normalized
    assert "interface" not in normalized
    assert normalized["description"] == "Employee ID"
    assert normalized["uiSchema"] == {"title": "Employee ID"}
    assert normalized["options"] == {"required": True}


def test_normalize_update_field_data_derives_interface_when_type_present():
    normalized = normalize_update_field_data(
        {
            "type": "string",
            "uiSchema": {"title": "Employee ID"},
        }
    )

    assert normalized["type"] == "string"
    assert normalized["interface"] == "input"


def test_normalize_field_data_maps_email_and_phone_to_supported_string_fields():
    email_field = normalize_field_data(
        {
            "name": "contact_email",
            "type": "email",
            "interface": "email",
        }
    )
    phone_field = normalize_field_data(
        {
            "name": "contact_phone",
            "type": "phone",
            "interface": "phone",
        }
    )

    assert email_field["type"] == "string"
    assert email_field["interface"] == "input"
    assert phone_field["type"] == "string"
    assert phone_field["interface"] == "input"


def test_normalize_update_field_data_maps_email_and_phone_to_supported_string_fields():
    email_field = normalize_update_field_data(
        {
            "type": "email",
            "interface": "email",
            "uiSchema": {"title": "Email"},
        }
    )
    phone_field = normalize_update_field_data(
        {
            "type": "phone",
            "interface": "phone",
            "uiSchema": {"title": "Phone"},
        }
    )

    assert email_field["type"] == "string"
    assert email_field["interface"] == "input"
    assert phone_field["type"] == "string"
    assert phone_field["interface"] == "input"


@pytest.mark.asyncio
async def test_create_field_treats_duplicate_column_error_as_idempotent_success():
    request = httpx.Request(
        "POST",
        "http://example.test/api/collections/proj_1_rooms/fields:create",
    )
    response = httpx.Response(
        500,
        request=request,
        json={"errors": [{"message": "column \"status\" of relation \"proj_1_rooms\" already exists"}]},
    )
    error = httpx.HTTPStatusError("duplicate column", request=request, response=response)

    with patch(
        "src.graph.tools.field_tools.FieldService.create_field",
        AsyncMock(side_effect=error),
    ), patch(
        "src.graph.tools.field_tools.FieldService.fetch_fields",
        AsyncMock(return_value=[{"name": "status", "interface": "select"}]),
    ):
        raw = await create_field.ainvoke(
            {
                "collectionName": "proj_1_rooms",
                "name": "status",
                "type": "string",
                "interface": "input",
            },
            config={"metadata": {"token": "test-token"}},
        )

    payload = json.loads(raw)
    assert payload["success"] is True
    assert payload["alreadyExists"] is True
    assert payload["verified"] is True
    assert payload["name"] == "status"


@pytest.mark.asyncio
async def test_create_field_skips_creation_when_field_already_exists_in_preflight_metadata():
    with patch(
        "src.graph.tools.field_tools.FieldService.fetch_fields",
        AsyncMock(return_value=[{"name": "status", "interface": "select"}]),
    ) as mock_fetch_fields, patch(
        "src.graph.tools.field_tools.FieldService.create_field",
        AsyncMock(),
    ) as mock_create_field:
        raw = await create_field.ainvoke(
            {
                "collectionName": "proj_1_rooms",
                "name": "status",
                "type": "string",
                "interface": "input",
            },
            config={"metadata": {"token": "test-token"}},
        )

    payload = json.loads(raw)
    mock_fetch_fields.assert_awaited_once_with("proj_1_rooms")
    mock_create_field.assert_not_awaited()
    assert payload["success"] is True
    assert payload["alreadyExists"] is True
    assert payload["source"] == "preflight_listFields"


@pytest.mark.asyncio
async def test_create_field_still_returns_error_when_duplicate_column_cannot_be_verified():
    request = httpx.Request(
        "POST",
        "http://example.test/api/collections/proj_1_rooms/fields:create",
    )
    response = httpx.Response(
        500,
        request=request,
        json={"errors": [{"message": "column \"status\" of relation \"proj_1_rooms\" already exists"}]},
    )
    error = httpx.HTTPStatusError("duplicate column", request=request, response=response)

    with patch(
        "src.graph.tools.field_tools.FieldService.create_field",
        AsyncMock(side_effect=error),
    ), patch(
        "src.graph.tools.field_tools.FieldService.fetch_fields",
        AsyncMock(return_value=[{"name": "room_no"}]),
    ):
        raw = await create_field.ainvoke(
            {
                "collectionName": "proj_1_rooms",
                "name": "status",
                "type": "string",
                "interface": "input",
            },
            config={"metadata": {"token": "test-token"}},
        )

    payload = json.loads(raw)
    assert payload["operation"] == "createField"
    assert payload["status_code"] == 500
    assert payload["metadataDrift"] is True
    assert "Stop further createField calls" in payload["hint"]


@pytest.mark.asyncio
async def test_create_field_returns_stop_signal_when_transaction_is_aborted():
    request = httpx.Request(
        "POST",
        "http://example.test/api/collections/proj_1_rooms/fields:create",
    )
    response = httpx.Response(
        500,
        request=request,
        json={"errors": [{"message": "current transaction is aborted, commands ignored until end of transaction block"}]},
    )
    error = httpx.HTTPStatusError("transaction aborted", request=request, response=response)

    with patch(
        "src.graph.tools.field_tools.FieldService.fetch_fields",
        AsyncMock(return_value=[]),
    ), patch(
        "src.graph.tools.field_tools.FieldService.create_field",
        AsyncMock(side_effect=error),
    ):
        raw = await create_field.ainvoke(
            {
                "collectionName": "proj_1_rooms",
                "name": "priority",
                "type": "integer",
                "interface": "number",
            },
            config={"metadata": {"token": "test-token"}},
        )

    payload = json.loads(raw)
    assert payload["operation"] == "createField"
    assert payload["status_code"] == 500
    assert payload["transactionAborted"] is True
    assert "stop issuing more createfield calls" in payload["hint"].lower()
