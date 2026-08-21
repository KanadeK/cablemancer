from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import zipfile
from email.parser import Parser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
EXPECTED_DEMO_FILES = {
    "report.json",
    "report.md",
    "report.txt",
    "setup.json",
    "topology.mmd",
}


def main() -> int:
    source_environment = os.environ.copy()
    source_environment["PYTHONPATH"] = str(SOURCE)
    source_environment["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"

    _run(
        "tests",
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        environment=source_environment,
    )
    _run(
        "bytecode compilation",
        [sys.executable, "-m", "compileall", "-q", "src", "tests", "scripts"],
    )

    with tempfile.TemporaryDirectory(prefix="cablemancer-verify-") as directory:
        temporary = Path(directory)
        demo_a = temporary / "demo-a"
        demo_b = temporary / "demo-b"
        for output in (demo_a, demo_b):
            _run(
                f"demo generation ({output.name})",
                [
                    sys.executable,
                    "-m",
                    "cablemancer",
                    "demo",
                    "--output-dir",
                    str(output),
                ],
                environment=source_environment,
            )
        first_demo = _read_demo(demo_a)
        if first_demo != _read_demo(demo_b):
            raise RuntimeError("demo artifacts differ across identical runs")

        wheel_dir = temporary / "wheel"
        _run(
            "wheel build",
            [
                sys.executable,
                "-m",
                "pip",
                "wheel",
                "--no-deps",
                "--no-build-isolation",
                "--wheel-dir",
                str(wheel_dir),
                str(ROOT),
            ],
            environment=source_environment,
        )
        wheels = tuple(wheel_dir.glob("cablemancer-*.whl"))
        if len(wheels) != 1:
            raise RuntimeError(f"expected one CableMancer wheel, found {len(wheels)}")
        wheel = wheels[0]
        _check_wheel(wheel)

        virtual_environment = temporary / "venv"
        _run(
            "clean virtual environment",
            [sys.executable, "-m", "venv", str(virtual_environment)],
        )
        if os.name == "nt":
            installed_python = virtual_environment / "Scripts" / "python.exe"
            installed_cli = virtual_environment / "Scripts" / "cablemancer.exe"
        else:
            installed_python = virtual_environment / "bin" / "python"
            installed_cli = virtual_environment / "bin" / "cablemancer"
        _run(
            "wheel installation",
            [
                str(installed_python),
                "-m",
                "pip",
                "install",
                "--no-deps",
                "--no-index",
                str(wheel),
            ],
        )
        version = _run(
            "installed console entry point",
            [str(installed_cli), "--version"],
            capture_output=True,
        )
        if version.stdout.strip() != "cablemancer 0.1.0":
            raise RuntimeError(f"unexpected installed version: {version.stdout!r}")

        installed_demo = temporary / "installed-demo"
        _run(
            "installed demo",
            [
                str(installed_cli),
                "demo",
                "--output-dir",
                str(installed_demo),
            ],
        )
        if first_demo != _read_demo(installed_demo):
            raise RuntimeError("installed wheel demo differs from source demo")

    print("VERIFY: PASS")
    return 0


def _run(
    label: str,
    command: list[str],
    *,
    environment: dict[str, str] | None = None,
    capture_output: bool = False,
) -> subprocess.CompletedProcess[str]:
    print(f"VERIFY: {label}", flush=True)
    return subprocess.run(
        command,
        cwd=ROOT,
        env=environment,
        text=True,
        capture_output=capture_output,
        check=True,
    )


def _read_demo(directory: Path) -> dict[str, bytes]:
    names = {path.name for path in directory.iterdir() if path.is_file()}
    if names != EXPECTED_DEMO_FILES:
        raise RuntimeError(f"unexpected demo files: {sorted(names)}")
    return {name: (directory / name).read_bytes() for name in sorted(names)}


def _check_wheel(wheel: Path) -> None:
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        required_suffixes = {
            "cablemancer/data/one-cable-desk.json",
            ".dist-info/METADATA",
            ".dist-info/entry_points.txt",
        }
        for suffix in required_suffixes:
            if not any(name.endswith(suffix) for name in names):
                raise RuntimeError(f"wheel is missing {suffix}")
        metadata_name = next(name for name in names if name.endswith(".dist-info/METADATA"))
        metadata = Parser().parsestr(archive.read(metadata_name).decode("utf-8"))
        if metadata["Name"] != "cablemancer" or metadata["Version"] != "0.1.0":
            raise RuntimeError("wheel metadata name/version mismatch")


if __name__ == "__main__":
    raise SystemExit(main())
