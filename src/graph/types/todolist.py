from typing import TypedDict, List, Optional, Literal, Dict, Any

TodoStatus = Literal['pending', 'completed']
TodoRole = Literal['coordinator', 'product_design', 'data_structure', 'data_flow', 'data_page']

class TodoItem(TypedDict):
    id: str
    content: str
    status: TodoStatus
    parentId: Optional[str]
    role: TodoRole
    createdAt: int
    updatedAt: int
    stage: Optional[int]
    dependsOn: Optional[List[str]]
    parallel: Optional[bool]
    expectedOutput: Optional[str]
    metadata: Optional[Dict[str, Any]]

class TodoList(TypedDict):
    threadId: str
    items: List[TodoItem]
    createdAt: int
    updatedAt: int
