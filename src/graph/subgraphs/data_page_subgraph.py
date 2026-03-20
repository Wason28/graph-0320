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
from ..services.page_service import PageService
from ..tools.page_tools import (
    list_pages,
    get_page,
    create_page,
    update_page,
    delete_page,
    get_ui_schema,
    get_ui_schema_properties,
    update_ui_schema,
    insert_ui_schema_adjacent,
)
from ..tools.collection_tools import fetch_collection_data
from ..tools.sequential_thinking_tools import sequential_thinking
from ..tools.skill_doc_tools import read_graph_data_page_doc, read_graph_data_page_doc_sync
from ..utils.prompt_builder import build_data_page_prompt
from ..utils.collection_utils import collection_metas_to_markdown
from ..utils.tool_utils import get_token_from_config
from ..utils.model_retry import ainvoke_with_retry
from ..utils.additional_context import get_parent_task_content, get_previous_results
from ..utils.skill_doc_context import build_loaded_skill_docs_section
from ..utils.nocobase_page_official import (
    build_official_page_guardrails_markdown,
    collect_page_schema_unknown_values,
)

RECURSION_LIMIT = 1000

class DataPageInput(TypedDict):
    currentTodos: List[Dict]
    context: Dict[str, Any]
    additionalContext: Optional[Dict[str, Any]]

class DataPageOutput(TypedDict):
    taskIds: List[str]
    success: bool
    result: str
    error: Optional[str]
    verification: Dict[str, Any]

class DataPageSubgraphState(TypedDict):
    input: DataPageInput
    messages: Annotated[List[BaseMessage], operator.add]
    tool_results: Annotated[List[BaseMessage], operator.add]
    preloaded_skill_docs: str
    output: DataPageOutput

tools = [
    sequential_thinking,
    read_graph_data_page_doc,
    list_pages,
    get_page,
    create_page,
    update_page,
    delete_page,
    get_ui_schema,
    get_ui_schema_properties,
    update_ui_schema,
    insert_ui_schema_adjacent,
    fetch_collection_data
]

DOC_TOOL_NAMES = {"readGraphDataPageDoc", "read_graph_data_page_doc"}

MUTATION_TOOL_NAMES = {
    "createPage",
    "create_page",
    "updatePage",
    "update_page",
    "deletePage",
    "delete_page",
    "updateUiSchema",
    "update_ui_schema",
    "insertUiSchemaAdjacent",
    "insert_ui_schema_adjacent",
}

VERIFICATION_TOOL_NAMES = {
    "getPage",
    "get_page",
    "getUiSchema",
    "get_ui_schema",
    "getUiSchemaProperties",
    "get_ui_schema_properties",
    "listPages",
    "list_pages",
}

DATA_PAGE_COMPONENT_HINTS = {
    "TableV2",
    "FormV2",
    "Details",
    "ActionBar",
    "TableBlockProvider",
    "FormBlockProvider",
    "DetailsBlockProvider",
    "ListBlockProvider",
    "FilterFormBlockProvider",
    "GridCard",
    "Kanban",
    "Calendar",
}

BLOCK_PROVIDER_DECORATORS = {
    "DataBlockProvider",
    "TableBlockProvider",
    "FormBlockProvider",
    "DetailsBlockProvider",
    "FilterFormBlockProvider",
    "ListBlockProvider",
}

FORBIDDEN_COMPONENT_NAMES = {
    "CollectionTable",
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

    route_patterns = [
        r"\b(route|routes|menu|navigation|group|link|parentid)\b",
        r"(菜单|导航|路由|分组|链接|模块入口|子页面|父级菜单)",
    ]
    block_patterns = [
        r"\b(block|blocks|section|layout|dashboard)\b",
        r"(区块|模块块|分区|布局|两栏|摘要区|工作区|仪表盘|页面结构)",
    ]
    view_patterns = [
        r"\b(table|form|details|list|grid|crud)\b",
        r"(表格|表单|详情|列表|卡片|管理页|crud|筛选|行操作|批量操作)",
    ]
    template_patterns = [
        r"\b(pageschema|createpage|starter|template|seed)\b",
        r"(直接创建页面|直接可创建|初始化页面|模板|页面骨架|页面壳子|起始布局)",
    ]
    ui_schema_patterns = [
        r"\b(ui schema|uischema|schemauid|updateuischema|getuischema)\b",
        r"(ui schema|页面内部结构|修改现有页面|补丁|局部更新|字段显隐|动作区|布局调整|现有页面)",
    ]

    if matches_any(route_patterns):
        add("routes.md")
    if matches_any(block_patterns):
        add("blocks.md")
    if matches_any(view_patterns):
        add("views.md")
    if matches_any(template_patterns):
        add("page-schema-templates.md")
    if matches_any(ui_schema_patterns):
        add("ui-schema.md")

    if matches_any([r"(示例|案例|例子|example|examples)"]):
        add("examples.md")

    create_page_patterns = [
        r"(帮我设计|创建|新建|生成|搭建).{0,12}(页面|管理页|详情页|表单页)",
        r"\b(create|build|generate)\b.{0,12}\b(page|pages)\b",
    ]

    if matches_any(create_page_patterns) and "page-schema-templates.md" not in docs:
        add("page-schema-templates.md")
    if matches_any(create_page_patterns) and "routes.md" not in docs:
        add("routes.md")

    return docs


def build_preloaded_skill_docs_section(current_todos: List[Dict], additional_context: Optional[Dict[str, Any]] = None) -> str:
    docs = infer_relevant_skill_docs(current_todos, additional_context)
    if not docs:
        return ""

    sections: List[str] = []
    for doc in docs:
        content = read_graph_data_page_doc_sync(doc)
        if isinstance(content, str) and content and not content.startswith("Error:"):
            sections.append(f"### {doc}\n{content}")

    if not sections:
        return ""

    return "\n\n## Preloaded Skill Docs\n\n" + "\n\n---\n\n".join(sections)


def build_data_page_system_prompt(context: Dict[str, Any], preloaded_skill_docs: str = "") -> str:
    system_prompt = build_data_page_prompt(context, tools)
    execution_guard = """

## Data Page Execution Guardrails

- "完整可用页面" means a route plus a usable business-facing page structure, not just a menu entry or markdown placeholder.
- For a new page, prefer `createPage` with `officialTemplate` for management/CRUD pages; only fall back to raw `pageSchema` when the task truly needs a custom schema shape.
- Standalone-safe official templates currently supported in runtime code include `basic_crud`, `table_list`, `filter_form`, `create_form`, and `details_with_pagination`.
- Do not use `officialTemplate.details` or `officialTemplate.edit_form` as top-level page routes; keep them inside verified record-context containers unless live validation says otherwise.
- `basic_crud` is the strongest default for management pages in this repo: it can already seed a filter block, filter/reset actions, a table block, top create action, row view/edit/delete actions, and popup create/edit/details blocks with real fields.
- Auto-seeded official template fields are currently restricted to scalar/non-association fields for render stability; do not promise association/form-subtable coverage unless you explicitly verified it.
- `createPage` accepts either a simplified `pageSchema.properties` seed or a full `Page` root schema. For management/list/form/details pages, prefer a seed that already contains real business blocks, not markdown-only placeholders.
- Do not create a placeholder intro page and present it as a complete management page.
- Do not invent block components, decorators, or hook names. In particular, do not use unsupported names such as `CollectionTable` or `useCreateBlockDecoratorProps`.
- For list/management pages, prefer official NocoBase renderable structure such as `TableBlockProvider -> CardItem -> ActionBar + TableV2`.
- Treat route verification as accessibility-aware: prefer current accessible routes and do not assume management-only route detail APIs are available.
- Use `updateUiSchema` only after you know the target `schemaUid` and the task truly requires deeper schema editing.
- When adding new schema branches or blocks, prefer inspecting with `getUiSchemaProperties` and inserting safely instead of assuming one root patch can create missing child paths.
- After creating or updating a page route, use `getUiSchema` with `include_async_node=true` whenever you need to verify tab content or seeded blocks.
- If `getUiSchema` or `updateUiSchema` fails with 403 or 500, do not claim the page is complete; clearly report that schema-level completion was blocked by platform capability or permission limits.
- If schema patching is blocked, prefer delivering the strongest route-level seeded page you can create through `createPage`.
"""
    system_prompt = f"{system_prompt}\n{execution_guard}\n\n{build_official_page_guardrails_markdown()}"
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


def _normalize_page_payload(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        return payload["data"]
    if isinstance(payload, dict):
        return payload
    return {}


def _normalize_page_records(payload: Any) -> List[Dict[str, Any]]:
    if isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
        if isinstance(data, dict):
            return [data]
        return [payload] if payload else []
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    return []


def _extract_page_targets(messages: List[BaseMessage]) -> List[Dict[str, Any]]:
    targets: List[Dict[str, Any]] = []
    payload_by_id: Dict[str, Any] = {}

    for message in messages:
        if isinstance(message, ToolMessage):
            payload_by_id[message.tool_call_id] = _parse_tool_payload(message)

    seen_page_ids: set[str] = set()
    seen_schema_uids: set[str] = set()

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
            page_payload = _normalize_page_payload(payload)

            if tool_name in {"createPage", "create_page", "updatePage", "update_page", "deletePage", "delete_page"}:
                page_id = page_payload.get("id") or args.get("route_id")
                if page_id is not None:
                    page_key = str(page_id)
                    if page_key not in seen_page_ids:
                        seen_page_ids.add(page_key)
                        values = args.get("values") or {}
                        if not isinstance(values, dict):
                            values = {}
                        targets.append(
                            {
                                "kind": "page",
                                "pageId": page_key,
                                "requestedType": values.get("type"),
                                "requestedTitle": values.get("title"),
                                "requestedPageSchema": values.get("pageSchema"),
                            }
                        )

            if tool_name in {
                "updateUiSchema",
                "update_ui_schema",
                "insertUiSchemaAdjacent",
                "insert_ui_schema_adjacent",
            }:
                schema_uid = args.get("schema_uid")
                if isinstance(schema_uid, str) and schema_uid and schema_uid not in seen_schema_uids:
                    seen_schema_uids.add(schema_uid)
                    targets.append({"kind": "ui_schema", "schemaUid": schema_uid})

    return targets


def _iter_schema_nodes(node: Any):
    if isinstance(node, dict):
        yield node
        properties = node.get("properties")
        if isinstance(properties, dict):
            for child in properties.values():
                yield from _iter_schema_nodes(child)
        items = node.get("items")
        if isinstance(items, list):
            for child in items:
                yield from _iter_schema_nodes(child)
        elif isinstance(items, dict):
            yield from _iter_schema_nodes(items)


def _page_schema_has_seeded_content(schema_payload: Dict[str, Any]) -> bool:
    properties = schema_payload.get("properties")
    if not isinstance(properties, dict) or not properties:
        return False

    for tab_node in properties.values():
        if not isinstance(tab_node, dict):
            continue
        child_properties = tab_node.get("properties")
        if isinstance(child_properties, dict) and child_properties:
            return True
        items = tab_node.get("items")
        if isinstance(items, list) and items:
            return True
        if isinstance(items, dict):
            return True

    return False


def _page_schema_has_data_components(schema_payload: Dict[str, Any]) -> bool:
    for node in _iter_schema_nodes(schema_payload):
        component = node.get("x-component")
        decorator = node.get("x-decorator")
        if component in DATA_PAGE_COMPONENT_HINTS or decorator in DATA_PAGE_COMPONENT_HINTS:
            return True
    return False


def _collect_renderability_errors(schema_payload: Dict[str, Any]) -> List[str]:
    errors: List[str] = []

    for node in _iter_schema_nodes(schema_payload):
        component = node.get("x-component")
        decorator = node.get("x-decorator")

        if component in FORBIDDEN_COMPONENT_NAMES:
            errors.append(f"unsupported x-component `{component}`")

        if component in BLOCK_PROVIDER_DECORATORS:
            errors.append(f"`{component}` must be used as x-decorator, not x-component")

        if component == "CollectionField" and not node.get("x-collection-field"):
            errors.append("CollectionField missing x-collection-field")

        if component == "Grid":
            child_properties = node.get("properties")
            if isinstance(child_properties, dict):
                for child in child_properties.values():
                    if isinstance(child, dict) and child.get("x-component") != "Grid.Row":
                        errors.append("Grid pages must wrap blocks with Grid.Row")
                        break

        if decorator == "TableBlockProvider":
            if component != "CardItem":
                errors.append("TableBlockProvider must wrap CardItem")
            decorator_props = node.get("x-decorator-props")
            if not isinstance(decorator_props, dict):
                errors.append("TableBlockProvider missing x-decorator-props")
            else:
                if not decorator_props.get("collection"):
                    errors.append("TableBlockProvider missing collection")
                if not decorator_props.get("resource"):
                    errors.append("TableBlockProvider missing resource")
                if decorator_props.get("action") != "list":
                    errors.append("TableBlockProvider action must be list for management table pages")

        if component == "TableV2":
            component_props = node.get("x-component-props")
            if not isinstance(component_props, dict):
                errors.append("TableV2 missing x-component-props")
            else:
                use_props = component_props.get("useProps")
                if use_props and use_props != "{{ useTableBlockProps }}":
                    errors.append(f"unsupported TableV2 useProps `{use_props}`")
            child_properties = node.get("properties")
            if isinstance(child_properties, dict):
                for child in child_properties.values():
                    if not isinstance(child, dict):
                        continue
                    child_component = child.get("x-component")
                    child_decorator = child.get("x-decorator")
                    if child_component == "CollectionField":
                        errors.append("TableV2 fields must be wrapped by TableV2.Column")
                        break
                    if child_component != "TableV2.Column" and child_decorator != "TableV2.Column.Decorator":
                        errors.append("TableV2 contains unsupported child nodes")
                        break

    errors.extend(collect_page_schema_unknown_values(schema_payload))

    deduped: List[str] = []
    for error in errors:
        if error not in deduped:
            deduped.append(error)
    return deduped


def _evaluate_page_targets(targets: List[Dict[str, Any]], checks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    page_checks = [check for check in checks if check["tool"] in {"getPage", "get_page"}]
    page_list_checks = [check for check in checks if check["tool"] in {"listPages", "list_pages"}]
    schema_checks = [check for check in checks if check["tool"] in {"getUiSchema", "get_ui_schema"}]
    evaluated: List[Dict[str, Any]] = []

    for target in targets:
        if target["kind"] == "page":
            page_id = target["pageId"]
            relevant = [
                check for check in page_checks
                if str(_normalize_page_payload(check["payload"]).get("id")) == page_id
                or str(check.get("tool_call_id", "")).endswith(f":{page_id}")
            ]
            if not relevant:
                for check in page_list_checks:
                    matching_records = [
                        record
                        for record in _normalize_page_records(check["payload"])
                        if str(record.get("id")) == page_id
                    ]
                    if matching_records:
                        relevant.append({**check, "payload": matching_records[-1]})
            if not relevant:
                evaluated.append({**target, "status": "not_verified", "errors": ["missing matching getPage/listPages verification"]})
                continue
            latest = relevant[-1]
            page_payload = _normalize_page_payload(latest["payload"])
            errors: List[str] = []
            if latest["status"] == "failed":
                errors.append(f"{latest['tool']} verification failed: {page_payload.get('error') or 'unknown error'}")
            if not page_payload.get("id"):
                errors.append("page missing id")
            if not page_payload.get("type"):
                errors.append("page missing type")
            if not page_payload.get("title"):
                errors.append("page missing title")
            if page_payload.get("type") == "page" and not page_payload.get("schemaUid"):
                errors.append("page route missing schemaUid")
            schema_uid = page_payload.get("schemaUid")
            if page_payload.get("type") == "page" and schema_uid:
                relevant_schema_checks = [
                    check
                    for check in schema_checks
                    if _normalize_page_payload(check["payload"]).get("x-uid") == schema_uid
                    or _normalize_page_payload(check["payload"]).get("schemaUid") == schema_uid
                    or str(check.get("tool_call_id", "")).endswith(f":{schema_uid}")
                ]
                if not relevant_schema_checks:
                    errors.append("missing matching getUiSchema verification")
                else:
                    latest_schema = relevant_schema_checks[-1]
                    schema_payload = _normalize_page_payload(latest_schema["payload"])
                    if latest_schema["status"] == "failed":
                        errors.append(
                            f"getUiSchema verification failed: {schema_payload.get('error') or 'unknown error'}"
                        )
                    elif schema_payload.get("x-component") != "Page":
                        errors.append("page schema root is not Page")
                    else:
                        errors.extend(_collect_renderability_errors(schema_payload))
                        if not _page_schema_has_seeded_content(schema_payload):
                            errors.append("page schema has no seeded content blocks")
                        elif not _page_schema_has_data_components(schema_payload):
                            requested_title = str(target.get("requestedTitle") or page_payload.get("title") or "")
                            requested_page_schema = target.get("requestedPageSchema")
                            if requested_page_schema is not None or re.search(
                                r"(管理|列表|详情|表单|录入|台账|dashboard|crud|manage|list|details|form)",
                                requested_title,
                                flags=re.IGNORECASE,
                            ):
                                errors.append("page schema has no business data components")
            evaluated.append(
                {
                    **target,
                    "status": "passed" if not errors else "failed",
                    "errors": errors,
                    "observed": {
                        "type": page_payload.get("type"),
                        "schemaUid": page_payload.get("schemaUid"),
                    },
                }
            )
            continue

        schema_uid = target["schemaUid"]
        relevant = [
            check for check in schema_checks
            if _normalize_page_payload(check["payload"]).get("x-uid") == schema_uid
            or _normalize_page_payload(check["payload"]).get("schemaUid") == schema_uid
            or str(check.get("tool_call_id", "")).endswith(f":{schema_uid}")
        ]
        if not relevant:
            evaluated.append({**target, "status": "not_verified", "errors": ["missing matching getUiSchema verification"]})
            continue
        latest = relevant[-1]
        schema_payload = _normalize_page_payload(latest["payload"])
        errors = []
        if latest["status"] == "failed":
            errors.append(f"getUiSchema verification failed: {schema_payload.get('error') or 'unknown error'}")
        if not schema_payload:
            errors.append("ui schema payload is empty")
        if schema_payload.get("x-uid") != schema_uid and schema_payload.get("schemaUid") != schema_uid:
            errors.append("ui schema uid mismatch")
        evaluated.append(
            {
                **target,
                "status": "passed" if not errors else "failed",
                "errors": errors,
                "observed": {
                    "x-uid": schema_payload.get("x-uid"),
                    "component": schema_payload.get("x-component"),
                },
            }
        )

    return evaluated


async def build_deterministic_verification(
    messages: List[BaseMessage],
    runtime_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    targets = _extract_page_targets(messages)
    if not targets:
        return {"performed": False, "status": "not_verified", "checks": [], "targets": []}

    token = get_token_from_config(runtime_config or {})
    if not token:
        return {"performed": False, "status": "not_verified", "checks": [], "targets": []}

    service = PageService(token)
    checks: List[Dict[str, Any]] = []
    route_index: Dict[str, Dict[str, Any]] = {}
    needs_page_lookup = any(target["kind"] == "page" for target in targets)
    if needs_page_lookup:
        try:
            routes_payload = await service.list_routes()
        except Exception as exc:
            routes_payload = {"error": str(exc)}
        checks.append(
            {
                "tool": "listPages",
                "tool_call_id": "deterministic:listPages",
                "status": _check_payload_status(routes_payload),
                "payload": routes_payload,
            }
        )
        for route in _normalize_page_records(routes_payload):
            route_id = route.get("id")
            if route_id is not None:
                route_index[str(route_id)] = route

    for target in targets:
        if target["kind"] == "page":
            page_id = target["pageId"]
            payload = route_index.get(page_id)
            if payload is not None:
                checks.append(
                    {
                        "tool": "getPage",
                        "tool_call_id": f"deterministic:getPage:{page_id}",
                        "status": _check_payload_status(payload),
                        "payload": payload,
                    }
                )
            else:
                try:
                    payload = await service.get_route_by_id(page_id)
                except Exception as exc:
                    payload = {"error": str(exc), "id": page_id}
                checks.append(
                    {
                        "tool": "getPage",
                        "tool_call_id": f"deterministic:getPage:{page_id}",
                        "status": _check_payload_status(payload),
                        "payload": payload,
                    }
                )
            page_payload = _normalize_page_payload(payload)
            schema_uid = page_payload.get("schemaUid")
            if page_payload.get("type") == "page" and isinstance(schema_uid, str) and schema_uid:
                try:
                    schema_payload = await service.get_ui_schema(schema_uid, include_async_node=True)
                except Exception as exc:
                    schema_payload = {"error": str(exc), "x-uid": schema_uid}
                checks.append(
                    {
                        "tool": "getUiSchema",
                        "tool_call_id": f"deterministic:getUiSchema:{schema_uid}",
                        "status": _check_payload_status(schema_payload),
                        "payload": schema_payload,
                    }
                )
        else:
            schema_uid = target["schemaUid"]
            try:
                payload = await service.get_ui_schema(schema_uid, include_async_node=True)
            except Exception as exc:
                payload = {"error": str(exc), "x-uid": schema_uid}
            checks.append(
                {
                    "tool": "getUiSchema",
                    "tool_call_id": f"deterministic:getUiSchema:{schema_uid}",
                    "status": _check_payload_status(payload),
                    "payload": payload,
                }
            )

    target_results = _evaluate_page_targets(targets, checks)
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

    targets = _extract_page_targets(messages)
    target_results = _evaluate_page_targets(targets, checks) if targets else []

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
    page_route_tool_call_ids = {
        call.get("id")
        for call in prior_ai_message.tool_calls
        if isinstance(call, dict)
        and call.get("id")
        and call.get("name") in {"createPage", "create_page"}
        and isinstance(call.get("args"), dict)
        and isinstance(call["args"].get("values"), dict)
        and call["args"]["values"].get("type", "page") == "page"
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

    requires_schema_verification = bool(
        recent_tool_names
        & {
            "updateUiSchema",
            "update_ui_schema",
            "insertUiSchemaAdjacent",
            "insert_ui_schema_adjacent",
        }
    ) or any(message.tool_call_id in page_route_tool_call_ids for message in trailing_tool_messages)

    return HumanMessage(
        content=(
            "你刚完成了数据页面变更。现在必须先做执行后校验，再继续总结或结束。"
            "请优先调用 `listPages` 校验刚才创建或更新的路由已经出现在当前可访问路由中；需要确认单个路由细节时再调用 `getPage`。"
            + (
                "如果你刚创建的是页面路由或修改了 UI Schema，你还需要调用 `getUiSchema`，并设置 `include_async_node=true`，校验页面 tab 内的 schema 和内容块是否已生效。"
                if requires_schema_verification
                else "只有在你本次明确修改了 UI Schema，或必须核对 schema 分支时，才调用 `getUiSchema`。"
            )
            + "如果 `getUiSchema` 返回 403 或 500，不要反复重试，直接在最终回答中明确标记为服务端校验失败。"
        )
    )

async def prepare_input(state: DataPageSubgraphState) -> Dict[str, Any]:
    input_data = state["input"]
    current_todos = input_data["currentTodos"]
    context = input_data["context"]
    additional_context = input_data.get("additionalContext", {})
    if not isinstance(additional_context, dict):
        additional_context = {}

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
    data_flow_res = previous_results.get("dataFlow")
    data_flow_str = f"数据流程设计结果：{data_flow_res}" if data_flow_res else ""

    task_description = f"""
## 任务列表

项目ID：{context.get('project_id')}

{tasks_description_str}

## 任务背景

{parent_task_str}

{product_design_str}

{data_structure_str}

{data_flow_str}

{collection_metas_desc}

## 任务要求

1. 根据所有任务内容、产品设计结果、数据结构设计结果和数据流程设计结果完成数据页面设计
2. 直接使用上下文中提供的Collections和Fields信息
3. 确保页面设计符合系统的业务逻辑、数据结构和用户体验要求
4. 为每个任务生成独立的设计结果
"""
    return {
        "messages": [HumanMessage(content=task_description)],
        "preloaded_skill_docs": build_preloaded_skill_docs_section(current_todos, additional_context),
    }

async def data_page_node(state: DataPageSubgraphState) -> Dict[str, Any]:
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

    system_message_content = build_data_page_system_prompt(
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
        operation="data_page_node",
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

async def should_continue(state: DataPageSubgraphState) -> str:
    last_message = state["messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tool_node"
    return END

workflow = StateGraph(DataPageSubgraphState)
workflow.add_node("prepare_input", prepare_input)
workflow.add_node("data_page", data_page_node)
workflow.add_node("tool_node", ToolNode(tools))

workflow.add_edge(START, "prepare_input")
workflow.add_edge("prepare_input", "data_page")
workflow.add_conditional_edges(
    "data_page",
    should_continue,
    {"tool_node": "tool_node", END: END}
)
workflow.add_edge("tool_node", "data_page")

graph = workflow.compile()

async def invoke_data_page(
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
    verification = result["output"]["verification"]
    if verification.get("performed") and verification.get("status") in {"partial", "failed"}:
        result["output"]["success"] = False
        if not result["output"].get("error"):
            result["output"]["error"] = (
                f"Deterministic verification {verification.get('status')} after data page mutation"
            )
    return result["output"]
