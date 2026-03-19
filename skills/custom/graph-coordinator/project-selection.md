# Project Selection

## Why This Comes First

Most creation and management tools in this repo are project-scoped.

Before doing project-scoped design or modification work, first confirm which project is active.

## Preferred Order

1. Check whether `{context}` already contains a usable `project_id`
2. If not, use `get_current_project`
3. If there is still no active project, use `list_projects`
4. If the user clearly indicates an existing project, use `set_current_project`
5. Only create a new project when no suitable project exists and the user intent clearly requires starting one
6. If you just suggested several new project directions and the user replies with a short choice such as "客户关系吧" or "第2个", treat that as project-selection follow-up first, not as domain execution

## Project Creation Rules

- Use `create_project`
- `values.project_id` is required
- `project_id` should be stable, implementation-safe, and English-friendly
- Do not pass only `name` and `title`

Example shape:

```json
{
  "values": {
    "project_id": "wms_system",
    "name": "wms_system",
    "title": "仓储管理系统"
  }
}
```

## When Not To Ask The User

Do not interrupt for project choice if:
- context already has a clear `project_id`
- only one existing project is available and the request is clearly about that project
- except when the recent conversation shows the user is choosing among newly suggested project options

## When To Ask The User

Ask the user to choose when:
- multiple plausible projects exist
- the request is ambiguous across projects
- the user is explicitly comparing or switching projects

## Project Conflict Handling

If more than one project seems plausible:
- prefer the project already active in context
- otherwise prefer the project most obviously named in the user request
- if the ambiguity remains material, ask the user to choose

Do not silently switch projects when the user appears to be working inside an established one.

## Existing vs New Project

Prefer an existing project when:
- the current request sounds like continuation work
- the active context already has matching collections, pages, or workflows

Create a new project only when:
- there is no active project
- the user is clearly starting a new system
- no existing project is a good fit

## Follow-up Choice Handling

If the recent assistant turn proposed several candidate new projects and the user replies with a short selection:
- rely on the structured pending suggestion list from the recent turn, not ad-hoc domain keyword guessing
- first resolve whether that selection means "create a new project from the suggested direction"
- do not treat the short reply as a data-structure/data-flow/data-page request
- if creating a new project is the intended next step, use `create_project`, then `set_current_project`, and only then continue with domain work
