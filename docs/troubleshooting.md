# Troubleshooting and repair

Start from the repository root with Python 3.11 or newer.

```console
python --version
python -m pip install -e .
cablemancer --version
```

On Windows, `py -3.11` can replace `python` when the Python launcher is present.

## CLI failures

| Symptom or code | Cause | Repair |
| --- | --- | --- |
| `No module named cablemancer` | Package is not installed and `src` is not on the import path. | Run `python -m pip install -e .`. |
| `IO_ERROR` | The input/output path is missing, inaccessible, or its parent does not exist. | Check the path, create the output parent, then rerun the same command. |
| `INVALID_JSON` | JSON syntax is invalid. | Open the reported line/column, fix JSON, then run `cablemancer validate FILE`. |
| `INVALID_CONFIG` | A required field/type/token/value is wrong, or a field is unknown. | Fix the reported JSON path, then validate again. |
| `DUPLICATE_ID`, `DUPLICATE_CHANNEL`, `DUPLICATE_FEATURE` | A value that must be unique is repeated. | Rename/remove the reported duplicate. |
| `DUPLICATE_FIELD` | A JSON object repeats a field name. | Remove the duplicate; CableMancer never guesses which value was intended. |
| `UNKNOWN_REFERENCE` | A component or port reference does not match a declared ID. | Fix the exact reported path; compare IDs case-sensitively. |
| `NO_PATH` | Direction or channel declarations do not form a route. | Add the missing real segment or correct its direction; do not invent a capability. |
| `UNIT_MISMATCH` | At least one path uses a different unit. | Normalize the source evidence and requirement to one honest unit. |
| `FEATURE_MISSING` | A traversed link does not declare every required feature. | Add evidence-backed feature claims or replace/reroute that segment. |
| `CAPACITY_SHORTFALL` | The best valid path is still too narrow. | Inspect `limiting_links`, lower the requirement only if correct, or replace/reroute the bottleneck. |

Normal validation failures never print a traceback. A traceback therefore means
an unexpected defect; rerun the focused test and include the traceback in a bug
report.

## Exit-code confusion

- `0`: configuration is valid and every analyzed requirement passes.
- `1`: configuration, usage, or I/O boundary failed.
- `2`: analysis is valid, but at least one requirement failed.

In PowerShell inspect `$LASTEXITCODE`; in POSIX shells inspect `$?` immediately
after the command.

## Acceptance gate failures

Run the complete gate:

```console
python scripts/verify.py
```

The gate fails fast and prints the command for the failed stage. Use this repair
sequence:

| Stage | Focused repair command |
| --- | --- |
| Tests | `python -m unittest discover -s tests -v` |
| Bytecode compilation | `python -m compileall -q src tests scripts` |
| Deterministic demo | Run `cablemancer demo --output-dir demo-a` and again with `demo-b`, then compare the five files. |
| Wheel build | `python -m pip wheel --no-deps --no-build-isolation --wheel-dir dist .` |
| Package contents | Rebuild the wheel; confirm `cablemancer/data/one-cable-desk.json` is included. |
| Installed CLI smoke | Create a fresh virtual environment, install only the built wheel, then run `cablemancer demo`. |

Delete only the temporary repair directories you created. Do not delete or
rewrite committed examples to make a failing test disappear.

## CI failure but local success

Open the failing job and rerun its printed command on the same Python version.
The CI matrix covers Linux, macOS, and Windows; path or newline assumptions are
the usual cross-platform difference. Do not weaken a platform assertion without
reproducing the failure.

If dependency installation fails, note that CableMancer has no runtime
dependencies. The only build/test tooling is Python, pip, and setuptools.
