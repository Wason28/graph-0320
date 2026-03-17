from typing import TypedDict, Annotated, List, Optional
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage
from .todo import TodoList
from copilotkit import CopilotKitState


class AgentState(CopilotKitState):
    token: Optional[str]
    todoList: Optional[TodoList]
    currentNode: Optional[str]
