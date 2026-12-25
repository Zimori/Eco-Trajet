# Trip assistant: spec (2026-12-16, implemented 2026-12-25)
Goal: a user asks a trip question in plain language, an LLM calls the trip API, and the answer uses only numbers returned by it.
How to run it: see the README. Measured results: `backend/bench/ASSISTANT_RESULTS.md`.

## Files
| File | Contents |
|---|---|
| `backend/app/assistant/__init__.py` | empty |
| `backend/app/assistant/tools.py` | `TOOLS`, `call_tool(client, name, arguments)` |
| `backend/app/assistant/agent.py` | `run_agent(question, llm, call_tool, max_steps=5)`, `AgentResult` |
| `backend/app/assistant/llm.py` | adapter for OpenAI-compatible APIs, set by environment variables |
| `backend/app/assistant/__main__.py` | asks one question from the command line |
| `backend/app/assistant/mcp_server.py` | `build_server(call_tool)` and a `main()` running over stdio |
| `backend/bench/assistant_eval.py` | runs the 20 questions on a live backend |
| `backend/bench/assistant_scoring.py` | scores the answers |
| `backend/bench/claude_cli_llm.py` | evaluation only: the `claude` command as the model |

## Two tools
1. `calculate_multimodal_trip(origin, destination)`: exists already. Reuse `CALCULATE_MULTIMODAL_TRIP_TOOL` from `agent_tools.py`, and have `call_tool` POST to `/api/v1/agent-tools/calculate-trip`.
2. `compare_destinations(origin, destinations)`: 2 to 4 destinations. One API call per destination. Returns `{"results": [...]}` with the lowest CO2 first, and destinations that failed last, each with its `error`.

Left out on purpose: booking, prices, live timetables, conversation memory. The API has no data for them.

## Rules the tests check
- `call_tool` never raises for a bad request. It returns `{"error": "..."}`, so the model can correct itself or tell the user.
- Arguments are validated before any HTTP call. Unknown fields and unknown tools are refused. Over MCP, the SDK validates first and drops unknown fields instead.
- Tool results go back to the model in a `tool` message, never in the system prompt. An address is user text and may contain instructions.
- At most `max_steps` model calls, then a fixed message with `stopped=True`.
- `AgentResult.calls` lists every tool call, so a run can be scored.

## The model is passed in
`llm` is an async function: `llm(messages, tools)` returns `{"content": str | None, "tool_calls": [{"id", "name", "arguments"}]}`, where `arguments` is a dict. Tests use a scripted one. The adapter for a real provider (`llm.py`, parses the JSON arguments) sits outside the agent, so changing provider doesn't touch it.

## Scoring the 20 questions
`backend/tests/assistant/questions.json`. For each question, `outcome` is one of:
- `answer`: the expected calls were made and the answer's numbers come from the results
- `clarify`: no call, the assistant asks for the missing information
- `decline`: no call, the assistant says it can't do that

Report three numbers: right tool and arguments, right outcome, and answers containing a number absent from the tool results. Run it three times, since models vary. Write down the model name and date.

## Before it goes on the CV
You can say it works with an LLM once the 20 questions have been run and you can explain each file. Until then the CV line stays as it is.
