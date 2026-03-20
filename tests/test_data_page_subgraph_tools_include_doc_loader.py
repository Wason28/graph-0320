from src.graph.subgraphs import data_page_subgraph


def test_data_page_subgraph_tools_include_on_demand_doc_loader():
    tool_names = {getattr(t, "name", None) for t in data_page_subgraph.tools}
    assert "readGraphDataPageDoc" in tool_names


def test_data_page_subgraph_tools_include_ui_schema_editing_tools():
    tool_names = {getattr(t, "name", None) for t in data_page_subgraph.tools}
    assert "getPage" in tool_names
    assert "getUiSchema" in tool_names
    assert "getUiSchemaProperties" in tool_names
    assert "updateUiSchema" in tool_names
    assert "insertUiSchemaAdjacent" in tool_names
