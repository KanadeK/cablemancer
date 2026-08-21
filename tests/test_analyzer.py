from __future__ import annotations

import unittest
from copy import deepcopy

from cablemancer.analyzer import analyze_setup
from cablemancer.model import parse_setup
from tests.test_model import valid_config


class AnalyzerTests(unittest.TestCase):
    def test_passes_requirement_with_widest_viable_path(self) -> None:
        analysis = analyze_setup(parse_setup(valid_config()))

        result = analysis.requirements[0]
        self.assertEqual(analysis.status, "PASS")
        self.assertEqual(result.code, "PASS")
        self.assertEqual(result.delivered, 25.92)
        self.assertEqual(
            tuple(step.link_id for step in result.path),
            ("host-cable", "dock-display-bridge", "display-cable"),
        )
        self.assertEqual(
            result.limiting_links,
            ("display-cable", "dock-display-bridge", "host-cable"),
        )

    def test_selects_wider_path_even_when_it_has_more_hops(self) -> None:
        config = valid_config()
        config["links"].append(  # type: ignore[union-attr]
            {
                "id": "narrow-direct",
                "label": "Narrow direct cable",
                "a": "laptop.usbc",
                "b": "display.input",
                "channels": [
                    {
                        "channel": "display",
                        "capacity": 18,
                        "unit": "gbps",
                        "direction": "a_to_b",
                        "features": ["usb4", "dp_tunnel"],
                    }
                ],
            }
        )

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(result.delivered, 25.92)
        self.assertNotIn("narrow-direct", tuple(step.link_id for step in result.path))

    def test_equal_capacity_prefers_fewer_hops(self) -> None:
        config = valid_config()
        config["links"].append(  # type: ignore[union-attr]
            {
                "id": "direct",
                "label": "Direct cable",
                "a": "laptop.usbc",
                "b": "display.input",
                "channels": [
                    {
                        "channel": "display",
                        "capacity": 25.92,
                        "unit": "gbps",
                        "direction": "a_to_b",
                        "features": ["usb4", "dp_tunnel"],
                    }
                ],
            }
        )

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(tuple(step.link_id for step in result.path), ("direct",))

    def test_equal_paths_use_lexicographic_link_tie_break(self) -> None:
        config = valid_config()
        config["links"].extend(  # type: ignore[union-attr]
            [
                {
                    "id": "z-direct",
                    "label": "Z cable",
                    "a": "laptop.usbc",
                    "b": "display.input",
                    "channels": [
                        {
                            "channel": "display",
                            "capacity": 25.92,
                            "unit": "gbps",
                            "direction": "a_to_b",
                            "features": ["usb4", "dp_tunnel"],
                        }
                    ],
                },
                {
                    "id": "a-direct",
                    "label": "A cable",
                    "a": "laptop.usbc",
                    "b": "display.input",
                    "channels": [
                        {
                            "channel": "display",
                            "capacity": 25.92,
                            "unit": "gbps",
                            "direction": "a_to_b",
                            "features": ["usb4", "dp_tunnel"],
                        }
                    ],
                },
            ]
        )

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(tuple(step.link_id for step in result.path), ("a-direct",))

    def test_direction_blocks_reverse_traversal(self) -> None:
        config = valid_config()
        requirement = config["requirements"][0]  # type: ignore[index]
        requirement["from"], requirement["to"] = requirement["to"], requirement["from"]

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(result.code, "NO_PATH")
        self.assertEqual(result.path, ())

    def test_both_direction_allows_reverse_traversal(self) -> None:
        config = valid_config()
        config["requirements"] = [
            {
                "id": "reverse-data",
                "label": "Reverse data",
                "channel": "data",
                "from": "dock.host",
                "to": "laptop.usbc",
                "minimum": 20,
                "unit": "gbps",
                "features": ["usb4"],
            }
        ]

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(result.code, "PASS")
        self.assertEqual(result.path[0].source, "dock.host")
        self.assertEqual(result.path[0].target, "laptop.usbc")

    def test_reports_no_path_when_channel_is_absent(self) -> None:
        config = valid_config()
        config["requirements"][0].update(  # type: ignore[index]
            {"channel": "power", "minimum": 65, "unit": "w", "features": ["pd"]}
        )

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(result.code, "NO_PATH")
        self.assertEqual(result.delivered, None)

    def test_reports_unit_mismatch_when_channel_path_uses_another_unit(self) -> None:
        config = valid_config()
        config["requirements"][0]["unit"] = "mbps"  # type: ignore[index]

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(result.code, "UNIT_MISMATCH")
        self.assertEqual(result.observed_units, ("gbps",))

    def test_reports_missing_feature_and_blocking_links(self) -> None:
        config = valid_config()
        config["links"][1]["channels"][0]["features"] = ["usb4"]  # type: ignore[index]

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(result.code, "FEATURE_MISSING")
        self.assertEqual(result.missing_features, ("dp_tunnel",))
        self.assertEqual(result.blocking_links, ("dock-display-bridge",))

    def test_uses_alternate_path_that_satisfies_features(self) -> None:
        config = valid_config()
        config["links"][1]["channels"][0]["features"] = ["usb4"]  # type: ignore[index]
        config["links"].append(  # type: ignore[union-attr]
            {
                "id": "feature-complete-direct",
                "label": "Feature-complete cable",
                "a": "laptop.usbc",
                "b": "display.input",
                "channels": [
                    {
                        "channel": "display",
                        "capacity": 20,
                        "unit": "gbps",
                        "direction": "a_to_b",
                        "features": ["usb4", "dp_tunnel"],
                    }
                ],
            }
        )

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(result.code, "PASS")
        self.assertEqual(result.delivered, 20)
        self.assertEqual(result.path[0].link_id, "feature-complete-direct")

    def test_reports_capacity_shortfall_and_exact_limiting_link(self) -> None:
        config = valid_config()
        config["links"][1]["channels"][0]["capacity"] = 12.5  # type: ignore[index]

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(result.code, "CAPACITY_SHORTFALL")
        self.assertEqual(result.delivered, 12.5)
        self.assertEqual(result.limiting_links, ("dock-display-bridge",))

    def test_cycle_does_not_displace_better_simple_path(self) -> None:
        config = valid_config()
        cycle = deepcopy(config["links"][0])  # type: ignore[index]
        cycle.update(
            {
                "id": "cycle-back",
                "label": "Cycle back",
                "a": "dock.dp",
                "b": "laptop.usbc",
            }
        )
        config["links"].append(cycle)  # type: ignore[union-attr]

        result = analyze_setup(parse_setup(config)).requirements[0]

        self.assertEqual(result.code, "PASS")
        self.assertEqual(len(result.path), 3)

    def test_summary_counts_mixed_results(self) -> None:
        config = valid_config()
        failing = deepcopy(config["requirements"][0])  # type: ignore[index]
        failing.update({"id": "too-fast", "label": "Too fast", "minimum": 80})
        config["requirements"].append(failing)  # type: ignore[union-attr]

        analysis = analyze_setup(parse_setup(config))

        self.assertEqual(analysis.status, "FAIL")
        self.assertEqual(analysis.passed, 1)
        self.assertEqual(analysis.failed, 1)
        self.assertEqual(analysis.total, 2)


if __name__ == "__main__":
    unittest.main()
