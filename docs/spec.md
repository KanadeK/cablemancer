# Spec: CableMancer v0.1.0

## Objective

CableMancer is a read-only, offline CLI for people planning or troubleshooting
USB-C desks and home labs. A user describes components, ports, cables, and
internal bridges as a directed capability graph. The tool answers whether each
declared power, data, or display requirement has a path, what capacity survives
the path, and which links limit or block it.

Success means a real setup can be checked without an account, network, product
database, or hardware access. It does not mean electrical safety, signal
integrity, negotiated runtime performance, or USB-IF certification.

### Assumptions

1. The public repository and release belong to GitHub user `KanadeK`.
2. Python 3.11+ and MIT are acceptable; runtime dependencies remain zero.
3. User-declared claims are evidence, not trusted facts. Unknown means not
   proven and therefore cannot pass a requirement.
4. Each requirement is analyzed independently in v0.1; shared bandwidth and
   power budgets are out of scope.
5. The user's instruction to choose and complete the project independently is
   authorization to proceed with this reviewed scope.

## Public interface

### Configuration contract

- `schema_version`: integer, exactly `1`.
- `name`: non-empty setup name.
- `components`: unique `{id, label, kind}` objects.
- `ports`: unique `{id, component, label}` objects referencing a component.
- `links`: unique links with endpoints `a` and `b`; each contains one or more
  channel declarations.
- Channel declaration: `channel` (`power`, `data`, or `display`), positive
  `capacity`, `unit`, direction (`both`, `a_to_b`, or `b_to_a`), and a unique
  list of lowercase feature tokens.
- `requirements`: unique `{id, label, channel, from, to, minimum, unit,
  features}` objects referencing ports.

Numeric protocol meaning is deliberately not inferred. The configuration owns
the unit and the claim; both must match across a path and its requirement.

### CLI contract

```text
cablemancer validate CONFIG
cablemancer analyze CONFIG [--format text|json|markdown] [--output FILE]
                         [--diagram FILE]
cablemancer demo [--output-dir DIR]
cablemancer --version
```

Exit codes:

- `0`: input valid and, for analysis, every requirement passes.
- `1`: invalid input, I/O failure, or execution failure.
- `2`: analysis completed but at least one requirement failed.

JSON analysis output has stable top-level fields `schema_version`, `setup`,
`status`, `summary`, and `requirements`. Errors printed by the CLI start with a
stable code such as `INVALID_CONFIG` or `IO_ERROR`.

## Tech stack

- Python 3.11+.
- Standard-library runtime: `argparse`, `dataclasses`, `json`, `heapq`, and
  `pathlib`.
- `setuptools` build backend through `pyproject.toml`.
- `unittest` for unit and CLI integration tests.

## Commands

```powershell
# Install editable
python -m pip install -e .

# Focused and full tests
python -m unittest tests.test_analyzer -v
python -m unittest discover -s tests -v

# End-to-end acceptance and packaging
python scripts/verify.py

# Real demo
python -m cablemancer demo --output-dir demo-output
```

## Project structure

```text
src/cablemancer/        typed model, analyzer, reports, CLI
tests/                  unit and end-to-end CLI tests
examples/               deterministic healthy and failing setups + reports
docs/                   spec, research, configuration, troubleshooting, ADRs
tasks/                  implementation plan and completion checklist
scripts/verify.py       one-command release acceptance gate
.github/workflows/      CI and tagged-release packaging
```

## Code style

Use explicit dataclasses and pure functions. Boundary code converts JSON to
typed objects once; internal code does not repeat impossible checks.

```python
def analyze_requirement(setup: Setup, requirement: Requirement) -> Result:
    path = widest_path(setup, requirement)
    return Result.from_path(requirement, path)
```

- Four-space indentation, type hints on public functions, `snake_case` names.
- Stable ordering is explicit, never dependent on set or dictionary iteration.
- Exceptions are narrow and never swallowed; expected boundary failures become
  `ConfigError` or `OSError` diagnostics.

## Testing strategy

- Model tests: valid parsing plus every boundary failure class.
- Analyzer tests: direction, features, cycles, widest path, deterministic ties,
  unit mismatch, no path, and capacity shortfall.
- Report tests: stable text/JSON/Markdown/Mermaid content.
- CLI tests: real subprocesses and exit codes for healthy, failing, and invalid
  committed fixtures.
- Release gate: full tests, bytecode compilation, demo generation, wheel build,
  clean install into a temporary virtual environment, and installed CLI smoke.

No test may be skipped. Generated reports must be deterministic across two
runs with identical input.

## Boundaries

### Always

- Validate JSON size, types, unique identifiers, references, directions,
  channels, units, feature tokens, and positive finite capacities at input.
- Preserve unknowns and failures explicitly.
- Run the relevant focused test before each implementation commit and the full
  acceptance gate before release.

### Ask first

- Add runtime dependencies, hardware access, networking, a product database,
  or a breaking configuration/report change.

### Never

- Execute content from the configuration.
- Probe, configure, or electrically test connected hardware.
- Download SKU claims automatically.
- Claim certification, guaranteed compatibility, negotiated performance, or
  safety from a static pass.

## Success criteria

1. The healthy one-cable desk fixture exits `0` and proves charging, display,
   and data requirements with explicit paths and capacities.
2. The bottleneck fixture exits `2`, identifies the limiting link, and retains
   valid reports.
3. The invalid fixture exits `1` with a stable boundary error and no traceback
   in normal CLI output.
4. Text, JSON, Markdown, and Mermaid artifacts are deterministic.
5. `python scripts/verify.py` passes from the repository and validates an
   installed wheel in a clean temporary environment.
6. CI passes on Windows, macOS, and Linux for supported Python versions.
7. The public GitHub repository has a clean `main`, v0.1.0 tag, Release assets,
   license, changelog, examples, contribution guidance, and repair commands.
8. Repository authorship and online contributors show only the user's intended
   GitHub identity; no secrets or co-author trailers are present.
9. Gmail notification is sent only after the public Release and CI are verified.

## Open questions

None block v0.1. Future simultaneous-flow budgeting requires a new spec because
it changes the meaning of a PASS.
