from typing import TypedDict, Annotated, List, Optional, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage
from .todo import TodoList

try:
    from copilotkit import CopilotKitState
except ModuleNotFoundError:
    class CopilotKitState(TypedDict, total=False):
        messages: Annotated[List[BaseMessage], add_messages]
        context: dict
        copilotkit: dict


class AgentState(CopilotKitState):
    token: Optional[str]
    todoList: Optional[TodoList]
    currentNode: Optional[str]
    projectSelectionPending: Optional[bool]
    pendingProjectSuggestions: Optional[List[dict[str, Any]]]
    pendingProjectSelectionSource: Optional[str]
