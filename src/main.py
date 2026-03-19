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


def render_message_content(content: object) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return safe_text(content)
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
                continue
            if isinstance(item, dict):
                item_type = item.get("type")
                if item_type == "text":
                    text = item.get("text")
                    if isinstance(text, str):
                        parts.append(text)
                elif item_type == "tool_use":
                    name = item.get("name", "tool")
                    parts.append(f"[Tool call: {name}]")
                elif item_type == "tool_result":
                    parts.append(render_message_content(item.get("content")))
        text = "\n".join(part.strip() for part in parts if str(part).strip())
        return safe_text(text)
    return safe_text(content)


def render_tool_args(args: object) -> str:
    if args is None:
        return ""
    if isinstance(args, dict):
        pairs: list[str] = []
        for key, value in args.items():
            rendered = safe_text(value)
            if len(rendered) > 120:
                rendered = rendered[:117] + "..."
            pairs.append(f"{key}={rendered}")
        return ", ".join(pairs)
    rendered = safe_text(args)
    if len(rendered) > 160:
        rendered = rendered[:157] + "..."
    return rendered


def render_tool_calls(tool_calls: object, node_name: str) -> str:
    if not isinstance(tool_calls, list) or not tool_calls:
        return f"[debug:{node_name}] tool calls"
    lines = [f"[debug:{node_name}] tool calls"]
    for index, call in enumerate(tool_calls, start=1):
        if not isinstance(call, dict):
            lines.append(f"  {index}. {safe_text(call)}")
            continue
        name = safe_text(call.get("name") or "tool")
        call_id = safe_text(call.get("id") or "")
        args = render_tool_args(call.get("args"))
        header = f"  {index}. {name}"
        if call_id:
            header += f" [{call_id}]"
        lines.append(header)
        if args:
            lines.append(f"     {args}")
    return "\n".join(lines)


def render_tool_result(content: object, node_name: str) -> str:
    text = render_message_content(content).strip()
    if not text:
        return f"[debug:{node_name}] tool result: <empty>"
    indented = "\n".join(f"  {line}" for line in text.splitlines())
    return f"[debug:{node_name}] tool result\n{indented}"


def get_first_tool_name(tool_calls: object) -> str:
    if not isinstance(tool_calls, list):
        return ""
    for call in tool_calls:
        if isinstance(call, dict):
            name = call.get("name")
            if isinstance(name, str) and name.strip():
                return name.strip()
    return ""


def render_tool_status(tool_calls: object) -> str:
    if not isinstance(tool_calls, list) or not tool_calls:
        return "Using tool"
    names: list[str] = []
    for call in tool_calls:
        if not isinstance(call, dict):
            continue
        name = call.get("name")
        if isinstance(name, str) and name.strip():
            names.append(name.strip())
    if not names:
        return "Using tool"
    if len(names) == 1:
        return f"Using tool: {names[0]}"
    return f"Using tools: {', '.join(names)}"


def get_assistant_text(message: object) -> str:
    if not isinstance(message, AIMessage):
        return ""
    text = render_message_content(message.content).strip()
    if not text:
        return ""
    if getattr(message, "tool_calls", None):
        return ""
    return text


def print_assistant_text(text: str) -> None:
    cleaned = text.strip()
    if not cleaned:
        return
    if "\n" in cleaned:
        print("Assistant:")
        print(cleaned)
        return
    print(f"Assistant: {cleaned}")


class LoadingIndicator:
    def __init__(self, message: str = "Assistant is thinking") -> None:
        self.message = message
        self._frames = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")
        self._task: asyncio.Task | None = None
        self._active = False
        self._last_render_width = 0

    async def _spin(self) -> None:
        index = 0
        while self._active:
            frame = self._frames[index % len(self._frames)]
            rendered = f"{self.message} {frame}"
            self._last_render_width = max(self._last_render_width, len(rendered))
            print(f"\r{rendered}", end="", flush=True)
            index += 1
            await asyncio.sleep(0.1)

    def start(self) -> None:
        if self._active:
            return
        self._active = True
        self._task = asyncio.create_task(self._spin())

    def set_message(self, message: str) -> None:
        self.message = message

    async def stop(self) -> None:
        if not self._active:
            return
        self._active = False
        if self._task is not None:
            await self._task
            self._task = None
        clear_width = max(self._last_render_width, len(self.message) + 2)
        print(f"\r{' ' * clear_width}\r", end="", flush=True)
        self._last_render_width = 0


async def run_chat_loop():
    print("Initialize Chat Loop...")
    print("Type 'quit', 'exit', or 'q' to end the conversation.")

    debug_tools = str(os.getenv("GRAPH_CLI_DEBUG_TOOLS", "")).strip().lower() in {"1", "true", "yes", "y"}
    
    config = {
        "configurable": {"thread_id": "1"},
        "metadata": {"token": app_config.nocobase.TOKEN}
    }
    
    while True:
        loading: LoadingIndicator | None = None
        try:
            # Use asyncio.to_thread to make input non-blocking if needed, 
            # but for simple CLI script, standard input is fine.
            # However, in some environments, input() might not work well with asyncio loop running.
            user_input = await asyncio.to_thread(input, "\nUser: ")
            
            if user_input.lower() in ["quit", "exit", "q"]:
                print("Goodbye!")
                break
                
            inputs = {"messages": [HumanMessage(content=user_input)]}
            last_assistant_text = ""
            last_tool_status = ""
            loading = LoadingIndicator()
            loading.start()
            
            async for event in graph.astream(inputs, config=config):
                for k, v in event.items():
                    # print(f"Node: {k}")
                    if "messages" in v:
                        last_message = v['messages'][-1]
                        if isinstance(last_message, AIMessage) and last_message.tool_calls:
                            tool_status = render_tool_status(last_message.tool_calls)
                            if tool_status != last_tool_status:
                                await loading.stop()
                                print(tool_status)
                                last_tool_status = tool_status
                                tool_name = get_first_tool_name(last_message.tool_calls)
                                loading.set_message(
                                    f"Waiting for result: {tool_name}" if tool_name else "Waiting for tool results"
                                )
                                loading.start()
                        if debug_tools:
                            if isinstance(last_message, AIMessage) and last_message.tool_calls:
                                tool_name = get_first_tool_name(last_message.tool_calls)
                                loading.set_message(
                                    f"Calling tool: {tool_name}" if tool_name else "Calling tools"
                                )
                                await loading.stop()
                                print(render_tool_calls(last_message.tool_calls, k))
                                loading.set_message(
                                    f"Waiting for result: {tool_name}" if tool_name else "Waiting for tool results"
                                )
                                loading.start()
                            if isinstance(last_message, ToolMessage):
                                tool_name = safe_text(getattr(last_message, "name", "")).strip()
                                loading.set_message(
                                    f"Processing result: {tool_name}" if tool_name else "Processing tool result"
                                )
                                await loading.stop()
                                print(render_tool_result(last_message.content, k))
                                loading.set_message("Generating reply")
                                loading.start()
                        assistant_text = get_assistant_text(last_message)
                        if assistant_text and assistant_text != last_assistant_text:
                            loading.set_message("Generating reply")
                            await loading.stop()
                            print_assistant_text(assistant_text)
                            last_assistant_text = assistant_text
            if loading is not None:
                await loading.stop()
                            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            try:
                if loading is not None:
                    await loading.stop()
            except Exception:
                pass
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
