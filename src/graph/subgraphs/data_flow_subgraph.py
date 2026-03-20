import os
import re
import json
from typing import TypedDict, Annotated, List, Dict, Any, Optional
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode
import operator

from src.config import config
from ..services.flow_service import FlowService
from ..tools.flow_tools import create_flow, update_flow, get_flow, list_flows, delete_flow, create_node, update_node, delete_node, execute_flow, get_flow_executions
from ..tools.sequential_thinking_tools import sequential_thinking
from ..tools.skill_doc_tools import read_graph_data_flow_doc, read_graph_data_flow_doc_sync
from ..utils.prompt_builder import build_data_flow_prompt
from ..utils.collection_utils import collection_metas_to_markdown
from ..utils.tool_utils import get_token_from_config
from ..utils.model_retry import ainvoke_with_retry
from ..utils.additional_context import get_parent_task_content, get_previous_results
from ..utils.skill_doc_context import build_loaded_skill_docs_section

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
    verification: Dict[str, Any]

class DataFlowSubgraphState(TypedDict):
    input: DataFlowInput
    messages: Annotated[List[BaseMessage], operator.add]
    tool_results: Annotated[List[BaseMessage], operator.add]
    preloaded_skill_docs: str
    output: DataFlowOutput

tools = [
    sequential_thinking,
    # On-demand skill doc loading (keeps system prompt small, expands node docs only when needed).
    read_graph_data_flow_doc,
    create_flow,
    update_flow,
    get_flow,
    list_flows,
    delete_flow,
    create_node,
    update_node,
    delete_node,
    execute_flow,
    get_flow_executions,
]

DOC_TOOL_NAMES = {"readGraphDataFlowDoc", "read_graph_data_flow_doc"}

MUTATION_TOOL_NAMES = {
    "create_flow",
    "update_flow",
    "delete_flow",
    "create_node",
    "update_node",
    "delete_node",
}

VERIFICATION_TOOL_NAMES = {
    "get_flow",
    "list_flows",
}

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


def infer_relevant_skill_docs(current_todos: List[Dict], additional_context: Optional[Dict[str, Any]] = None) -> List[str]:
    texts: List[str] = []

    def append_text(value: Any) -> None:
        if isinstance(value, str) and value.strip():
            texts.append(value.lower())

    for todo in current_todos or []:
        append_text(todo.get("content"))

    if isinstance(additional_context, dict):
        parent = additional_context.get("parentTaskInfo")
        if isinstance(parent, dict):
            append_text(parent.get("content"))

        previous_results = additional_context.get("previousResults")
        if isinstance(previous_results, dict):
            for value in previous_results.values():
                append_text(value)

    combined = "\n".join(texts)
    docs: List[str] = []

    def add(doc: str) -> None:
        if doc not in docs:
            docs.append(doc)

    def matches_any(patterns: List[str]) -> bool:
        return any(re.search(pattern, combined) for pattern in patterns)

    trigger_patterns = [
        r"\b(trigger|schedule|cron|action trigger|collection trigger)\b",
        r"(时间|定时|周期|每天|每周|每月|凌晨|晚上|早上|定点).{0,8}(触发|执行|运行|启动|检查)",
        r"(当|在).{0,12}(创建|新增|更新|删除|提交|下单|审批通过|状态变化).{0,6}(时|后)",
        r"(创建后|新增后|更新后|删除后|提交后|下单后|审批通过后|状态变更后)",
        r"(监听|监控).{0,12}(新增|更新|删除|变化)",
        r"(触发器|计划任务|定时器)",
    ]
    data_patterns = [
        r"\b(create|update|destroy|delete|query|aggregate|sql|upsert)\b",
        r"(新增|创建|写入|插入|保存|更新|修改|删除|清理|归档|同步|回写|批量更新|更新状态|统计|汇总|聚合|查询)",
        r"(查找|筛选|检索|读取).{0,8}(记录|数据|订单|库存|结果)",
        r"(把|将).{0,12}(状态|字段|数据|结果).{0,8}(写回|更新|同步|保存)",
    ]
    control_patterns = [
        r"\b(condition|if|else|branch|parallel|loop|delay|end)\b",
        r"(如果|若|否则|满足条件|不满足|判断|按条件|分支|并行|循环|重试|等待|延时|结束)",
        r"(审批流|分流|路由到|走人工审核|直接结束|超时后)",
    ]
    communication_patterns = [
        r"\b(request|http|notify|notification|mail|email|cc|webhook)\b",
        r"(调用|发送|推送|通知|邮件|短信|Webhook|回调|接口|API|第三方|物流接口|企业微信|钉钉)",
    ]
    advanced_patterns = [
        r"\b(script|manual|calculation|variable|output|json|datecalculation)\b",
        r"(脚本|人工审核|手动处理|人工确认|计算|公式|变量|输出|映射|转换|日期计算|时间差|JSON)",
    ]

    semantic_categories: List[str] = []

    if matches_any(trigger_patterns):
        semantic_categories.append("nodes/triggers.md")
    if matches_any(data_patterns):
        semantic_categories.append("nodes/data-operations.md")
    if matches_any(control_patterns):
        semantic_categories.append("nodes/control-flow.md")
    if matches_any(communication_patterns):
        semantic_categories.append("nodes/communication.md")
    if matches_any(advanced_patterns):
        semantic_categories.append("nodes/advanced.md")

    if matches_any(
        [
            r"(有哪些|支持哪些|可用的).{0,8}(节点|类型)",
            r"(不知道|不确定).{0,8}(用什么节点|节点类型)",
            r"(先看|先了解|先列出).{0,8}(节点|类型)",
            r"(workflow|data flow).{0,12}(node types?|available nodes?)",
        ]
    ) and not semantic_categories:
        add("nodes/overview.md")

    for doc in semantic_categories:
        add(doc)

    if len(docs) > 1 or ("nodes/overview.md" in docs and len(texts) > 1):
        add("best-practices.md")

    return docs


def build_preloaded_skill_docs_section(current_todos: List[Dict], additional_context: Optional[Dict[str, Any]] = None) -> str:
    docs = infer_relevant_skill_docs(current_todos, additional_context)
    if not docs:
        return ""

    sections: List[str] = []
    for doc in docs:
        content = read_graph_data_flow_doc_sync(doc)
        if isinstance(content, str) and content and not content.startswith("Error:"):
            sections.append(f"### {doc}\n{content}")

    if not sections:
        return ""

    return "\n\n## Preloaded Skill Docs\n\n" + "\n\n---\n\n".join(sections)


def build_data_flow_system_prompt(context: Dict[str, Any], preloaded_skill_docs: str = "") -> str:
    system_prompt = build_data_flow_prompt(context, tools)
    execution_guard = """

## Data Flow Execution Guardrails

- If workflow write tools are available, implement the workflow directly in the system.
- Use `createFlow`, `updateFlow`, `createNode`, `updateNode`, and `deleteNode` instead of stopping at a JSON draft.
- If the user asks to enable or disable a workflow, use `updateFlow` with `values.enabled=true/false`.
- Do not ask the user to choose between direct system creation and JSON output by default.
- Do not ask the user for low-level workflow resource names such as `workflows`, `flow_nodes`, or similar internal storage names.
- Treat workflow persistence details as already abstracted by the available tools and services.
"""
    system_prompt = f"{system_prompt}\n{execution_guard}"
    if preloaded_skill_docs:
        return f"{system_prompt}\n\n{preloaded_skill_docs}"
    return system_prompt


def _parse_tool_payload(message: ToolMessage) -> Any:
    content = message.content
    if isinstance(content, str):
        try:
            return json.loads(content)
        except Exception:
            return content
    return content


def _check_payload_status(payload: Any) -> str:
    if isinstance(payload, dict) and payload.get("error"):
        return "failed"
    return "passed"


def _normalize_flow_payload(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        return payload["data"]
    if isinstance(payload, dict):
        return payload
    return {}


def _extract_flow_targets(messages: List[BaseMessage]) -> List[Dict[str, Any]]:
    targets: List[Dict[str, Any]] = []
    payload_by_id: Dict[str, Any] = {}

    for message in messages:
        if isinstance(message, ToolMessage):
            payload_by_id[message.tool_call_id] = _parse_tool_payload(message)

    seen_flow_ids: set[int] = set()
    for message in messages:
        if not isinstance(message, AIMessage) or not message.tool_calls:
            continue
        for call in message.tool_calls:
            if not isinstance(call, dict):
                continue
            tool_name = call.get("name")
            if tool_name not in MUTATION_TOOL_NAMES:
                continue
            args = call.get("args") or {}
            if not isinstance(args, dict):
                args = {}
            payload = payload_by_id.get(call.get("id"))
            flow_id = None
            if tool_name == "create_flow":
                if isinstance(payload, dict):
                    flow_id = payload.get("flowId") or payload.get("id")
            else:
                flow_id = args.get("flowId")

            if isinstance(flow_id, int) and flow_id not in seen_flow_ids:
                seen_flow_ids.add(flow_id)
                targets.append({"kind": "flow", "flowId": flow_id})

    return targets


def _flow_nodes(flow_payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    nodes = flow_payload.get("nodes")
    if isinstance(nodes, list):
        return [node for node in nodes if isinstance(node, dict)]
    return []


def _validate_trigger(flow_payload: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    flow_type = flow_payload.get("type")
    config = flow_payload.get("config")
    if not isinstance(config, dict):
        config = {}

    if not flow_type:
        return ["flow missing trigger type"]

    if flow_type == "collection":
        required = ["collection", "mode", "condition", "appends"]
        for key in required:
            if key not in config:
                errors.append(f"collection trigger missing {key}")
        if config.get("mode") in (2, 3) and "changed" not in config:
            errors.append("collection trigger missing changed for mode 2/3")
    elif flow_type == "schedule":
        for key in ["mode", "startsOn", "repeat", "endsOn", "limit"]:
            if key not in config:
                errors.append(f"schedule trigger missing {key}")
    elif flow_type == "action":
        for key in ["collection", "global", "actions", "appends"]:
            if key not in config:
                errors.append(f"action trigger missing {key}")

    return errors


def _validate_nodes(flow_payload: Dict[str, Any]) -> List[str]:
    nodes = _flow_nodes(flow_payload)
    errors: List[str] = []
    if not nodes:
        return ["flow has no nodes"]

    ids = {node.get("id") for node in nodes if node.get("id") is not None}
    root_count = 0

    for node in nodes:
        node_id = node.get("id")
        node_type = node.get("type")
        node_title = node.get("title")
        node_label = f"node[{node_id or '?'}]"

        if node_id is None:
            errors.append("node missing id")
        if not node_type:
            errors.append(f"{node_label} missing type")
        if not node_title:
            errors.append(f"{node_label} missing title")

        upstream_id = node.get("upstreamId")
        if upstream_id in (None, ""):
            root_count += 1
        elif upstream_id not in ids:
            errors.append(f"{node_label} upstreamId points to missing node {upstream_id}")

        if node_type in {"condition", "parallel", "multi-conditions"}:
            downstream = [item for item in nodes if item.get("upstreamId") == node_id]
            if node_type == "condition":
                config = node.get("config")
                if not isinstance(config, dict):
                    config = {}
                if "rejectOnFalse" not in config:
                    errors.append(f"{node_label} condition missing rejectOnFalse")
                if config.get("rejectOnFalse") is False:
                    branch_indexes = {item.get("branchIndex") for item in downstream}
                    if 1 not in branch_indexes:
                        errors.append(f"{node_label} condition missing YES branch branchIndex=1")
                    if 0 not in branch_indexes:
                        errors.append(f"{node_label} condition missing NO branch branchIndex=0")
            for item in downstream:
                if item.get("branchIndex") is None:
                    child_label = f"node[{item.get('id') or '?'}]"
                    errors.append(f"{child_label} missing branchIndex under {node_label}")

    if root_count == 0:
        errors.append("flow has no root executable node")
    if root_count > 1:
        errors.append("flow has multiple root executable nodes")

    return errors


def _evaluate_flow_targets(targets: List[Dict[str, Any]], checks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    get_flow_checks = [check for check in checks if check["tool"] == "get_flow"]
    evaluated: List[Dict[str, Any]] = []

    for target in targets:
        flow_id = target["flowId"]
        relevant = [
            check for check in get_flow_checks
            if _normalize_flow_payload(check["payload"]).get("id") == flow_id
            or str(check.get("tool_call_id", "")).endswith(f":{flow_id}")
        ]
        if not relevant:
            evaluated.append({**target, "status": "not_verified", "errors": ["missing matching get_flow verification"]})
            continue

        latest = relevant[-1]
        flow_payload = _normalize_flow_payload(latest["payload"])
        errors = []
        if latest["status"] == "failed":
            errors.append(f"get_flow verification failed: {flow_payload.get('error') or 'unknown error'}")
        errors.extend(_validate_trigger(flow_payload))
        errors.extend(_validate_nodes(flow_payload))
        evaluated.append(
            {
                **target,
                "status": "passed" if not errors else "failed",
                "errors": errors,
                "observed": {
                    "type": flow_payload.get("type"),
                    "nodeCount": len(_flow_nodes(flow_payload)),
                },
            }
        )

    return evaluated


async def build_deterministic_verification(
    messages: List[BaseMessage],
    runtime_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    targets = _extract_flow_targets(messages)
    if not targets:
        return {"performed": False, "status": "not_verified", "checks": [], "targets": []}

    token = get_token_from_config(runtime_config or {})
    if not token:
        return {"performed": False, "status": "not_verified", "checks": [], "targets": []}

    service = FlowService(token)
    checks: List[Dict[str, Any]] = []
    for target in targets:
        flow_id = target["flowId"]
        try:
            payload = await service.get_flow(flow_id)
        except Exception as exc:
            payload = {"error": str(exc), "flowId": flow_id}
        checks.append(
            {
                "tool": "get_flow",
                "tool_call_id": f"deterministic:get_flow:{flow_id}",
                "status": _check_payload_status(payload),
                "payload": payload,
            }
        )

    target_results = _evaluate_flow_targets(targets, checks)
    target_statuses = {item["status"] for item in target_results}
    if target_statuses == {"passed"}:
        summary_status = "passed"
    elif target_statuses == {"failed"}:
        summary_status = "failed"
    else:
        summary_status = "partial"

    return {
        "performed": True,
        "status": summary_status,
        "checks": checks,
        "targets": target_results,
    }


def build_verification_summary(messages: List[BaseMessage]) -> Dict[str, Any]:
    tool_name_by_id: Dict[str, str] = {}
    for message in messages:
        if isinstance(message, AIMessage) and message.tool_calls:
            for call in message.tool_calls:
                if isinstance(call, dict) and call.get("id") and call.get("name"):
                    tool_name_by_id[call["id"]] = call["name"]

    checks: List[Dict[str, Any]] = []
    for message in messages:
        if not isinstance(message, ToolMessage):
            continue
        tool_name = tool_name_by_id.get(message.tool_call_id)
        if tool_name not in VERIFICATION_TOOL_NAMES:
            continue
        payload = _parse_tool_payload(message)
        check_status = _check_payload_status(payload)
        checks.append(
            {
                "tool": tool_name,
                "tool_call_id": message.tool_call_id,
                "status": check_status,
                "payload": payload,
            }
        )

    targets = _extract_flow_targets(messages)
    target_results = _evaluate_flow_targets(targets, checks) if targets else []

    if target_results:
        statuses = {item["status"] for item in target_results}
        if statuses == {"passed"}:
            summary_status = "passed"
        elif statuses == {"failed"}:
            summary_status = "failed"
        else:
            summary_status = "partial"
    elif not checks:
        summary_status = "not_verified"
    else:
        check_statuses = {check["status"] for check in checks}
        if check_statuses == {"passed"}:
            summary_status = "passed"
        elif check_statuses == {"failed"}:
            summary_status = "failed"
        else:
            summary_status = "partial"

    return {
        "performed": bool(checks),
        "status": summary_status,
        "checks": checks,
        "targets": target_results,
    }


def build_verification_followup_message(messages: List[BaseMessage]) -> Optional[HumanMessage]:
    trailing_tool_messages: List[ToolMessage] = []
    for message in reversed(messages):
        if isinstance(message, ToolMessage):
            trailing_tool_messages.append(message)
            continue
        break

    if not trailing_tool_messages:
        return None

    prior_ai_message: Optional[AIMessage] = None
    for message in reversed(messages[: len(messages) - len(trailing_tool_messages)]):
        if isinstance(message, AIMessage):
            prior_ai_message = message
            break

    if prior_ai_message is None or not prior_ai_message.tool_calls:
        return None

    tool_name_by_id = {
        call.get("id"): call.get("name")
        for call in prior_ai_message.tool_calls
        if isinstance(call, dict) and call.get("id") and call.get("name")
    }
    recent_tool_names = {
        tool_name_by_id.get(message.tool_call_id)
        for message in trailing_tool_messages
        if tool_name_by_id.get(message.tool_call_id)
    }

    if not (recent_tool_names & MUTATION_TOOL_NAMES):
        return None
    if recent_tool_names & VERIFICATION_TOOL_NAMES:
        return None

    return HumanMessage(
        content=(
            "你刚完成了数据流程变更。现在必须先做执行后校验，再继续总结或结束。"
            "请调用 `get_flow` 或 `list_flows`，确认刚才创建、更新或删除的工作流/节点已经真实生效，"
            "并在最终回答中明确说明触发器、节点链路或目标流程状态的校验结果。"
        )
    )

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
    
    parent_task_content = get_parent_task_content(additional_context)
    parent_task_str = f"父任务：{parent_task_content}" if parent_task_content else ""
    
    previous_results = get_previous_results(additional_context)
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
    return {
        "messages": [HumanMessage(content=task_description)],
        "preloaded_skill_docs": build_preloaded_skill_docs_section(current_todos, additional_context),
    }

async def data_flow_node(state: DataFlowSubgraphState) -> Dict[str, Any]:
    input_data = state["input"]
    messages = state["messages"]
    
    agent_context = input_data["context"]
    
    loaded_skill_docs = build_loaded_skill_docs_section(
        messages,
        allowed_tool_names=DOC_TOOL_NAMES,
        heading="## Loaded Skill Docs",
    )
    skill_docs = state.get("preloaded_skill_docs", "")
    if loaded_skill_docs:
        skill_docs = f"{skill_docs}\n\n{loaded_skill_docs}".strip() if skill_docs else loaded_skill_docs

    system_message_content = build_data_flow_system_prompt(
        agent_context,
        skill_docs,
    )
    
    model = get_model()
    model_with_tools = model.bind_tools(tools)
    
    invocation_messages: List[Any] = [
        {"role": "system", "content": system_message_content},
        *messages,
    ]

    response = await ainvoke_with_retry(
        model_with_tools,
        invocation_messages,
        operation="data_flow_node",
    )
    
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

async def should_continue(state: DataFlowSubgraphState) -> str:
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
    additional_context: Dict[str, Any],
    runtime_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    initial_state = {
        "input": {
            "currentTodos": current_todos,
            "context": context,
            "additionalContext": additional_context
        },
        "messages": [],
        "tool_results": [],
        "preloaded_skill_docs": "",
        "output": {"taskIds": [], "success": False, "result": "", "error": "", "verification": {"performed": False, "status": "not_verified", "checks": [], "targets": []}}
    }
    
    config = dict(runtime_config or {})
    config["recursion_limit"] = RECURSION_LIMIT
    result = await graph.ainvoke(
        initial_state,
        config=config
    )
    result["output"]["verification"] = await build_deterministic_verification(result.get("messages", []), config)
    return result["output"]
