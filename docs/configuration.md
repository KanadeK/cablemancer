# Configuration reference

CableMancer accepts UTF-8 JSON up to 1,000,000 bytes. The root object is strict:
unknown fields fail instead of being ignored as possible typos.

## Minimal complete configuration

```json
{
  "schema_version": 1,
  "name": "Direct charging path",
  "components": [
    {"id": "charger", "label": "Charger", "kind": "power_supply"},
    {"id": "laptop", "label": "Laptop", "kind": "computer"}
  ],
  "ports": [
    {"id": "charger.out", "component": "charger", "label": "Output"},
    {"id": "laptop.in", "component": "laptop", "label": "Input"}
  ],
  "links": [
    {
      "id": "usb-c-cable",
      "label": "Declared 100 W cable",
      "a": "charger.out",
      "b": "laptop.in",
      "channels": [
        {
          "channel": "power",
          "capacity": 100,
          "unit": "w",
          "direction": "a_to_b",
          "features": ["pd"]
        }
      ]
    }
  ],
  "requirements": [
    {
      "id": "charge",
      "label": "Charge the laptop",
      "channel": "power",
      "from": "charger.out",
      "to": "laptop.in",
      "minimum": 65,
      "unit": "w",
      "features": ["pd"]
    }
  ]
}
```

All arrays must be non-empty. IDs, kinds, units, and feature names are lowercase
tokens using letters, digits, `.`, `_`, `/`, or `-`; a token must begin with a
letter. IDs are unique within their own collection. Human-readable names and
labels must be printable single-line text so reports cannot contain forged
status lines or terminal controls.

## Root fields

| Field | Meaning |
| --- | --- |
| `schema_version` | Integer `1`. |
| `name` | Human-readable setup name. |
| `components` | Physical or logical things that own ports. |
| `ports` | Endpoints referenced by links and requirements. |
| `links` | Cables, adapters, or internal device paths. |
| `requirements` | Independent questions the analyzer must prove. |

`kind` is descriptive only. CableMancer does not infer behavior from values
such as `dock`, `computer`, or `display`.

## Links and channels

A link joins distinct ports `a` and `b`. A link may declare one power, one data,
and one display channel. Each channel has:

- `capacity`: a positive finite number;
- `unit`: an exact token such as `w` or `gbps`;
- `direction`: `a_to_b`, `b_to_a`, or `both`;
- `features`: unique opaque tokens explicitly supported on that segment.

Internal paths matter. If a dock receives power at `dock.power_in` and sends it
through `dock.host`, describe that internal bridge as a link. Otherwise there is
no declared path and CableMancer correctly returns `NO_PATH`.

CableMancer deliberately does not convert units or expand protocol names. A
`mbps` link cannot satisfy a `gbps` requirement, and a link marked `usb4` does
not automatically gain `pd` or `dp_tunnel`.

## Requirements

A requirement chooses one channel, a source port, a target port, a positive
minimum, an exact unit, and zero or more required features. Every traversed
channel must use the unit and contain every feature.

The analyzer picks the viable path whose minimum link capacity is largest. If
paths have equal capacity it uses fewer hops, then lexicographically sorted link
IDs. This makes reports deterministic.

Requirements are analyzed independently in v0.1. Do not interpret two passing
requirements as proof that their simultaneous flows fit a shared budget.

## Result codes

| Code | Meaning |
| --- | --- |
| `PASS` | A declared path meets unit, features, direction, and minimum. |
| `NO_PATH` | No directed path exists for the requested channel. |
| `UNIT_MISMATCH` | A channel path exists, but no path uses the requested unit throughout. |
| `FEATURE_MISSING` | Unit-compatible paths exist, but no path declares every feature. |
| `CAPACITY_SHORTFALL` | A viable path exists, but its bottleneck is below the minimum. |

## Reports

Text is the human default. JSON has stable top-level fields `schema_version`,
`setup`, `status`, `summary`, `claims_boundary`, and `requirements`. Markdown
preserves the same facts for issues or reviews. Mermaid describes every declared
directed channel and appends analysis results as comments.

```console
cablemancer analyze setup.json --format json --output report.json
cablemancer analyze setup.json --format markdown \
  --output report.md --diagram topology.mmd
```

See [the examples](../examples/README.md) for passing, failing, and invalid
configurations.
