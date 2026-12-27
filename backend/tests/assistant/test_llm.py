import asyncio
import json

import httpx
import pytest

from app.assistant.llm import chat_completions, client_from_env

TRIP = {"origin": "Paris", "destination": "Lyon"}


def ask(message, messages, seen=None):
    def handler(request):
        if seen is not None:
            seen.append((request.url, json.loads(request.content)))
        return httpx.Response(200, json={"choices": [{"message": message}]})

    async def go():
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport, base_url="http://llm/v1") as client:
            return await chat_completions(client, "small-model")(messages, [{"type": "function"}])

    return asyncio.run(go())


def tool_call(arguments):
    function = {"name": "calculate_multimodal_trip", "arguments": arguments}
    return {"content": None, "tool_calls": [{"id": "c0", "type": "function", "function": function}]}


def test_text_reply():
    seen = []
    question = [{"role": "user", "content": "Hi"}]
    assert ask({"content": "Hello"}, question, seen) == {"content": "Hello", "tool_calls": []}
    url, body = seen[0]
    assert url == "http://llm/v1/chat/completions"
    assert body == {
        "model": "small-model",
        "messages": question,
        "tools": [{"type": "function"}],
    }


def test_tool_call_arguments_are_parsed_and_sent_back_as_json():
    reply = ask(tool_call(json.dumps(TRIP)), [])
    assert reply["tool_calls"] == [
        {"id": "c0", "name": "calculate_multimodal_trip", "arguments": TRIP}
    ]
    seen = []
    ask({"content": "ok"}, [{"role": "assistant", **reply}], seen)
    sent = seen[0][1]["messages"][0]["tool_calls"][0]
    assert sent["type"] == "function"
    assert json.loads(sent["function"]["arguments"]) == TRIP


@pytest.mark.parametrize("raw", ['{"origin": "Par', '["Paris"]'])
def test_malformed_arguments_are_left_to_tool_validation(raw):
    assert ask(tool_call(raw), [])["tool_calls"][0]["arguments"] == {"invalid_json": raw}


def test_key_is_optional(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    assert "authorization" not in client_from_env().headers
    monkeypatch.setenv("LLM_API_KEY", "k")
    assert client_from_env().headers["authorization"] == "Bearer k"
