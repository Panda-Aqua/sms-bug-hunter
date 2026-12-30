# SMS Bug Hunter

Claude tests a fake SMS gateway that has bugs planted in it. Then plain code checks whether Claude really found them.

AI can write a convincing bug report about a bug that doesn't exist. So every report here is replayed against a working gateway and a broken one, and it only counts if the two behave differently.

![Demo: six tests run on a working and a broken gateway, Claude reports a bug, plain code confirms it, and the score is shown](docs/demo.gif)

*A 35-second replay of real output, shortened to fit. The hunt is from the saved run in `results/`.*

## How it works

```mermaid
flowchart LR
    S[SPEC.md] --> C[Claude]
    C <-->|MCP tools| G[Fake gateway<br/>with a planted bug]
    C -->|bug report + steps| R[Replay on broken<br/>and working gateways]
    R -->|results differ| Y[Confirmed]
    R -->|results match| N[False alarm]
```

Claude gets the spec and the tools. It doesn't see the gateway's code, and it isn't told whether a bug was planted. No real texts are ever sent.

## Try it

You need Python 3.11 or newer.

**Windows:** double-click `setup-windows.bat`. It installs everything into a `.venv` folder, then runs the tests and the demo. For the commands below, run `.venv\Scripts\activate.bat` in Command Prompt first.

**Mac or Linux:**

```
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m smslab demo
```

The demo needs no API key. It runs six fixed tests on a working gateway, then on one broken gateway per planted bug.

### Let Claude hunt

This uses the Claude API, which is billed per use. Set `ANTHROPIC_API_KEY`, then:

```
python -m smslab hunt --bug bug-01    # one hunt, with the report printed
python -m smslab score --runs 3       # every bug plus a working gateway, saved to results/
```

### Or use Claude Code

Open this folder in Claude Code and approve the `smslab` server. One bug is planted by default. To plant a different one, change the bug ID in `.mcp.json` and reconnect the server. On Mac or Linux, also change the `command` there to `${CLAUDE_PROJECT_DIR:-.}/.venv/bin/python`. Then ask:

> Test the gateway against SPEC.md using only the smslab tools.

Claude Code can open the source files and see the answers, so use it to explore and use `score` for real numbers.

## Results

Claude Sonnet 5.6, one run per gateway, December 29, 2026:

| Gateway | Claude's reports | False alarms | Tool calls |
|---|---|---|---|
| Working, no bug | None, as it should be | 0 | 84 |
| bug-01 | Found it | 0 | 103 |
| bug-02 | Found it | 0 | 78 |

**Caught 2 of 2 planted bugs, with 0 false alarms in 3 runs.** Claude could only use the tools, not read the source code. The full reports are in [results/2026-12-30-030655.json](results/2026-12-30-030655.json) (file names use UTC time).

This is a small sample: two bugs, one run each. More runs and harder bugs are next.

## What's in here

| File | What it does |
|---|---|
| `SPEC.md` | How the gateway should behave |
| `smslab/gateway.py` | The fake gateway and its planted bugs |
| `smslab/server.py` | MCP server that gives Claude its tools |
| `smslab/agent.py` | The loop that lets Claude test and report |
| `smslab/grade.py` | Replays each report to check it |
| `smslab/cases.py` | Six fixed tests, as a baseline |

## Limits

- Only two planted bugs so far, so a perfect score wouldn't mean much yet.
- The gateway is simplified. It has no delays, carrier filtering or picture messages.

## Next

- [ ] Add more bugs, with different kinds of failure
- [ ] Repeat the score with more runs and other models
- [ ] Add late and out-of-order delivery

## About

Built by [Tyler Gulley](https://github.com/Panda-Aqua) with Claude. I work in IT and have a background in telecom network engineering. [BUILT_WITH_CLAUDE.md](BUILT_WITH_CLAUDE.md) shows how it was made, including what went wrong.
