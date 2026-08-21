from __future__ import annotations

import json
import unittest

from cablemancer.analyzer import analyze_setup
from cablemancer.model import parse_setup
from cablemancer.reports import (
    CLAIMS_BOUNDARY,
    analysis_to_dict,
    render_json,
    render_markdown,
    render_mermaid,
    render_text,
)
from tests.test_model import valid_config


class ReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.setup = parse_setup(valid_config())
        self.analysis = analyze_setup(self.setup)

    def test_json_contract_contains_paths_and_summary(self) -> None:
        report = analysis_to_dict(self.analysis)

        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["setup"], "One-cable desk")
        self.assertEqual(report["summary"], {"total": 1, "passed": 1, "failed": 0})
        requirement = report["requirements"][0]
        self.assertEqual(requirement["required"], {"value": 17.82, "unit": "gbps"})
        self.assertEqual(requirement["delivered"], {"value": 25.92, "unit": "gbps"})
        self.assertEqual(requirement["path"][0]["link_id"], "host-cable")

    def test_json_is_deterministic_valid_utf8_text(self) -> None:
        first = render_json(self.analysis)
        second = render_json(self.analysis)

        self.assertEqual(first, second)
        self.assertTrue(first.endswith("\n"))
        self.assertEqual(json.loads(first)["status"], "PASS")

    def test_text_report_includes_claims_path_and_capacity(self) -> None:
        report = render_text(self.analysis)

        self.assertIn("CableMancer: One-cable desk", report)
        self.assertIn("Status: PASS (1/1 requirements passed)", report)
        self.assertIn(CLAIMS_BOUNDARY, report)
        self.assertIn("laptop.usbc --host-cable--> dock.host", report)
        self.assertIn("Required: 17.82 gbps | Delivered: 25.92 gbps", report)

    def test_markdown_report_contains_summary_and_details(self) -> None:
        report = render_markdown(self.analysis)

        self.assertIn("# CableMancer report: One-cable desk", report)
        self.assertIn("| Main display | display | PASS | 17.82 gbps | 25.92 gbps |", report)
        self.assertIn("## Main display", report)
        self.assertIn("`host-cable`", report)
        self.assertIn(CLAIMS_BOUNDARY, report)

    def test_failure_json_preserves_machine_readable_diagnostics(self) -> None:
        config = valid_config()
        config["links"][1]["channels"][0]["features"] = ["usb4"]  # type: ignore[index]
        analysis = analyze_setup(parse_setup(config))

        requirement = analysis_to_dict(analysis)["requirements"][0]

        self.assertEqual(requirement["code"], "FEATURE_MISSING")
        self.assertEqual(requirement["missing_features"], ["dp_tunnel"])
        self.assertEqual(requirement["blocking_links"], ["dock-display-bridge"])

    def test_mermaid_uses_generated_ids_and_channel_directions(self) -> None:
        diagram = render_mermaid(self.setup, self.analysis)

        self.assertTrue(diagram.startswith("flowchart LR\n"))
        self.assertIn('p0["Laptop / USB-C', diagram)
        self.assertIn('p0 -->|"display: 25.92 gbps', diagram)
        self.assertIn('p0 -->|"data: 40 gbps', diagram)
        self.assertIn("%% main-display: PASS", diagram)

    def test_mermaid_escapes_user_labels_as_data(self) -> None:
        config = valid_config()
        config["ports"][0]["label"] = 'USB-C | <unsafe> "quoted"'  # type: ignore[index]
        setup = parse_setup(config)

        diagram = render_mermaid(setup, analyze_setup(setup))

        self.assertNotIn("<unsafe>", diagram)
        self.assertIn("&#124;", diagram)
        self.assertIn("&lt;unsafe&gt;", diagram)
        self.assertIn("&quot;", diagram)


if __name__ == "__main__":
    unittest.main()
