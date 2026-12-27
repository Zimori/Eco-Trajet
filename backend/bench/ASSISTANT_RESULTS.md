# Trip assistant results

The 20 questions of `backend/tests/assistant/questions.json`, run on the real API with `backend/bench/assistant_eval.py` and scored by `backend/bench/assistant_scoring.py`.

## 2026-12-25: claude-haiku-5-5, through the `claude` command line

| Run | Right tool and arguments | Right outcome | Answers with a number absent from the tool results |
|---|---|---|---|
| 1 | 20/20 | 19/20 | 2 |
| 2 | 20/20 | 18/20 | 2 |
| 3 | 20/20 | 19/20 | 2 |

These are the automatic scores. The scorer was not changed after the runs.

Each of the 60 answers was then read against its tool results. All the automatic failures are limits of the scorer, and no trip figure was wrong:

| Question | Runs | Flagged | What the answer does |
|---|---|---|---|
| 13 | 2, 3 | wrong outcome | asks for the origin and destination, without a question mark |
| 14 | 1, 2, 3 | absent numbers `2`, `4` | "send 2 to 4 addresses", the limit of the tool |
| 15 | 3 | absent number `8:00` | declines, and repeats the "at 8" of the question |
| 19 | 1, 2 | absent number `0 g`, so wrong outcome | gives 2,033 g and says it refuses to report 0 g |

The reading also found errors that the three numbers don't measure:

- Questions 4 and 12 are in English and were answered in French in all three runs (6 answers of 60), against the system prompt.
- Question 2 was answered with "TGV" in two runs and "train à grande vitesse" in the other. The tool only returns `train`; its description says "high-speed rail".

### How the model was called

- `claude -p --model haiku` (Claude Code 2.1.358), one process per model call, from an empty temporary folder, with built-in tools, settings, hooks, MCP servers and skills off. The exact flags are in `backend/bench/claude_cli_llm.py`.
- **Tool calling is emulated.** The tool schemas are written in the system prompt and the reply is forced into a JSON schema (`--json-schema`). This is not the native function calling of the API, and results may differ with it.
- The command line still adds a short block of its own (operating system, working folder, date, account).
- The adapter for OpenAI-compatible APIs (`backend/app/assistant/llm.py`) was only tested against a mock server, not with a real model.

### Setup

- Backend on the full SNCF and ADEME data from `make seed`, self-hosted OSRM on all of France.
- Addresses geocoded by the public Nominatim, cached and limited to one request per second by a local wrapper around the app.
- Before the runs, the adapter was tried on questions 1 and 12. The first try did not call the tool because the model believed it was not available, so the wording of the emulation protocol was changed. The assistant's own system prompt was not changed.

### Limits

- 20 short questions written for this project, one small model, three runs on one day. A set this small and this easy can't separate good models.
- The answers were read by the same side that built the assistant, not by an independent reader.
- The number check compares figures with the results of the whole conversation. It would miss a figure given to the wrong city, and a number without a unit can match by chance.
- The check says the answer repeats the API. It doesn't say the API is right.

Reproduce (backend running on port 8000):

```sh
PYTHONPATH=backend python -m bench.assistant_eval --llm claude-cli --runs 3 --out runs.json
PYTHONPATH=backend python -m bench.assistant_eval --rescore backend/bench/assistant_runs_2026-12-25.json
```

Every answer, call and tool result is in `assistant_runs_2026-12-25.json`.
