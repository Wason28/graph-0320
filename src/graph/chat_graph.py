from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import AIMessage, ToolMessage
from .types.state import AgentState
from .nodes.coordinator import coordinator_node
from .subgraphs.tool_execution import invoke_tool_execution
from .tools import all_tools
from langgraph.types import Command
from typing_extensions import Literal
import json
import logging

logger = logging.getLogger("chat_graph")

async def tool_execution_node(state: AgentState) -> dict:
    last_message = state["messages"][-1]
    
    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return {"messages": []}
    
    tool_calls = last_message.tool_calls
    all_tool_call_ids = {tc["id"] for tc in tool_calls if "id" in tc}
    
    try:
        result = await invoke_tool_execution(tool_calls, all_tools)
        
        returned_ids = {msg.tool_call_id for msg in result if isinstance(msg, ToolMessage)}
        missing_ids = all_tool_call_ids - returned_ids
        
        if missing_ids:
            logger.warning(f"Missing tool_call_ids: {missing_ids}, adding fallback ToolMessages")
            for missing_id in missing_ids:
                result.append(
                    ToolMessage(
                        content=json.dumps({"error": "Tool execution did not return a result"}),
                        tool_call_id=missing_id
                    )
                )
        
        return {
            "messages": result,
            "currentNode": state.get("currentNode")
        }
    except Exception as e:
        logger.error(f"Tool execution error: {e}")
        error_messages = []
        for tc in tool_calls:
            if "id" in tc:
                error_messages.append(
                    ToolMessage(
                        content=json.dumps({"error": f"Tool execution error: {str(e)}"}),
                        tool_call_id=tc["id"]
                    )
                )
        return {
            "messages": error_messages,
            "currentNode": state.get("currentNode")
        }

async def coordinator_node_with_routing(state: AgentState, config) -> Command[Literal["tool_node", "__end__"]]:
    result = await coordinator_node(state, config)
    last_message = result["messages"][-1]

    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        fe_tools = state.get("copilotkit", {}).get("actions", [])
        fe_tool_names = {tool.get("name") for tool in fe_tools}

        backend_tool_calls = []
        frontend_tool_calls = []

        for tc in last_message.tool_calls:
            tool_name = tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", None)
            if tool_name in fe_tool_names:
                frontend_tool_calls.append(tc)
            else:
                backend_tool_calls.append(tc)

        if backend_tool_calls:
            return Command(goto="tool_node", update=result)

        if frontend_tool_calls:
            frontend_tool_responses = []
            for tc in frontend_tool_calls:
                tc_id = tc.get("id") if isinstance(tc, dict) else getattr(tc, "id", None)
                if tc_id:
                    frontend_tool_responses.append(
                        ToolMessage(
                            content=json.dumps({"status": "pending", "note": "Frontend tool execution pending"}),
                            tool_call_id=tc_id
                        )
                    )
            if frontend_tool_responses:
                result["messages"].extend(frontend_tool_responses)

    return Command(goto="__end__", update=result)

workflow = StateGraph(AgentState)
workflow.add_node("coordinator_node", coordinator_node_with_routing)
workflow.add_node("tool_node", tool_execution_node)

workflow.add_edge(START, "coordinator_node")
workflow.add_edge("tool_node", "coordinator_node")

checkpointer = MemorySaver()
graph = workflow.compile(checkpointer=checkpointer)
