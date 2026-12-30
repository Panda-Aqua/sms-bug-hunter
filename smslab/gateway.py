"""A fake SMS gateway that lives in memory. It never sends a real text.

SPEC.md says how it should behave. BUGS lists the ways it can be broken on
purpose, so we can measure whether Claude notices.
"""

import re

SMS_LIMIT = 1600  # characters

# One-slot characters in the GSM-7 alphabet, then the ones that take two slots.
GSM_BASIC = set(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà"
)
GSM_EXTENDED = set("^{}\\[~]|€\f")

STOP_WORDS = {"STOP", "UNSUBSCRIBE", "CANCEL", "END", "QUIT"}

# Opaque IDs, so an ID never gives the answer away. Descriptions are for people.
BUGS = {
    "bug-01": "Opt-out words only work in capitals: 'STOP' works, 'stop' is ignored.",
    "bug-02": "A message long enough to split is delivered to the customer twice.",
}


def segment_info(body: str) -> tuple[str, int]:
    """Return (encoding, number of segments) for a message."""
    if all(c in GSM_BASIC or c in GSM_EXTENDED for c in body):
        encoding, single, multi = "GSM-7", 160, 153
        costs = [2 if c in GSM_EXTENDED else 1 for c in body]
    else:
        encoding, single, multi = "UCS-2", 70, 67
        costs = [len(c.encode("utf-16-be")) // 2 for c in body]

    if sum(costs) <= single:
        return encoding, 1

    # A two-slot character can't be split across segments, so fill one at a time.
    segments, used = 1, 0
    for cost in costs:
        if used + cost > multi:
            segments, used = segments + 1, 0
        used += cost
    return encoding, segments


class Gateway:
    def __init__(self, bug: str | None = None):
        if bug is not None and bug not in BUGS:
            raise ValueError(f"Unknown bug {bug!r}. Choose from: {', '.join(BUGS)}")
        self.bug = bug
        self.reset()

    def reset(self) -> dict:
        self.messages: list[dict] = []
        self.opted_out: set[str] = set()
        return {"status": "reset"}

    def send(self, to: str, body: str) -> dict:
        """The business texts a customer."""
        if not re.fullmatch(r"\+1[2-9][0-9]{9}", to):
            return {"status": "rejected", "error": "invalid_number"}
        if not body.strip():
            return {"status": "rejected", "error": "empty_body"}
        if len(body) > SMS_LIMIT:
            return {"status": "rejected", "error": "body_too_long"}
        if to in self.opted_out:
            return {"status": "rejected", "error": "opted_out"}
        return self._deliver(to, body)

    def receive(self, sender: str, body: str) -> dict:
        """A customer texts the business. Returns the automatic reply, if any."""
        if not re.fullmatch(r"\+1[2-9][0-9]{9}", sender):
            return {"status": "rejected", "error": "invalid_number"}
        self.messages.append({"direction": "inbound", "number": sender, "body": body})

        word = body.strip()
        if self.bug != "bug-01":
            word = word.upper()

        reply = None
        if word in STOP_WORDS:
            self.opted_out.add(sender)
            reply = "You are unsubscribed. Reply START to resubscribe."
        elif word == "START":
            self.opted_out.discard(sender)
            reply = "You are resubscribed. Reply STOP to unsubscribe."
        elif word == "HELP":
            reply = "SMS Lab test line. Reply STOP to unsubscribe."
        if reply:
            self._deliver(sender, reply)
        return {"status": "received", "auto_reply": reply}

    def history(self, number: str) -> dict:
        return {"messages": [m for m in self.messages if m["number"] == number]}

    def _deliver(self, to: str, body: str) -> dict:
        encoding, segments = segment_info(body)
        message = {
            "direction": "outbound",
            "number": to,
            "body": body,
            "encoding": encoding,
            "segments": segments,
        }
        self.messages.append(message)
        if self.bug == "bug-02" and segments > 1:
            self.messages.append(dict(message))
        return {"status": "delivered", "encoding": encoding, "segments": segments}
