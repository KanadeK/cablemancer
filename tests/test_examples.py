from __future__ import annotations

import unittest
from importlib.resources import files
from pathlib import Path

from cablemancer.analyzer import analyze_setup
from cablemancer.errors import ConfigError
from cablemancer.model import load_setup

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


class ExampleTests(unittest.TestCase):
    def test_committed_healthy_example_is_the_builtin_demo(self) -> None:
        committed = (EXAMPLES / "one-cable-desk.json").read_text(encoding="utf-8")
        builtin = files("cablemancer.data").joinpath("one-cable-desk.json").read_text(
            encoding="utf-8"
        )
        analysis = analyze_setup(load_setup(EXAMPLES / "one-cable-desk.json"))

        self.assertEqual(committed, builtin)
        self.assertEqual(analysis.status, "PASS")
        self.assertEqual((analysis.passed, analysis.total), (3, 3))

    def test_power_bottleneck_names_the_limiting_cable(self) -> None:
        analysis = analyze_setup(load_setup(EXAMPLES / "power-bottleneck.json"))
        result = analysis.requirements[0]

        self.assertEqual(result.code, "CAPACITY_SHORTFALL")
        self.assertEqual(result.delivered, 45)
        self.assertEqual(result.limiting_links, ("charging-cable",))

    def test_display_feature_gap_names_missing_claim_and_link(self) -> None:
        analysis = analyze_setup(load_setup(EXAMPLES / "display-feature-gap.json"))
        result = analysis.requirements[0]

        self.assertEqual(result.code, "FEATURE_MISSING")
        self.assertEqual(result.missing_features, ("dp_tunnel",))
        self.assertEqual(result.blocking_links, ("display-cable",))

    def test_invalid_example_fails_at_the_unknown_endpoint(self) -> None:
        with self.assertRaises(ConfigError) as raised:
            load_setup(EXAMPLES / "invalid-unknown-port.json")

        self.assertEqual(raised.exception.code, "UNKNOWN_REFERENCE")
        self.assertEqual(raised.exception.path, "$.links[0].b")


if __name__ == "__main__":
    unittest.main()
