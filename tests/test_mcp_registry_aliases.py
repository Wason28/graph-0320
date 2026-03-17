from src.graph.mcp.registry import TOOL_REGISTRY


def test_tool_registry_contains_common_aliases():
    assert "fetchCollections" in TOOL_REGISTRY
    assert "callDataFlowManager" in TOOL_REGISTRY
    assert "createFlow" in TOOL_REGISTRY


def test_aliases_point_to_same_tool_object():
    assert TOOL_REGISTRY["createFlow"] is TOOL_REGISTRY["create_flow"]
    assert TOOL_REGISTRY["callDataFlowManager"] is TOOL_REGISTRY["call_data_flow_manager"]

