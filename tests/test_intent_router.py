from src.graph.utils.intent_router import detect_intent


def test_intent_data_structure():
    assert detect_intent("新增订单表和字段") == "data_structure"
    assert detect_intent("add fields to collection") == "data_structure"


def test_intent_data_flow():
    assert detect_intent("给wms设计数据流程") == "data_flow"
    assert detect_intent("创建workflow流程") == "data_flow"


def test_intent_product_design():
    assert detect_intent("先做这个系统的产品设计") == "product_design"
    assert detect_intent("请做需求分析和模块规划") == "product_design"


def test_intent_data_page():
    assert detect_intent("设计订单列表页面") == "data_page"
    assert detect_intent("update uiSchema for form") == "data_page"


def test_project_scope_queries_do_not_get_misclassified_as_domain_intents():
    assert detect_intent("项目列表") == "unknown"
    assert detect_intent("当前项目是什么") == "unknown"


def test_customer_relationship_phrase_is_not_misclassified_as_data_structure():
    assert detect_intent("客户关系吧") == "unknown"
