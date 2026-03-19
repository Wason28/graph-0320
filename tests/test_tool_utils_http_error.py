import json

import httpx

from src.graph.utils.tool_utils import handle_tool_error


def test_handle_tool_error_includes_http_response_body_and_hint_for_executed_workflow_update():
    request = httpx.Request(
        "POST",
        "http://example.test/api/workflows:update?filterByTk=1",
    )
    response = httpx.Response(
        400,
        request=request,
        json={"errors": [{"message": "config of executed workflow can not be updated"}]},
    )
    error = httpx.HTTPStatusError("bad request", request=request, response=response)

    payload = json.loads(handle_tool_error(error, "updateFlow"))

    assert payload["operation"] == "updateFlow"
    assert payload["status_code"] == 400
    assert payload["response_body"] == {
        "errors": [{"message": "config of executed workflow can not be updated"}]
    }
    assert "Create or switch to a new revision" in payload["hint"]


def test_handle_tool_error_includes_hint_for_workflow_not_triggered_execute():
    request = httpx.Request(
        "POST",
        "http://example.test/api/workflows:execute?filterByTk=1",
    )
    response = httpx.Response(
        400,
        request=request,
        json={"errors": [{"message": "workflow not triggered"}]},
    )
    error = httpx.HTTPStatusError("bad request", request=request, response=response)

    payload = json.loads(handle_tool_error(error, "executeFlow"))

    assert payload["operation"] == "executeFlow"
    assert payload["status_code"] == 400
    assert payload["reason"] == "workflow_not_triggered"
    assert payload["response_body"] == {"errors": [{"message": "workflow not triggered"}]}
    assert "did not start the workflow" in payload["hint"]
