import pytest

from smslab.__main__ import make_client


def test_hidden_characters_are_removed_from_the_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "\x16sk-ant-fake\r\n")
    assert make_client().api_key == "sk-ant-fake"


@pytest.mark.parametrize("key", ["", "\x16", "not-a-key"])
def test_unusable_key_stops_with_a_message(monkeypatch, key):
    monkeypatch.setenv("ANTHROPIC_API_KEY", key)
    with pytest.raises(SystemExit, match="ANTHROPIC_API_KEY") as stopped:
        make_client()
    assert "not-a-key" not in str(stopped.value)  # never print the key
