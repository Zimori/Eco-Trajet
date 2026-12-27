import asyncio
import json

import httpx
import pytest


def run(name, arguments, handler):
    from app.assistant.tools import call_tool

    async def go():
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport, base_url="http://api") as client:
            return await call_tool(client, name, arguments)

    return asyncio.run(go())


def trip(co2):
    return {"status": "ok", "total_co2_grams": co2, "modes": ["car", "train"]}


def unreachable(request):
    raise AssertionError("invalid arguments must not reach the API")


def test_both_tools_are_declared_strictly():
    from app.assistant.tools import TOOLS

    functions = {t["function"]["name"]: t["function"] for t in TOOLS}
    assert set(functions) == {"calculate_multimodal_trip", "compare_destinations"}
    assert all(f["parameters"]["additionalProperties"] is False for f in functions.values())


def test_trip_posts_to_the_existing_endpoint():
    def handler(request):
        assert (request.method, request.url.path) == ("POST", "/api/v1/agent-tools/calculate-trip")
        assert json.loads(request.content) == {"origin": "Paris", "destination": "Lyon"}
        return httpx.Response(200, json=trip(2000))

    arguments = {"origin": "Paris", "destination": "Lyon"}
    assert run("calculate_multimodal_trip", arguments, handler) == trip(2000)


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("book_ticket", {"origin": "Paris", "destination": "Lyon"}),
        ("calculate_multimodal_trip", {"origin": "Paris"}),
        ("calculate_multimodal_trip", {"origin": "Paris", "destination": "Lyon", "fast": True}),
        ("compare_destinations", {"origin": "Paris", "destinations": ["Lyon"]}),
        ("compare_destinations", {"origin": "Paris", "destinations": list("abcde")}),
    ],
)
def test_invalid_calls_return_an_error_without_calling_the_api(name, arguments):
    assert run(name, arguments, unreachable)["error"]


@pytest.mark.parametrize("status", [422, 502])
def test_api_errors_are_returned_not_raised(status):
    result = run(
        "calculate_multimodal_trip",
        {"origin": "Nowhere", "destination": "Lyon"},
        lambda request: httpx.Response(status, json={"detail": "Unable to geocode"}),
    )
    assert "Unable to geocode" in result["error"]


def test_network_failure_is_returned_not_raised():
    def handler(request):
        raise httpx.ConnectError("down")

    assert run("calculate_multimodal_trip", {"origin": "A", "destination": "B"}, handler)["error"]


def test_comparison_puts_lowest_co2_first_and_failures_last():
    def handler(request):
        destination = json.loads(request.content)["destination"]
        if destination == "Atlantis":
            return httpx.Response(422, json={"detail": "Unable to geocode"})
        return httpx.Response(
            200, json=trip({"Lille": 900, "Nice": 5000}[destination]) | {"destination": destination}
        )

    arguments = {"origin": "Paris", "destinations": ["Atlantis", "Nice", "Lille"]}
    results = run("compare_destinations", arguments, handler)["results"]
    assert [r["destination"] for r in results] == ["Lille", "Nice", "Atlantis"]
    assert results[-1]["error"]
