from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_model import valid_config

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


class CliTests(unittest.TestCase):
    def test_validate_accepts_well_formed_setup(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config = self._write_config(Path(directory), valid_config())
            result = self._run("validate", str(config))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("VALID: One-cable desk", result.stdout)

    def test_analyze_text_returns_zero_for_passing_setup(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config = self._write_config(Path(directory), valid_config())
            result = self._run("analyze", str(config))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Status: PASS (1/1 requirements passed)", result.stdout)

    def test_analyze_json_returns_machine_readable_report(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config = self._write_config(Path(directory), valid_config())
            result = self._run("analyze", str(config), "--format", "json")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["summary"]["passed"], 1)

    def test_valid_but_failing_setup_returns_two_and_keeps_report(self) -> None:
        data = valid_config()
        data["links"][1]["channels"][0]["capacity"] = 12.5  # type: ignore[index]
        with tempfile.TemporaryDirectory() as directory:
            config = self._write_config(Path(directory), data)
            result = self._run("analyze", str(config), "--format", "json")

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(
            json.loads(result.stdout)["requirements"][0]["code"],
            "CAPACITY_SHORTFALL",
        )

    def test_invalid_setup_returns_one_without_traceback(self) -> None:
        data = valid_config()
        data["links"][0]["a"] = "missing.port"  # type: ignore[index]
        with tempfile.TemporaryDirectory() as directory:
            config = self._write_config(Path(directory), data)
            result = self._run("analyze", str(config))

        self.assertEqual(result.returncode, 1)
        self.assertIn("UNKNOWN_REFERENCE at $.links[0].a", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_missing_file_returns_io_error(self) -> None:
        result = self._run("analyze", "definitely-missing.json")

        self.assertEqual(result.returncode, 1)
        self.assertIn("IO_ERROR:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_output_and_diagram_files_are_written(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = self._write_config(root, valid_config())
            report = root / "report.md"
            diagram = root / "topology.mmd"
            result = self._run(
                "analyze",
                str(config),
                "--format",
                "markdown",
                "--output",
                str(report),
                "--diagram",
                str(diagram),
            )

            report_text = report.read_text(encoding="utf-8")
            diagram_text = diagram.read_text(encoding="utf-8")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("WROTE:", result.stdout)
        self.assertIn("# CableMancer report", report_text)
        self.assertTrue(diagram_text.startswith("flowchart LR"))

    def test_demo_generates_deterministic_real_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "demo"
            first = self._run("demo", "--output-dir", str(output))
            first_bytes = {
                path.name: path.read_bytes()
                for path in sorted(output.iterdir())
                if path.is_file()
            }
            second = self._run("demo", "--output-dir", str(output))
            second_bytes = {
                path.name: path.read_bytes()
                for path in sorted(output.iterdir())
                if path.is_file()
            }

        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(first_bytes, second_bytes)
        self.assertEqual(
            set(first_bytes),
            {"report.json", "report.md", "report.txt", "setup.json", "topology.mmd"},
        )

    def test_version_is_available_without_subcommand(self) -> None:
        result = self._run("--version")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "cablemancer 0.1.0")

    def test_invalid_usage_returns_input_error_code(self) -> None:
        result = self._run("analyze")

        self.assertEqual(result.returncode, 1)
        self.assertIn("the following arguments are required: config", result.stderr)

    def _run(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(SRC)
        return subprocess.run(
            [sys.executable, "-m", "cablemancer", *arguments],
            cwd=ROOT,
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )

    def _write_config(self, directory: Path, data: dict[str, object]) -> Path:
        path = directory / "setup.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path


if __name__ == "__main__":
    unittest.main()
