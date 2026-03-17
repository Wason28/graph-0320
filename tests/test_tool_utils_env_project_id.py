import os

from src.graph.utils.tool_utils import get_project_id_from_config


def test_get_project_id_from_config_falls_back_to_env(monkeypatch):
    monkeypatch.setenv("CURRENT_PROJECT_ID", "p_demo")
    cfg = {"metadata": {}}
    assert get_project_id_from_config(cfg) == "p_demo"

