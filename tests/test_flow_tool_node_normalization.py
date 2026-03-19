import json
from unittest.mock import AsyncMock, patch

import pytest

from src.graph.tools.flow_tools import create_node


@pytest.mark.asyncio
async def test_create_node_normalizes_manual_node_defaults_from_nocobase():
    with patch("src.graph.tools.flow_tools.FlowService") as MockService:
        service = MockService.return_value
        service.create_node = AsyncMock(return_value={"id": 301})

        raw = await create_node.ainvoke(
            {
                "flowId": 9,
                "values": {
                    "key": "manual_review",
                    "type": "manual",
                    "title": "Manual review",
                    "upstreamId": 1001,
                    "config": {"assignees": [1, 2]},
                },
            },
            config={"metadata": {"token": "token"}},
        )

    payload = json.loads(raw)
    assert payload["id"] == 301
    service.create_node.assert_awaited_once_with(
        9,
        {
            "key": "manual_review",
            "type": "manual",
            "title": "Manual review",
            "upstreamId": 1001,
            "config": {
                "assignees": [1, 2],
                "schema": None,
                "forms": {},
                "mode": 1,
            },
        },
    )
