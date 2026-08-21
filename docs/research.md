# Research and differentiation audit

Research date: 2026-08-21

## Search method

The audit combined the local workspace inventory, prior-project memory, GitHub
repository search, and Exa web search. Queries included variants of:

- `open source cooking schedule optimizer multiple dishes serve time`
- `gallery wall layout optimizer nail coordinates SVG`
- `physical bookshelf layout optimizer book dimensions`
- `USB-C topology planner validator dock cable power delivery`
- `declarative USB-C setup planner host dock display power path`

This is a bounded prior-art search, not proof that no similar code exists.
Differentiation is evaluated by user job and executable behavior, not repository
name alone.

## Rejected directions

| Direction | Representative prior art | Why rejected |
| --- | --- | --- |
| Multi-dish execution scheduler | [convivium](https://github.com/bell-kevin/convivium), [cooking-buddy](https://github.com/mRabitsky/cooking-buddy) | Same backward/resource-constrained cooking schedule job. |
| Gallery-wall optimizer | [Gallery-Designer](https://github.com/eslutz/Gallery-Designer) | Already combines auto layout, obstacles, hooks, and installation measurements. |
| Physical bookshelf optimizer | [shelf-optimizer](https://github.com/mathiashaebich/shelf-optimizer), [bookshift](https://github.com/distichum/bookshift) | Physical dimensions, shelf constraints, and placement are established. |
| Live USB-C inspector | [WhatCable](https://github.com/darrylmorley/whatcable), [usbeehive](https://github.com/abrauchli/usbeehive), [libtypec](https://github.com/libtypec/libtypec) | These inspect OS-exposed state on attached hardware; duplicating them would add little. |

## Adjacent non-GitHub tools

[HomeTechOps' USB-C dock planner](https://hometechops.com/tools/usb-c-dock-monitor-setup-planner)
and [Cable Check Lab](https://cablechecklab.com/) demonstrate demand for
pre-purchase compatibility reasoning. They are adjacent calculators, so
CableMancer must not compete by adding another product picker.

## Chosen gap

CableMancer's job is **configuration-as-evidence for an arbitrary multi-hop
setup**:

- cross-platform and offline because it consumes declared facts, not OS probes;
- graph-shaped, including internal bridges and alternate routes;
- versionable and reviewable in Git;
- deterministic machine-readable results suitable for CI;
- no bundled SKU database and no claim of real negotiation.

The GitHub searches did not surface a highly similar public repository centered
on that complete job. The closest projects are complementary: their observed
facts can later be copied into a CableMancer configuration, but CableMancer does
not read or depend on them.

## Official facts shaping the claims boundary

- [USB-IF cable guidance](https://www.usb.org/cable_connector) says cables have
  different capabilities and that cable certification does not certify or
  augment connected products.
- [USB-IF Power Delivery guidance](https://www.usb.org/usb-charger-pd) documents
  flexible power direction and up to 240 W, reinforcing that power is a
  separate channel rather than a property implied by the connector.
- [USB4 overview](https://www.usb.org/usb4) describes data/display sharing and
  scaling to mutual capability.
- [USB-IF compliance tools](https://usb.org/compliancetools) are the appropriate
  route for official electrical/compliance analysis. CableMancer is not one.

## Adoption hypothesis

The shareable hook is: **"Infrastructure as code for the cable behind your
desk."** A useful README demo, zero-runtime-dependency install, honest failure
reports, and editable examples improve discoverability. Stars and traffic remain
external outcomes and are not promised by the release gate.
