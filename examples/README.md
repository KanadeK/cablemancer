# Examples

Run these commands from the repository root after `python -m pip install -e .`.

| File | Expected result | Exit |
| --- | --- | ---: |
| `one-cable-desk.json` | Three declared power/display/data paths pass. | `0` |
| `power-bottleneck.json` | `CAPACITY_SHORTFALL`; `charging-cable` delivers 45 W versus 65 W required. | `2` |
| `display-feature-gap.json` | `FEATURE_MISSING`; `display-cable` lacks `dp_tunnel`. | `2` |
| `invalid-unknown-port.json` | `UNKNOWN_REFERENCE` at `$.links[0].b`. | `1` |

```console
cablemancer validate examples/one-cable-desk.json
cablemancer analyze examples/one-cable-desk.json
cablemancer analyze examples/power-bottleneck.json --format json
cablemancer analyze examples/display-feature-gap.json --format markdown
cablemancer analyze examples/invalid-unknown-port.json
```

The first file is also the package's built-in demo. Tests require the committed
and packaged copies to be byte-for-byte identical, so release wheels cannot
silently ship a stale example.

All capacities and features in these files are illustrative user declarations,
not vendor claims or compatibility recommendations.
