"""Six fixed test cases. They are the baseline to compare Claude with."""

from .gateway import Gateway

ALICE = "+12705550101"


def long_message_splits(gw: Gateway) -> bool:
    """160 plain characters fit in one segment; 161 need two."""
    return gw.send(ALICE, "a" * 160)["segments"] == 1 and gw.send(ALICE, "a" * 161)["segments"] == 2


def emoji_shrinks_segments(gw: Gateway) -> bool:
    """One emoji drops the limit from 160 to 70, and the emoji itself uses two."""
    fits = gw.send(ALICE, "a" * 68 + "😀")
    over = gw.send(ALICE, "a" * 69 + "😀")
    return fits["encoding"] == "UCS-2" and fits["segments"] == 1 and over["segments"] == 2


def stop_blocks_messages(gw: Gateway) -> bool:
    """STOP blocks later messages, however the customer types it."""
    for word in ("STOP", "stop", " Stop "):
        gw.reset()
        gw.receive(ALICE, word)
        if gw.send(ALICE, "Sale today!").get("error") != "opted_out":
            return False
    return True


def start_resubscribes(gw: Gateway) -> bool:
    """START lets messages through again after STOP."""
    gw.receive(ALICE, "STOP")
    gw.receive(ALICE, "START")
    return gw.send(ALICE, "Welcome back")["status"] == "delivered"


def bad_numbers_rejected(gw: Gateway) -> bool:
    """Numbers that are malformed are refused and nothing is sent."""
    bad = ("2705550101", "+1270555", "+1270555010x", "")
    return all(gw.send(n, "hi").get("error") == "invalid_number" for n in bad) and not gw.messages


def messages_arrive_once(gw: Gateway) -> bool:
    """Every accepted message shows up once in the history, short or long."""
    for body in ("Hi", "a" * 160, "a" * 161, "a" * 400):
        gw.reset()
        gw.send(ALICE, body)
        if len(gw.history(ALICE)["messages"]) != 1:
            return False
    return True


CASES = [
    long_message_splits,
    emoji_shrinks_segments,
    stop_blocks_messages,
    start_resubscribes,
    bad_numbers_rejected,
    messages_arrive_once,
]


def run_cases(bug: str | None = None) -> dict[str, bool]:
    return {case.__name__: case(Gateway(bug)) for case in CASES}
