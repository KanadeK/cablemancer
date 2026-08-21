# CableMancer v0.1.0 task checklist

## Task 1: Contract and evidence

**Acceptance criteria:**

- [x] Prior projects and external alternatives are recorded.
- [x] Public contract, boundaries, commands, and success criteria are explicit.
- [x] Architecture trade-offs are preserved in an ADR.

**Verification:** inspect `docs/ideas`, `docs/research.md`, `docs/spec.md`, and
`docs/decisions/0001-declarative-capability-graph.md`.

**Dependencies:** None

**Files:** documentation only

## Task 2: Typed configuration boundary

**Acceptance criteria:**

- [ ] Valid v1 JSON becomes immutable typed model objects.
- [ ] Malformed types, duplicates, bad references, directions, units, feature
  tokens, file size, and non-finite/non-positive values fail explicitly.

**Verification:** `python -m unittest tests.test_model -v`

**Dependencies:** Task 1

**Files:** `model.py`, `errors.py`, `test_model.py`

## Task 3: Directed capability analysis

**Acceptance criteria:**

- [ ] Widest viable paths respect channel, direction, unit, and features.
- [ ] Results distinguish no path, missing feature, and capacity shortfall and
  name bottleneck links.
- [ ] Cycles and equal-capacity ties remain deterministic.

**Verification:** `python -m unittest tests.test_analyzer -v`

**Dependencies:** Task 2

**Files:** `analyzer.py`, `test_analyzer.py`

## Task 4: Reports

**Acceptance criteria:**

- [ ] Text, JSON, Markdown, and Mermaid include the same result facts.
- [ ] Output is stable and contains the static-analysis claims boundary.

**Verification:** `python -m unittest tests.test_reports -v`

**Dependencies:** Task 3

**Files:** `reports.py`, `test_reports.py`

## Task 5: CLI vertical slice

**Acceptance criteria:**

- [ ] `validate`, `analyze`, `demo`, and `--version` work as specified.
- [ ] Real subprocesses prove exit codes 0, 1, and 2.

**Verification:** `python -m unittest tests.test_cli -v`

**Dependencies:** Tasks 2-4

**Files:** `cli.py`, `__main__.py`, `test_cli.py`, `pyproject.toml`

## Task 6: Examples and docs

**Acceptance criteria:**

- [ ] Healthy, bottleneck, feature-gap, and invalid examples exercise real code.
- [ ] README and configuration guide let a new user reproduce each outcome.
- [ ] Troubleshooting maps every gate failure to a repair command.

**Verification:** run documented quick start against committed examples.

**Dependencies:** Task 5

**Files:** examples and documentation only

## Task 7: CI and packaging

**Acceptance criteria:**

- [ ] Acceptance script runs tests, compile, deterministic demo, wheel build,
  clean-install smoke, and package-content checks.
- [ ] CI covers Windows, macOS, and Linux; release workflow attaches artifacts.

**Verification:** `python scripts/verify.py`

**Dependencies:** Tasks 5-6

**Files:** `verify.py`, workflows, packaging metadata

## Task 8: Review and publish

**Acceptance criteria:**

- [ ] Full quality, security, secret, author, and contributor checks pass.
- [ ] Clean `main`, public repository, green CI, immutable v0.1.0 tag, and
  downloadable Release assets are verified online.
- [ ] Gmail self-delivery contains only verified URLs and results.

**Verification:** local acceptance plus GitHub Actions/Release and Gmail results.

**Dependencies:** All earlier tasks

**Files:** no new product behavior
