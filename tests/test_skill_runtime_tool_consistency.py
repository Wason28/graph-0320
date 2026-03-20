from src.graph.subgraphs import data_page_subgraph, data_structure_subgraph
from src.graph.utils.prompt_builder import load_skill


def test_data_structure_skill_and_runtime_both_support_list_collections():
    skill = load_skill("graph-data-structure", inline_refs=False)
    tool_names = {getattr(t, "name", None) for t in data_structure_subgraph.tools}

    assert "listCollections" in skill
    assert "listCollections" in tool_names


def test_data_structure_skill_forbids_internal_field_storage_probing():
    skill = load_skill("graph-data-structure", inline_refs=False)

    assert "Do not ask the user which internal collection stores field definitions" in skill
    assert "Do not use generic record-query tools to guess where field metadata is stored" in skill
    assert "repair it with `updateField`" in skill
    assert "field metadata drift" in skill


def test_data_page_skill_and_runtime_both_support_ui_schema_editing():
    skill = load_skill("graph-data-page", inline_refs=False)
    tool_names = {getattr(t, "name", None) for t in data_page_subgraph.tools}

    assert "getUiSchema" in skill
    assert "getUiSchemaProperties" in skill
    assert "updateUiSchema" in skill
    assert "insertUiSchemaAdjacent" in skill
    assert "getUiSchema" in tool_names
    assert "getUiSchemaProperties" in tool_names
    assert "updateUiSchema" in tool_names
    assert "insertUiSchemaAdjacent" in tool_names
