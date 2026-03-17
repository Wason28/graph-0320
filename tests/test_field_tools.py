from src.graph.tools.field_tools import normalize_update_field_data


def test_normalize_update_field_data_strips_none_values():
    normalized = normalize_update_field_data(
        {
            "type": None,
            "interface": None,
            "description": "Employee ID",
            "ui_schema": {
                "title": "Employee ID",
                "description": None,
            },
            "options": {
                "required": True,
                "default": None,
            },
        }
    )

    assert "type" not in normalized
    assert "interface" not in normalized
    assert normalized["description"] == "Employee ID"
    assert normalized["uiSchema"] == {"title": "Employee ID"}
    assert normalized["options"] == {"required": True}


def test_normalize_update_field_data_derives_interface_when_type_present():
    normalized = normalize_update_field_data(
        {
            "type": "string",
            "uiSchema": {"title": "Employee ID"},
        }
    )

    assert normalized["type"] == "string"
    assert normalized["interface"] == "input"
