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
from ..services.collection_service import CollectionService
from ..services.field_service import FieldService
from ..tools.collection_tools import list_collections, create_collection, update_collection, delete_collection
from ..tools.field_tools import list_fields, get_field, create_field, update_field, delete_field
from ..tools.sequential_thinking_tools import sequential_thinking
from ..tools.skill_doc_tools import read_graph_data_structure_doc, read_graph_data_structure_doc_sync
from ..utils.prompt_builder import build_data_structure_prompt
from ..utils.collection_utils import collection_metas_to_markdown
from ..utils.tool_utils import get_token_from_config
from ..utils.model_retry import ainvoke_with_retry
from ..utils.additional_context import get_parent_task_content, get_previous_results
from ..utils.skill_doc_context import build_loaded_skill_docs_section

RECURSION_LIMIT = 1000

class DataStructureInput(TypedDict):
    currentTodos: List[Dict]
    context: Dict[str, Any]
    additionalContext: Optional[Dict[str, Any]]

class DataStructureOutput(TypedDict):
    taskIds: List[str]
    success: bool
    result: str
    error: Optional[str]
    verification: Dict[str, Any]

class DataStructureSubgraphState(TypedDict):
    input: DataStructureInput
    messages: Annotated[List[BaseMessage], operator.add]
    tool_results: Annotated[List[BaseMessage], operator.add]
    preloaded_skill_docs: str
    output: DataStructureOutput

tools = [
    sequential_thinking,
    # On-demand skill doc loading (keeps system prompt small, expands schema docs only when needed).
    read_graph_data_structure_doc,
    list_collections,
    create_collection,
    update_collection,
    delete_collection,
    list_fields,
    get_field,
    create_field,
    update_field,
    delete_field
]

DOC_TOOL_NAMES = {"readGraphDataStructureDoc", "read_graph_data_structure_doc"}

MUTATION_TOOL_NAMES = {
    "create_collection",
    "update_collection",
    "delete_collection",
    "createField",
    "create_field",
    "updateField",
    "update_field",
    "deleteField",
    "delete_field",
}

VERIFICATION_TOOL_NAMES = {
    "listCollections",
    "list_collections",
    "listFields",
    "list_fields",
    "getField",
    "get_field",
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

    collection_patterns = [
        r"\b(schema|model|entity|entities|collection|table)\b",
        r"(数据结构|表结构|实体|实体建模|模型设计|集合设计|集合建模|数据模型|业务对象)",
        r"(订单|客户|商品|仓库|库存|角色|用户).{0,8}(表|集合|实体)",
    ]
    collection_type_patterns = [
        r"\b(inheritance|tree|calendar|file|comment|expression|sql|view|external)\b",
        r"(继承|树形|树结构|日历|文件|评论|表达式|sql|视图|外部数据源|外部表|外部集合)",
    ]
    field_catalog_patterns = [
        r"\b(field|attribute|column|columns)\b",
        r"(字段|属性|列|字段类型|可用字段|需要哪些字段|有哪些字段)",
        r"(手机号|邮箱|附件|富文本|markdown|json|地理|颜色|图标|多选|下拉|日期|时间)",
    ]
    field_type_patterns = [
        r"\b(string|text|integer|decimal|boolean|date|datetime|json|email|phone|url|attachment)\b",
        r"(短文本|长文本|整数|小数|布尔|日期|时间戳|金额|数量|编码|邮箱|手机|链接|附件|默认值)",
        r"(required|unique|defaultvalue|uiSchema\.title|interface)",
    ]
    association_patterns = [
        r"\b(relation|association|belongsTo|hasMany|hasOne|belongsToMany|foreign key)\b",
        r"(关联|关系|一对多|多对一|一对一|多对多|外键|从属|隶属)",
    ]
    validation_patterns = [
        r"\b(required|unique|validation|constraint|constraints|rule|rules)\b",
        r"(必填|唯一|校验|约束|规则|去重|格式限制|长度限制|最小值|最大值)",
    ]

    if matches_any(collection_patterns):
        add("collection-modeling.md")
    if matches_any(collection_type_patterns):
        add("collection-types.md")
    if matches_any(field_catalog_patterns):
        add("field-catalog.md")
    if matches_any(field_type_patterns):
        add("field-types.md")
    if matches_any(association_patterns):
        add("associations.md")
    if matches_any(validation_patterns):
        add("validation.md")

    if matches_any([r"(示例|参考案例|样例|例子|example|examples)"]):
        add("examples.md")

    if matches_any([r"(不确定|先看|先列出|有哪些).{0,10}(集合类型|字段类型|字段|能力|支持)"]) and not docs:
        add("collection-types.md")
        add("field-catalog.md")

    return docs


def build_preloaded_skill_docs_section(current_todos: List[Dict], additional_context: Optional[Dict[str, Any]] = None) -> str:
    docs = infer_relevant_skill_docs(current_todos, additional_context)
    if not docs:
        return ""

    sections: List[str] = []
    for doc in docs:
        content = read_graph_data_structure_doc_sync(doc)
        if isinstance(content, str) and content and not content.startswith("Error:"):
            sections.append(f"### {doc}\n{content}")

    if not sections:
        return ""

    return "\n\n## Preloaded Skill Docs\n\n" + "\n\n---\n\n".join(sections)


def build_data_structure_system_prompt(context: Dict[str, Any], preloaded_skill_docs: str = "") -> str:
    system_prompt = build_data_structure_prompt(context, tools)
    execution_guard = """

## Data Structure Execution Guardrails

- Work at the schema layer only: collections, fields, relations, validation, and verification.
- If the user gives a business title without an English collection name, choose a safe default base name and continue.
- If the user asks for core/common fields, create a practical starter field set directly.
- Use `createCollection` / `listCollections` for collections, and `createField` / `listFields` for fields.
- Before creating fields for a collection, call `listFields` first and only create the missing ones.
- Use `updateField` to repair wrong relation targets, incorrect field config, or field metadata drift.
- If a relation field points to the wrong collection, patch its `target` with `updateField` and re-check with `listFields`.
- If the database says a column already exists but field metadata looks inconsistent, stay within `listFields` / `updateField` repair logic first.
- If `createField` reports duplicate-column or transaction-aborted errors, stop the current field batch instead of continuing with more `createField` calls.
- Do not use generic record-query tools to guess where field metadata is stored.
- Do not ask the user which internal collection/table stores field definitions.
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


def _normalize_records(payload: Any) -> List[Dict[str, Any]]:
    if isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
        return [payload] if payload else []
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    return []


def _extract_mutation_targets(messages: List[BaseMessage]) -> List[Dict[str, Any]]:
    targets: List[Dict[str, Any]] = []
    tool_payload_by_id: Dict[str, Any] = {}
    tool_args_by_id: Dict[str, Dict[str, Any]] = {}

    for message in messages:
        if isinstance(message, ToolMessage):
            tool_payload_by_id[message.tool_call_id] = _parse_tool_payload(message)

    for message in messages:
        if not isinstance(message, AIMessage) or not message.tool_calls:
            continue
        for call in message.tool_calls:
            if not isinstance(call, dict):
                continue
            tool_name = call.get("name")
            if tool_name not in MUTATION_TOOL_NAMES:
                continue
            tool_call_id = call.get("id")
            args = call.get("args") or {}
            if not isinstance(args, dict):
                args = {}
            payload = tool_payload_by_id.get(tool_call_id)
            tool_args_by_id[tool_call_id] = args

            if tool_name == "create_collection":
                collection_name = None
                if isinstance(payload, dict):
                    collection_name = payload.get("collectionName")
                    if not collection_name and isinstance(payload.get("data"), dict):
                        collection_name = payload["data"].get("name")
                if not collection_name:
                    base_name = (args.get("values") or {}).get("name") if isinstance(args.get("values"), dict) else None
                    project_id = args.get("projectId")
                    if base_name and project_id:
                        collection_name = f"{project_id}_{base_name}" if not str(base_name).startswith(f"{project_id}_") else base_name
                if collection_name:
                    targets.append({"kind": "collection", "action": "create", "collectionName": collection_name})
            elif tool_name == "update_collection":
                if args.get("name"):
                    targets.append({"kind": "collection", "action": "update", "collectionName": args["name"]})
            elif tool_name == "delete_collection":
                if args.get("name"):
                    targets.append({"kind": "collection", "action": "delete", "collectionName": args["name"]})
            elif tool_name in {"createField", "create_field"}:
                field_name = args.get("name")
                if not field_name and isinstance(payload, dict):
                    field_name = payload.get("name") or (payload.get("data") or {}).get("name")
                if args.get("collectionName") and field_name:
                    targets.append(
                        {
                            "kind": "field",
                            "action": "create",
                            "collectionName": args["collectionName"],
                            "fieldName": field_name,
                        }
                    )
            elif tool_name in {"updateField", "update_field"} and args.get("collectionName") and args.get("fieldName"):
                expected = {}
                for key, value in args.items():
                    if key not in {"collectionName", "fieldName"}:
                        expected[key] = value
                targets.append(
                    {
                        "kind": "field",
                        "action": "update",
                        "collectionName": args["collectionName"],
                        "fieldName": args["fieldName"],
                        "expected": expected,
                    }
                )
            elif tool_name in {"deleteField", "delete_field"} and args.get("collectionName") and args.get("fieldName"):
                targets.append(
                    {
                        "kind": "field",
                        "action": "delete",
                        "collectionName": args["collectionName"],
                        "fieldName": args["fieldName"],
                    }
                )

    return targets


def _evaluate_targets(targets: List[Dict[str, Any]], checks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    collection_checks = [check for check in checks if check["tool"] in {"listCollections", "list_collections"}]
    field_checks = [check for check in checks if check["tool"] in {"listFields", "list_fields"}]
    get_field_checks = [check for check in checks if check["tool"] in {"getField", "get_field"}]

    evaluated: List[Dict[str, Any]] = []
    for target in targets:
        if target["kind"] == "collection":
            if not collection_checks:
                evaluated.append({**target, "status": "not_verified", "reason": "missing_listCollections"})
                continue
            target_name = target["collectionName"]
            latest = collection_checks[-1]
            if latest["status"] == "failed":
                evaluated.append(
                    {
                        **target,
                        "status": "failed",
                        "reason": "listCollections_failed",
                        "errors": [f"listCollections verification failed: {(latest['payload'] or {}).get('error', 'unknown error')}"],
                    }
                )
                continue
            names = {item.get("name") for item in _normalize_records(latest["payload"]) if item.get("name")}
            exists = target_name in names
            passed = exists if target["action"] in {"create", "update"} else not exists
            evaluated.append(
                {
                    **target,
                    "status": "passed" if passed else "failed",
                    "reason": "matched_listCollections",
                    "observed": {"exists": exists},
                }
            )
            continue

        if not field_checks:
            evaluated.append({**target, "status": "not_verified", "reason": "missing_listFields"})
            continue
        target_collection = target["collectionName"]
        relevant = [check for check in field_checks if check.get("collectionName") == target_collection]
        if not relevant:
            relevant = field_checks
        latest = relevant[-1]
        if latest["status"] == "failed":
            evaluated.append(
                {
                    **target,
                    "status": "failed",
                    "reason": "listFields_failed",
                    "errors": [f"listFields verification failed: {(latest['payload'] or {}).get('error', 'unknown error')}"],
                }
            )
            continue
        names = {item.get("name") for item in _normalize_records(latest["payload"]) if item.get("name")}
        exists = target["fieldName"] in names
        passed = exists if target["action"] in {"create", "update"} else not exists
        observed: Dict[str, Any] = {"exists": exists}
        reason = "matched_listFields"
        errors: List[str] = []

        if passed and target["action"] == "update" and target.get("expected"):
            matching_field_checks = [
                check
                for check in get_field_checks
                if check.get("collectionName") == target_collection and check.get("fieldName") == target["fieldName"]
            ]
            if not matching_field_checks:
                evaluated.append({**target, "status": "not_verified", "reason": "missing_getField"})
                continue
            latest_field_check = matching_field_checks[-1]
            payload = latest_field_check.get("payload")
            if latest_field_check["status"] == "failed" or not isinstance(payload, dict):
                evaluated.append(
                    {
                        **target,
                        "status": "failed",
                        "reason": "getField_failed",
                        "errors": [f"getField verification failed: {(payload or {}).get('error', 'unknown error')}"],
                    }
                )
                continue

            expected = target["expected"]
            mismatches: Dict[str, Dict[str, Any]] = {}
            for key, expected_value in expected.items():
                actual_value = payload.get(key)
                if actual_value != expected_value:
                    mismatches[key] = {"expected": expected_value, "actual": actual_value}
            if mismatches:
                passed = False
                reason = "getField_mismatch"
                errors = [f"{key} mismatch" for key in mismatches]
                observed["mismatches"] = mismatches
            else:
                observed["field"] = payload
                reason = "matched_getField"

        evaluated.append(
            {
                **target,
                "status": "passed" if passed else "failed",
                "reason": reason,
                "observed": observed,
                **({"errors": errors} if errors else {}),
            }
        )

    return evaluated


async def build_deterministic_verification(
    messages: List[BaseMessage],
    runtime_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    targets = _extract_mutation_targets(messages)
    if not targets:
        return {"performed": False, "status": "not_verified", "checks": [], "targets": []}

    token = get_token_from_config(runtime_config or {})
    if not token:
        return {"performed": False, "status": "not_verified", "checks": [], "targets": []}

    collection_service = CollectionService(token)
    field_service = FieldService(token)
    checks: List[Dict[str, Any]] = []

    collection_targets = [target for target in targets if target["kind"] == "collection"]
    if collection_targets:
        project_ids = sorted(
            {
                target["collectionName"].split("_", 1)[0]
                for target in collection_targets
                if "_" in target["collectionName"]
            }
        )
        for project_id in project_ids:
            try:
                payload = await collection_service.fetch_collections(project_id)
            except Exception as exc:
                payload = {"error": str(exc), "projectId": project_id}
            checks.append(
                {
                    "tool": "listCollections",
                    "tool_call_id": f"deterministic:listCollections:{project_id}",
                    "status": _check_payload_status(payload),
                    "payload": payload,
                }
            )

    field_collection_names = sorted({target["collectionName"] for target in targets if target["kind"] == "field"})
    for collection_name in field_collection_names:
        try:
            payload = await field_service.fetch_fields(collection_name)
        except Exception as exc:
            payload = {"error": str(exc), "collectionName": collection_name}
        checks.append(
            {
                "tool": "listFields",
                "tool_call_id": f"deterministic:listFields:{collection_name}",
                "status": _check_payload_status(payload),
                "collectionName": collection_name,
                "payload": payload,
            }
        )
    updated_field_targets = [target for target in targets if target["kind"] == "field" and target["action"] == "update"]
    for target in updated_field_targets:
        collection_name = target["collectionName"]
        field_name = target["fieldName"]
        try:
            payload = await field_service.get_field(collection_name, field_name)
        except Exception as exc:
            payload = {"error": str(exc), "collectionName": collection_name, "fieldName": field_name}
        checks.append(
            {
                "tool": "getField",
                "tool_call_id": f"deterministic:getField:{collection_name}:{field_name}",
                "status": _check_payload_status(payload),
                "collectionName": collection_name,
                "fieldName": field_name,
                "payload": payload,
            }
        )

    target_results = _evaluate_targets(targets, checks)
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
                "collectionName": next(
                    (
                        (call.get("args") or {}).get("collectionName")
                        for item in messages
                        if isinstance(item, AIMessage) and item.tool_calls
                        for call in item.tool_calls
                        if isinstance(call, dict)
                        and call.get("id") == message.tool_call_id
                    ),
                    None,
                ),
                "payload": payload,
            }
        )

    targets = _extract_mutation_targets(messages)
    target_results = _evaluate_targets(targets, checks) if targets else []

    if target_results:
        target_statuses = {item["status"] for item in target_results}
        if target_statuses == {"passed"}:
            summary_status = "passed"
        elif target_statuses == {"failed"}:
            summary_status = "failed"
        elif "not_verified" in target_statuses:
            summary_status = "partial"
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
            "你刚完成了数据结构变更。现在必须先做执行后校验，再继续总结或结束。"
            "请调用 `listCollections` 和/或 `listFields`，确认刚才创建、更新或删除的集合与字段"
            "已经真实落库。若本次修改了已有字段，尤其是关系字段，请再调用 `getField` 校验关键属性"
            "（至少包括 target、type、foreignKey、targetKey）是否已按预期生效，并在最终回答中明确写出校验结果。"
        )
    )

async def prepare_input(state: DataStructureSubgraphState) -> Dict[str, Any]:
    input_data = state["input"]
    current_todos = input_data["currentTodos"]
    context = input_data["context"]
    additional_context = input_data.get("additionalContext") or {}
    
    tasks_desc = []
    for todo in current_todos:
        tasks_desc.append(f"- 任务ID：{todo.get('id')}\n- 任务内容：{todo.get('content')}\n- 任务角色：{todo.get('role')}\n- 任务状态：{todo.get('status')}")
    
    tasks_description_str = "\n\n".join(tasks_desc)
    
    parent_task_content = get_parent_task_content(additional_context)
    parent_task_str = f"父任务：{parent_task_content}" if parent_task_content else ""
    
    previous_results = get_previous_results(additional_context)
    product_design_res = previous_results.get("productDesign")
    product_design_str = f"产品设计结果：{product_design_res}" if product_design_res else ""

    collection_metas = context.get("collections", [])
    collection_metas_desc = collection_metas_to_markdown(collection_metas) if collection_metas else "暂无集合信息"

    task_description = f"""
## 任务列表

项目ID：{context.get('project_id')}

{tasks_description_str}

## 任务背景

{parent_task_str}
{product_design_str}

## 已有集合信息

{collection_metas_desc}

## 任务要求

1. 根据所有任务内容和产品设计结果完成数据结构设计
2. 如果提供了collectionMetas信息请直接使用这些信息，优先复用已有集合结构
3. 为每个任务生成独立的设计结果
"""
    return {
        "messages": [HumanMessage(content=task_description)],
        "preloaded_skill_docs": build_preloaded_skill_docs_section(current_todos, additional_context),
    }

async def data_structure_node(state: DataStructureSubgraphState) -> Dict[str, Any]:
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

    system_message_content = build_data_structure_system_prompt(
        agent_context,
        skill_docs,
    )
    
    model = get_model()
    model_with_tools = model.bind_tools(tools)
    
    verification_message = build_verification_followup_message(messages)
    invocation_messages: List[Any] = [
        {"role": "system", "content": system_message_content},
        *messages,
    ]
    if verification_message is not None:
        invocation_messages.append(verification_message)

    response = await ainvoke_with_retry(
        model_with_tools,
        invocation_messages,
        operation="data_structure_node",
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

async def should_continue(state: DataStructureSubgraphState) -> str:
    last_message = state["messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tool_node"
    return END

workflow = StateGraph(DataStructureSubgraphState)
workflow.add_node("prepare_input", prepare_input)
workflow.add_node("data_structure", data_structure_node)
workflow.add_node("tool_node", ToolNode(tools))

workflow.add_edge(START, "prepare_input")
workflow.add_edge("prepare_input", "data_structure")
workflow.add_conditional_edges(
    "data_structure",
    should_continue,
    {"tool_node": "tool_node", END: END}
)
workflow.add_edge("tool_node", "data_structure")

graph = workflow.compile()

async def invoke_data_structure(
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
