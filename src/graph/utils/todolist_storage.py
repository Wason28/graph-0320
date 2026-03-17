import os
import json
import time
from typing import List, Optional, Dict, Any, Tuple
from ..types.todolist import TodoList, TodoItem, TodoRole, TodoStatus
from .uid_utils import uid

DATA_DIR = os.path.join(os.getcwd(), 'data', 'todolists')

def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)

def get_file_path(thread_id: str) -> str:
    return os.path.join(DATA_DIR, f"{thread_id}.json")

def create_empty_todolist(thread_id: str) -> TodoList:
    now = int(time.time() * 1000)
    return {
        "threadId": thread_id,
        "items": [],
        "createdAt": now,
        "updatedAt": now
    }

def load_todolist(thread_id: str) -> TodoList:
    ensure_data_dir()
    file_path = get_file_path(thread_id)
    if not os.path.exists(file_path):
        return create_empty_todolist(thread_id)
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Failed to load todolist for thread {thread_id}: {e}")
        return create_empty_todolist(thread_id)

def save_todolist(todolist: TodoList):
    ensure_data_dir()
    file_path = get_file_path(todolist['threadId'])
    todolist['updatedAt'] = int(time.time() * 1000)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(todolist, f, indent=2, ensure_ascii=False)

def generate_id() -> str:
    return f"{int(time.time() * 1000)}-{uid(7)}"

def add_todo_items(thread_id: str, items: List[Dict]) -> List[TodoItem]:
    todolist = load_todolist(thread_id)
    now = int(time.time() * 1000)
    new_items = []

    for item in items:
        if item.get('parentId'):
            parent = next((i for i in todolist['items'] if i['id'] == item['parentId']), None)
            if not parent:
                raise ValueError('Parent task does not exist')

        new_item: TodoItem = {
            "id": generate_id(),
            "content": item['content'],
            "status": "pending",
            "parentId": item.get('parentId'),
            "role": item['role'],
            "createdAt": now,
            "updatedAt": now,
            "stage": None,
            "dependsOn": None,
            "parallel": None,
            "expectedOutput": None,
            "metadata": None
        }
        todolist['items'].append(new_item)
        new_items.append(new_item)

    save_todolist(todolist)
    return new_items

def complete_todo_items(thread_id: str, item_ids: List[str], caller_role: str) -> Dict[str, List[Any]]:
    todolist = load_todolist(thread_id)
    success = []
    failed = []

    for item_id in item_ids:
        item = next((i for i in todolist['items'] if i['id'] == item_id), None)
        if not item:
            failed.append({"itemId": item_id, "reason": "Task not found"})
            continue
        
        if item['role'] != caller_role:
            failed.append({"itemId": item_id, "reason": "No permission"})
            continue

        has_subtasks = any(i['parentId'] == item_id and i['status'] != 'completed' for i in todolist['items'])
        if has_subtasks:
            failed.append({"itemId": item_id, "reason": "Subtasks incomplete"})
            continue

        item['status'] = 'completed'
        item['updatedAt'] = int(time.time() * 1000)
        success.append(item)

    save_todolist(todolist)
    return {"success": success, "failed": failed}

def remove_todo_item(thread_id: str, item_id: str, caller_role: str) -> Optional[TodoItem]:
    todolist = load_todolist(thread_id)
    index = next((i for i, item in enumerate(todolist['items']) if item['id'] == item_id), -1)
    
    if index == -1:
        return None
        
    item = todolist['items'][index]
    if item['role'] != caller_role:
        return None
        
    has_subtasks = any(i['parentId'] == item_id for i in todolist['items'])
    if has_subtasks:
        return None
        
    removed_item = todolist['items'].pop(index)
    save_todolist(todolist)
    return removed_item

def list_todo_items(thread_id: str) -> List[TodoItem]:
    return load_todolist(thread_id)['items']

def get_todo_items_by_role(thread_id: str, role: str) -> List[TodoItem]:
    return [i for i in list_todo_items(thread_id) if i['role'] == role]

def clear_todo_items(thread_id: str) -> List[TodoItem]:
    todolist = load_todolist(thread_id)
    removed_items = list(todolist['items'])
    todolist['items'] = []
    save_todolist(todolist)
    return removed_items
