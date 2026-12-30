import pytest

from smslab.cases import CASES, run_cases
from smslab.gateway import BUGS, Gateway, segment_info

ALICE = "+12705550101"


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.__name__)
def test_working_gateway_passes_every_case(case):
    assert case(Gateway())


@pytest.mark.parametrize(
    "bug, broken_case",
    [("bug-01", "stop_blocks_messages"), ("bug-02", "messages_arrive_once")],
)
def test_each_bug_breaks_only_its_own_case(bug, broken_case):
    failed = [name for name, passed in run_cases(bug).items() if not passed]
    assert failed == [broken_case]


@pytest.mark.parametrize(
    "body, expected",
    [
        ("a" * 306, ("GSM-7", 2)),
        ("a" * 307, ("GSM-7", 3)),
        ("€" * 80, ("GSM-7", 1)),
        ("€" * 81, ("GSM-7", 2)),
        ("€" * 153, ("GSM-7", 3)),  # 76 fit per segment, because € can't be split
        ("😀" * 35, ("UCS-2", 1)),
        ("😀" * 67, ("UCS-2", 3)),  # 33 fit per segment
    ],
)
def test_segment_edges(body, expected):
    assert segment_info(body) == expected


def test_stop_affects_only_the_sender():
    gw = Gateway()
    gw.receive(ALICE, "STOP")
    assert gw.send("+12705550102", "hi")["status"] == "delivered"


def test_stop_inside_a_sentence_does_not_opt_out():
    gw = Gateway()
    assert gw.receive(ALICE, "please stop by at 5")["auto_reply"] is None
    assert gw.send(ALICE, "ok")["status"] == "delivered"


def test_unknown_bug_is_an_error():
    with pytest.raises(ValueError):
        Gateway("bug-99")


def test_bug_ids_do_not_leak_the_answer():
    assert all(name.startswith("bug-") and name[4:].isdigit() for name in BUGS)
