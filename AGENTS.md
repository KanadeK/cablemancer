# CableMancer project context

## Stack

- Python 3.11+ with the standard library only at runtime.
- `src/` layout; `unittest` for tests; `setuptools` for packaging.

## Commands

- Focused tests: `python -m unittest tests.test_<module> -v`
- Full tests: `python -m unittest discover -s tests -v`
- Acceptance: `python scripts/verify.py`
- Demo: `python -m cablemancer demo --output-dir demo-output`

## Conventions

- Validate only at the JSON/CLI boundary; internal functions trust typed dataclasses.
- Fail fast on malformed input. Never silently invent capabilities or paths.
- Keep reports deterministic: stable ordering, no current timestamps in generated files.
- Public error codes and JSON field names are compatibility contracts.

## Boundaries

- Never probe hardware, contact a network service, or claim USB-IF certification.
- Never turn an unknown capability into a pass.
- Do not add a runtime dependency without an accepted ADR.
- Touch only files required by the current task and run the relevant test before commit.
