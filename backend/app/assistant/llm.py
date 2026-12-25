"""Adapter for any OpenAI-compatible chat completions API, hosted or local."""

import json
import os

import httpx


def client_from_env() -> httpx.AsyncClient:
    key = os.getenv("LLM_API_KEY")  # local servers usually need none
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    return httpx.AsyncClient(base_url=os.environ["LLM_BASE_URL"], headers=headers, timeout=120)


def chat_completions(client: httpx.AsyncClient, model: str):
    async def llm(messages: list[dict], tools: list[dict]) -> dict:
        body = {"model": model, "messages": [_to_wire(m) for m in messages], "tools": tools}
        response = await client.post("chat/completions", json=body)
        response.raise_for_status()
        message = response.json()["choices"][0]["message"]
        return {
            "content": message.get("content"),
            "tool_calls": [
                {
                    "id": call["id"],
                    "name": call["function"]["name"],
                    "arguments": _parse_arguments(call["function"]["arguments"]),
                }
                for call in message.get("tool_calls") or []
            ],
        }

    return llm


def _to_wire(message: dict) -> dict:
    if not message.get("tool_calls"):
        return message
    calls = [
        {
            "id": call["id"],
            "type": "function",
            "function": {"name": call["name"], "arguments": json.dumps(call["arguments"])},
        }
        for call in message["tool_calls"]
    ]
    return message | {"tool_calls": calls}


def _parse_arguments(raw: str) -> dict:
    try:
        arguments = json.loads(raw)
    except ValueError:
        arguments = None
    # Tool validation refuses this field, so the model is told and can try again.
    return arguments if isinstance(arguments, dict) else {"invalid_json": raw}
