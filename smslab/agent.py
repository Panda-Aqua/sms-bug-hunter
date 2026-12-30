"""Claude tests the gateway through its tools and files bug reports.

Claude sees SPEC.md and the tools. It never sees the gateway's code, and it is
never told whether a bug was planted.
"""

import json
from pathlib import Path

from mcp.server.mcpserver.exceptions import ToolError

from .gateway import Gateway
from .server import build_server

DEFAULT_MODEL = "claude-sonnet-5-6"
MAX_TURNS = 30  # stops a run that loops, which also caps the cost
SPEC = Path(__file__).parent.parent / "SPEC.md"

PROMPT = """You are a careful QA tester for an SMS gateway. Test it against the spec below.

- Plan your cases, then run them with the tools. Cover every section of the spec.
- Reset the gateway between unrelated cases.
- If something contradicts the spec, reproduce it from a fresh reset, then call report_bug.
- Report only what you observed. The gateway may have no bugs at all, and a false
  report counts against you just as a missed bug does.
- When you are done, finish with a short summary of what you tested.

<spec>
{spec}
</spec>"""

REPORT_TOOL = {
    "name": "report_bug",
    "description": "File one confirmed bug. The repro steps are replayed to check it.",
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "expected": {"type": "string", "description": "What the spec says"},
            "actual": {"type": "string", "description": "What happened"},
            "likely_cause": {"type": "string"},
            "repro": {
                "type": "array",
                "description": "The fewest tool calls that show the bug from a fresh reset",
                "items": {
                    "type": "object",
                    "properties": {
                        "tool": {
                            "type": "string",
                            "enum": ["send_sms", "customer_texts", "get_history"],
                        },
                        "args": {"type": "object"},
                    },
                    "required": ["tool", "args"],
                },
            },
        },
        "required": ["title", "expected", "actual", "likely_cause", "repro"],
    },
}


async def hunt(client, gateway: Gateway, model: str = DEFAULT_MODEL) -> dict:
    """Run one bug hunt. Returns the reports, a summary and why the run ended."""
    server = build_server(gateway)
    tools = [
        {"name": t.name, "description": t.description, "input_schema": t.input_schema}
        for t in await server.list_tools()
    ]
    tools.append(REPORT_TOOL)

    messages = [{"role": "user", "content": "Test the gateway."}]
    result = {"reports": [], "summary": "", "ended": "max_turns", "tool_calls": 0}

    for _ in range(MAX_TURNS):
        response = await client.messages.create(
            model=model,
            max_tokens=8000,
            system=PROMPT.format(spec=SPEC.read_text(encoding="utf-8")),
            tools=tools,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            result["ended"] = response.stop_reason
            result["summary"] = "".join(b.text for b in response.content if b.type == "text")
            break

        answers = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            result["tool_calls"] += 1
            if block.name == "report_bug":
                missing = [
                    k for k in REPORT_TOOL["input_schema"]["required"] if k not in block.input
                ]
                if missing:
                    output, failed = f"Not filed. Missing: {', '.join(missing)}", True
                else:
                    result["reports"].append(block.input)
                    output, failed = "Report filed.", False
            else:
                output, failed = await _call(server, block.name, block.input)
            answers.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": output,
                    "is_error": failed,
                }
            )
        messages.append({"role": "user", "content": answers})

    return result


async def _call(server, name: str, args: dict) -> tuple[str, bool]:
    """Call one gateway tool. A bad call goes back to Claude so it can try again."""
    try:
        reply = await server.call_tool(name, args)
        return "".join(c.text for c in reply.content if c.type == "text"), bool(reply.is_error)
    except ToolError as error:
        return json.dumps({"error": str(error)}), True
