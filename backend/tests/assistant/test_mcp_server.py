import asyncio


def test_mcp_server_exposes_the_same_tools():
    from app.assistant.mcp_server import build_server
    from app.assistant.tools import TOOLS

    async def call_tool(name, arguments):
        return {}

    listed = asyncio.run(build_server(call_tool).list_tools())
    assert {t.name for t in listed} == {t["function"]["name"] for t in TOOLS}


def test_mcp_client_gets_results_and_errors():
    from mcp import Client

    from app.assistant.mcp_server import build_server

    async def call_tool(name, arguments):
        if arguments["origin"] == "Nowhere":
            return {"error": "Unable to geocode"}
        return {"name": name, "arguments": arguments}

    async def go():
        async with Client(build_server(call_tool)) as client:
            for name, arguments in [
                ("calculate_multimodal_trip", {"origin": "Paris", "destination": "Lyon"}),
                ("compare_destinations", {"origin": "Paris", "destinations": ["Lyon", "Nice"]}),
            ]:
                result = await client.call_tool(name, arguments)
                assert result.structured_content == {"name": name, "arguments": arguments}
            failed = await client.call_tool(
                "calculate_multimodal_trip", {"origin": "Nowhere", "destination": "Lyon"}
            )
            assert failed.is_error
            assert "Unable to geocode" in failed.content[0].text

    asyncio.run(go())
