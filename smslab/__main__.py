"""Command line: python -m smslab demo | hunt | score"""

import argparse
import asyncio
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from anthropic import APIError, AsyncAnthropic

from .agent import DEFAULT_MODEL, hunt
from .cases import run_cases
from .gateway import BUGS, Gateway
from .grade import grade, is_real


def demo() -> None:
    for bug in (None, *BUGS):
        print(f"\nGateway with {bug} planted" if bug else "\nWorking gateway")
        for name, passed in run_cases(bug).items():
            print(f"  {'PASS' if passed else 'FAIL'}  {name.replace('_', ' ')}")
    print("\nThose six cases are fixed. To let Claude make up its own: python -m smslab hunt")


def make_client():
    # Pasting with Ctrl+V into a hidden prompt can add an invisible character, which
    # the API answers with a bare "400" that doesn't mention the key.
    raw = os.environ.get("ANTHROPIC_API_KEY", "")
    key = "".join(c for c in raw if c.isprintable()).strip()
    if not key:
        sys.exit("Set ANTHROPIC_API_KEY first, or use Claude Code instead (see README.md).")
    if not key.startswith("sk-ant-"):
        sys.exit("ANTHROPIC_API_KEY doesn't look like a Claude API key. Copy it again and retry.")
    return AsyncAnthropic(api_key=key)


async def run_hunt(bug: str | None, model: str) -> None:
    result = await hunt(make_client(), Gateway(bug), model)
    for report in result["reports"]:
        verdict = "CONFIRMED" if is_real(report, bug) else "FALSE ALARM"
        print(f"\n[{verdict}] {report['title']}")
        print(f"  Expected: {report['expected']}\n  Actual:   {report['actual']}")
        print(f"  Likely cause: {report['likely_cause']}\n  Steps:")
        for number, step in enumerate(report["repro"], 1):
            print(f"    {number}. {step['tool']} {json.dumps(step['args'], ensure_ascii=False)}")
    if not result["reports"]:
        print("\nClaude reported no bugs.")
    print(f"\n{result['summary']}\n({result['tool_calls']} tool calls, ended: {result['ended']})")


async def run_score(runs: int, model: str) -> None:
    """Hunt every bug, plus a working gateway, several times each."""
    client = make_client()
    rows = []
    for bug in [None, *BUGS]:
        for run in range(1, runs + 1):
            result = await hunt(client, Gateway(bug), model)
            rows.append({**grade(result["reports"], bug), "run": run, **result})
            row = rows[-1]
            print(
                f"{row['bug']:8} run {run}: caught={row['caught']} "
                f"false_alarms={row['false_alarms']} ended={row['ended']}"
            )

    planted = [r for r in rows if r["caught"] is not None]
    print(f"\nCaught {sum(r['caught'] for r in planted)} of {len(planted)} planted-bug runs")
    print(f"False alarms: {sum(r['false_alarms'] for r in rows)} across {len(rows)} runs")

    Path("results").mkdir(exist_ok=True)
    path = Path("results") / f"{datetime.now(UTC):%Y-%m-%d-%H%M%S}.json"
    path.write_text(json.dumps({"model": model, "rows": rows}, indent=2), encoding="utf-8")
    print(f"Saved {path}")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # so emoji print on Windows
    parser = argparse.ArgumentParser(prog="smslab")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="run the six fixed cases (no API key needed)")
    one = commands.add_parser("hunt", help="let Claude hunt once")
    one.add_argument("--bug", choices=[*BUGS, "none"], default="bug-01")
    many = commands.add_parser("score", help="hunt every bug several times and save the results")
    many.add_argument("--runs", type=int, default=3)
    for command in (one, many):
        command.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args()

    if args.command == "demo":
        demo()
        return
    try:
        if args.command == "hunt":
            asyncio.run(run_hunt(None if args.bug == "none" else args.bug, args.model))
        else:
            asyncio.run(run_score(args.runs, args.model))
    except APIError as error:
        sys.exit(f"The Claude API returned an error, so nothing was saved: {error}")


if __name__ == "__main__":
    main()
