export type TodoStatus = 'pending' | 'in_progress' | 'completed';
export type TodoPriority = 'high' | 'medium' | 'low';

export type TodoItem = {
  todoId: string;
  content: string;
  status: TodoStatus;
  priority: TodoPriority;
  createdAt: string;
  updatedAt: string;
};

export type TodoList = TodoItem[];

export type AgentState = {
  token?: string;
  todoList?: TodoList;
  currentNode?: string;
};
