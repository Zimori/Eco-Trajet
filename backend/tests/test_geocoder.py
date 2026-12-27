import asyncio
import itertools
import time

import httpx
import pytest

from app.api.v1.endpoints import routing


def test_calls_are_spaced_and_repeated_addresses_are_cached(monkeypatch):
    monkeypatch.setattr(routing, "NOMINATIM_INTERVAL_S", 0.05)
    calls = []

    def handler(request):
        calls.append((request.url.params["q"], time.monotonic()))
        found = request.url.params["q"] != "Nowhere"
        return httpx.Response(200, json=[{"lat": "48.8", "lon": "2.3"}] if found else [])

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            geocoder = routing.NominatimGeocoder(client)
            await asyncio.gather(*(geocoder.geocode(a) for a in ("Paris", "Lyon", "Paris")))
            with pytest.raises(ValueError, match="Nowhere"):
                await geocoder.geocode("Nowhere")
            return await geocoder.geocode("Lille")

    assert asyncio.run(go()) == (48.8, 2.3)
    assert [address for address, _ in calls] == ["Paris", "Lyon", "Nowhere", "Lille"]
    times = [at for _, at in calls]
    assert all(b - a >= 0.05 for a, b in itertools.pairwise(times))
