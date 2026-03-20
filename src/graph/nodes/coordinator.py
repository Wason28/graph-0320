from langchain_core.messages import SystemMessage, AIMessage, ToolMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnableConfig
from ..types.state import AgentState
from ..tools import get_all_tools, get_coordinator_tools
from ..utils.prompt_builder import build_coordinator_prompt
from ..utils.model_retry import ainvoke_with_retry
import logging
import os
import re
import uuid

from ..utils.intent_router import detect_intent
from ..utils.todolist_storage import add_todo_items

logger = logging.getLogger("coordinator")


def _contains_any(text: str, patterns: list[str]) -> bool:
    lowered = text.lower()
    return any(pattern.lower() in lowered for pattern in patterns)


def _message_content_to_text(message) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
                continue
            if isinstance(item, dict):
                for key in ("text", "content", "value"):
                    value = item.get(key)
                    if isinstance(value, str) and value:
                        parts.append(value)
                        break
        return " ".join(parts)
    if content is None:
        return ""
    return str(content)


def _is_project_lookup_or_switch_request(text: str) -> bool:
    lowered = (text or "").strip().lower()
    if not lowered:
        return False

    if "项目" not in lowered and "project" not in lowered:
        return False

    if _contains_any(
        lowered,
        [
            "产品设计",
            "需求分析",
            "模块规划",
            "数据流程",
            "流程",
            "工作流",
            "workflow",
            "flow",
            "集合",
            "数据结构",
            "数据表",
            "表结构",
            "字段",
            "field",
            "collection",
            "页面",
            "数据页面",
            "路由",
            "表单",
            "ui",
            "uischema",
            "ui schema",
        ],
    ):
        return False

    return _contains_any(
        lowered,
        [
            "项目列表",
            "列出项目",
            "有哪些项目",
            "项目有哪些",
            "当前项目",
            "当前是哪个项目",
            "切换项目",
            "切换到项目",
            "设置当前项目",
            "project list",
            "list projects",
            "current project",
            "switch project",
            "set current project",
        ],
    )


def _is_actionable_single_domain_request(intent: str, text: str) -> bool:
    content = (text or "").strip()
    lowered = content.lower()
    if not lowered:
        return False

    if intent == "product_design":
        if _contains_any(
            lowered,
            [
                "产品设计",
                "需求分析",
                "模块规划",
                "功能规划",
                "业务方案",
                "业务设计",
                "prd",
            ],
        ):
            return True
        vague_patterns = [
            "设计一个系统",
            "做一个系统",
            "设计一个应用",
            "做一个应用",
        ]
        if lowered in vague_patterns:
            return False

    if intent == "data_flow":
        if _contains_any(
            lowered,
            [
                "flowid",
                "workflow id",
                "enabled",
                "禁用",
                "启用",
                "监听",
                "触发",
                "新增后",
                "更新后",
                "删除后",
                "完成后",
                "状态变化",
                "自动",
                "回填",
                "通知",
                "审批",
                "条件",
                "节点",
                "schedule",
                "collection",
                "action",
            ],
        ):
            return True
        vague_patterns = [
            "创建一个流程",
            "新建一个流程",
            "重新创建一个流程",
            "做一个流程",
            "设计一个流程",
            "创建一个工作流",
            "新建一个工作流",
            "重新创建一个工作流",
            "做一个工作流",
            "设计一个工作流",
        ]
        if lowered in vague_patterns:
            return False

    if intent == "data_structure":
        vague_patterns = [
            "创建一个集合",
            "新建一个集合",
            "建一个表",
            "建表",
            "设计数据结构",
        ]
        if lowered in vague_patterns:
            return False

    if intent == "data_page":
        vague_patterns = [
            "设计页面",
            "页面设计",
            "创建页面",
            "新建页面",
            "创建一个页面",
            "新建一个页面",
            "做一个页面",
            "设计一个页面",
        ]
        if lowered in vague_patterns:
            return False

    return True


def _is_data_flow_followup_action(text: str) -> bool:
    lowered = (text or "").strip().lower()
    if not lowered:
        return False
    return _contains_any(
        lowered,
        [
            "启用",
            "禁用",
            "开启",
            "停用",
            "enable",
            "disable",
            "enabled",
            "disabled",
        ],
    )


def _message_has_data_flow_context(message) -> bool:
    if isinstance(message, AIMessage):
        for tool_call in message.tool_calls or []:
            if isinstance(tool_call, dict) and tool_call.get("name") == "call_data_flow_manager":
                return True

    text = _message_content_to_text(message).lower()
    if not text:
        return False

    return _contains_any(
        text,
        [
            "数据流程",
            "流程",
            "工作流",
            "workflow",
            "flowid",
            "flow id",
            "workflowid",
            "workflow id",
            "\"flowid\"",
            "\"workflowid\"",
            "\"enabled\"",
            "\"disabled\"",
            "\"workflow_id\"",
            "节点",
            "触发",
            "审批",
            "自动化",
        ],
    )


def _infer_followup_intent(messages, latest_text: str) -> str | None:
    if not _is_data_flow_followup_action(latest_text):
        return None

    recent_messages = messages[:-1] if messages else []
    for message in reversed(recent_messages[-8:]):
        if _message_has_data_flow_context(message):
            return "data_flow"

    return None


def _message_has_project_selection_context(message) -> bool:
    text = _message_content_to_text(message).lower()
    if not text:
        return False

    return _contains_any(
        text,
        [
            "创建新项目",
            "新项目",
            "新项目方向",
            "项目方向",
            "项目列表",
            "选择项目",
            "选项目",
            "项目候选",
            "project",
            "crm",
            "oa",
            "物业",
            "物流",
            "培训",
            "选一个",
            "切换到对应项目",
        ],
    )


def _normalize_selection_text(text: str) -> str:
    normalized = (text or "").strip().lower()
    normalized = re.sub(r"[`'\"“”‘’，。！？!?,.;；:：\-\s]+", "", normalized)
    normalized = re.sub(r"^(那就|就|我选|选|用|要|那|还是|然后)", "", normalized)
    normalized = re.sub(r"(吧|呀|啊|呢)$", "", normalized)
    return normalized


def _normalize_message_signature(text: str) -> str:
    normalized = (text or "").strip().lower()
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized


def _extract_project_suggestions_from_text(text: str) -> list[dict[str, str]]:
    suggestions: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = re.search(r"`([a-z0-9_]+)`", line)
        if not match:
            continue
        project_id = match.group(1)
        if project_id in seen_ids:
            continue
        tail = line[match.end() :].strip(" -:：;；,.，")
        title = re.split(r"[；;。.!?！？]", tail, maxsplit=1)[0].strip(" -:：")
        suggestions.append(
            {
                "project_id": project_id,
                "name": project_id,
                "title": title or project_id,
            }
        )
        seen_ids.add(project_id)
    return suggestions


def _match_pending_project_selection(latest_text: str, suggestions: list[dict]) -> dict | None:
    if not suggestions:
        return None

    ordinal_patterns = [
        r"^第?([1-9]\d*)个?$",
        r"^([1-9]\d*)$",
    ]
    lowered = (latest_text or "").strip().lower()
    for pattern in ordinal_patterns:
        match = re.match(pattern, lowered)
        if match:
            index = int(match.group(1)) - 1
            if 0 <= index < len(suggestions):
                return suggestions[index]

    normalized_latest = _normalize_selection_text(latest_text)
    if not normalized_latest:
        return None

    best: tuple[int, dict] | None = None
    for suggestion in suggestions:
        project_id = str(suggestion.get("project_id") or "")
        title = str(suggestion.get("title") or "")
        candidates = {
            _normalize_selection_text(project_id),
            _normalize_selection_text(title),
        }
        for candidate in list(candidates):
            if not candidate:
                continue
            if normalized_latest == candidate:
                return suggestion
            if len(candidate) >= 2 and (candidate in normalized_latest or normalized_latest in candidate):
                score = min(len(candidate), len(normalized_latest))
                if best is None or score > best[0]:
                    best = (score, suggestion)
    return best[1] if best else None


def _looks_like_short_followup_selection(text: str) -> bool:
    lowered = (text or "").strip().lower()
    if not lowered:
        return False
    if len(lowered) > 16:
        return False
    if _contains_any(
        lowered,
        [
            "当前项目",
            "project_id",
            "项目id",
            "切换",
            "启用",
            "禁用",
            "流程",
            "页面",
            "字段",
            "表",
            "工作流",
        ],
    ):
        return False
    return True


def _latest_assistant_message(messages):
    if not messages:
        return None
    for message in reversed(messages[:-1]):
        if isinstance(message, AIMessage):
            return message
    return None


def _is_immediate_project_selection_prompt(
    messages,
    suggestions: list[dict] | None = None,
    source_text: str | None = None,
) -> bool:
    latest_assistant = _latest_assistant_message(messages)
    if latest_assistant is None:
        return False

    if latest_assistant.tool_calls:
        return False

    assistant_text = _message_content_to_text(latest_assistant)
    if source_text and _normalize_message_signature(assistant_text) != _normalize_message_signature(source_text):
        return False

    if not _message_has_project_selection_context(latest_assistant):
        return False

    if suggestions is None:
        suggestions = _extract_project_suggestions_from_text(assistant_text)

    return bool(suggestions)


def _is_project_selection_followup(
    messages,
    latest_text: str,
    pending: bool = False,
    suggestions: list[dict] | None = None,
    source_text: str | None = None,
) -> bool:
    if (
        pending
        and _looks_like_short_followup_selection(latest_text)
        and _is_immediate_project_selection_prompt(messages, suggestions, source_text)
    ):
        return True
    if not _looks_like_short_followup_selection(latest_text):
        return False

    return _is_immediate_project_selection_prompt(messages, suggestions, source_text)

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
            latest_text = last_msg.content or ""
            project_selection_pending = bool(state.get("projectSelectionPending"))
            pending_project_suggestions = state.get("pendingProjectSuggestions") or []
            pending_project_selection_source = state.get("pendingProjectSelectionSource")
            project_id = None
            ctx = state.get("context", {}) or {}
            if isinstance(ctx, dict):
                project_id = ctx.get("project_id")
            if not project_id:
                project_id = config.get("metadata", {}).get("project_id")
            if not project_id:
                project_id = os.getenv("CURRENT_PROJECT_ID")

            intent = detect_intent(latest_text)
            if intent == "unknown":
                inferred_intent = _infer_followup_intent(messages, latest_text)
                if inferred_intent:
                    intent = inferred_intent
            project_selection_followup = _is_project_selection_followup(
                messages,
                latest_text,
                pending=project_selection_pending,
                suggestions=pending_project_suggestions,
                source_text=pending_project_selection_source,
            )
            if project_selection_followup:
                matched_project = _match_pending_project_selection(
                    latest_text,
                    pending_project_suggestions,
                )
                if matched_project:
                    selected_project_id = matched_project.get("project_id")
                    selected_name = matched_project.get("name") or selected_project_id
                    selected_title = matched_project.get("title") or selected_project_id
                    tc_create = f"autogen_tc_{uuid.uuid4().hex[:10]}"
                    tc_set = f"autogen_tc_{uuid.uuid4().hex[:10]}"
                    return {
                        "messages": [
                            AIMessage(
                                content="",
                                tool_calls=[
                                    {
                                        "id": tc_create,
                                        "name": "create_project",
                                        "args": {
                                            "values": {
                                                "project_id": selected_project_id,
                                                "name": selected_name,
                                                "title": selected_title,
                                            }
                                        },
                                    },
                                    {
                                        "id": tc_set,
                                        "name": "set_current_project",
                                        "args": {
                                            "project_id": selected_project_id,
                                        },
                                    },
                                ],
                            )
                        ],
                        "currentNode": "coordinator_node",
                        "projectSelectionPending": False,
                        "pendingProjectSuggestions": [],
                        "pendingProjectSelectionSource": None,
                    }
            if (
                not _is_project_lookup_or_switch_request(latest_text)
                and project_id
                and not project_selection_followup
                and intent in ("product_design", "data_structure", "data_flow", "data_page")
                and _is_actionable_single_domain_request(intent, latest_text)
            ):
                role = intent
                tool_name = {
                    "product_design": "call_product_design_manager",
                    "data_structure": "call_data_structure_manager",
                    "data_flow": "call_data_flow_manager",
                    "data_page": "call_data_page_manager",
                }[intent]

                thread_id = config.get("configurable", {}).get("thread_id") or "graph"
                todo_items = add_todo_items(
                    str(thread_id),
                    [{"content": latest_text, "role": role}],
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
                        "projectSelectionPending": False,
                        "pendingProjectSuggestions": [],
                        "pendingProjectSelectionSource": None,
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

    tools = get_coordinator_tools()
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
        
    response = await ainvoke_with_retry(
        model_with_tools,
        messages,
        operation="coordinator_node",
        config=config,
    )

    project_selection_pending = False
    pending_project_suggestions: list[dict] = []
    pending_project_selection_source: str | None = None
    if isinstance(response, AIMessage) and not response.tool_calls:
        project_selection_pending = _message_has_project_selection_context(response)
        if project_selection_pending:
            pending_project_suggestions = _extract_project_suggestions_from_text(
                _message_content_to_text(response)
            )
            if pending_project_suggestions:
                pending_project_selection_source = _message_content_to_text(response)
            else:
                project_selection_pending = False

    return {
        "messages": [response],
        "currentNode": "coordinator_node",
        "projectSelectionPending": project_selection_pending,
        "pendingProjectSuggestions": pending_project_suggestions,
        "pendingProjectSelectionSource": pending_project_selection_source,
    }
