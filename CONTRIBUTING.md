# Contributing

Contributions should preserve CableMancer's narrow job: deterministic analysis
of user-declared capability graphs.

## Set up

```console
git clone https://github.com/KanadeK/cablemancer.git
cd cablemancer
python -m pip install -e .
python -m unittest discover -s tests -v
```

Use Python 3.11 or newer. The runtime must remain standard-library only unless a
proposal first explains why the public contract cannot be met without a new
dependency.

## Change process

1. Open an issue for behavior or schema changes. Describe the user job and the
   smallest public-contract change.
2. Add a failing focused test.
3. Implement only the behavior required by that test.
4. Run the focused test, then `python scripts/verify.py`.
5. Update the configuration reference, changelog, and ADR when the public
   contract or architecture changes.

Bug reports should include the smallest sanitized configuration, command,
expected result, actual result, CableMancer version, Python version, and OS.
Never include device serial numbers, account data, or other secrets.

Hardware/protocol claims need a public primary source. A connector or marketing
name alone is not evidence for capacity, direction, or a feature token.

## Pull-request checklist

- Tests cover success and failure behavior without skips.
- User-controlled labels remain data, never executable content.
- CLI errors keep stable codes and no expected traceback.
- Outputs remain deterministic across two identical runs.
- No co-author trailers, generated secrets, or unrelated cleanup are included.

By contributing, you agree that your contribution is licensed under the MIT
license in this repository.
