import json
import os
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from src.graph.tools import project_tools
from src.graph.tools.project_tools import get_current_project, set_current_project


def test_project_tools_env_file_points_to_repo_root():
    expected = Path(__file__).resolve().parents[1] / ".env.local"
    assert project_tools.ENV_FILE_PATH == expected


@pytest.mark.asyncio
async def test_set_current_project_updates_runtime_even_when_env_file_is_missing(monkeypatch):
    monkeypatch.delenv("CURRENT_PROJECT_ID", raising=False)
    monkeypatch.setattr(project_tools, "ENV_FILE_PATH", Path("/tmp/definitely-missing-project-tools.env"))

    with patch("src.graph.tools.project_tools.ProjectService") as MockService:
        service = MockService.return_value
        service.get_by_project_id = AsyncMock(
            return_value={"project_id": "erp_system", "project_name": "ERP管理系统"}
        )

        raw = await set_current_project.ainvoke(
            {"project_id": "erp_system"},
            config={"metadata": {"token": "token"}},
        )

    payload = json.loads(raw)
    assert payload["success"] is True
    assert payload["persisted"] is False
    assert os.getenv("CURRENT_PROJECT_ID") == "erp_system"
    service.get_by_project_id.assert_awaited_once_with("erp_system")


@pytest.mark.asyncio
async def test_get_current_project_prefers_runtime_env_over_stale_metadata(monkeypatch):
    monkeypatch.setenv("CURRENT_PROJECT_ID", "erp_system")

    with patch("src.graph.tools.project_tools.ProjectService") as MockService, patch(
        "src.graph.tools.project_tools.update_env_project_id",
        return_value=True,
    ):
        service = MockService.return_value
        service.get_by_project_id = AsyncMock(
            return_value={
                "project_id": "erp_system",
                "project_name": "ERP管理系统",
                "project_description": "ERP",
            }
        )

        raw = await get_current_project.ainvoke(
            {},
            config={"metadata": {"token": "token", "project_id": "wms_system_v2"}},
        )

    payload = json.loads(raw)
    assert payload["success"] is True
    assert payload["project_id"] == "erp_system"
    service.get_by_project_id.assert_awaited_once_with("erp_system")


@pytest.mark.asyncio
async def test_conversation_like_switch_then_get_current_project_returns_new_project(monkeypatch):
    monkeypatch.delenv("CURRENT_PROJECT_ID", raising=False)
    monkeypatch.setattr(project_tools, "ENV_FILE_PATH", Path("/tmp/definitely-missing-project-tools.env"))

    project_payload = {
        "project_id": "erp_system",
        "project_name": "ERP管理系统",
        "project_description": "ERP",
    }

    with patch("src.graph.tools.project_tools.ProjectService") as MockService:
        service = MockService.return_value
        service.get_by_project_id = AsyncMock(return_value=project_payload)

        switch_raw = await set_current_project.ainvoke(
            {"project_id": "erp_system"},
            config={"metadata": {"token": "token"}},
        )
        current_raw = await get_current_project.ainvoke(
            {},
            config={"metadata": {"token": "token", "project_id": "wms_system_v2"}},
        )

    switch_payload = json.loads(switch_raw)
    current_payload = json.loads(current_raw)

    assert switch_payload["success"] is True
    assert switch_payload["project_id"] == "erp_system"
    assert current_payload["success"] is True
    assert current_payload["project_id"] == "erp_system"
