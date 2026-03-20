from .project_tools import list_projects, create_project, delete_project, update_project, get_current_project, set_current_project
from .record_tools import list_records, create_record, delete_record, update_record
from .todolist_tools import todolist_add, todolist_complete, todolist_remove, todolist_list, todolist_clear, todolist_get_by_role
from .sequential_thinking_tools import sequential_thinking
from .collection_tools import list_collections, fetch_collection_data, create_collection, update_collection, delete_collection
from .field_tools import list_fields, get_field, create_field, update_field, delete_field
from .flow_tools import create_flow, update_flow, get_flow, create_node, update_node, delete_node, execute_flow, get_flow_executions, list_flows, delete_flow
from .page_tools import (
    list_pages,
    get_page,
    create_page,
    update_page,
    delete_page,
    get_ui_schema,
    get_ui_schema_properties,
    update_ui_schema,
    insert_ui_schema_adjacent,
)
from .skill_doc_tools import read_graph_data_flow_doc, read_graph_data_structure_doc, read_graph_data_page_doc


def get_all_tools():
    from .routing_tools import (
        call_product_design_manager,
        call_data_structure_manager,
        call_data_flow_manager,
        call_data_page_manager,
    )

    return [
        list_projects,
        get_current_project,
        set_current_project,
        create_project,
        update_project,
        delete_project,
        list_records,
        create_record,
        update_record,
        delete_record,
        todolist_add,
        todolist_complete,
        todolist_remove,
        todolist_list,
        todolist_clear,
        todolist_get_by_role,
        sequential_thinking,
        list_collections,
        fetch_collection_data,
        create_collection,
        update_collection,
        delete_collection,
        list_fields,
        get_field,
        create_field,
        update_field,
        delete_field,
        create_flow,
        update_flow,
        get_flow,
        create_node,
        update_node,
        delete_node,
        execute_flow,
        get_flow_executions,
        list_flows,
        delete_flow,
        list_pages,
        get_page,
        create_page,
        update_page,
        delete_page,
        get_ui_schema,
        get_ui_schema_properties,
        update_ui_schema,
        insert_ui_schema_adjacent,
        call_product_design_manager,
        call_data_structure_manager,
        call_data_flow_manager,
        call_data_page_manager,
        read_graph_data_flow_doc,
        read_graph_data_structure_doc,
        read_graph_data_page_doc,
    ]


def get_coordinator_tools():
    from .routing_tools import (
        call_product_design_manager,
        call_data_structure_manager,
        call_data_flow_manager,
        call_data_page_manager,
    )

    return [
        list_projects,
        get_current_project,
        set_current_project,
        create_project,
        update_project,
        delete_project,
        list_records,
        create_record,
        update_record,
        delete_record,
        todolist_add,
        todolist_complete,
        todolist_remove,
        todolist_list,
        todolist_clear,
        todolist_get_by_role,
        sequential_thinking,
        call_product_design_manager,
        call_data_structure_manager,
        call_data_flow_manager,
        call_data_page_manager,
    ]
