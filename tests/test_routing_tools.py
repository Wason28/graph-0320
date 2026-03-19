import json
from unittest.mock import AsyncMock, patch

import pytest

from src.graph.tools.routing_tools import call_data_flow_manager, call_data_structure_manager


@pytest.mark.asyncio
async def test_call_data_structure_manager_uses_structure_label_in_failed_result():
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "Add picking task fields",
                "role": "data_structure",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value={"project_id": "proj_1", "collections": [{"name": "pick_tasks", "fields": []}]}),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
        patch(
            "src.graph.tools.routing_tools.invoke_data_structure",
            AsyncMock(
                return_value={
                    "taskIds": ["todo-1"],
                    "success": False,
                    "result": "Fields were partially created.",
                    "error": "duplicate column detected",
                    "verification": {"performed": True, "status": "partial", "checks": [], "targets": []},
                }
            ),
        ),
    ):
        raw_response = await call_data_structure_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)
    assert response["results"][0]["result"].startswith("Data structure task did not complete successfully.")
    assert "verification=partial" in response["results"][0]["result"]


@pytest.mark.asyncio
async def test_call_data_flow_manager_uses_flow_label_in_failed_result():
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "Create stock log backfill workflow after outbound",
                "role": "data_flow",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value={"project_id": "proj_1", "collections": [{"name": "stock_logs", "fields": []}]}),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
        patch(
            "src.graph.tools.routing_tools.invoke_data_flow",
            AsyncMock(
                return_value={
                    "taskIds": ["todo-1"],
                    "success": False,
                    "result": "Workflow was created but verification failed.",
                    "error": "workflow verification failed",
                    "verification": {"performed": True, "status": "failed", "checks": [], "targets": []},
                }
            ),
        ),
    ):
        raw_response = await call_data_flow_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)
    assert response["results"][0]["result"].startswith("Data flow task did not complete successfully.")
    assert "verification=failed" in response["results"][0]["result"]


@pytest.mark.asyncio
async def test_call_data_structure_manager_marks_partial_verification_as_unsuccessful():
    todo_list = {
        "items": [
            {
                "id": "todo-1",
                "content": "Repair relation targets",
                "role": "data_structure",
                "status": "pending",
            }
        ]
    }
    runtime_config = {
        "configurable": {"thread_id": "test-thread"},
        "metadata": {"token": "test-token"},
    }

    with (
        patch(
            "src.graph.tools.routing_tools.build_context_with_collections",
            AsyncMock(return_value={"project_id": "proj_1", "collections": [{"name": "employees", "fields": []}]}),
        ),
        patch("src.graph.tools.routing_tools.load_todolist", return_value=todo_list),
        patch(
            "src.graph.tools.routing_tools.invoke_data_structure",
            AsyncMock(
                return_value={
                    "taskIds": ["todo-1"],
                    "success": True,
                    "result": "Relation fields were updated.",
                    "error": None,
                    "verification": {"performed": True, "status": "partial", "checks": [], "targets": []},
                }
            ),
        ),
    ):
        raw_response = await call_data_structure_manager.ainvoke(
            {
                "todoIds": ["todo-1"],
                "context": {"project_id": "proj_1"},
            },
            config=runtime_config,
        )

    response = json.loads(raw_response)
    assert response["success"] is False
    assert response["results"][0]["success"] is False
    assert response["results"][0]["error"] == "Deterministic verification partial after manager execution"
