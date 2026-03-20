from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from ..utils.tool_utils import log_tool_call, log_tool_result, handle_tool_error
import json
from pydantic import BaseModel, Field
from typing import Optional

class SequentialThinkingSchema(BaseModel):
    thought: str = Field(description="Current thought content")
    thoughtNumber: int = Field(description="Current thought number (starts from 1)")
    totalThoughts: int = Field(description="Estimated total thoughts")
    nextThoughtNeeded: bool = Field(description="Whether next thought is needed")
    isRevision: Optional[bool] = Field(None, description="Is this a revision")
    revisesThought: Optional[int] = Field(None, description="Thought number being revised")
    branchFromThought: Optional[int] = Field(None, description="Branch from thought number")
    branchId: Optional[str] = Field(None, description="Branch identifier")

@tool(args_schema=SequentialThinkingSchema)
async def sequential_thinking(thought: str, thoughtNumber: int, totalThoughts: int, nextThoughtNeeded: bool, config: RunnableConfig, isRevision: Optional[bool] = None, revisesThought: Optional[int] = None, branchFromThought: Optional[int] = None, branchId: Optional[str] = None) -> str:
    """Sequential thinking tool for structured multi-step problem solving."""
    args = {
        "thought": thought,
        "thoughtNumber": thoughtNumber,
        "totalThoughts": totalThoughts,
        "nextThoughtNeeded": nextThoughtNeeded,
        "isRevision": isRevision,
        "revisesThought": revisesThought,
        "branchFromThought": branchFromThought,
        "branchId": branchId
    }
    log_tool_call("sequentialThinking", args)
    try:
        result = args
        log_tool_result("sequentialThinking", result)
        return json.dumps(result)
    except Exception as e:
        return handle_tool_error(e, "sequentialThinking")
