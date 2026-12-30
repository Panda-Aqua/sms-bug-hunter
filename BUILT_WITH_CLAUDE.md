# How I built this with Claude

Claude wrote the code, tests and docs, including the first draft of this log. I chose the idea, ran it on my own computer and reported what broke. This log records what happened along the way.

## 2026-12-29: first version
- **Asked for:** a starter project where Claude tests SMS features, with a fake gateway, five test cases and one planted bug.
- **What went wrong:** the `smslab` tools wouldn't connect in VS Code. The only message was "Connection closed."
- **Cause:** Claude Code starts the tools with the Python inside `.venv`, and that folder didn't exist yet.
- **Fix:** running `setup-windows.bat`, which creates it. All 25 tests then passed.

## 2026-12-29: first bug hunt
- **Asked for:** a test of the gateway against `SPEC.md`, using only the tools and not the source code.
- **Result:** Claude found bug-01 and gave steps to reproduce it.
- **Check:** the same steps were replayed on the broken gateway and a working one. The two behaved differently, so the report is real.
- **Limit:** the hunt ran in a new chat, because the first one had already seen the demo reveal the answer.

## 2026-12-29: second planted bug
- **Asked for:** a second bug, to make the test harder.
- **Added:** bug-02, one new line in the spec, a sixth test case, and tests showing that each bug breaks only its own case.

## 2026-12-29: second bug hunt
- **Asked for:** the same test as before, in a new chat with bug-02 planted.
- **Result:** Claude found it. The gateway's reply looked normal, so it only showed up by checking a second tool.
- **Check:** its steps and its table of message sizes were replayed on the broken gateway and a working one. The report is real.
- **Correction:** Claude had put the first hunt in the README as a results table. That broke this project's own rule that results come only from `score`, so the table was removed and the hunts are recorded here.
- **Limit:** one try per bug. A real score needs repeated runs.

## 2026-12-29: first measured score
- **Asked for:** a real score through the Claude API, where Claude can't open the source code.
- **What went wrong:** the first try stopped with a bare "400" error that didn't say why.
- **Likely cause:** pasting the API key into a hidden prompt added an invisible character. The same error came back when that was tried with a fake key.
- **Fix:** the program now removes hidden characters and gives a clear message when a key looks wrong. Tests cover both.
- **Result:** 2 of 2 planted bugs caught, with no false alarms in 3 runs. Every report was replayed again from the saved file and matched.
- **Worth noting:** in the bug-01 run, a segment count looked wrong to Claude. It rebuilt the message, decided it had miscounted, and didn't report it.
- **Limit:** one run per gateway is a small sample.
