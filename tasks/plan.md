# Implementation plan: CableMancer v0.1.0

## Overview

Build a zero-runtime-dependency Python CLI in risk-first vertical slices. Prove
the public configuration and graph semantics first, then add reports, a real CLI
flow, documentation, packaging, and publication.

## Architecture decisions

- Explicit link capabilities instead of protocol-name inference.
- Directed widest-path analysis with deterministic tie-breaking.
- Boundary validation once; typed immutable dataclasses internally.
- Each requirement is independent in v0.1.
- Reports contain no runtime timestamp so identical input is reproducible.

## Dependency graph

```text
JSON contract + model
        |
        v
directed graph analyzer
        |
        +--> text/JSON/Markdown reports
        |             |
        +-------------+--> CLI + demo
                              |
                              v
                    acceptance gate + CI + release
```

## Task list

### Phase 1: Contract and core

- [x] Task 1: Record idea, overlap audit, spec, ADR, and plan.
- [ ] Task 2: Parse and validate the v1 model with focused boundary tests.
- [ ] Task 3: Analyze directed capability paths and bottlenecks with focused tests.

### Checkpoint: core

- [ ] Model and analyzer tests pass.
- [ ] Healthy and failing in-memory graphs produce deterministic results.

### Phase 2: Complete user flow

- [ ] Task 4: Render stable text, JSON, Markdown, and Mermaid artifacts.
- [ ] Task 5: Add `validate`, `analyze`, `demo`, version, and exit-code integration.
- [ ] Task 6: Commit real healthy, bottleneck, feature-gap, and invalid examples.

### Checkpoint: executable

- [ ] Real subprocess tests cover exit 0, 1, and 2.
- [ ] Two demo runs produce byte-identical files.

### Phase 3: Ship

- [ ] Task 7: Complete README, configuration, troubleshooting, security,
  contribution, changelog, CI, and release packaging.
- [ ] Task 8: Run full review and acceptance; merge to clean `main`.
- [ ] Task 9: Create the public repository, verify CI, publish v0.1.0, and
  confirm online assets/contributors.
- [ ] Task 10: Send the verified release summary through Gmail.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Static pass mistaken for certification | High | Claims boundary in every report and README; no protocol inference. |
| Graph output changes nondeterministically | Medium | Sorted traversal/ties and byte-equality tests. |
| Invalid external JSON reaches graph logic | Medium | Single strict parser with stable path-aware errors. |
| GitHub CLI token remains invalid | Medium | Use the connected GitHub account where supported; otherwise complete official re-authentication before publication and report the blocker honestly. |
| Online CI exposes platform differences | Medium | Standard-library runtime, OS matrix, and tagged artifacts built by workflow. |

## Open questions

None for v0.1. Simultaneous shared-capacity scheduling is explicitly deferred.
