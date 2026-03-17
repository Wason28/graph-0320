import pytest
import sys
import os
from unittest.mock import MagicMock, patch

# Add project root to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from langchain_core.messages import HumanMessage, AIMessage

@pytest.mark.asyncio
async def test_graph_simple_flow():
    # Mock OpenAI to avoid API calls and costs
    with patch("src.graph.nodes.coordinator.ChatOpenAI") as MockChatOpenAI:
        mock_llm = MagicMock()
        mock_llm.bind_tools.return_value = mock_llm
        
        # Mock LLM response to simulate tool call or final answer
        # For simplicity, let's mock a final answer
        # IMPORTANT: Since actual code awaits model_with_tools.ainvoke,
        # we need to make sure our mock returns an awaitable or handle it correctly.
        # MagicMock by default is not awaitable. AsyncMock is better.
        from unittest.mock import AsyncMock
        mock_llm.ainvoke = AsyncMock(return_value=AIMessage(content="Here are the projects: ..."))
        
        MockChatOpenAI.return_value = mock_llm
        
        # We need to import graph AFTER patching if it initializes things at module level
        # But graph structure is static, node functions are what run.
        # `coordinator_node` instantiates ChatOpenAI inside the function, so patching works.
        
        from src.graph.chat_graph import graph
        
        inputs = {"messages": [HumanMessage(content="Hello")]}
        config = {"configurable": {"thread_id": "test_1"}}
        
        # Run graph
        result = await graph.ainvoke(inputs, config=config)
        
        assert result is not None
        assert "messages" in result
        # Check if the last message is our mocked response
        assert result["messages"][-1].content == "Here are the projects: ..."

@pytest.mark.asyncio
async def test_structure():
    from src.graph.chat_graph import graph
    assert graph is not None
