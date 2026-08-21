# CableMancer

## Problem statement

How might we let laptop, dock, display, and home-lab users review an entire
USB-C setup before they buy or reconnect it, without pretending that a static
tool can electrically test hardware?

## Directions explored

1. A multi-dish cooking scheduler was rejected because `convivium` and
   `cooking-buddy` already solve essentially the same resource-constrained
   scheduling problem.
2. A gallery-wall optimizer was rejected because `Gallery-Designer` already
   combines scaled layouts, obstacle avoidance, hooks, and installation
   measurements.
3. A physical bookshelf optimizer was rejected because `shelf-optimizer`,
   `bookshift`, and library organizers already cover physical dimensions and
   placement.
4. A manual-to-maintenance planner was rejected because it overlaps the local
   ManualCare project.
5. A jet-lag schedule generator was rejected for v0.1 because the health claims
   and validation burden are too large for a small trustworthy release.
6. A live USB-C inspector was rejected because WhatCable, usbeehive, and
   libtypec already occupy that space.
7. A declarative USB-C topology preflight remained: describe ports, cables, and
   internal dock bridges as a graph, then prove whether named power, data, and
   display requirements have a viable path.

## Recommended direction

Build a zero-runtime-dependency CLI that treats a desk setup like a small
netlist. Each link declares only what its manual, label, or test evidence says
it can carry. CableMancer finds the widest viable path, checks direction and
required features, identifies the first limiting links, and emits reviewable
text, JSON, Markdown, and Mermaid evidence.

The differentiation is context, not a new USB decoder: existing open-source
tools primarily inspect a connection that is already attached to one machine.
CableMancer works before purchase, on every OS, across multi-hop setups, and
keeps the assumptions in a file that can be diffed and reviewed.

## Key assumptions to validate

- [x] Users can obtain advertised capacity and feature claims from labels or
  manuals. CableMancer preserves unknowns as failures instead of guessing.
- [x] A link graph is expressive enough for cables and dock internals. The
  committed examples must model charging, data, and display through one dock.
- [ ] Users value configuration-as-evidence enough to maintain it. Public usage
  and issues after release are the real test; Star count cannot be guaranteed.

## MVP scope

- Versioned JSON input for components, ports, directed links, channel
  capacities, feature sets, and requirements.
- Boundary validation with stable machine-readable error codes.
- Deterministic widest-path analysis for `power`, `data`, and `display`.
- PASS/FAIL reports with path, delivered capacity, missing features, and
  bottleneck links.
- Text, JSON, Markdown, and Mermaid output.
- Healthy, bottlenecked, and invalid committed examples.
- Tests, CI, installable wheel, source archive, documentation, and v0.1.0
  GitHub Release.

## Not doing (and why)

- Hardware probing -- platform-specific and already served by mature projects.
- Electrical or USB-IF compliance certification -- static declarations cannot
  establish signal integrity or product conformance.
- A product capability database -- SKU data goes stale and creates a large
  provenance burden.
- A browser editor -- the risky assumption is the analyzer, not a canvas UI.
- Automatic protocol-to-bandwidth inference -- marketing names and standards
  evolve; explicit numeric claims remain reviewable.
- Routing multiple simultaneous flows -- v0.1 checks each stated requirement
  independently and says so.

## Open questions

No blocking questions remain for v0.1. The user explicitly delegated final
topic selection and end-to-end delivery; this one-pager records that scoped
decision.
