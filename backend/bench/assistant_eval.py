"""Runs the 20 assistant questions on a live backend and scores them.

    PYTHONPATH=backend python -m bench.assistant_eval --llm env --runs 3 --out runs.json
    PYTHONPATH=backend python -m bench.assistant_eval --rescore runs.json

`--llm env` reads LLM_BASE_URL, LLM_MODEL and LLM_API_KEY; `--llm claude-cli` uses the logged-in
`claude` command. Every answer is saved, so the automatic score can be checked by hand.
"""

import argparse
import asyncio
import json
import os
from datetime import date
from pathlib import Path

import httpx

from app.assistant.agent import run_agent
from app.assistant.llm import chat_completions, client_from_env
from app.assistant.tools import call_tool
from bench.assistant_scoring import score
from bench.claude_cli_llm import claude_cli

QUESTIONS_FILE = Path(__file__).resolve().parents[1] / "tests/assistant/questions.json"
QUESTIONS = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))


async def ask(question, llm, api):
    results = []

    async def recording_call_tool(name, arguments):
        results.append(await call_tool(api, name, arguments))
        return results[-1]

    result = await run_agent(question["question"], llm, recording_call_tool)
    return {
        "id": question["id"],
        "answer": result.answer,
        "calls": result.calls,
        "results": results,
        "stopped": result.stopped,
    }


async def evaluate(args, record):
    if args.llm == "claude-cli":
        await run_questions(args, claude_cli("haiku", record["models"]), record)
    else:
        record["models"].append(os.environ["LLM_MODEL"])
        async with client_from_env() as client:
            await run_questions(args, chat_completions(client, os.environ["LLM_MODEL"]), record)


async def run_questions(args, llm, record):
    """Fills `record` as it goes, so an interrupted evaluation keeps its answers."""
    questions = [q for q in QUESTIONS if not args.ids or q["id"] in args.ids]
    async with httpx.AsyncClient(base_url=args.url, timeout=60) as api:
        (await api.get("/health")).raise_for_status()
        for _ in range(args.runs):
            record["runs"].append([])
            for question in questions:
                record["runs"][-1].append(await ask(question, llm, api))


def report(record):
    print(f"{record['date']}, {record['llm']}, {', '.join(record['models'])}")
    questions = {q["id"]: q for q in QUESTIONS}
    for number, run in enumerate(record["runs"], 1):
        scores = [(r, score(questions[r["id"]], r)) for r in run]
        print(
            f"run {number}: right calls {sum(s['calls_ok'] for _, s in scores)}/{len(run)}, "
            f"right outcome {sum(s['outcome_ok'] for _, s in scores)}/{len(run)}, "
            f"answers with an absent number {sum(bool(s['absent_numbers']) for _, s in scores)}"
        )
        for r, s in scores:
            if not (s["calls_ok"] and s["outcome_ok"]) or s["absent_numbers"]:
                print(f"  #{r['id']} {s} {r['answer']!r}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=os.getenv("TRIP_API_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--llm", choices=["env", "claude-cli"], default="env")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--ids", type=int, nargs="*", help="only these questions")
    parser.add_argument("--out", type=Path, help="save every answer, call and tool result")
    parser.add_argument("--rescore", type=Path, help="score a saved file instead of running")
    args = parser.parse_args()
    if args.rescore:
        record = json.loads(args.rescore.read_text(encoding="utf-8"))
    else:
        record = {"date": date.today().isoformat(), "llm": args.llm, "models": [], "runs": []}
        try:
            asyncio.run(evaluate(args, record))
        finally:
            if args.out:
                text = json.dumps(record, ensure_ascii=False, indent=1)
                args.out.write_text(text + "\n", encoding="utf-8")
    report(record)


if __name__ == "__main__":
    main()
