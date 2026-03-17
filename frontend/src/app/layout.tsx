import type { Metadata } from "next";

import { CopilotKit } from "@copilotkit/react-core";
import "./globals.css";
import "@copilotkit/react-ui/styles.css";

export const metadata: Metadata = {
  title: "Graph Agent - 智能项目管理助手",
  description: "基于 LangGraph 和 CopilotKit 的智能项目管理助手",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body className={"antialiased"}>
        <CopilotKit runtimeUrl="/api/copilotkit" agent="graph_agent">
          {children}
        </CopilotKit>
      </body>
    </html>
  );
}
