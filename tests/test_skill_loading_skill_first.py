from src.graph.utils.prompt_builder import load_skill


def test_skill_graph_coordinator_embeds_template():
    content = load_skill("graph-coordinator")
    assert content
    # A stable headline from coordinator template.
    assert "产品架构师" in content


def test_skill_graph_data_flow_uses_workflow_builder():
    content = load_skill("graph-data-flow")
    assert content
    # A stable phrase from the workflow builder skill.
    assert "工作流全生命周期管理" in content or "工作流全生命周期" in content


def test_skill_graph_data_flow_supports_on_demand_loading():
    # The dataflow skill is multi-file; the manager prompt should stay small and
    # load node docs via readGraphDataFlowDoc only when needed.
    content = load_skill("graph-data-flow", inline_refs=False)
    assert content
    assert "On-Demand Loading" in content
    # A rough sanity bound: no inlining of the full nodes docs.
    assert len(content) < 20_000
