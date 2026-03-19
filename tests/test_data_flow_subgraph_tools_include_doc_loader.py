from src.graph.subgraphs import data_flow_subgraph


def test_data_flow_subgraph_tools_include_on_demand_doc_loader():
    tool_names = {getattr(t, "name", None) for t in data_flow_subgraph.tools}
    assert "readGraphDataFlowDoc" in tool_names


def test_data_flow_subgraph_tools_include_execution_and_monitoring_tools():
    tool_names = {getattr(t, "name", None) for t in data_flow_subgraph.tools}
    assert "executeFlow" in tool_names
    assert "getFlowExecutions" in tool_names
