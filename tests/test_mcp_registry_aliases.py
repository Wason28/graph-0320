from src.graph.mcp.registry import TOOL_REGISTRY


def test_tool_registry_contains_common_aliases():
    assert "fetchCollections" in TOOL_REGISTRY
    assert "callDataFlowManager" in TOOL_REGISTRY
    assert "callDataProductDesignManager" in TOOL_REGISTRY
    assert "createFlow" in TOOL_REGISTRY
    assert "list_collections" in TOOL_REGISTRY
    assert "get_page" in TOOL_REGISTRY
    assert "get_ui_schema" in TOOL_REGISTRY


def test_aliases_point_to_same_tool_object():
    assert TOOL_REGISTRY["createFlow"] is TOOL_REGISTRY["create_flow"]
    assert TOOL_REGISTRY["callDataProductDesignManager"] is TOOL_REGISTRY["call_product_design_manager"]
    assert TOOL_REGISTRY["callDataFlowManager"] is TOOL_REGISTRY["call_data_flow_manager"]
    assert TOOL_REGISTRY["listCollections"] is TOOL_REGISTRY["list_collections"]
    assert TOOL_REGISTRY["getPage"] is TOOL_REGISTRY["get_page"]
    assert TOOL_REGISTRY["getUiSchema"] is TOOL_REGISTRY["get_ui_schema"]
