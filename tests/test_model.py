from __future__ import annotations

import json
import math
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from cablemancer.errors import ConfigError
from cablemancer.model import MAX_CONFIG_BYTES, load_setup, parse_setup


def valid_config() -> dict[str, object]:
    return {
        "schema_version": 1,
        "name": "One-cable desk",
        "components": [
            {"id": "laptop", "label": "Laptop", "kind": "host"},
            {"id": "dock", "label": "Dock", "kind": "dock"},
            {"id": "display", "label": "Display", "kind": "display"},
        ],
        "ports": [
            {"id": "laptop.usbc", "component": "laptop", "label": "USB-C"},
            {"id": "dock.host", "component": "dock", "label": "Host"},
            {"id": "dock.dp", "component": "dock", "label": "Display"},
            {"id": "display.input", "component": "display", "label": "Input"},
        ],
        "links": [
            {
                "id": "host-cable",
                "label": "Host cable",
                "a": "laptop.usbc",
                "b": "dock.host",
                "channels": [
                    {
                        "channel": "data",
                        "capacity": 40,
                        "unit": "gbps",
                        "direction": "both",
                        "features": ["usb4"],
                    },
                    {
                        "channel": "display",
                        "capacity": 25.92,
                        "unit": "gbps",
                        "direction": "a_to_b",
                        "features": ["usb4", "dp_tunnel"],
                    },
                ],
            },
            {
                "id": "dock-display-bridge",
                "label": "Dock display bridge",
                "a": "dock.host",
                "b": "dock.dp",
                "channels": [
                    {
                        "channel": "display",
                        "capacity": 25.92,
                        "unit": "gbps",
                        "direction": "a_to_b",
                        "features": ["dp_tunnel", "usb4"],
                    }
                ],
            },
            {
                "id": "display-cable",
                "label": "Display cable",
                "a": "dock.dp",
                "b": "display.input",
                "channels": [
                    {
                        "channel": "display",
                        "capacity": 25.92,
                        "unit": "gbps",
                        "direction": "a_to_b",
                        "features": ["dp_tunnel", "usb4"],
                    }
                ],
            },
        ],
        "requirements": [
            {
                "id": "main-display",
                "label": "Main display",
                "channel": "display",
                "from": "laptop.usbc",
                "to": "display.input",
                "minimum": 17.82,
                "unit": "gbps",
                "features": ["usb4", "dp_tunnel"],
            }
        ],
    }


class ParseSetupTests(unittest.TestCase):
    def test_parses_valid_configuration_into_immutable_model(self) -> None:
        setup = parse_setup(valid_config())

        self.assertEqual(setup.name, "One-cable desk")
        self.assertEqual(setup.components[1].id, "dock")
        self.assertEqual(setup.links[0].channels[1].features, ("dp_tunnel", "usb4"))
        self.assertEqual(setup.requirements[0].source, "laptop.usbc")

    def test_rejects_non_object_root(self) -> None:
        self.assert_config_error([], "INVALID_CONFIG", "$")

    def test_requires_schema_version_one(self) -> None:
        config = valid_config()
        config["schema_version"] = 2

        self.assert_config_error(config, "INVALID_CONFIG", "$.schema_version")

    def test_reports_missing_required_field(self) -> None:
        config = valid_config()
        del config["name"]

        self.assert_config_error(config, "INVALID_CONFIG", "$.name")

    def test_rejects_unknown_field_instead_of_ignoring_typo(self) -> None:
        config = valid_config()
        config["components"][0]["lable"] = "typo"  # type: ignore[index]

        self.assert_config_error(config, "INVALID_CONFIG", "$.components[0].lable")

    def test_rejects_control_characters_in_human_labels(self) -> None:
        config = valid_config()
        config["components"][0]["label"] = "Laptop\n[PASS] forged"  # type: ignore[index]

        self.assert_config_error(config, "INVALID_CONFIG", "$.components[0].label")

    def test_rejects_duplicate_component_id(self) -> None:
        config = valid_config()
        config["components"][1]["id"] = "laptop"  # type: ignore[index]

        self.assert_config_error(config, "DUPLICATE_ID", "$.components[1].id")

    def test_rejects_port_with_unknown_component(self) -> None:
        config = valid_config()
        config["ports"][0]["component"] = "missing"  # type: ignore[index]

        self.assert_config_error(config, "UNKNOWN_REFERENCE", "$.ports[0].component")

    def test_rejects_link_with_unknown_port(self) -> None:
        config = valid_config()
        config["links"][0]["a"] = "missing.port"  # type: ignore[index]

        self.assert_config_error(config, "UNKNOWN_REFERENCE", "$.links[0].a")

    def test_rejects_self_link(self) -> None:
        config = valid_config()
        config["links"][0]["b"] = "laptop.usbc"  # type: ignore[index]

        self.assert_config_error(config, "INVALID_CONFIG", "$.links[0].b")

    def test_rejects_duplicate_channel_on_link(self) -> None:
        config = valid_config()
        channel = deepcopy(config["links"][0]["channels"][0])  # type: ignore[index]
        config["links"][0]["channels"].append(channel)  # type: ignore[index]

        self.assert_config_error(config, "DUPLICATE_CHANNEL", "$.links[0].channels[2].channel")

    def test_rejects_unknown_channel(self) -> None:
        config = valid_config()
        config["links"][0]["channels"][0]["channel"] = "audio"  # type: ignore[index]

        self.assert_config_error(config, "INVALID_CONFIG", "$.links[0].channels[0].channel")

    def test_rejects_unknown_direction(self) -> None:
        config = valid_config()
        config["links"][0]["channels"][0]["direction"] = "sideways"  # type: ignore[index]

        self.assert_config_error(config, "INVALID_CONFIG", "$.links[0].channels[0].direction")

    def test_rejects_non_positive_capacity(self) -> None:
        config = valid_config()
        config["links"][0]["channels"][0]["capacity"] = 0  # type: ignore[index]

        self.assert_config_error(config, "INVALID_CONFIG", "$.links[0].channels[0].capacity")

    def test_rejects_boolean_as_capacity(self) -> None:
        config = valid_config()
        config["links"][0]["channels"][0]["capacity"] = True  # type: ignore[index]

        self.assert_config_error(config, "INVALID_CONFIG", "$.links[0].channels[0].capacity")

    def test_rejects_non_finite_minimum(self) -> None:
        config = valid_config()
        config["requirements"][0]["minimum"] = math.inf  # type: ignore[index]

        self.assert_config_error(config, "INVALID_CONFIG", "$.requirements[0].minimum")

    def test_rejects_invalid_feature_token(self) -> None:
        config = valid_config()
        config["requirements"][0]["features"] = ["DP Alt Mode"]  # type: ignore[index]

        self.assert_config_error(config, "INVALID_CONFIG", "$.requirements[0].features[0]")

    def test_rejects_duplicate_feature(self) -> None:
        config = valid_config()
        config["requirements"][0]["features"] = ["usb4", "usb4"]  # type: ignore[index]

        self.assert_config_error(config, "DUPLICATE_FEATURE", "$.requirements[0].features[1]")

    def test_rejects_requirement_with_unknown_port(self) -> None:
        config = valid_config()
        config["requirements"][0]["to"] = "missing.port"  # type: ignore[index]

        self.assert_config_error(config, "UNKNOWN_REFERENCE", "$.requirements[0].to")

    def assert_config_error(
        self, data: object, code: str, path: str
    ) -> ConfigError:
        with self.assertRaises(ConfigError) as raised:
            parse_setup(data)
        self.assertEqual(raised.exception.code, code)
        self.assertEqual(raised.exception.path, path)
        return raised.exception


class LoadSetupTests(unittest.TestCase):
    def test_loads_utf8_json_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "setup.json"
            path.write_text(json.dumps(valid_config()), encoding="utf-8")

            setup = load_setup(path)

        self.assertEqual(setup.schema_version, 1)

    def test_rejects_invalid_json_with_line_context(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "setup.json"
            path.write_text('{"schema_version":', encoding="utf-8")

            with self.assertRaises(ConfigError) as raised:
                load_setup(path)

        self.assertEqual(raised.exception.code, "INVALID_JSON")
        self.assertIn("line 1", str(raised.exception))

    def test_rejects_duplicate_json_field_instead_of_using_last_value(self) -> None:
        text = json.dumps(valid_config()).replace(
            '"name": "One-cable desk"',
            '"name": "shadow", "name": "One-cable desk"',
            1,
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.json"
            path.write_text(text, encoding="utf-8")

            with self.assertRaises(ConfigError) as raised:
                load_setup(path)

        self.assertEqual(raised.exception.code, "DUPLICATE_FIELD")
        self.assertIn("'name'", raised.exception.message)

    def test_rejects_excessive_json_nesting_without_raw_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested.json"
            path.write_text("[" * 5_000 + "0" + "]" * 5_000, encoding="utf-8")

            with self.assertRaises(ConfigError) as raised:
                load_setup(path)

        self.assertEqual(raised.exception.code, "INVALID_JSON")
        self.assertIn("nesting", raised.exception.message)

    def test_rejects_file_over_size_limit_before_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "large.json"
            path.write_bytes(b" " * (MAX_CONFIG_BYTES + 1))

            with self.assertRaises(ConfigError) as raised:
                load_setup(path)

        self.assertEqual(raised.exception.code, "CONFIG_TOO_LARGE")


if __name__ == "__main__":
    unittest.main()
