# ADR-0001: Use a declarative capability graph

## Status

Accepted

## Date

2026-08-21

## Context

USB-C uses one connector for multiple power, data, and display modes. A useful
preflight must represent every limiting segment, including cables, ports, and a
dock's internal bridges. At the same time, a static cross-platform project
cannot observe electrical quality or the protocol negotiation that will happen
on a real machine.

Official USB-IF guidance emphasizes that cables have different capabilities,
that users must select a cable suited to the environment, and that certification
of a cable neither certifies nor augments connected products. USB4 likewise
scales a connection to the best mutual capability of the connected devices.

## Decision

Represent the setup as ports joined by directed, channel-specific links. Every
link carries explicit numeric capacity, unit, and feature claims supplied by
the user. For each independent requirement, choose the viable path with the
largest minimum capacity (the widest path), then report its limiting links.

Do not infer capabilities from marketing protocol names. Feature tokens are
opaque requirements that must be present on every traversed channel. This makes
the engine useful as standards evolve and keeps every conclusion traceable to
the input file.

Use Python 3.11+ with no runtime dependencies. The standard library is enough
for JSON parsing, typed dataclasses, graph search, CLI handling, and reports.

## Alternatives considered

### Live OS telemetry

- Pro: observes an attached system.
- Con: platform-specific, incomplete on some hardware, unusable before purchase,
  and already addressed by WhatCable, usbeehive, and libtypec.
- Rejected for this project.

### Curated product/SKU database

- Pro: easier initial input.
- Con: model variants and vendor claims become stale; provenance and maintenance
  dominate the small project.
- Rejected for v0.1.

### Hardcoded USB/Thunderbolt/DisplayPort capability table

- Pro: compact configuration.
- Con: silently turns evolving names into assumed facts and cannot capture a
  vendor's narrower implementation.
- Rejected. Explicit capacity is more honest.

### Linear chains only

- Pro: much simpler parser.
- Con: duplicates shared segments and cannot model alternate dock routes.
- Rejected in favor of a small graph.

## Consequences

- Configuration is more verbose than a product picker.
- Reports can explain exactly which declared segment limits a result.
- Unknown or omitted capability cannot pass accidentally.
- A PASS means only that declared claims are internally sufficient for one
  requirement; it is not a runtime or certification result.
## Sources

- https://www.usb.org/cable_connector
- https://www.usb.org/usb-charger-pd
- https://www.usb.org/usb4
- https://packaging.python.org/en/latest/specifications/pyproject-toml/
