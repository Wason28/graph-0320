import json
from unittest.mock import AsyncMock, patch

import pytest

from src.graph.tools.routing_tools import call_product_design_manager


@pytest.mark.asyncio
async def test_call_product_design_manager_invokes_subgraph_for_each_todo():
    todo_items = [
        {"id": "todo-1", "content": "设计订单模块产品方案", "role": "product_design", "status": "pending"},
        {"id": "todo-2", "content": "设计库存模块产品方案", "role": "product_design", "status": "pending"},
    ]

    with (
        patch("src.graph.tools.routing_tools.load_todolist", return_value={"items": todo_items}),
        patch(
            "src.graph.tools.routing_tools.invoke_product_design",
            AsyncMock(side_effect=[{"result": "订单模块方案"}, {"result": "库存模块方案"}]),
        ) as mock_invoke,
    ):
        raw = await call_product_design_manager.ainvoke(
            {
                "todoIds": ["todo-1", "todo-2"],
                "context": {"project_id": "proj_1"},
            },
            config={"configurable": {"thread_id": "thread-1"}, "metadata": {"project_id": "proj_1"}},
        )

    payload = json.loads(raw)
    assert payload["success"] is True
    assert payload["successCount"] == 2
    assert payload["errorCount"] == 0
    assert [item["todoId"] for item in payload["results"]] == ["todo-1", "todo-2"]
    assert payload["results"][0]["result"] == "订单模块方案"
    assert payload["results"][1]["result"] == "库存模块方案"
    assert mock_invoke.await_count == 2
