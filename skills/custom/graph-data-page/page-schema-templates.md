# Page Schema Templates

This file contains repo-oriented `pageSchema.properties` starter patterns that can be used directly with `createPage`.

Important note:
- `createPage` in this repo can work in two modes:
  - simplified mode: it wraps `pageSchema.properties` inside an auto-generated `Page -> Grid` shell
  - full-schema mode: if you pass a full `Page` root schema, the service reuses that page UID and derives route tabs from the schema
- so the payloads here focus on simplified seeding unless noted otherwise
- nested `x-uid` placeholders in seeded blocks are regenerated automatically at create time
- builder-only keys such as `x-toolbar`, `x-settings`, `x-initializer`, and `x-async` are stripped during create-time seeding
- for "完整可用页面"/management/list/form/details requests, these shell templates are only a starting point; do not stop here if the page still lacks real business blocks
- for management/CRUD pages, prefer `createPage.values.officialTemplate` first; use these `pageSchema.properties` starters only when the target page is not already covered by runtime official templates

## Prefer Official Templates First

Before reaching for the shell patterns below, check whether the page should be created through `officialTemplate`.

Current runtime-supported official templates:
- `basic_crud`
- `table_list`
- `filter_form`
- `create_form`
- `details_with_pagination`

Context-bound template, not for top-level standalone pages:
- `details`
- `edit_form`

Strong default:
- if the user asks for a "完整可用页面", management page, CRUD page, list page with filters/actions, or a standard admin page, prefer `officialTemplate: { name: "basic_crud", ... }`
- in current runtime, `basic_crud` already seeds:
  - a filter form block
  - generated filter fields
  - filter/reset actions
  - a table block
  - top create action
  - row view/edit/delete actions
  - popup create/edit/details blocks with generated fields

## Template 1: Empty Starter Grid

Use when:
- the user wants a page shell now
- detailed block composition will be added later

```javascript
{
  properties: {}
}
```

## Template 2: Markdown Intro Block

Use when:
- creating a landing page
- creating a placeholder business page with explanatory content

```javascript
{
  properties: {
    intro_block: {
      type: "void",
      title: "Introduction",
      "x-component": "Markdown.Void",
      "x-toolbar": "BlockSchemaToolbar",
      "x-settings": "blockSettings:markdown",
      "x-decorator": "CardItem",
      "x-uid": "intro_block_uid",
      "x-component-props": {
        content: "# Orders\\n\\nThis page is ready for later business block configuration."
      }
    }
  }
}
```

## Template 3: Two-Section Starter Layout

Use when:
- a page needs a top summary section and a lower workspace section
- the final data blocks will be refined later

```javascript
{
  properties: {
    summary_section: {
      type: "void",
      title: "Summary",
      "x-component": "Markdown.Void",
      "x-toolbar": "BlockSchemaToolbar",
      "x-settings": "blockSettings:markdown",
      "x-decorator": "CardItem",
      "x-uid": "summary_section_uid",
      "x-component-props": {
        content: "Summary section placeholder"
      }
    },
    workspace_section: {
      type: "void",
      title: "Workspace",
      "x-component": "Markdown.Void",
      "x-toolbar": "BlockSchemaToolbar",
      "x-settings": "blockSettings:markdown",
      "x-decorator": "CardItem",
      "x-uid": "workspace_section_uid",
      "x-component-props": {
        content: "Workspace section placeholder"
      }
    }
  }
}
```

## Template 4: CRUD Route Shell Pattern

Use when:
- the user wants a management page now
- you can create the route immediately, but the final table block still needs schema refinement

```javascript
{
  properties: {
    crud_shell_intro: {
      type: "void",
      title: "Orders Management",
      "x-component": "Markdown.Void",
      "x-toolbar": "BlockSchemaToolbar",
      "x-settings": "blockSettings:markdown",
      "x-decorator": "CardItem",
      "x-uid": "crud_shell_intro_uid",
      "x-component-props": {
        content: "This page route has been created. The next step is to patch UI schema into a full CRUD table layout."
      }
    }
  }
}
```

## Template 5: Details Route Shell Pattern

Use when:
- the page should become a record details page
- the route must exist immediately
- details block composition will be refined after creation

```javascript
{
  properties: {
    details_shell_intro: {
      type: "void",
      title: "Record Details",
      "x-component": "Markdown.Void",
      "x-toolbar": "BlockSchemaToolbar",
      "x-settings": "blockSettings:markdown",
      "x-decorator": "CardItem",
      "x-uid": "details_shell_intro_uid",
      "x-component-props": {
        content: "Details route shell created. Refine the UI schema into a Details block if exact field rendering is required."
      }
    }
  }
}
```

## Template 6: Form Route Shell Pattern

Use when:
- the user wants a dedicated entry/edit page
- a route shell is needed before final form schema customization

```javascript
{
  properties: {
    form_shell_intro: {
      type: "void",
      title: "Data Entry",
      "x-component": "Markdown.Void",
      "x-toolbar": "BlockSchemaToolbar",
      "x-settings": "blockSettings:markdown",
      "x-decorator": "CardItem",
      "x-uid": "form_shell_intro_uid",
      "x-component-props": {
        content: "Form route shell created. Patch the UI schema into a full FormV2 structure for production-grade entry."
      }
    }
  }
}
```

## UI Schema Fragment: Table-Oriented Block

Use when:
- you already have `schemaUid`
- you want to patch an existing page into a CRUD/table-oriented structure

Representative shape from NocoBase UI schema docs:

```javascript
{
  orders_table_block: {
    type: "void",
    "x-decorator": "TableBlockProvider",
    "x-decorator-props": {
      collection: "orders",
      resource: "orders",
      action: "list",
      params: { pageSize: 20 },
      rowKey: "id",
      showIndex: true,
      dragSort: false,
      disableTemplate: false
    },
    "x-component": "CardItem",
    properties: {
      actions: {
        type: "void",
        "x-component": "ActionBar"
      },
      table: {
        type: "array",
        "x-component": "TableV2",
        "x-component-props": {
          rowKey: "id",
          useProps: "{{ useTableBlockProps }}"
        },
        properties: {
          status: {
            type: "void",
            title: "Status",
            "x-component": "CollectionField",
            "x-collection-field": "orders.status"
          }
        }
      }
    }
  }
}
```

Note:
- this is the minimum renderable direction; provider/decorator placement matters
- do not replace this with made-up components such as `CollectionTable`
- for filter-heavy CRUD pages, pair the table structure with a filter form block

## UI Schema Fragment: Details-Oriented Block

Use when:
- patching an existing page into a details view

```javascript
{
  order_details_block: {
    type: "void",
    title: "Order Details",
    "x-decorator": "CardItem",
    "x-toolbar": "BlockSchemaToolbar",
    "x-settings": "blockSettings:details",
    "x-component": "Details",
    "x-uid": "order_details_block_uid"
  }
}
```

Note:
- NocoBase docs commonly pair details with `DetailsBlockProvider`, `Grid`, and sometimes `Pagination`

## UI Schema Fragment: Form-Oriented Block

Use when:
- patching an existing page into a create/edit page

```javascript
{
  order_form_block: {
    type: "void",
    title: "Order Form",
    "x-decorator": "CardItem",
    "x-toolbar": "BlockSchemaToolbar",
    "x-settings": "blockSettings:form",
    "x-component": "FormV2",
    "x-uid": "order_form_block_uid"
  }
}
```

Note:
- NocoBase docs commonly pair forms with `FormBlockProvider`, `Grid`, and create/update action bars

## LLM Usage Rule

- Use these templates only for direct `createPage` seeding
- Do not pretend these templates are a full replacement for mature table/form/details block configuration
- For true CRUD pages, prefer:
  1. create route shell
  2. inspect schema
  3. patch schema to final structure
- Use the UI schema fragments here as starting shapes, not as guaranteed final production schema

## Best-Fit Situations

Good fit:
- first-pass business module page
- menu-ready route that should exist immediately
- placeholder page that later gets deeper block configuration

Poor fit:
- exact table field/action requirements
- complex detail/form interactions
- production-grade multi-block pages that require schema inspection and targeted patching

## Practical LLM Decision Rule

- If the user needs a page to exist right away, create a route using one of the route-shell templates
- If the user needs a fully functional CRUD/details/form experience, continue by patching the schema with the relevant UI schema fragment pattern
- Never claim a full CRUD page is complete if only the route shell has been created
- When checking the result of a newly created page, read it back with `getUiSchema(include_async_node=true)` so tab content is included
