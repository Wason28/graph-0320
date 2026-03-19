from src.graph.utils.additional_context import get_parent_task_content, get_previous_results


def test_get_parent_task_content_accepts_dict_and_string():
    assert get_parent_task_content({"parentTaskInfo": {"content": "设计订单模块"}}) == "设计订单模块"
    assert get_parent_task_content({"parentTaskInfo": "设计订单模块"}) == "设计订单模块"


def test_get_previous_results_merges_list_and_ignores_invalid_values():
    assert get_previous_results(
        {
            "previousResults": [
                {"productDesign": "pd"},
                {"dataStructure": "ds"},
                "ignored",
            ]
        }
    ) == {"productDesign": "pd", "dataStructure": "ds"}
    assert get_previous_results({"previousResults": "ignored"}) == {}
