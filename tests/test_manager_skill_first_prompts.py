from src.graph.subgraphs.data_flow_subgraph import build_data_flow_system_prompt
from src.graph.subgraphs.data_page_subgraph import build_data_page_system_prompt
from src.graph.subgraphs.data_structure_subgraph import build_data_structure_system_prompt
from src.graph.utils.prompt_builder import build_coordinator_prompt


def test_data_structure_manager_uses_skill_first_system_prompt():
    prompt = build_data_structure_system_prompt({"project_id": "proj_1"})

    assert "Graph Data Structure" in prompt
    assert "On-Demand Loading" in prompt
    assert "readGraphDataStructureDoc" in prompt
    assert "Do not ask the user which internal collection/table stores field definitions" in prompt
    assert "Do not use generic record-query tools to guess where field metadata is stored" in prompt
    assert "Use `updateField` to repair wrong relation targets" in prompt
    assert "patch its `target` with `updateField`" in prompt


def test_data_flow_manager_uses_skill_first_system_prompt():
    prompt = build_data_flow_system_prompt({"project_id": "proj_1"})

    assert "Graph Data Flow (Workflow Builder)" in prompt
    assert "On-Demand Loading" in prompt
    assert "readGraphDataFlowDoc" in prompt
    assert "If workflow write tools are available, implement the workflow directly in the system" in prompt
    assert "If the user asks to enable or disable a workflow, use `updateFlow` with `values.enabled=true/false`" in prompt
    assert "Do not ask the user to choose between direct system creation and JSON output by default" in prompt
    assert "Do not ask the user for low-level workflow resource names" in prompt


def test_data_page_manager_uses_skill_first_system_prompt():
    prompt = build_data_page_system_prompt({"project_id": "proj_1"})

    assert "Graph Data Page" in prompt
    assert "On-Demand Loading" in prompt
    assert "readGraphDataPageDoc" in prompt


def test_coordinator_prompt_enforces_manager_only_domain_execution_boundary():
    prompt = build_coordinator_prompt({"project_id": "proj_1"}, [])

    assert "Coordinator callable tools are intentionally limited" in prompt
    assert "call_product_design_manager" in prompt
    assert "call_data_structure_manager" in prompt
    assert "call_data_flow_manager" in prompt
    assert "call_data_page_manager" in prompt
    assert "Do not call domain-level implementation tools directly from coordinator" in prompt
