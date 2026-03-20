import asyncio

import pytest
from langchain_core.messages import ToolMessage

from src.graph.tools.sequential_thinking_tools import sequential_thinking
from src.graph.tools.skill_doc_tools import read_graph_data_page_doc


@pytest.mark.asyncio
async def test_read_graph_data_page_doc_supports_tool_call_ainvoke():
    result = await asyncio.wait_for(
        read_graph_data_page_doc.ainvoke(
            {
                "name": "readGraphDataPageDoc",
                "args": {"doc": "routes.md"},
                "id": "tc_read_routes",
                "type": "tool_call",
            },
            config={"configurable": {}, "metadata": {}},
        ),
        timeout=3,
    )

    assert isinstance(result, ToolMessage)
    assert "# Routes" in result.content
    assert "Route Types" in result.content


@pytest.mark.asyncio
async def test_sequential_thinking_supports_tool_call_ainvoke():
    result = await asyncio.wait_for(
        sequential_thinking.ainvoke(
            {
                "name": "sequential_thinking",
                "args": {
                    "thought": "check route plan",
                    "thoughtNumber": 1,
                    "totalThoughts": 1,
                    "nextThoughtNeeded": False,
                },
                "id": "tc_seq",
                "type": "tool_call",
            },
            config={"configurable": {}, "metadata": {}},
        ),
        timeout=3,
    )

    assert isinstance(result, ToolMessage)
    assert "check route plan" in result.content
    assert '"thoughtNumber": 1' in result.content
