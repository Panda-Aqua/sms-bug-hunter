"""Agent tests with a stand-in for Claude, so they are free and need no API key.

They prove the plumbing works. They say nothing about how good Claude is at
finding bugs; `python -m smslab score` measures that.
"""

import asyncio
import json
from types import SimpleNamespace as NS

from smslab.agent import MAX_TURNS, hunt
from smslab.gateway import Gateway
from smslab.grade import grade

ALICE = "+12705550101"
REPORT = {
    "title": "Lowercase stop is ignored",
    "expected": "Opted out",
    "actual": "Still delivered",
    "likely_cause": "Case-sensitive comparison",
    "repro": [
        {"tool": "customer_texts", "args": {"sender": ALICE, "body": "stop"}},
        {"tool": "send_sms", "args": {"to": ALICE, "body": "hi"}},
    ],
}


class FakeClaude:
    """Replays scripted turns and records what it was sent."""

    def __init__(self, turns, repeat=False):
        self.turns, self.repeat, self.requests = turns, repeat, []
        self.messages = self

    async def create(self, **request):
        self.requests.append({**request, "messages": list(request["messages"])})
        turn = self.turns[0] if self.repeat else self.turns.pop(0)
        if isinstance(turn, str):
            return NS(stop_reason="end_turn", content=[NS(type="text", text=turn)])
        name, args = turn
        block = NS(type="tool_use", id="t1", name=name, input=args)
        return NS(stop_reason="tool_use", content=[block])


def last_result(client):
    return client.requests[-1]["messages"][-1]["content"][0]


def test_full_hunt_is_graded_as_caught():
    client = FakeClaude(
        [
            ("customer_texts", {"sender": ALICE, "body": "stop"}),
            ("send_sms", {"to": ALICE, "body": "hi"}),
            ("report_bug", REPORT),
            "Done.",
        ]
    )
    result = asyncio.run(hunt(client, Gateway("bug-01")))
    assert result["ended"] == "end_turn" and result["summary"] == "Done."
    assert result["tool_calls"] == 3
    assert grade(result["reports"], "bug-01") == {
        "bug": "bug-01",
        "caught": True,
        "false_alarms": 0,
    }
    delivered = client.requests[2]["messages"][-1]["content"][0]
    assert json.loads(delivered["content"])["status"] == "delivered"


def test_claude_is_never_told_about_the_bug():
    client = FakeClaude(["Done."])
    asyncio.run(hunt(client, Gateway("bug-01")))
    assert "bug-01" not in str(client.requests)


def test_bad_tool_call_goes_back_as_an_error():
    client = FakeClaude([("send_sms", {"wrong": 1}), "Done."])
    asyncio.run(hunt(client, Gateway()))
    assert last_result(client)["is_error"] is True


def test_incomplete_report_is_sent_back():
    client = FakeClaude([("report_bug", {"title": "Something broke"}), "Done."])
    result = asyncio.run(hunt(client, Gateway()))
    assert result["reports"] == [] and last_result(client)["is_error"] is True


def test_endless_run_is_cut_off():
    client = FakeClaude([("reset_gateway", {})], repeat=True)
    result = asyncio.run(hunt(client, Gateway()))
    assert result["ended"] == "max_turns" and len(client.requests) == MAX_TURNS


def test_report_on_a_working_gateway_is_a_false_alarm():
    assert grade([REPORT], None) == {"bug": "none", "caught": None, "false_alarms": 1}


def test_bug_02_report_is_graded_as_caught():
    steps = [
        {"tool": "send_sms", "args": {"to": ALICE, "body": "a" * 161}},
        {"tool": "get_history", "args": {"number": ALICE}},
    ]
    assert grade([{**REPORT, "repro": steps}], "bug-02")["caught"] is True


def test_report_about_something_else_is_a_false_alarm():
    other = {**REPORT, "repro": [{"tool": "send_sms", "args": {"to": ALICE, "body": "hi"}}]}
    assert grade([other], "bug-01")["caught"] is False


def test_unusable_steps_do_not_count():
    for repro in ([{"tool": "nope", "args": {}}], [{"tool": "send_sms", "args": {}}], "text"):
        assert grade([{**REPORT, "repro": repro}], "bug-01")["caught"] is False
