"""The two trip tools offered to the model, and the function that runs them."""

from typing import Annotated, Any

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ..api.v1.endpoints.agent_tools import CALCULATE_MULTIMODAL_TRIP_TOOL
from ..api.v1.endpoints.routing import AgentTripRequest


class CompareRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    origin: str = Field(min_length=1, description="Departure address.")
    destinations: list[Annotated[str, Field(min_length=1)]] = Field(
        min_length=2, max_length=4, description="2 to 4 arrival addresses to compare."
    )


TOOLS = [
    CALCULATE_MULTIMODAL_TRIP_TOOL,
    {
        "type": "function",
        "function": {
            "name": "compare_destinations",
            "description": (
                "Calculates the trip from one origin to each of 2 to 4 destinations and "
                "returns them with the lowest CO2 first. Destinations that failed come "
                "last, each with its error."
            ),
            "parameters": CompareRequest.model_json_schema(),
        },
    },
]

REQUESTS = {
    "calculate_multimodal_trip": AgentTripRequest,
    "compare_destinations": CompareRequest,
}


async def call_tool(client: httpx.AsyncClient, name: str, arguments: dict) -> dict[str, Any]:
    """Run a tool. Failures come back as {"error": ...} so the model can read them."""
    if name not in REQUESTS:
        return {"error": f"Unknown tool {name!r}."}
    try:
        request = REQUESTS[name].model_validate(arguments)
    except ValidationError as exc:
        problems = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
        return {"error": f"Invalid arguments. {'; '.join(problems)}"}
    if isinstance(request, AgentTripRequest):
        return await _calculate(client, request.origin, request.destination)

    # One at a time: each trip geocodes two addresses on a rate-limited public service.
    results = [
        {"destination": destination} | await _calculate(client, request.origin, destination)
        for destination in request.destinations
    ]
    results.sort(key=lambda r: ("error" in r, r.get("total_co2_grams", 0)))
    return {"results": results}


async def _calculate(client: httpx.AsyncClient, origin: str, destination: str) -> dict[str, Any]:
    try:
        response = await client.post(
            "/api/v1/agent-tools/calculate-trip",
            json={"origin": origin, "destination": destination},
        )
        if response.is_success:
            return response.json()
    except (httpx.HTTPError, ValueError) as exc:
        return {"error": f"Trip API unavailable: {exc!r}"}
    return {"error": f"Trip API refused the trip: {response.text}"}
