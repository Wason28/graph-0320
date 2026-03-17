"use client";

import { TodoListCard } from "@/components/TodoListCard";
import { ProjectCard } from "@/components/ProjectCard";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { AgentState } from "@/lib/types";
import {
  useCoAgent,
  useFrontendTool,
  useRenderToolCall,
  useHumanInTheLoop,
} from "@copilotkit/react-core";
import { CopilotKitCSSProperties, CopilotSidebar } from "@copilotkit/react-ui";
import { useState } from "react";

export default function GraphAgentPage() {
  const [themeColor, setThemeColor] = useState("#3b82f6");

  useFrontendTool({
    name: "setThemeColor",
    parameters: [
      {
        name: "themeColor",
        description: "设置主题颜色，例如 #3b82f6 或 red",
        required: true,
      },
    ],
    handler({ themeColor }) {
      setThemeColor(themeColor);
    },
  });

  return (
    <main
      style={
        { "--copilot-kit-primary-color": themeColor } as CopilotKitCSSProperties
      }
    >
      <CopilotSidebar
        disableSystemMessage={true}
        clickOutsideToClose={false}
        defaultOpen
        labels={{
          title: "项目管理助手",
          initial: "你好！我是智能项目管理助手，可以帮你管理项目、记录、待办事项等。",
        }}
        suggestions={[
          {
            title: "查看项目",
            message: "列出所有项目",
          },
          {
            title: "待办事项",
            message: "添加一个待办事项：完成项目文档",
          },
          {
            title: "主题设置",
            message: "把主题颜色改成绿色",
          },
          {
            title: "数据管理",
            message: "查看当前项目的数据集合",
          },
          {
            title: "删除确认",
            message: "删除项目 ID 为 1 的项目",
          },
        ]}
      >
        <YourMainContent themeColor={themeColor} />
      </CopilotSidebar>
    </main>
  );
}

function YourMainContent({ themeColor }: { themeColor: string }) {
  const { state, setState } = useCoAgent<AgentState>({
    name: "graph_agent",
    initialState: {
      todoList: [],
    },
  });

  useFrontendTool({
    name: "updateTodoList",
    parameters: [
      {
        name: "todoList",
        description: "更新后的待办事项列表",
        type: "object[]",
        required: true,
      },
    ],
    handler: ({ todoList }) => {
      setState({
        ...state,
        todoList: todoList,
      });
    },
  });

  useRenderToolCall(
    {
      name: "get_current_project",
      description: "获取当前项目信息",
      parameters: [],
      render: () => {
        return <ProjectCard themeColor={themeColor} />;
      },
    },
    [themeColor],
  );

  useRenderToolCall(
    {
      name: "list_projects",
      description: "列出所有项目",
      parameters: [],
      render: () => {
        return (
          <div className="bg-white/20 backdrop-blur-md p-6 rounded-xl shadow-xl max-w-md w-full mt-6">
            <h3 className="text-xl font-bold text-white mb-4">项目列表</h3>
            <p className="text-white/90">正在加载项目列表...</p>
          </div>
        );
      },
    },
    [themeColor],
  );

  useHumanInTheLoop(
    {
      name: "delete_project",
      description: "删除项目前需要用户确认",
      render: ({ respond, status }) => {
        return (
          <ConfirmDialog
            message="确定要删除这个项目吗？此操作不可撤销。"
            themeColor={themeColor}
            status={status}
            respond={respond}
          />
        );
      },
    },
    [themeColor],
  );

  useHumanInTheLoop(
    {
      name: "delete_record",
      description: "删除记录前需要用户确认",
      render: ({ respond, status }) => {
        return (
          <ConfirmDialog
            message="确定要删除这条记录吗？此操作不可撤销。"
            themeColor={themeColor}
            status={status}
            respond={respond}
          />
        );
      },
    },
    [themeColor],
  );

  return (
    <div
      style={{ backgroundColor: themeColor }}
      className="h-screen flex justify-center items-center flex-col transition-colors duration-300"
    >
      <TodoListCard state={state} setState={setState} />
    </div>
  );
}
