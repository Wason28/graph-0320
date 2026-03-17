from .project_tools import list_projects, create_project, delete_project, update_project, get_current_project, set_current_project
from .record_tools import list_records, create_record, delete_record, update_record
from .todolist_tools import todolist_add, todolist_complete, todolist_remove, todolist_list, todolist_clear, todolist_get_by_role
from .sequential_thinking_tools import sequential_thinking
from .collection_tools import list_collections, fetch_collection_data, create_collection, update_collection, delete_collection
from .field_tools import list_fields, create_field, update_field, delete_field
from .flow_tools import create_flow, update_flow, get_flow, create_node, update_node, delete_node, execute_flow, get_flow_executions, list_flows, delete_flow
from .page_tools import list_pages, get_page, create_page, update_page, delete_page, get_ui_schema, update_ui_schema
from .routing_tools import call_data_structure_manager, call_data_flow_manager, call_data_page_manager
from .skill_doc_tools import read_graph_data_flow_doc

all_tools = [
    # Project Tools
    list_projects,
    get_current_project,
    set_current_project,
    create_project,
    update_project,
    delete_project,
    
    # Record Tools
    list_records,
    create_record,
    update_record,
    delete_record,
    
    # Todo List Tools
    todolist_add,
    todolist_complete,
    todolist_remove,
    todolist_list,
    todolist_clear,
    todolist_get_by_role,
    
    # Thinking Tools
    sequential_thinking,
    
    # Collection Tools
    list_collections,
    fetch_collection_data,
    create_collection,
    update_collection,
    delete_collection,
    
    # Field Tools
    list_fields,
    create_field,
    update_field,
    delete_field,
    
    # Flow Tools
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
    
    # Page Tools
    list_pages,
    get_page,
    create_page,
    update_page,
    delete_page,
    get_ui_schema,
    update_ui_schema,
    
    # Routing Tools (Manager Tools)
    call_data_structure_manager,
    call_data_flow_manager,
    call_data_page_manager,

    # Skill Docs (On-demand prompt expansion)
    read_graph_data_flow_doc,
]
