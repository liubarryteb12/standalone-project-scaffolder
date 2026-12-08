# Claude Code Project Guidelines

Rules live in [AGENT.md](AGENT.md). Read it first; this file only points at what matters per phase.

- **Before implementing**: query domain specs with `python tools/dev/reference_cli.py find-for-task --task "<current_task>"`, and align vocabulary with [GLOSSARY.md](GLOSSARY.md).
- **Before writing code**: agree the seams under test and one acceptance command that currently fails. No red command, no implementation.
- **While implementing**: work strictly inside `workspace/runs/<PLAN_ID>/01_work/`; keep diffs minimal and vertical (one test, one implementation, repeat).
- **Before delivering**: read [CODING_STANDARDS.md](CODING_STANDARDS.md) in full, then report Standards and Spec as two separate review axes, plus evidence (before/after output) and rollback risk.
- **Acceptance**: `python -m pytest tests/unit` and the three `validate` commands in [spec.md](spec.md) §4 must exit 0 before any item is checked off in `TODO.md`.
