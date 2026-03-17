from typing import TypedDict, List, Optional, Literal

TodoStatus = Literal['pending', 'in_progress', 'completed']
TodoPriority = Literal['high', 'medium', 'low']

class TodoItem(TypedDict):
    todoId: str
    content: str
    status: TodoStatus
    priority: TodoPriority
    createdAt: str
    updatedAt: str

TodoList = List[TodoItem]
