from __future__ import annotations

import os
from typing import Literal

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from pydantic import BaseModel, Field


def _repo_root() -> str:
    # skill_doc_tools.py lives at <repo>/src/graph/tools/skill_doc_tools.py
    # repo root is 4 parents up from file path.
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


_DATA_FLOW_ROOT = os.path.join(_repo_root(), "skills", "custom", "graph-data-flow")
_DATA_STRUCTURE_ROOT = os.path.join(_repo_root(), "skills", "custom", "graph-data-structure")
_DATA_PAGE_ROOT = os.path.join(_repo_root(), "skills", "custom", "graph-data-page")


_ALLOWED_DATA_FLOW_DOCS = {
    "SKILL.md": "Main skill prompt (without frontmatter).",
    "tools.md": "Graph workflow tools reference.",
    "best-practices.md": "Workflow best practices.",
    "examples.md": "Workflow patterns and examples.",
    "condition-syntax.md": "Condition syntax reference.",
    "nodes/README.md": "Nodes folder index.",
    "nodes/overview.md": "Node overview list.",
    "nodes/data-operations.md": "Data operation nodes.",
    "nodes/control-flow.md": "Control-flow nodes.",
    "nodes/communication.md": "Communication nodes.",
    "nodes/triggers.md": "Trigger types and configs.",
    "nodes/advanced.md": "Advanced nodes.",
}


_ALLOWED_DATA_STRUCTURE_DOCS = {
    "SKILL.md": "Main skill prompt (without frontmatter).",
    "tools.md": "Graph data-structure tools reference.",
    "collection-modeling.md": "Collection modeling guidance.",
    "collection-types.md": "Collection type coverage and repo guidance.",
    "field-catalog.md": "Field family catalog from NocoBase docs.",
    "field-types.md": "Practical scalar field mapping guidance.",
    "associations.md": "Association modeling guidance.",
    "validation.md": "Validation and constraint guidance.",
    "examples.md": "Data-structure examples.",
}


_ALLOWED_DATA_PAGE_DOCS = {
    "SKILL.md": "Main skill prompt (without frontmatter).",
    "tools.md": "Graph data-page tools reference.",
    "routes.md": "Route and page modeling guidance.",
    "blocks.md": "Block and page composition guidance.",
    "views.md": "Table/form/details/list page patterns.",
    "page-schema-templates.md": "Ready-to-use pageSchema templates.",
    "ui-schema.md": "UI schema editing guidance.",
    "examples.md": "Data-page examples.",
}


def _strip_frontmatter(md: str) -> str:
    if md.startswith("---"):
        parts = md.split("---", 2)
        if len(parts) >= 3:
            return parts[2].strip()
    return md


class ReadGraphDataFlowDocSchema(BaseModel):
    doc: Literal[
        "SKILL.md",
        "tools.md",
        "best-practices.md",
        "examples.md",
        "condition-syntax.md",
        "nodes/README.md",
        "nodes/overview.md",
        "nodes/data-operations.md",
        "nodes/control-flow.md",
        "nodes/communication.md",
        "nodes/triggers.md",
        "nodes/advanced.md",
    ] = Field(description="Document path under skills/custom/graph-data-flow/")


class ReadGraphDataStructureDocSchema(BaseModel):
    doc: Literal[
        "SKILL.md",
        "tools.md",
        "collection-modeling.md",
        "collection-types.md",
        "field-catalog.md",
        "field-types.md",
        "associations.md",
        "validation.md",
        "examples.md",
    ] = Field(description="Document path under skills/custom/graph-data-structure/")


class ReadGraphDataPageDocSchema(BaseModel):
    doc: Literal[
        "SKILL.md",
        "tools.md",
        "routes.md",
        "blocks.md",
        "views.md",
        "page-schema-templates.md",
        "ui-schema.md",
        "examples.md",
    ] = Field(description="Document path under skills/custom/graph-data-page/")


def _read_skill_doc(doc: str, *, allowed_docs: dict[str, str], root: str) -> str:
    rel = doc.replace("\\", "/")
    if rel not in allowed_docs:
        return f"Error: Unsupported doc '{doc}'. Allowed: {sorted(allowed_docs.keys())}"

    full_path = os.path.normpath(os.path.join(root, rel))
    if not full_path.startswith(os.path.normpath(root)):
        return "Error: Invalid doc path"

    try:
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()
        if rel == "SKILL.md":
            content = _strip_frontmatter(content)
        return content
    except FileNotFoundError:
        return f"Error: doc not found: {rel}"
    except Exception as e:
        return f"Error: failed to read doc '{rel}': {e}"


def read_graph_data_flow_doc_sync(doc: str) -> str:
    return _read_skill_doc(doc, allowed_docs=_ALLOWED_DATA_FLOW_DOCS, root=_DATA_FLOW_ROOT)


def read_graph_data_structure_doc_sync(doc: str) -> str:
    return _read_skill_doc(doc, allowed_docs=_ALLOWED_DATA_STRUCTURE_DOCS, root=_DATA_STRUCTURE_ROOT)


def read_graph_data_page_doc_sync(doc: str) -> str:
    return _read_skill_doc(doc, allowed_docs=_ALLOWED_DATA_PAGE_DOCS, root=_DATA_PAGE_ROOT)


@tool("readGraphDataFlowDoc", args_schema=ReadGraphDataFlowDocSchema)
async def read_graph_data_flow_doc(doc: str, config: RunnableConfig) -> str:
    """Read a graph-data-flow skill document on-demand.

    Use this tool to keep the main dataflow system prompt small and load detailed
    node documentation only when needed.
    """

    return read_graph_data_flow_doc_sync(doc)


@tool("readGraphDataStructureDoc", args_schema=ReadGraphDataStructureDocSchema)
async def read_graph_data_structure_doc(doc: str, config: RunnableConfig) -> str:
    """Read a graph-data-structure skill document on-demand.

    Use this tool to keep the main data-structure system prompt small and load
    detailed collection/field/association references only when needed.
    """

    return read_graph_data_structure_doc_sync(doc)


@tool("readGraphDataPageDoc", args_schema=ReadGraphDataPageDocSchema)
async def read_graph_data_page_doc(doc: str, config: RunnableConfig) -> str:
    """Read a graph-data-page skill document on-demand."""

    return read_graph_data_page_doc_sync(doc)
