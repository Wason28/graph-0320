from src.graph.utils.prompt_builder import load_skill


def test_skill_graph_coordinator_embeds_template():
    content = load_skill("graph-coordinator")
    assert content
    assert "Graph Coordinator" in content
    assert "Project Selection" in content
    assert "Single-Domain Delegation" in content
    assert "Recommended Stage Order" in content
    assert "Result Triage" in content
    assert "values.project_id" in content
    assert "Coordinator callable tools are intentionally limited" in content
    assert "call_product_design_manager" in content
    assert "Do not call domain-level implementation tools directly from coordinator" in content


def test_skill_graph_data_flow_uses_workflow_builder():
    content = load_skill("graph-data-flow")
    assert content
    # Stable markers from the canonical workflow builder skill.
    assert "Graph Data Flow (Workflow Builder)" in content
    assert "Workflow Lifecycle Management" in content


def test_skill_graph_data_flow_supports_on_demand_loading():
    # The dataflow skill is multi-file; the manager prompt should stay small and
    # load node docs via readGraphDataFlowDoc only when needed.
    content = load_skill("graph-data-flow", inline_refs=False)
    assert content
    assert "On-Demand Loading" in content
    assert "Do not ask the user to choose between \"direct system creation\" and \"JSON output\"" in content
    assert "Do not ask the user to identify low-level workflow resource names" in content
    assert "workflow enable/disable should be done with `updateFlow`" in content
    assert "Do not claim that enable/disable is unavailable when `updateFlow` exists" in content
    assert "createFlow` in this repo requires `projectId`" in content
    assert "put node-specific settings under `values.config.*`" in content
    assert "verify the persisted result with `getFlow` or `listFlows`" in content
    # A rough sanity bound: no inlining of the full nodes docs.
    assert len(content) < 20_000


def test_skill_graph_product_design_embeds_multi_file_docs():
    content = load_skill("graph-product-design")
    assert content
    assert "Graph Product Design" in content
    assert "Requirement Analysis" in content
    assert "Output Contract" in content
    assert "OIDC login" in content
    assert "Recommended Section Layout" in content
    assert "Service Desk" in content


def test_skill_graph_data_structure_embeds_multi_file_docs():
    content = load_skill("graph-data-structure")
    assert content
    assert "Graph Data Structure" in content
    assert "Collection Modeling" in content
    assert "Association Types" in content


def test_skill_graph_data_structure_supports_on_demand_loading():
    content = load_skill("graph-data-structure", inline_refs=False)
    assert content
    assert "On-Demand Loading" in content
    assert len(content) < 20_000


def test_skill_graph_data_page_supports_on_demand_loading():
    content = load_skill("graph-data-page", inline_refs=False)
    assert content
    assert "On-Demand Loading" in content
    assert "readGraphDataPageDoc" in content
    assert len(content) < 20_000


def test_skill_graph_data_page_embeds_page_schema_templates():
    content = load_skill("graph-data-page")
    assert content
    assert "Page Schema Templates" in content
    assert "createPage" in content
    assert "CRUD Route Shell Pattern" in content
    assert "FormV2" in content
    assert "schemaUid" in content
    assert "FilterFormBlockProvider" in content


def test_skill_graph_simple_response_mentions_create_project_id_requirement():
    content = load_skill("graph-simple-response")
    assert content
    assert "Graph Simple Response" in content
    assert "Direct Reply Rules" in content
    assert "Fallback Rules" in content
    assert "values.project_id" in content
