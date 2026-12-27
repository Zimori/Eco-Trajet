"""The same two tools as an MCP server, for clients that bring their own model."""

import os
from collections.abc import Awaitable, Callable
from functools import partial
from typing import Annotated, Any

import anyio
import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from .tools import TOOLS, call_tool

DESCRIPTIONS = {t["function"]["name"]: t["function"]["description"] for t in TOOLS}


def build_server(call_tool: Callable[[str, dict], Awaitable[dict]]) -> MCPServer:
    server = MCPServer("eco-trajet")

    async def run(name: str, arguments: dict) -> dict[str, Any]:
        result = await call_tool(name, arguments)
        if "error" in result:
            raise ToolError(result["error"])
        return result

    @server.tool(description=DESCRIPTIONS["calculate_multimodal_trip"])
    async def calculate_multimodal_trip(origin: str, destination: str) -> dict[str, Any]:
        return await run(
            "calculate_multimodal_trip", {"origin": origin, "destination": destination}
        )

    @server.tool(description=DESCRIPTIONS["compare_destinations"])
    async def compare_destinations(
        origin: str, destinations: Annotated[list[str], Field(min_length=2, max_length=4)]
    ) -> dict[str, Any]:
        return await run("compare_destinations", {"origin": origin, "destinations": destinations})

    return server


async def serve() -> None:
    url = os.getenv("TRIP_API_URL", "http://127.0.0.1:8000")
    async with httpx.AsyncClient(base_url=url, timeout=60) as client:
        await build_server(partial(call_tool, client)).run_stdio_async()


def main() -> None:
    anyio.run(serve)


if __name__ == "__main__":
    main()
