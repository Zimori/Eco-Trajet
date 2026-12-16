import asyncio


def test_mcp_server_exposes_the_same_tools():
    from app.assistant.mcp_server import build_server
    from app.assistant.tools import TOOLS

    async def call_tool(name, arguments):
        return {}

    listed = asyncio.run(build_server(call_tool).list_tools())
    assert {t.name for t in listed} == {t["function"]["name"] for t in TOOLS}
