"""Evaluation only: use the `claude` command line as the model, without an API key.

The CLI has no function calling for outside tools, so it is emulated: the tool schemas are
described in the system prompt and the reply is forced into a JSON schema.
"""

import asyncio
import json
import os
import tempfile

REPLY_SCHEMA = {
    "type": "object",
    "properties": {
        "content": {"type": ["string", "null"]},
        "tool_calls": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "arguments": {"type": "object"}},
                "required": ["name", "arguments"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["content", "tool_calls"],
    "additionalProperties": False,
}

PROTOCOL = """

These are your tools:
{tools}

They are available and work, but they are not native tools: the program that reads your reply \
runs them. The user message is the conversation so far, as JSON. Reply with the next assistant \
message, as JSON:
- to use a tool, fill tool_calls with its name and arguments and leave content null. The program \
runs it and sends you the conversation again with the result added as a "tool" message;
- to answer the user, write the answer in content and leave tool_calls empty."""


def claude_cli(model: str, used_models: list[str]):
    async def llm(messages: list[dict], tools: list[dict]) -> dict:
        system, *conversation = messages
        schemas = json.dumps([t["function"] for t in tools], ensure_ascii=False)
        command = [
            "claude", "-p", "--model", model, "--output-format", "json",
            "--json-schema", json.dumps(REPLY_SCHEMA),
            "--system-prompt", system["content"] + PROTOCOL.format(tools=schemas),
            "--tools", "", "--safe-mode", "--setting-sources", "", "--strict-mcp-config",
            "--disable-slash-commands", "--no-session-persistence",
        ]  # fmt: skip
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
        # An empty folder, so no project instructions or memory reach the prompt.
        with tempfile.TemporaryDirectory() as empty:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=empty,
                env=env,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            prompt = json.dumps(conversation, ensure_ascii=False)
            out, err = await process.communicate(prompt.encode())
        if process.returncode:
            raise RuntimeError(f"claude failed: {err.decode()[-500:]} {out.decode()[-500:]}")
        reply = json.loads(out)
        used_models.extend(m for m in reply["modelUsage"] if m not in used_models)
        message = reply["structured_output"]
        calls = [{"id": f"c{len(messages)}-{i}", **c} for i, c in enumerate(message["tool_calls"])]
        return {"content": message["content"], "tool_calls": calls}

    return llm
