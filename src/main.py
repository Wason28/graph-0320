import asyncio
import sys
import os

# Add project root to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.graph.chat_graph import graph
from langchain_core.messages import HumanMessage
from langchain_core.messages import AIMessage, ToolMessage
from src.config import config as app_config


def configure_stdio() -> None:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is None:
            continue
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="backslashreplace")


def safe_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.encode("utf-8", "backslashreplace").decode("utf-8")
    return str(value).encode("utf-8", "backslashreplace").decode("utf-8")


async def run_chat_loop():
    print("Initialize Chat Loop...")
    print("Type 'quit', 'exit', or 'q' to end the conversation.")

    debug_tools = str(os.getenv("GRAPH_CLI_DEBUG_TOOLS", "")).strip().lower() in {"1", "true", "yes", "y"}
    
    config = {
        "configurable": {"thread_id": "1"},
        "metadata": {"token": app_config.nocobase.TOKEN}
    }
    
    while True:
        try:
            # Use asyncio.to_thread to make input non-blocking if needed, 
            # but for simple CLI script, standard input is fine.
            # However, in some environments, input() might not work well with asyncio loop running.
            user_input = await asyncio.to_thread(input, "\nUser: ")
            
            if user_input.lower() in ["quit", "exit", "q"]:
                print("Goodbye!")
                break
                
            inputs = {"messages": [HumanMessage(content=user_input)]}
            
            async for event in graph.astream(inputs, config=config):
                for k, v in event.items():
                    # print(f"Node: {k}")
                    if "messages" in v:
                        last_message = v['messages'][-1]
                        if debug_tools:
                            if isinstance(last_message, AIMessage) and last_message.tool_calls:
                                print(f"[debug] tool_calls@{k}: {safe_text(last_message.tool_calls)}")
                            if isinstance(last_message, ToolMessage):
                                print(f"[debug] tool_result@{k}: {safe_text(last_message.content)}")
                        if last_message.content:
                            print(f"Assistant: {safe_text(last_message.content)}")
                            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {safe_text(e)}")

if __name__ == "__main__":
    configure_stdio()
    if sys.platform == 'win32':
        # Use WindowsSelectorEventLoopPolicy for better compatibility with subprocesses/stdin
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        
    try:
        asyncio.run(run_chat_loop())
    except KeyboardInterrupt:
        pass
