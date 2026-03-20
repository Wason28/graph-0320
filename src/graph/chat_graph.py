from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import AIMessage, ToolMessage
from .types.state import AgentState
from .nodes.coordinator import coordinator_node
from .subgraphs.tool_execution import invoke_tool_execution
from .tools import get_all_tools
from .tools.manager_scope import build_manager_scope_tool_messages
from langgraph.types import Command
from typing_extensions import Literal
import json
import logging

logger = logging.getLogger("chat_graph")


def _parse_tool_payload(message: ToolMessage):
    content = message.content
    if isinstance(content, str):
        try:
            return json.loads(content)
        except Exception:
            return content
    return content


def _extract_context_updates(tool_calls, tool_messages, current_context: dict | None) -> dict | None:
    context = dict(current_context or {})
    payload_by_id = {
        msg.tool_call_id: _parse_tool_payload(msg)
        for msg in tool_messages
        if isinstance(msg, ToolMessage)
    }
    updated = False

    for call in tool_calls:
        if not isinstance(call, dict):
            continue
        tool_name = call.get("name")
        tool_call_id = call.get("id")
        args = call.get("args") or {}
        payload = payload_by_id.get(tool_call_id)

        if tool_name == "set_current_project":
            project_id = None
            if isinstance(payload, dict) and payload.get("success") and payload.get("project_id"):
                project_id = payload.get("project_id")
            elif isinstance(args, dict):
                project_id = args.get("project_id")
            if project_id:
                context["project_id"] = project_id
                updated = True

        if tool_name == "create_project":
            project_id = None
            if isinstance(payload, dict):
                project_id = payload.get("project_id")
            if not project_id and isinstance(args, dict):
                values = args.get("values")
                if isinstance(values, dict):
                    project_id = values.get("project_id")
            if project_id:
                context["project_id"] = project_id
                updated = True

    return context if updated else None


def _extract_project_selection_pending_update(tool_calls, tool_messages):
    payload_by_id = {
        msg.tool_call_id: _parse_tool_payload(msg)
        for msg in tool_messages
        if isinstance(msg, ToolMessage)
    }
    for call in tool_calls:
        if not isinstance(call, dict):
            continue
        tool_name = call.get("name")
        if tool_name not in {"set_current_project", "create_project"}:
            continue
        payload = payload_by_id.get(call.get("id"))
        if isinstance(payload, dict) and not payload.get("error"):
            return False
    return None


def _extract_pending_project_suggestions_update(tool_calls, tool_messages):
    payload_by_id = {
        msg.tool_call_id: _parse_tool_payload(msg)
        for msg in tool_messages
        if isinstance(msg, ToolMessage)
    }
    for call in tool_calls:
        if not isinstance(call, dict):
            continue
        tool_name = call.get("name")
        if tool_name not in {"set_current_project", "create_project"}:
            continue
        payload = payload_by_id.get(call.get("id"))
        if isinstance(payload, dict) and not payload.get("error"):
            return []
    return None


def _extract_pending_project_selection_source_update(tool_calls, tool_messages):
    payload_by_id = {
        msg.tool_call_id: _parse_tool_payload(msg)
        for msg in tool_messages
        if isinstance(msg, ToolMessage)
    }
    for call in tool_calls:
        if not isinstance(call, dict):
            continue
        tool_name = call.get("name")
        if tool_name not in {"set_current_project", "create_project"}:
            continue
        payload = payload_by_id.get(call.get("id"))
        if isinstance(payload, dict) and not payload.get("error"):
            return None
    return None

async def tool_execution_node(state: AgentState) -> dict:
    last_message = state["messages"][-1]
    
    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return {"messages": []}
    
    tool_calls = last_message.tool_calls
    all_tool_call_ids = {tc["id"] for tc in tool_calls if "id" in tc}

    scope_errors = build_manager_scope_tool_messages(tool_calls)
    if scope_errors:
        return {
            "messages": scope_errors,
            "currentNode": state.get("currentNode")
        }
    
    try:
        result = await invoke_tool_execution(tool_calls, get_all_tools())
        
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
        
        updates = {
            "messages": result,
            "currentNode": state.get("currentNode")
        }
        context_updates = _extract_context_updates(tool_calls, result, state.get("context"))
        if context_updates is not None:
            updates["context"] = context_updates
        pending_update = _extract_project_selection_pending_update(tool_calls, result)
        if pending_update is not None:
            updates["projectSelectionPending"] = pending_update
        suggestions_update = _extract_pending_project_suggestions_update(tool_calls, result)
        if suggestions_update is not None:
            updates["pendingProjectSuggestions"] = suggestions_update
        source_update = _extract_pending_project_selection_source_update(tool_calls, result)
        if source_update is not None or any(
            isinstance(call, dict) and call.get("name") in {"set_current_project", "create_project"}
            for call in tool_calls
        ):
            updates["pendingProjectSelectionSource"] = source_update
        return updates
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
