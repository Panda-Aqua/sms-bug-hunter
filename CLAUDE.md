# Notes for Claude

A fake SMS gateway with bugs planted on purpose, and an agent that hunts for them.

## Commands
- Test: `python -m pytest`
- Lint: `ruff check . && ruff format --check .`
- Demo without an API key: `python -m smslab demo`

## Rules
- `SPEC.md` is the source of truth. Change the spec first, then `gateway.py`, then the tests.
- Never fix a planted bug. They sit behind `self.bug` checks in `gateway.py`.
- A new bug needs an opaque ID (`bug-02`), an entry in `BUGS`, and a test showing that it breaks something. With no bug set, behaviour must not change.
- Never put a bug's description in a prompt, tool description or tool result. That gives Claude the answer.
- Grading stays in plain code. Don't ask a model to grade.
- Never write results by hand. They come only from `python -m smslab score`.
- Use made-up numbers in the 555-01xx range. Never connect a real SMS provider.

## If you are asked to bug-hunt with the smslab tools
Use only `SPEC.md` and the tools. Don't open `smslab/` or `tests/`, because they contain the answers.
