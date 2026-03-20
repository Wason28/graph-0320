from src.graph.utils.nocobase_page_official import (
    build_basic_crud_page_schema,
    build_create_form_block_schema,
    build_details_block_schema,
    build_edit_form_block_schema,
    build_filter_form_block_schema,
    build_official_page_guardrails_markdown,
    build_table_block_schema,
    collect_page_schema_unknown_values,
    get_official_page_schema_catalog,
    select_official_seed_fields,
)


def test_official_page_catalog_contains_core_crud_names():
    catalog = get_official_page_schema_catalog()

    assert "TableBlockProvider" in catalog["x-decorator"]
    assert "FilterFormBlockProvider" in catalog["x-decorator"]
    assert "FormBlockProvider" in catalog["x-decorator"]
    assert "DetailsBlockProvider" in catalog["x-decorator"]
    assert "TableV2" in catalog["x-component"]
    assert "FormV2" in catalog["x-component"]
    assert "Details" in catalog["x-component"]
    assert "useTableBlockProps" in catalog["x-use-component-props"]
    assert "useCreateFormBlockProps" in catalog["x-use-component-props"]
    assert "useEditFormBlockProps" in catalog["x-use-component-props"]
    assert "useDetailsProps" in catalog["x-use-component-props"]


def test_official_guardrails_markdown_mentions_official_only_contract():
    text = build_official_page_guardrails_markdown()

    assert "Only use page schema names observed in the local `nocobase-main` code/docs" in text
    assert "table_list" in text
    assert "filter_form" in text
    assert "`x-component`" in text


def test_basic_crud_page_schema_uses_only_official_names():
    schema = build_basic_crud_page_schema(
        "orders",
        fields=[
            {"name": "order_no", "title": "订单号"},
            {"name": "status", "title": "状态"},
        ],
    )

    assert collect_page_schema_unknown_values(schema) == []

    tab = next(iter(schema["properties"].values()))
    filter_row = list(tab["properties"].values())[0]
    table_row = list(tab["properties"].values())[1]
    filter_col = next(iter(filter_row["properties"].values()))
    table_col = next(iter(table_row["properties"].values()))
    filter_block = filter_col["properties"]["filter_form_block"]
    table_block = table_col["properties"]["table_block"]
    filter_form = next(iter(filter_block["properties"].values()))
    filter_grid = filter_form["properties"]["grid"]
    filter_actions = next(
        value for key, value in filter_form["properties"].items() if key != "grid"
    )["properties"]
    top_actions = table_block["properties"]["actions"]["properties"]
    create_action = next(iter(top_actions.values()))
    row_actions = table_block["properties"]["table"]["properties"]["actions"]["properties"]["actions"]["properties"]

    filter_field_row = next(iter(filter_grid["properties"].values()))
    filter_field_col = next(iter(filter_field_row["properties"].values()))
    filter_field = filter_field_col["properties"]["order_no"]

    assert filter_field["x-settings"] == "fieldSettings:FilterFormItem"
    assert filter_field["x-use-decorator-props"] == "useFormItemProps"
    assert {action.get("title") for action in filter_actions.values()} == {'{{ t("Filter") }}', '{{ t("Reset") }}'}
    assert create_action["x-action"] == "create"
    assert {action["x-action"] for action in row_actions.values()} == {"view", "update", "destroy"}


def test_individual_official_block_templates_use_only_official_names():
    schemas = [
        build_table_block_schema("orders", fields=[{"name": "status", "title": "状态"}]),
        build_filter_form_block_schema("orders"),
        build_create_form_block_schema("orders"),
        build_edit_form_block_schema("orders"),
        build_details_block_schema("orders"),
        build_details_block_schema("orders", with_pagination=True),
    ]

    for schema in schemas:
        assert collect_page_schema_unknown_values(schema) == []


def test_select_official_seed_fields_skips_relation_like_fields():
    fields = [
        {"name": "order_no", "title": "订单号", "interface": "input"},
        {"name": "customer", "title": "客户", "interface": "m2o", "target": "customers"},
        {
            "name": "attachment",
            "title": "附件",
            "uiSchema": {"x-component": "AssociationField", "x-component-props": {"fieldNames": {"label": "title"}}},
        },
    ]

    assert [field["name"] for field in select_official_seed_fields(fields)] == ["order_no"]


def test_form_and_details_block_seed_only_scalar_fields():
    fields = [
        {"name": "order_no", "title": "订单号", "interface": "input"},
        {"name": "status", "title": "状态", "interface": "select"},
        {"name": "customer", "title": "客户", "interface": "m2o", "target": "customers"},
    ]

    details_block = build_details_block_schema("orders", fields=fields)
    details_form = next(iter(details_block["properties"].values()))
    details_grid = details_form["properties"]["grid"]["properties"]
    details_field_names = [
        next(iter(next(iter(row["properties"].values()))["properties"].keys()))
        for row in details_grid.values()
    ]

    create_block = build_create_form_block_schema("orders", fields=fields)
    create_form = next(iter(create_block["properties"].values()))
    create_grid = create_form["properties"]["grid"]["properties"]
    create_field_names = [
        next(iter(next(iter(row["properties"].values()))["properties"].keys()))
        for row in create_grid.values()
    ]

    assert details_field_names == ["order_no", "status"]
    assert create_field_names == ["order_no", "status"]


def test_unknown_values_detector_rejects_invented_page_schema_names():
    schema = {
        "x-component": "Page",
        "properties": {
            "tab_1": {
                "x-component": "Grid",
                "properties": {
                    "bad_block": {
                        "x-component": "CollectionTable",
                    }
                },
            }
        },
    }

    errors = collect_page_schema_unknown_values(schema)
    assert any("CollectionTable" in error for error in errors)
