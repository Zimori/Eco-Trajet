"""Ask one question: python -m app.assistant "How much CO2 for Paris to Lyon?" """

import asyncio
import os
import sys
from functools import partial

import httpx

from .agent import run_agent
from .llm import chat_completions, client_from_env
from .tools import call_tool


async def main(question: str) -> None:
    url = os.getenv("TRIP_API_URL", "http://127.0.0.1:8000")
    async with client_from_env() as model, httpx.AsyncClient(base_url=url, timeout=60) as api:
        llm = chat_completions(model, os.environ["LLM_MODEL"])
        print((await run_agent(question, llm, partial(call_tool, api))).answer)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
