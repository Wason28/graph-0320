from langchain_core.messages import AIMessage, ToolMessage

from src.graph.utils.skill_doc_context import build_loaded_skill_docs_section


def test_build_loaded_skill_docs_section_collects_matching_doc_tool_outputs():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_read_routes",
                    "name": "readGraphDataPageDoc",
                    "args": {"doc": "routes.md"},
                }
            ],
        ),
        ToolMessage(
            content="# Routes\n\n## Route Types\n\npage\ngroup\nlink",
            tool_call_id="tc_read_routes",
        ),
    ]

    section = build_loaded_skill_docs_section(
        messages,
        allowed_tool_names={"readGraphDataPageDoc", "read_graph_data_page_doc"},
    )

    assert "## Loaded Skill Docs" in section
    assert "### routes.md" in section
    assert "Route Types" in section
    assert "group" in section
    assert "link" in section


def test_build_loaded_skill_docs_section_ignores_non_matching_tools_and_errors():
    messages = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "tc_read_page_doc",
                    "name": "readGraphDataPageDoc",
                    "args": {"doc": "routes.md"},
                },
                {
                    "id": "tc_other",
                    "name": "list_pages",
                    "args": {},
                },
            ],
        ),
        ToolMessage(content="Error: doc not found: routes.md", tool_call_id="tc_read_page_doc"),
        ToolMessage(content='{"data": []}', tool_call_id="tc_other"),
    ]

    section = build_loaded_skill_docs_section(
        messages,
        allowed_tool_names={"readGraphDataPageDoc", "read_graph_data_page_doc"},
    )

    assert section == ""
