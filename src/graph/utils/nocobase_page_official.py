import os
import re
from copy import deepcopy
from functools import lru_cache
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set

from .uid_utils import uid


OFFICIAL_SCHEMA_KEYS: Sequence[str] = (
    "x-component",
    "x-decorator",
    "x-designer",
    "x-initializer",
    "x-use-decorator-props",
    "x-use-component-props",
    "x-settings",
    "x-toolbar",
)

_CRUD_RELEVANT_KEYS: Sequence[str] = (
    "x-component",
    "x-decorator",
    "x-designer",
    "x-initializer",
    "x-use-decorator-props",
    "x-use-component-props",
)

_CRUD_TEMPLATE_NAMES: Sequence[str] = (
    "table_list",
    "filter_form",
    "create_form",
    "edit_form",
    "details",
    "details_with_pagination",
)

_RELATION_FIELD_INTERFACES: Set[str] = {
    "o2o",
    "oho",
    "obo",
    "m2o",
    "m2m",
    "hasOne",
    "belongsTo",
    "belongsToMany",
    "hasMany",
    "subTable",
}


def _repo_root() -> str:
    current_file = os.path.abspath(__file__)
    utils_dir = os.path.dirname(current_file)
    graph_dir = os.path.dirname(utils_dir)
    src_dir = os.path.dirname(graph_dir)
    project_dir = os.path.dirname(src_dir)
    return os.path.dirname(project_dir)


def _official_scan_roots() -> List[str]:
    root = _repo_root()
    return [
        os.path.join(root, "nocobase-main", "packages", "core", "client", "src", "block-provider"),
        os.path.join(root, "nocobase-main", "packages", "core", "client", "src", "modules", "blocks"),
        os.path.join(root, "nocobase-main", "packages", "core", "client", "src", "modules", "actions"),
        os.path.join(
            root,
            "nocobase-main",
            "packages",
            "core",
            "client",
            "src",
            "application",
            "schema-initializer",
            "CompatibleSchemaInitializer.tsx",
        ),
        os.path.join(root, "nocobase-main", "packages", "core", "test", "src", "e2e", "templatesOfPage.ts"),
    ]


def _iter_official_files() -> Iterable[str]:
    for root in _official_scan_roots():
        if not os.path.exists(root):
            continue
        if os.path.isfile(root):
            yield root
            continue
        for current_root, _, filenames in os.walk(root):
            for filename in filenames:
                if filename.endswith((".ts", ".tsx", ".md")):
                    yield os.path.join(current_root, filename)


@lru_cache(maxsize=1)
def get_official_page_schema_catalog() -> Dict[str, Set[str]]:
    catalog: Dict[str, Set[str]] = {key: set() for key in OFFICIAL_SCHEMA_KEYS}

    for path in _iter_official_files():
        try:
            with open(path, "r", encoding="utf-8") as file:
                content = file.read()
        except Exception:
            continue

        for key in OFFICIAL_SCHEMA_KEYS:
            patterns = [
                rf"['\"]{re.escape(key)}['\"]\s*:\s*['\"]([^'\"]+)['\"]",
                rf"{re.escape(key)}\s*:\s*['\"]([^'\"]+)['\"]",
            ]
            for pattern in patterns:
                for match in re.finditer(pattern, content):
                    value = match.group(1).strip()
                    if value:
                        catalog[key].add(value)

    return catalog


def is_official_page_schema_value(key: str, value: str) -> bool:
    if key not in OFFICIAL_SCHEMA_KEYS:
        return True
    return value in get_official_page_schema_catalog().get(key, set())


def build_official_page_guardrails_markdown() -> str:
    catalog = get_official_page_schema_catalog()
    lines = [
        "## Official NocoBase Page Contract",
        "",
        "- Only use page schema names observed in the local `nocobase-main` code/docs; never invent components, decorators, designers, initializers, hooks, settings, or toolbars.",
        f"- Supported official template families currently implemented in code: {', '.join(_CRUD_TEMPLATE_NAMES)}.",
        "- If a required page structure cannot be expressed with the official names below, report that limitation instead of guessing.",
        "",
        "### Official Schema Names (CRUD-relevant subset)",
    ]

    for key in _CRUD_RELEVANT_KEYS:
        values = sorted(catalog.get(key, set()))
        if not values:
            continue
        picked = [value for value in values if value in {
            "Page",
            "Grid",
            "Grid.Row",
            "Grid.Col",
            "CardItem",
            "ActionBar",
            "TableV2",
            "TableV2.Column",
            "FormV2",
            "Details",
            "Pagination",
            "CollectionField",
            "Action",
            "Action.Container",
            "Action.Container.Footer",
            "TableBlockProvider",
            "FilterFormBlockProvider",
            "FormBlockProvider",
            "DetailsBlockProvider",
            "TableV2.Column.Decorator",
            "TableV2.Column.ActionBar",
            "FormItem",
            "DndContext",
            "TableBlockDesigner",
            "TableV2.Column.Designer",
            "TableV2.ActionColumnDesigner",
            "Action.Designer",
            "page:addBlock",
            "table:configureActions",
            "table:configureColumns",
            "filterForm:configureFields",
            "filterForm:configureActions",
            "form:configureFields",
            "createForm:configureActions",
            "editForm:configureActions",
            "details:configureFields",
            "details:configureActions",
            "useTableBlockDecoratorProps",
            "useTableBlockProps",
            "useFilterFormBlockDecoratorProps",
            "useFilterFormBlockProps",
            "useCreateFormBlockDecoratorProps",
            "useCreateFormBlockProps",
            "useEditFormBlockDecoratorProps",
            "useEditFormBlockProps",
            "useDetailsDecoratorProps",
            "useDetailsProps",
            "useFilterBlockActionProps",
            "useResetBlockActionProps",
            "useFormItemProps",
            "useDetailsWithPaginationDecoratorProps",
            "useDetailsWithPaginationProps",
        }]
        if not picked:
            continue
        lines.append(f"- `{key}`: {', '.join(f'`{value}`' for value in picked)}")

    return "\n".join(lines)


def _json_schema_node(
    *,
    schema_type: str = "void",
    component: Optional[str] = None,
    decorator: Optional[str] = None,
    title: Optional[str] = None,
    properties: Optional[Dict[str, Any]] = None,
    index: Optional[int] = None,
) -> Dict[str, Any]:
    node: Dict[str, Any] = {
        "_isJSONSchemaObject": True,
        "version": "2.0",
        "type": schema_type,
        "x-uid": uid(),
        "x-async": False,
    }
    if component is not None:
        node["x-component"] = component
    if decorator is not None:
        node["x-decorator"] = decorator
    if title is not None:
        node["title"] = title
    if properties is not None:
        node["properties"] = properties
    if index is not None:
        node["x-index"] = index
    return node


def _is_relation_like_field(field: Dict[str, Any]) -> bool:
    interface = field.get("interface")
    if isinstance(interface, str) and interface in _RELATION_FIELD_INTERFACES:
        return True

    if field.get("target") or field.get("treeChildren"):
        return True

    ui_schema = field.get("uiSchema")
    if not isinstance(ui_schema, dict):
        return False

    component = ui_schema.get("x-component")
    if isinstance(component, str) and "AssociationField" in component:
        return True

    component_props = ui_schema.get("x-component-props")
    if isinstance(component_props, dict) and "fieldNames" in component_props:
        return True

    return False


def select_official_seed_fields(
    fields: Optional[List[Dict[str, Any]]],
    *,
    allow_relation_fields: bool = False,
) -> List[Dict[str, Any]]:
    selected: List[Dict[str, Any]] = []
    for field in fields or []:
        if not isinstance(field, dict):
            continue
        field_name = field.get("name")
        if not isinstance(field_name, str) or not field_name.strip():
            continue
        if not allow_relation_fields and _is_relation_like_field(field):
            continue
        selected.append(field)
    return selected


def build_table_column_schema(collection_name: str, field_name: str, title: Optional[str] = None, index: int = 1) -> Dict[str, Any]:
    field_node = _json_schema_node(schema_type="string", component="CollectionField", title=title, index=1)
    field_node["x-collection-field"] = f"{collection_name}.{field_name}"
    field_node["x-component-props"] = {"style": {"width": "100%"}, "ellipsis": True}
    field_node["x-read-pretty"] = True
    field_node["x-decorator"] = None
    field_node["x-decorator-props"] = {"labelStyle": {"display": "none"}}

    column = _json_schema_node(component="TableV2.Column", decorator="TableV2.Column.Decorator", title=title, index=index)
    column["x-designer"] = "TableV2.Column.Designer"
    column["x-toolbar"] = "TableColumnSchemaToolbar"
    column["x-settings"] = "fieldSettings:TableColumn"
    column["properties"] = {field_name: field_node}
    return column


def _build_form_or_details_field(collection_name: str, field_name: str, title: Optional[str], index: int) -> Dict[str, Any]:
    field_node = _json_schema_node(schema_type="string", component="CollectionField", title=title, index=1)
    field_node["x-toolbar"] = "FormItemSchemaToolbar"
    field_node["x-settings"] = "fieldSettings:FormItem"
    field_node["x-decorator"] = "FormItem"
    field_node["x-collection-field"] = f"{collection_name}.{field_name}"
    field_node["x-component-props"] = {}

    col = _json_schema_node(component="Grid.Col", index=1)
    col["properties"] = {field_name: field_node}

    row = _json_schema_node(component="Grid.Row", index=index)
    row["properties"] = {uid(): col}
    return row


def build_field_grid_schema(collection_name: str, fields: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
    grid = _json_schema_node(component="Grid", index=1)
    grid["x-initializer"] = "form:configureFields"
    grid["properties"] = {}
    for index, field in enumerate(fields or [], start=1):
        field_name = field["name"]
        grid["properties"][uid()] = _build_form_or_details_field(
            collection_name,
            field_name,
            field.get("title"),
            index,
        )
    return grid


def build_details_field_grid_schema(collection_name: str, fields: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
    grid = _json_schema_node(component="Grid", index=2)
    grid["x-initializer"] = "details:configureFields"
    grid["properties"] = {}
    for index, field in enumerate(fields or [], start=1):
        field_name = field["name"]
        grid["properties"][uid()] = _build_form_or_details_field(
            collection_name,
            field_name,
            field.get("title"),
            index,
        )
    return grid


def _build_filter_field(collection_name: str, field_name: str, title: Optional[str], index: int) -> Dict[str, Any]:
    field_node = _json_schema_node(schema_type="string", component="CollectionField", index=1)
    if title:
        field_node["title"] = title
    field_node["required"] = False
    field_node["x-toolbar"] = "FormItemSchemaToolbar"
    field_node["x-settings"] = "fieldSettings:FilterFormItem"
    field_node["x-decorator"] = "FormItem"
    field_node["x-use-decorator-props"] = "useFormItemProps"
    field_node["x-collection-field"] = f"{collection_name}.{field_name}"
    field_node["x-component-props"] = {"utc": False}

    col = _json_schema_node(component="Grid.Col", index=1)
    col["properties"] = {field_name: field_node}

    row = _json_schema_node(component="Grid.Row", index=index)
    row["properties"] = {uid(): col}
    return row


def build_filter_field_grid_schema(collection_name: str, fields: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
    grid = _json_schema_node(component="Grid", index=1)
    grid["x-initializer"] = "filterForm:configureFields"
    grid["properties"] = {}
    for index, field in enumerate(fields or [], start=1):
        field_name = field["name"]
        grid["properties"][uid()] = _build_filter_field(
            collection_name,
            field_name,
            field.get("title"),
            index,
        )
    return grid


def _wrap_block_in_popup_grid(block_name: str, block: Dict[str, Any], *, add_new_mode: bool) -> Dict[str, Any]:
    grid = _json_schema_node(component="Grid", index=1)
    grid["x-initializer"] = "popup:addNew:addBlock" if add_new_mode else "popup:common:addBlock"
    row = _json_schema_node(component="Grid.Row", index=1)
    col = _json_schema_node(component="Grid.Col", index=1)
    col["properties"] = {block_name: block}
    row["properties"] = {uid(): col}
    grid["properties"] = {uid(): row}
    return grid


def _build_popup_tabs(title: str, grid_initializer: str, block_name: str, block: Dict[str, Any]) -> Dict[str, Any]:
    tab = _json_schema_node(component="Tabs.TabPane", title=title, index=1)
    tab["x-designer"] = "Tabs.Designer"
    tab["x-component-props"] = {}
    tab["properties"] = {
        "grid": _wrap_block_in_popup_grid(block_name, block, add_new_mode=grid_initializer == "popup:addNew:addBlock")
    }

    tabs = _json_schema_node(component="Tabs", index=1)
    tabs["x-component-props"] = {}
    tabs["x-initializer"] = "popup:addTab"
    if grid_initializer == "popup:addNew:addBlock":
        tabs["x-initializer-props"] = {"gridInitializer": "popup:addNew:addBlock"}
    tabs["properties"] = {"tab1": tab}
    return tabs


def build_create_action_schema(collection_name: str, *, data_source: str = "main", fields: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
    action = _json_schema_node(component="Action", index=1)
    action["title"] = "{{t('Add new')}}"
    action["x-action"] = "create"
    action["x-acl-action"] = "create"
    action["x-toolbar"] = "ActionSchemaToolbar"
    action["x-settings"] = "actionSettings:addNew"
    action["x-decorator"] = "ACLActionProvider"
    action["x-component-props"] = {
        "openMode": "drawer",
        "type": "primary",
        "component": "CreateRecordAction",
        "icon": "PlusOutlined",
    }
    action["x-acl-action-props"] = {"skipScopeCheck": True}
    action["x-align"] = "right"
    drawer = _json_schema_node(component="Action.Container", title='{{ t("Add record") }}', index=1)
    drawer["x-component-props"] = {"className": "nb-action-popup"}
    drawer["properties"] = {
        "tabs": _build_popup_tabs(
            '{{t("Add new")}}',
            "popup:addNew:addBlock",
            "create_form_block",
            build_create_form_block_schema(collection_name, data_source=data_source, fields=fields),
        )
    }
    action["properties"] = {"drawer": drawer}
    return action


def build_view_action_schema(collection_name: str, *, data_source: str = "main", fields: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
    action = _json_schema_node(component="Action.Link", index=1)
    action["title"] = "View record"
    action["x-action"] = "view"
    action["x-toolbar"] = "ActionSchemaToolbar"
    action["x-settings"] = "actionSettings:view"
    action["x-decorator"] = "ACLActionProvider"
    action["x-designer-props"] = {"linkageAction": True}
    action["x-component-props"] = {"openMode": "drawer", "danger": False}
    drawer = _json_schema_node(component="Action.Container", title='{{ t("View record") }}', index=1)
    drawer["x-component-props"] = {"className": "nb-action-popup"}
    drawer["properties"] = {
        "tabs": _build_popup_tabs(
            '{{t("Details")}}',
            "popup:common:addBlock",
            "details_block",
            build_details_block_schema(collection_name, data_source=data_source, fields=fields),
        )
    }
    action["properties"] = {"drawer": drawer}
    return action


def build_update_action_schema(collection_name: str, *, data_source: str = "main", fields: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
    action = _json_schema_node(component="Action.Link", index=2)
    action["title"] = '{{ t("Edit") }}'
    action["x-action"] = "update"
    action["x-acl-action"] = "update"
    action["x-toolbar"] = "ActionSchemaToolbar"
    action["x-settings"] = "actionSettings:edit"
    action["x-decorator"] = "ACLActionProvider"
    action["x-designer-props"] = {"linkageAction": True}
    action["x-component-props"] = {"openMode": "drawer", "icon": "EditOutlined"}
    drawer = _json_schema_node(component="Action.Container", title='{{ t("Edit record") }}', index=1)
    drawer["x-component-props"] = {"className": "nb-action-popup"}
    drawer["properties"] = {
        "tabs": _build_popup_tabs(
            '{{t("Edit")}}',
            "popup:common:addBlock",
            "edit_form_block",
            build_edit_form_block_schema(collection_name, data_source=data_source, fields=fields),
        )
    }
    action["properties"] = {"drawer": drawer}
    return action


def build_destroy_action_schema() -> Dict[str, Any]:
    action = _json_schema_node(component="Action.Link", index=3)
    action["title"] = '{{ t("Delete") }}'
    action["x-action"] = "destroy"
    action["x-component-props"] = {
        "icon": "DeleteOutlined",
        "confirm": {
            "title": "{{t('Delete record')}}",
            "content": "{{t('Are you sure you want to delete it?')}}",
        },
        "refreshDataBlockRequest": True,
    }
    action["x-use-component-props"] = "useDestroyActionProps"
    action["x-toolbar"] = "ActionSchemaToolbar"
    action["x-settings"] = "actionSettings:delete"
    action["x-decorator"] = "ACLActionProvider"
    action["x-designer-props"] = {"linkageAction": True}
    action["x-action-settings"] = {"triggerWorkflows": []}
    return action


def build_table_block_schema(
    collection_name: str,
    *,
    data_source: str = "main",
    fields: Optional[List[Dict[str, str]]] = None,
    include_action_column: bool = False,
    include_create_action: bool = False,
    include_row_actions: bool = False,
) -> Dict[str, Any]:
    field_defs = select_official_seed_fields(fields) or [{"name": "id", "title": "ID"}]

    columns: Dict[str, Any] = {}
    for index, field_def in enumerate(field_defs, start=1):
        field_name = field_def["name"]
        columns[field_name] = build_table_column_schema(
            collection_name,
            field_name,
            title=field_def.get("title"),
            index=index,
        )

    if include_action_column:
        action_column = _json_schema_node(component="TableV2.Column", decorator="TableV2.Column.ActionBar", title='{{ t("Actions") }}', index=len(columns) + 1)
        action_column["x-designer"] = "TableV2.ActionColumnDesigner"
        action_column["x-action-column"] = "actions"
        action_column["x-initializer"] = "table:configureItemActions"
        action_space = _json_schema_node(component="Space", decorator="DndContext", index=1)
        action_space["x-component-props"] = {"split": "|"}
        action_space["properties"] = {}
        if include_row_actions:
            action_space["properties"] = {
                uid(): build_view_action_schema(collection_name, data_source=data_source, fields=field_defs),
                uid(): build_update_action_schema(collection_name, data_source=data_source, fields=field_defs),
                uid(): build_destroy_action_schema(),
            }
        action_column["properties"] = {"actions": action_space}
        columns["actions"] = action_column

    table = _json_schema_node(schema_type="array", component="TableV2", index=2)
    table["x-initializer"] = "table:configureColumns"
    table["x-use-component-props"] = "useTableBlockProps"
    table["x-component-props"] = {"rowKey": "id", "rowSelection": {"type": "checkbox"}}
    table["properties"] = columns

    action_bar = _json_schema_node(component="ActionBar", index=1)
    action_bar["x-initializer"] = "table:configureActions"
    action_bar["x-component-props"] = {"style": {"marginBottom": "var(--nb-spacing)"}}
    action_bar["properties"] = {}
    if include_create_action:
        action_bar["properties"][uid()] = build_create_action_schema(collection_name, data_source=data_source, fields=field_defs)

    block = _json_schema_node(component="CardItem", decorator="TableBlockProvider", index=1)
    block["x-acl-action"] = f"{collection_name}:list"
    block["x-use-decorator-props"] = "useTableBlockDecoratorProps"
    block["x-decorator-props"] = {
        "dataSource": data_source,
        "collection": collection_name,
        "resource": collection_name,
        "action": "list",
        "params": {"pageSize": 20},
        "rowKey": "id",
        "showIndex": True,
        "dragSort": False,
        "disableTemplate": False,
    }
    block["x-designer"] = "TableBlockDesigner"
    block["x-filter-targets"] = []
    block["properties"] = {"actions": action_bar, "table": table}
    return block


def build_filter_submit_action_schema() -> Dict[str, Any]:
    action = _json_schema_node(component="Action", index=1)
    action["title"] = '{{ t("Filter") }}'
    action["x-action"] = "submit"
    action["x-use-component-props"] = "useFilterBlockActionProps"
    action["x-designer"] = "Action.Designer"
    action["x-component-props"] = {"type": "primary", "htmlType": "submit"}
    return action


def build_filter_reset_action_schema() -> Dict[str, Any]:
    action = _json_schema_node(component="Action", index=2)
    action["title"] = '{{ t("Reset") }}'
    action["x-use-component-props"] = "useResetBlockActionProps"
    action["x-designer"] = "Action.Designer"
    return action


def build_filter_form_block_schema(
    collection_name: str,
    *,
    data_source: str = "main",
    fields: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    field_defs = select_official_seed_fields(fields)
    form = _json_schema_node(component="FormV2", index=1)
    form["x-use-component-props"] = "useFilterFormBlockProps"
    form["properties"] = {
        "grid": build_filter_field_grid_schema(collection_name, field_defs),
        uid(): {
            **_json_schema_node(component="ActionBar", index=2),
            "x-initializer": "filterForm:configureActions",
            "x-component-props": {
                "layout": "one-column",
                "style": {"float": "right", "overflow": "hidden"},
            },
            "properties": {
                uid(): build_filter_submit_action_schema(),
                uid(): build_filter_reset_action_schema(),
            },
        },
    }

    block = _json_schema_node(component="CardItem", decorator="FilterFormBlockProvider", index=1)
    block["x-use-decorator-props"] = "useFilterFormBlockDecoratorProps"
    block["x-decorator-props"] = {"dataSource": data_source, "collection": collection_name}
    block["x-toolbar"] = "BlockSchemaToolbar"
    block["x-settings"] = "blockSettings:filterForm"
    block["x-filter-targets"] = []
    block["properties"] = {uid(): form}
    return block


def build_create_submit_action_schema() -> Dict[str, Any]:
    action = _json_schema_node(component="Action", index=1)
    action["title"] = '{{ t("Submit") }}'
    action["x-action"] = "submit"
    action["x-use-component-props"] = "useCreateActionProps"
    action["x-toolbar"] = "ActionSchemaToolbar"
    action["x-settings"] = "actionSettings:createSubmit"
    action["x-component-props"] = {"type": "primary", "htmlType": "submit"}
    return action


def build_update_submit_action_schema() -> Dict[str, Any]:
    action = _json_schema_node(component="Action", index=1)
    action["title"] = '{{ t("Submit") }}'
    action["x-action"] = "submit"
    action["x-use-component-props"] = "useUpdateActionProps"
    action["x-toolbar"] = "ActionSchemaToolbar"
    action["x-settings"] = "actionSettings:updateSubmit"
    action["x-component-props"] = {"type": "primary", "htmlType": "submit"}
    action["x-action-settings"] = {"triggerWorkflows": []}
    return action


def _build_form_block_schema(
    collection_name: str,
    *,
    data_source: str,
    mode: str,
    fields: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    field_defs = select_official_seed_fields(fields)
    if mode == "create":
        acl_action = f"{collection_name}:create"
        decorator_props_hook = "useCreateFormBlockDecoratorProps"
        component_props_hook = "useCreateFormBlockProps"
        settings = "blockSettings:createForm"
        action_initializer = "createForm:configureActions"
        action_scope = {"skipScopeCheck": True}
        submit_action = build_create_submit_action_schema()
    else:
        acl_action = f"{collection_name}:update"
        decorator_props_hook = "useEditFormBlockDecoratorProps"
        component_props_hook = "useEditFormBlockProps"
        settings = "blockSettings:editForm"
        action_initializer = "editForm:configureActions"
        action_scope = {"skipScopeCheck": False}
        submit_action = build_update_submit_action_schema()

    form = _json_schema_node(component="FormV2", index=1)
    form["x-use-component-props"] = component_props_hook
    form["properties"] = {
        "grid": build_field_grid_schema(collection_name, field_defs),
        uid(): {
            **_json_schema_node(component="ActionBar", index=2),
            "x-initializer": action_initializer,
            "x-component-props": {"layout": "one-column"},
            "properties": {uid(): submit_action},
        },
    }

    block = _json_schema_node(component="CardItem", decorator="FormBlockProvider", index=1)
    block["x-acl-action-props"] = action_scope
    block["x-acl-action"] = acl_action
    block["x-use-decorator-props"] = decorator_props_hook
    block["x-decorator-props"] = {
        "dataSource": data_source,
        "collection": collection_name,
        "action": "get" if mode == "edit" else None,
    }
    if mode == "create":
        block["x-decorator-props"].pop("action", None)
    block["x-toolbar"] = "BlockSchemaToolbar"
    block["x-settings"] = settings
    block["properties"] = {uid(): form}
    return block


def build_create_form_block_schema(
    collection_name: str,
    *,
    data_source: str = "main",
    fields: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    return _build_form_block_schema(collection_name, data_source=data_source, mode="create", fields=fields)


def build_edit_form_block_schema(
    collection_name: str,
    *,
    data_source: str = "main",
    fields: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    return _build_form_block_schema(collection_name, data_source=data_source, mode="edit", fields=fields)


def build_details_block_schema(
    collection_name: str,
    *,
    data_source: str = "main",
    fields: Optional[List[Dict[str, str]]] = None,
    with_pagination: bool = False,
) -> Dict[str, Any]:
    field_defs = select_official_seed_fields(fields)
    details = _json_schema_node(component="Details", index=1)
    details["x-read-pretty"] = True
    details["x-use-component-props"] = "useDetailsWithPaginationProps" if with_pagination else "useDetailsProps"
    details["properties"] = {
        uid(): {
            **_json_schema_node(component="ActionBar", index=1),
            "x-initializer": "details:configureActions",
            "x-component-props": {"style": {"marginBottom": 24}},
            "properties": {},
        },
        "grid": build_details_field_grid_schema(collection_name, field_defs),
    }
    if with_pagination:
        details["properties"]["pagination"] = {
            **_json_schema_node(component="Pagination", index=3),
            "x-use-component-props": "useDetailsPaginationProps",
        }

    block = _json_schema_node(component="CardItem", decorator="DetailsBlockProvider", index=1)
    block["x-acl-action"] = f"{collection_name}:{'view' if with_pagination else 'get'}"
    block["x-use-decorator-props"] = (
        "useDetailsWithPaginationDecoratorProps" if with_pagination else "useDetailsDecoratorProps"
    )
    block["x-decorator-props"] = {
        "dataSource": data_source,
        "collection": collection_name,
        "readPretty": True,
        "action": "list" if with_pagination else "get",
    }
    if with_pagination:
        block["x-decorator-props"]["params"] = {"pageSize": 1}
    block["x-toolbar"] = "BlockSchemaToolbar"
    block["x-settings"] = "blockSettings:detailsWithPagination" if with_pagination else "blockSettings:details"
    block["properties"] = {uid(): details}
    return block


def build_basic_crud_page_schema(
    collection_name: str,
    *,
    fields: Optional[List[Dict[str, str]]] = None,
    data_source: str = "main",
    include_filter: bool = True,
) -> Dict[str, Any]:
    tab_key = uid()
    page_schema = _json_schema_node(component="Page")
    tab = _json_schema_node(component="Grid", index=1)
    tab["x-initializer"] = "page:addBlock"

    rows: Dict[str, Any] = {}
    row_index = 1
    if include_filter:
        filter_row = _json_schema_node(component="Grid.Row", index=row_index)
        filter_col = _json_schema_node(component="Grid.Col", index=1)
        filter_col["properties"] = {
            "filter_form_block": build_filter_form_block_schema(
                collection_name,
                data_source=data_source,
                fields=fields,
            )
        }
        filter_row["properties"] = {uid(): filter_col}
        rows[uid()] = filter_row
        row_index += 1

    table_row = _json_schema_node(component="Grid.Row", index=row_index)
    table_col = _json_schema_node(component="Grid.Col", index=1)
    table_col["properties"] = {
        "table_block": build_table_block_schema(
            collection_name,
            data_source=data_source,
            fields=fields,
            include_action_column=True,
            include_create_action=True,
            include_row_actions=True,
        )
    }
    table_row["properties"] = {uid(): table_col}
    rows[uid()] = table_row

    tab["properties"] = rows
    page_schema["properties"] = {tab_key: tab}
    return page_schema


def collect_page_schema_unknown_values(schema: Dict[str, Any]) -> List[str]:
    catalog = get_official_page_schema_catalog()
    errors: List[str] = []

    def visit(node: Any) -> None:
        if isinstance(node, dict):
            for key in OFFICIAL_SCHEMA_KEYS:
                value = node.get(key)
                if isinstance(value, str) and value not in catalog.get(key, set()):
                    errors.append(f"unsupported official value for `{key}`: `{value}`")
            for child in node.values():
                visit(child)
        elif isinstance(node, list):
            for child in node:
                visit(child)

    visit(schema)
    deduped: List[str] = []
    for error in errors:
        if error not in deduped:
            deduped.append(error)
    return deduped
