from langchain_core.messages import SystemMessage, AIMessage, ToolMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnableConfig
from ..types.state import AgentState
from ..tools import all_tools
from ..utils.prompt_builder import build_coordinator_prompt
import logging
import os
import uuid

from ..utils.intent_router import detect_intent
from ..utils.todolist_storage import add_todo_items

logger = logging.getLogger("coordinator")

def clean_messages(messages):
    def normalize_message(msg):
        if isinstance(msg, (SystemMessage, HumanMessage, AIMessage, ToolMessage)):
            return msg
        if isinstance(msg, dict):
            role = msg.get("role")
            content = msg.get("content", "")
            if role == "system":
                return SystemMessage(content=content)
            if role == "user":
                return HumanMessage(content=content)
            if role == "assistant":
                tool_calls = msg.get("tool_calls") or msg.get("toolCalls")
                if isinstance(tool_calls, list) and tool_calls:
                    return AIMessage(content=content, tool_calls=tool_calls)
                return AIMessage(content=content)
            if role == "tool":
                tool_call_id = msg.get("tool_call_id") or msg.get("toolCallId") or msg.get("tool_callId")
                if tool_call_id:
                    return ToolMessage(content=content, tool_call_id=tool_call_id)
        return None

    cleaned = []
    pending_tool_calls = set()

    def flush_pending(reason: str):
        nonlocal pending_tool_calls
        if not pending_tool_calls:
            return
        logger.warning(f"{reason}, adding fallback ToolMessages: {sorted(pending_tool_calls)}")
        for tc_id in list(pending_tool_calls):
            cleaned.append(ToolMessage(content='{"error": "Tool execution was interrupted"}', tool_call_id=tc_id))
            pending_tool_calls.discard(tc_id)

    for raw in messages:
        msg = normalize_message(raw)
        if msg is None:
            logger.warning(f"Dropping unknown message type: {type(raw)}")
            continue

        if isinstance(msg, ToolMessage):
            if msg.tool_call_id in pending_tool_calls:
                cleaned.append(msg)
                pending_tool_calls.discard(msg.tool_call_id)
            else:
                # Even if it's orphaned, we should still add it to cleaned to maintain message integrity
                logger.warning(f"Orphaned ToolMessage with tool_call_id: {msg.tool_call_id}, still including in message history")
                cleaned.append(msg)
            continue

        if pending_tool_calls:
            flush_pending("Non-tool message encountered before all tool calls answered")

        if isinstance(msg, AIMessage) and msg.tool_calls:
            ids: list[str] = []
            invalid = False
            for tc in msg.tool_calls:
                if not isinstance(tc, dict):
                    invalid = True
                    break
                tc_id = tc.get("id")
                if not isinstance(tc_id, str) or not tc_id:
                    invalid = True
                    break
                ids.append(tc_id)
            if invalid:
                logger.warning("Dropping invalid tool_calls from historical AIMessage to keep message sequence valid")
                msg = AIMessage(content=msg.content or "")
            else:
                for tc_id in ids:
                    pending_tool_calls.add(tc_id)

        cleaned.append(msg)

    if pending_tool_calls:
        flush_pending("Unanswered tool calls at end of messages")

    return cleaned

async def coordinator_node(state: AgentState, config: RunnableConfig) -> dict:
    from src.config import config as app_config

    # Best-effort auto-routing: if the user clearly asked for a single domain
    # (data_structure / data_flow / data_page) AND a current project is known,
    # create a domain todo item and call the corresponding manager tool directly.
    try:
        messages = state.get("messages", [])
        last_msg = messages[-1] if messages else None
        if isinstance(last_msg, HumanMessage):
            project_id = None
            ctx = state.get("context", {}) or {}
            if isinstance(ctx, dict):
                project_id = ctx.get("project_id")
            if not project_id:
                project_id = config.get("metadata", {}).get("project_id")
            if not project_id:
                project_id = os.getenv("CURRENT_PROJECT_ID")

            intent = detect_intent(last_msg.content or "")
            if project_id and intent in ("data_structure", "data_flow", "data_page"):
                role = intent
                tool_name = {
                    "data_structure": "call_data_structure_manager",
                    "data_flow": "call_data_flow_manager",
                    "data_page": "call_data_page_manager",
                }[intent]

                thread_id = config.get("configurable", {}).get("thread_id") or "graph"
                todo_items = add_todo_items(
                    str(thread_id),
                    [{"content": last_msg.content or "", "role": role}],
                )
                todo_ids = [i["id"] for i in todo_items if isinstance(i, dict) and i.get("id")]
                if todo_ids:
                    tc_id = f"autogen_tc_{uuid.uuid4().hex[:10]}"
                    return {
                        "messages": [
                            AIMessage(
                                content="",
                                tool_calls=[
                                    {
                                        "id": tc_id,
                                        "name": tool_name,
                                        "args": {
                                            "todoIds": todo_ids,
                                            "context": {"project_id": project_id},
                                        },
                                    }
                                ],
                            )
                        ],
                        "currentNode": "coordinator_node",
                    }
    except Exception:
        # Auto-routing is best-effort; never break core coordinator behavior.
        pass
    
    kwargs = app_config.openai.get_model_kwargs()
    
    # 临时移除 OPENAI_PROXY 环境变量以避免 langchain-openai 自动读取
    proxy_env = os.environ.pop('OPENAI_PROXY', None)
    try:
        model = ChatOpenAI(**kwargs)
    finally:
        # 恢复环境变量
        if proxy_env:
            os.environ['OPENAI_PROXY'] = proxy_env

    tools = all_tools
    fe_tools = state.get("copilotkit", {}).get("actions", [])
    all_available_tools = [
        *fe_tools,
        *tools,
    ]
    model_with_tools = model.bind_tools([
        *all_available_tools,
    ])

    system_message_content = build_coordinator_prompt(
        state.get("context", {}),
        all_available_tools
    )
    
    cleaned_messages = clean_messages(state["messages"])
    history_messages = [msg for msg in cleaned_messages if not isinstance(msg, SystemMessage)]
    messages = [SystemMessage(content=system_message_content), *history_messages]
        
    response = await model_with_tools.ainvoke(messages, config=config)
    
    return {
        "messages": [response],
        "currentNode": "coordinator_node"
    }
