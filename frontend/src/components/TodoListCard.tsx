import { AgentState, TodoItem } from "@/lib/types";

export interface TodoListCardProps {
  state: AgentState;
  setState: (state: AgentState) => void;
}

const priorityColors = {
  high: "bg-red-500",
  medium: "bg-yellow-500",
  low: "bg-green-500",
};

const statusLabels = {
  pending: "待处理",
  in_progress: "进行中",
  completed: "已完成",
};

export function TodoListCard({ state, setState }: TodoListCardProps) {
  const handleRemoveTodo = (todoId: string) => {
    setState({
      ...state,
      todoList: state.todoList?.filter((t) => t.todoId !== todoId),
    });
  };

  const handleToggleStatus = (todoId: string) => {
    setState({
      ...state,
      todoList: state.todoList?.map((t) =>
        t.todoId === todoId
          ? {
              ...t,
              status: t.status === "completed" ? "pending" : "completed",
              updatedAt: new Date().toISOString(),
            }
          : t
      ),
    });
  };

  return (
    <div className="bg-white/20 backdrop-blur-md p-8 rounded-2xl shadow-xl max-w-3xl w-full mx-4">
      <h1 className="text-4xl font-bold text-white mb-2 text-center">
        待办事项
      </h1>
      <p className="text-gray-200 text-center italic mb-6">
        智能项目管理助手 - 让 AI 帮你管理任务 🚀
      </p>
      <hr className="border-white/20 my-6" />

      <div className="flex flex-col gap-3">
        {state.todoList?.map((todo: TodoItem) => (
          <div
            key={todo.todoId}
            className={`bg-white/15 p-4 rounded-xl text-white relative group hover:bg-white/20 transition-all ${
              todo.status === "completed" ? "opacity-60" : ""
            }`}
          >
            <div className="flex items-start gap-3">
              <button
                onClick={() => handleToggleStatus(todo.todoId)}
                className={`mt-1 w-5 h-5 rounded border-2 flex items-center justify-center transition-all ${
                  todo.status === "completed"
                    ? "bg-white border-white"
                    : "border-white/50 hover:border-white"
                }`}
              >
                {todo.status === "completed" && (
                  <span className="text-green-600 text-sm">✓</span>
                )}
              </button>

              <div className="flex-1">
                <p
                  className={`pr-8 ${
                    todo.status === "completed" ? "line-through" : ""
                  }`}
                >
                  {todo.content}
                </p>
                <div className="flex items-center gap-2 mt-2 text-sm">
                  <span
                    className={`px-2 py-0.5 rounded text-xs ${
                      priorityColors[todo.priority]
                    }`}
                  >
                    {todo.priority === "high"
                      ? "高优先级"
                      : todo.priority === "medium"
                      ? "中优先级"
                      : "低优先级"}
                  </span>
                  <span className="text-white/70">
                    {statusLabels[todo.status]}
                  </span>
                </div>
              </div>

              <button
                onClick={() => handleRemoveTodo(todo.todoId)}
                className="opacity-0 group-hover:opacity-100 transition-opacity bg-red-500 hover:bg-red-600 text-white rounded-full h-6 w-6 flex items-center justify-center"
              >
                ✕
              </button>
            </div>
          </div>
        ))}
      </div>

      {state.todoList?.length === 0 && (
        <p className="text-center text-white/80 italic my-8">
          暂无待办事项。告诉助手添加一些任务吧！
        </p>
      )}

      {state.todoList && state.todoList.length > 0 && (
        <div className="mt-6 pt-4 border-t border-white/20 text-center text-white/70 text-sm">
          共 {state.todoList.length} 个任务 | 已完成:{" "}
          {state.todoList.filter((t) => t.status === "completed").length} 个
        </div>
      )}
    </div>
  );
}
