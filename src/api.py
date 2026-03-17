import os
import sys
import warnings

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
from fastapi import FastAPI
import uvicorn
from src.graph.chat_graph import graph
from copilotkit import LangGraphAGUIAgent
from ag_ui_langgraph import add_langgraph_fastapi_endpoint

_ = load_dotenv()

if os.getenv("LANGSMITH_TRACING", "").lower() == "true":
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_ENDPOINT"] = os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
    os.environ["LANGSMITH_API_KEY"] = os.getenv("LANGSMITH_API_KEY", "")
    os.environ["LANGSMITH_PROJECT"] = os.getenv("LANGSMITH_PROJECT", "default")
    print(f"LangSmith tracing enabled for project: {os.environ['LANGSMITH_PROJECT']}")

app = FastAPI(title="Graph Agent API")

add_langgraph_fastapi_endpoint(
    app=app,
    agent=LangGraphAGUIAgent(
        name="graph_agent",
        description="智能项目管理助手，支持项目、记录、字段、流程等管理功能",
        graph=graph,
        config={
            "recursion_limit": 1000,
        },
    ),
    path="/",
)


def main():
    port = int(os.getenv("LANGGRAPH_PORT", "8123"))
    uvicorn.run(
        "src.api:app",
        host="0.0.0.0",
        port=port,
        reload=True,
    )


warnings.filterwarnings("ignore", category=UserWarning, module="pydantic")
if __name__ == "__main__":
    main()
