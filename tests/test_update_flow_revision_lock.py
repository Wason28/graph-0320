import json
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from src.graph.tools.flow_tools import update_flow


@pytest.mark.asyncio
async def test_update_flow_returns_structured_revision_lock_response():
    request = httpx.Request(
        "POST",
        "http://example.test/api/workflows:update?filterByTk=1",
    )
    response = httpx.Response(
        400,
        request=request,
        json={"errors": [{"message": "config of executed workflow can not be updated"}]},
    )
    error = httpx.HTTPStatusError("bad request", request=request, response=response)

    with patch("src.graph.tools.flow_tools.FlowService") as MockService:
        service = MockService.return_value
        service.update_flow = AsyncMock(side_effect=error)

        raw = await update_flow.ainvoke(
            {
                "flowId": 1,
                "values": {
                    "title": "demo",
                    "type": "schedule",
                    "config": {"repeat": "0 0 2 * * *"},
                    "enabled": True,
                },
            },
            config={"metadata": {"token": "token"}},
        )

    payload = json.loads(raw)
    assert payload["success"] is False
    assert payload["reason"] == "executed_workflow_revision_locked"
    assert payload["retryable"] is False
    assert payload["nextAction"] == "create_or_switch_revision"
    assert payload["response_body"] == {
        "errors": [{"message": "config of executed workflow can not be updated"}]
    }
