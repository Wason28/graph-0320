# Routes

## Route Types

NocoBase route management documents these route kinds:
- `group`
- `page`
- `tab`
- `link`

In this repo, the main route creation path explicitly supports:
- `group`
- `page`
- `link`

Treat `tab` as an internal page structure concept unless the current tool payload clearly exposes it.

## Route Manager Facts From NocoBase

In NocoBase route manager docs:
- routes affect the menu structure
- routes can be shown or hidden in menu
- page routes can enable page tabs
- page routes receive an auto-generated path
- common row actions include add child, edit, view, and delete
- common batch actions include refresh, delete, hide in menu, and show in menu

In this repo:
- route creation is desktop-route oriented
- batch actions are not exposed as dedicated first-class tools
- use `updatePage` to express supported visibility or option changes instead of inventing route-manager-only actions

## Practical Selection Rules

### Use `group` when

- the user wants a menu group or category
- multiple child pages belong together

### Use `page` when

- the user wants a navigable business page
- the route should host blocks and data views

### Use `link` when

- the destination is an external URL
- the route is just a jump target

## Menu and Navigation Notes

- route changes affect the visible navigation structure
- `hideInMenu` controls whether a route is shown in the menu
- nested routes require correct `parentId`
- if the user wants grouped navigation, create the group before the child pages
- if the user asks for tabs, remember NocoBase supports the concept but this repo primarily exposes it as generated/internal page structure rather than a first-class route creation type

## Repo Guidance

- prefer stable route titles that match the business language
- create groups before child pages when organizing a module
- use `listPages` first if the page may already exist
- treat route reads as permission-aware; prefer accessible page data over management-only assumptions
