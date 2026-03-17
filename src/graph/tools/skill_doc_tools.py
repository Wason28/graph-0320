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


_ALLOWED_DOCS = {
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


@tool("readGraphDataFlowDoc", args_schema=ReadGraphDataFlowDocSchema)
def read_graph_data_flow_doc(doc: str, config: RunnableConfig) -> str:
    """Read a graph-data-flow skill document on-demand.

    Use this tool to keep the main dataflow system prompt small and load detailed
    node documentation only when needed.
    """

    # Resolve and restrict to the skill directory.
    rel = doc.replace("\\", "/")
    if rel not in _ALLOWED_DOCS:
        return f"Error: Unsupported doc '{doc}'. Allowed: {sorted(_ALLOWED_DOCS.keys())}"

    full_path = os.path.normpath(os.path.join(_DATA_FLOW_ROOT, rel))
    # Safety check: ensure path stays within the root.
    if not full_path.startswith(os.path.normpath(_DATA_FLOW_ROOT)):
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
