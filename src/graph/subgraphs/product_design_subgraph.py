import os
from typing import TypedDict, Annotated, List, Dict, Any, Optional
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode
import operator

from src.config import config
from ..tools.sequential_thinking_tools import sequential_thinking
from ..utils.prompt_builder import build_product_design_prompt
from ..utils.model_retry import ainvoke_with_retry
from ..utils.additional_context import get_parent_task_content

# Define state
class ProductDesignInput(TypedDict):
    currentTodo: Dict[str, Any]
    context: Dict[str, Any]
    additionalContext: Optional[Dict[str, Any]]

class ProductDesignOutput(TypedDict):
    result: str

class ProductDesignSubgraphState(TypedDict):
    input: ProductDesignInput
    messages: Annotated[List[BaseMessage], operator.add]
    tool_results: Annotated[List[BaseMessage], operator.add]
    output: ProductDesignOutput

# Tools
tools = [
    sequential_thinking
]

# LLM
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

async def prepare_input(state: ProductDesignSubgraphState) -> Dict[str, Any]:
    input_data = state["input"]
    todo = input_data["currentTodo"]
    additional_context = input_data.get("additionalContext", {})
    
    parent_task_content = get_parent_task_content(additional_context)
    parent_task_str = f"父任务：{parent_task_content}" if parent_task_content else ""
    
    user_requirements = additional_context.get("userRequirements")
    user_req_str = f"用户需求：{user_requirements}" if user_requirements else ""

    task_description = f"""
## 当前任务

任务ID：{todo.get('id')}
任务内容：{todo.get('content')}
任务角色：{todo.get('role')}
任务状态：{todo.get('status')}

## 任务背景

{parent_task_str}

{user_req_str}

## 任务要求

1. 根据任务内容完成产品设计
"""
    return {"messages": [HumanMessage(content=task_description)]}

async def product_design_node(state: ProductDesignSubgraphState) -> Dict[str, Any]:
    input_data = state["input"]
    messages = state["messages"]
    
    agent_context = input_data["context"]
    
    system_message_content = build_product_design_prompt(agent_context, tools)
    
    model = get_model()
    model_with_tools = model.bind_tools(tools)
    
    response = await ainvoke_with_retry(
        model_with_tools,
        [
            {"role": "system", "content": system_message_content},
            *messages,
        ],
        operation="product_design_node",
    )
    
    if response.tool_calls:
        return {
            "messages": [response],
            "tool_results": []
        }
    
    return {
        "output": {
            "result": str(response.content)
        }
    }

async def should_continue(state: ProductDesignSubgraphState) -> str:
    last_message = state["messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tool_node"
    return END

# Graph
workflow = StateGraph(ProductDesignSubgraphState)
workflow.add_node("prepare_input", prepare_input)
workflow.add_node("product_design", product_design_node)
workflow.add_node("tool_node", ToolNode(tools))

workflow.add_edge(START, "prepare_input")
workflow.add_edge("prepare_input", "product_design")
workflow.add_conditional_edges(
    "product_design",
    should_continue,
    {"tool_node": "tool_node", END: END}
)
workflow.add_edge("tool_node", "product_design")

graph = workflow.compile()

async def invoke_product_design(
    current_todo: Dict[str, Any],
    context: Dict[str, Any],
    additional_context: Dict[str, Any]
) -> Dict[str, Any]:
    initial_state = {
        "input": {
            "currentTodo": current_todo,
            "context": context,
            "additionalContext": additional_context
        },
        "messages": [],
        "tool_results": [],
        "output": {"result": ""}
    }
    
    result = await graph.ainvoke(initial_state)
    return result["output"]
