from src.graph.subgraphs import data_structure_subgraph


def test_data_structure_subgraph_tools_include_on_demand_doc_loader():
    tool_names = {getattr(t, "name", None) for t in data_structure_subgraph.tools}
    assert "readGraphDataStructureDoc" in tool_names


def test_data_structure_subgraph_tools_include_collection_verification_tool():
    tool_names = {getattr(t, "name", None) for t in data_structure_subgraph.tools}
    assert "listCollections" in tool_names
