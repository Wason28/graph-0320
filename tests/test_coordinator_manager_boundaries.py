from src.graph.tools import get_coordinator_tools


def test_coordinator_only_exposes_manager_tools_for_domain_execution():
    tool_names = {getattr(tool, "name", None) for tool in get_coordinator_tools()}

    assert "list_projects" in tool_names
    assert "get_current_project" in tool_names
    assert "set_current_project" in tool_names
    assert "create_project" in tool_names
    assert "update_project" in tool_names
    assert "delete_project" in tool_names
    assert "todolist_add" in tool_names
    assert "todolist_complete" in tool_names
    assert "todolist_remove" in tool_names
    assert "todolist_list" in tool_names
    assert "todolist_clear" in tool_names
    assert "todolist_get_by_role" in tool_names
    assert "sequential_thinking" in tool_names

    assert "call_product_design_manager" in tool_names
    assert "call_data_structure_manager" in tool_names
    assert "call_data_flow_manager" in tool_names
    assert "call_data_page_manager" in tool_names

    assert "list_records" in tool_names
    assert "create_record" in tool_names
    assert "update_record" in tool_names
    assert "delete_record" in tool_names
    assert "createField" not in tool_names
    assert "create_flow" not in tool_names
    assert "createPage" not in tool_names
