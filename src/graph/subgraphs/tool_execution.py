from typing import TypedDict, Annotated, List, Dict, Any
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import BaseMessage, ToolMessage, AIMessage, ToolCall
from langchain_core.tools import StructuredTool
from langgraph.prebuilt import ToolNode
import operator
import json
from ..utils.tool_dependency_resolver import resolve_tool_dependencies
from ..tools.manager_scope import build_manager_scope_tool_messages

class ToolExecutionState(TypedDict):
    tool_calls: List[ToolCall]
    messages: Annotated[List[BaseMessage], operator.add]
    tool_results: Annotated[List[ToolMessage], operator.add]
    current_batch: int
    batches: List[List[ToolCall]]
    done: bool

async def prepare_batches(state: ToolExecutionState) -> dict:
    tool_calls = state["tool_calls"]
    if not tool_calls:
        return {"batches": [], "done": True}
    
    batches = resolve_tool_dependencies(tool_calls)
    return {"batches": batches, "current_batch": 0, "done": False}

async def prepare_tool_calls(state: ToolExecutionState) -> dict:
    batches = state["batches"]
    current_batch = state["current_batch"]
    
    if current_batch >= len(batches):
        return {"done": True}
        
    batch = batches[current_batch]
    ai_message = AIMessage(content="", tool_calls=batch)
    return {"messages": [ai_message]}

async def collect_results(state: ToolExecutionState) -> dict:
    batch = state["batches"][state["current_batch"]]
    batch_ids = {tc["id"] for tc in batch if "id" in tc}
    
    new_tool_results = [
        msg for msg in state["messages"] 
        if isinstance(msg, ToolMessage) and msg.tool_call_id in batch_ids
    ]
    return {"tool_results": new_tool_results}

async def update_batch_index(state: ToolExecutionState) -> dict:
    next_batch = state["current_batch"] + 1
    done = next_batch >= len(state["batches"])
    return {"current_batch": next_batch, "done": done}

def create_tool_execution_subgraph(tools: List[StructuredTool]):
    workflow = StateGraph(ToolExecutionState)
    workflow.add_node("prepare_batches", prepare_batches)
    workflow.add_node("prepare_tool_calls", prepare_tool_calls)
    workflow.add_node("tool_node", ToolNode(tools))
    workflow.add_node("collect_results", collect_results)
    workflow.add_node("update_batch_index", update_batch_index)
    
    workflow.add_edge(START, "prepare_batches")
    workflow.add_conditional_edges(
        "prepare_batches",
        lambda state: "end" if state.get("done") else "prepare_tool_calls",
        {"prepare_tool_calls": "prepare_tool_calls", "end": END}
    )
    workflow.add_edge("prepare_tool_calls", "tool_node")
    workflow.add_edge("tool_node", "collect_results")
    workflow.add_edge("collect_results", "update_batch_index")
    workflow.add_conditional_edges(
        "update_batch_index",
        lambda state: "end" if state.get("done") else "prepare_tool_calls",
        {"prepare_tool_calls": "prepare_tool_calls", "end": END}
    )
    
    return workflow.compile()

async def invoke_tool_execution(tool_calls: List[ToolCall], tools: List[StructuredTool]) -> List[BaseMessage]:
    if not tool_calls:
        return []

    normalized_tool_calls = [dict(tool_call) for tool_call in tool_calls if isinstance(tool_call, dict)]
    scope_errors = build_manager_scope_tool_messages(normalized_tool_calls)
    if scope_errors:
        return scope_errors
    
    subgraph = create_tool_execution_subgraph(tools)
    initial_state = {
        "tool_calls": tool_calls,
        "messages": [],
        "tool_results": [],
        "current_batch": 0,
        "batches": [],
        "done": False
    }
    
    try:
        result = await subgraph.ainvoke(initial_state)
        tool_results = result.get("tool_results", [])
        
        all_tool_call_ids = {tc["id"] for tc in tool_calls if "id" in tc}
        returned_ids = {msg.tool_call_id for msg in tool_results if isinstance(msg, ToolMessage)}
        missing_ids = all_tool_call_ids - returned_ids
        
        for missing_id in missing_ids:
            tool_results.append(
                ToolMessage(
                    content=json.dumps({"error": "Tool execution failed or timed out"}),
                    tool_call_id=missing_id
                )
            )
        
        return tool_results
    except Exception as e:
        error_results = []
        for tc in tool_calls:
            if "id" in tc:
                error_results.append(
                    ToolMessage(
                        content=json.dumps({"error": f"Tool execution error: {str(e)}"}),
                        tool_call_id=tc["id"]
                    )
                )
        return error_results
