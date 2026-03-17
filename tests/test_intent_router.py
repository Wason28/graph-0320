from src.graph.utils.intent_router import detect_intent


def test_intent_data_structure():
    assert detect_intent("新增订单表和字段") == "data_structure"
    assert detect_intent("add fields to collection") == "data_structure"


def test_intent_data_flow():
    assert detect_intent("给wms设计数据流程") == "data_flow"
    assert detect_intent("创建workflow流程") == "data_flow"


def test_intent_data_page():
    assert detect_intent("设计订单列表页面") == "data_page"
    assert detect_intent("update uiSchema for form") == "data_page"

