import json
from unittest.mock import AsyncMock, patch

import pytest

from src.graph.tools.flow_tools import create_node, update_node


@pytest.mark.asyncio
async def test_create_node_moves_output_value_into_config():
    with patch("src.graph.tools.flow_tools.FlowService") as MockService:
        service = MockService.return_value
        service.create_node = AsyncMock(return_value={"id": 101})

        raw = await create_node.ainvoke(
            {
                "flowId": 9,
                "values": {
                    "key": "set_output",
                    "type": "output",
                    "title": "Set output",
                    "upstreamId": 1001,
                    "value": {"foo": "bar"},
                },
            },
            config={"metadata": {"token": "token"}},
        )

    payload = json.loads(raw)
    assert payload["id"] == 101
    service.create_node.assert_awaited_once_with(
        9,
        {
            "key": "set_output",
            "type": "output",
            "title": "Set output",
            "upstreamId": 1001,
            "config": {"value": {"foo": "bar"}},
        },
    )


@pytest.mark.asyncio
async def test_update_node_moves_output_value_into_config():
    with patch("src.graph.tools.flow_tools.FlowService") as MockService:
        service = MockService.return_value
        service.update_node = AsyncMock(return_value={"id": 202})

        raw = await update_node.ainvoke(
            {
                "flowId": 9,
                "nodeId": 22,
                "values": {
                    "type": "output",
                    "title": "Set output",
                    "value": "{{$jobsMapByNodeKey.calc.result}}",
                    "config": {},
                },
            },
            config={"metadata": {"token": "token"}},
        )

    payload = json.loads(raw)
    assert payload["id"] == 202
    service.update_node.assert_awaited_once_with(
        9,
        22,
        {
            "type": "output",
            "title": "Set output",
            "config": {"value": "{{$jobsMapByNodeKey.calc.result}}"},
        },
    )
