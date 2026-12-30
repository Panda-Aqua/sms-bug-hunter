"""Check bug reports by replaying them. No AI is involved in the grading.

Each report's steps run on the broken gateway and on a correct one. If the two
answer differently, the report found the planted bug. If they match, it's a
false alarm.
"""

from .gateway import Gateway


def replay(gateway: Gateway, steps: list[dict]) -> list:
    actions = {
        "send_sms": gateway.send,
        "customer_texts": gateway.receive,
        "get_history": gateway.history,
    }
    return [actions[step["tool"]](**step["args"]) for step in steps]


def is_real(report: dict, bug: str | None) -> bool:
    try:
        steps = report["repro"]
        return replay(Gateway(bug), steps) != replay(Gateway(), steps)
    except (KeyError, TypeError, AttributeError):
        return False  # steps that can't be replayed prove nothing


def grade(reports: list[dict], bug: str | None) -> dict:
    real = sum(is_real(r, bug) for r in reports)
    return {
        "bug": bug or "none",
        "caught": real > 0 if bug else None,
        "false_alarms": len(reports) - real,
    }
