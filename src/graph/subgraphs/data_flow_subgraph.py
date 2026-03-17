import os
from typing import TypedDict, Annotated, List, Dict, Any, Optional
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode
import operator

from src.config import config
from ..tools.flow_tools import create_flow, update_flow, list_flows, delete_flow, create_node, update_node, delete_node
from ..tools.sequential_thinking_tools import sequential_thinking
from ..tools.skill_doc_tools import read_graph_data_flow_doc
from ..utils.prompt_builder import build_data_flow_prompt
from ..utils.collection_utils import collection_metas_to_markdown

RECURSION_LIMIT = 1000

class DataFlowInput(TypedDict):
    currentTodos: List[Dict]
    context: Dict[str, Any]
    additionalContext: Optional[Dict[str, Any]]

class DataFlowOutput(TypedDict):
    taskIds: List[str]
    success: bool
    result: str
    error: Optional[str]

class DataFlowSubgraphState(TypedDict):
    input: DataFlowInput
    messages: Annotated[List[BaseMessage], operator.add]
    tool_results: Annotated[List[BaseMessage], operator.add]
    output: DataFlowOutput

tools = [
    sequential_thinking,
    # On-demand skill doc loading (keeps system prompt small, expands node docs only when needed).
    read_graph_data_flow_doc,
    create_flow,
    update_flow,
    list_flows,
    delete_flow,
    create_node,
    update_node,
    delete_node
]

def get_model():
    from src.config import config
    import os
    
    kwargs = config.openai.get_model_kwargs()
    kwargs["streaming"] = True
    
    # 临时移除 OPENAI_PROXY 环境变量以避免 langchain-openai 自动读取
    proxy_env = os.environ.pop('OPENAI_PROXY', None)
    try:
        model = ChatOpenAI(**kwargs)
    finally:
        # 恢复环境变量
        if proxy_env:
            os.environ['OPENAI_PROXY'] = proxy_env
    
    return model

async def prepare_input(state: DataFlowSubgraphState) -> Dict[str, Any]:
    input_data = state["input"]
    current_todos = input_data["currentTodos"]
    context = input_data["context"]
    additional_context = input_data.get("additionalContext", {})

    collection_metas_desc = collection_metas_to_markdown(context.get("collections"))
    
    tasks_desc = []
    for index, todo in enumerate(current_todos):
        tasks_desc.append(f"### 任务 {index + 1}\n- 任务ID：{todo.get('id')}\n- 任务内容：{todo.get('content')}\n- 任务角色：{todo.get('role')}\n- 任务状态：{todo.get('status')}")
    
    tasks_description_str = "\n\n".join(tasks_desc)
    
    parent_task_info = additional_context.get("parentTaskInfo")
    parent_task_str = f"父任务：{parent_task_info.get('content')}" if parent_task_info else ""
    
    previous_results = additional_context.get("previousResults", {})
    product_design_res = previous_results.get("productDesign")
    product_design_str = f"产品设计结果：{product_design_res}" if product_design_res else ""
    data_structure_res = previous_results.get("dataStructure")
    data_structure_str = f"数据结构设计结果：{data_structure_res}" if data_structure_res else ""

    task_description = f"""
## 任务列表

项目ID：{context.get('project_id')}

{tasks_description_str}

## 任务背景

{parent_task_str}

{product_design_str}

{data_structure_str}

{collection_metas_desc}

## 任务要求

1. 根据所有任务内容、产品设计结果和数据结构设计结果完成数据流程设计
2. 直接使用上下文中提供的Collections和Fields信息，不要调用fetchCollections和fetchFields工具
3. 确保流程设计符合系统的业务逻辑和数据结构
4. 为每个任务生成独立的设计结果
"""
    return {"messages": [HumanMessage(content=task_description)]}

async def data_flow_node(state: DataFlowSubgraphState) -> Dict[str, Any]:
    input_data = state["input"]
    messages = state["messages"]
    
    agent_context = input_data["context"]
    
    system_message_content = build_data_flow_prompt(agent_context, tools)
    
    model = get_model()
    model_with_tools = model.bind_tools(tools)
    
    response = await model_with_tools.ainvoke([
        {"role": "system", "content": system_message_content},
        *messages
    ])
    
    if response.tool_calls:
        return {
            "messages": [response],
            "tool_results": []
        }
    
    return {
        "output": {
            "taskIds": [t.get("id") for t in input_data["currentTodos"]],
            "success": True,
            "result": str(response.content),
            "error": None
        }
    }

def should_continue(state: DataFlowSubgraphState) -> str:
    last_message = state["messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tool_node"
    return END

workflow = StateGraph(DataFlowSubgraphState)
workflow.add_node("prepare_input", prepare_input)
workflow.add_node("data_flow", data_flow_node)
workflow.add_node("tool_node", ToolNode(tools))

workflow.add_edge(START, "prepare_input")
workflow.add_edge("prepare_input", "data_flow")
workflow.add_conditional_edges(
    "data_flow",
    should_continue,
    {"tool_node": "tool_node", END: END}
)
workflow.add_edge("tool_node", "data_flow")

graph = workflow.compile()

async def invoke_data_flow(
    current_todos: List[Dict],
    context: Dict[str, Any],
    additional_context: Dict[str, Any]
) -> Dict[str, Any]:
    initial_state = {
        "input": {
            "currentTodos": current_todos,
            "context": context,
            "additionalContext": additional_context
        },
        "messages": [],
        "tool_results": [],
        "output": {"taskIds": [], "success": False, "result": "", "error": ""}
    }
    
    result = await graph.ainvoke(
        initial_state,
        config={"recursion_limit": RECURSION_LIMIT}
    )
    return result["output"]
