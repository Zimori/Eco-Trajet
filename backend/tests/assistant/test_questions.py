"""Checks the evaluation set itself, so it passes before the agent exists."""

import json
from pathlib import Path

from app.api.v1.endpoints.routing import AgentTripRequest

QUESTIONS = json.loads(Path(__file__).with_name("questions.json").read_text(encoding="utf-8"))


def test_questions_are_well_formed():
    assert [q["id"] for q in QUESTIONS] == list(range(1, 21))
    for q in QUESTIONS:
        assert q["outcome"] in {"answer", "clarify", "decline"}
        assert bool(q["calls"]) == (q["outcome"] == "answer"), q["id"]
        for call in q["calls"]:
            if call["name"] == "calculate_multimodal_trip":
                AgentTripRequest(**call["arguments"])
            else:
                assert call["name"] == "compare_destinations"
                assert set(call["arguments"]) == {"origin", "destinations"}
                assert 2 <= len(call["arguments"]["destinations"]) <= 4
