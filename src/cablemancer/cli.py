from __future__ import annotations

import argparse
import sys
from importlib.resources import files
from pathlib import Path
from typing import Callable, Sequence

from . import __version__
from .analyzer import Analysis, analyze_setup
from .errors import ConfigError
from .model import Setup, load_setup
from .reports import render_json, render_markdown, render_mermaid, render_text

Renderer = Callable[[Analysis], str]
RENDERERS: dict[str, Renderer] = {
    "json": render_json,
    "markdown": render_markdown,
    "text": render_text,
}


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="cablemancer",
        description="Preflight declared power, data, and display paths.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="validate a setup file")
    validate.add_argument("config", type=Path)

    analyze = commands.add_parser("analyze", help="analyze every requirement")
    analyze.add_argument("config", type=Path)
    analyze.add_argument(
        "--format",
        choices=tuple(RENDERERS),
        default="text",
        dest="report_format",
    )
    analyze.add_argument("--output", type=Path)
    analyze.add_argument("--diagram", type=Path)

    demo = commands.add_parser("demo", help="generate a complete passing demo")
    demo.add_argument("--output-dir", type=Path, default=Path("cablemancer-demo"))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        if arguments.command == "validate":
            return _validate(arguments.config)
        if arguments.command == "analyze":
            return _analyze(
                arguments.config,
                arguments.report_format,
                arguments.output,
                arguments.diagram,
            )
        return _demo(arguments.output_dir)
    except ConfigError as error:
        print(error, file=sys.stderr)
        return 1
    except OSError as error:
        print(f"IO_ERROR: {error}", file=sys.stderr)
        return 1


def entrypoint() -> None:
    raise SystemExit(main())


def _validate(config: Path) -> int:
    setup = load_setup(config)
    print(
        f"VALID: {setup.name} "
        f"({len(setup.components)} components, {len(setup.links)} links, "
        f"{len(setup.requirements)} requirements)"
    )
    return 0


def _analyze(
    config: Path,
    report_format: str,
    output: Path | None,
    diagram: Path | None,
) -> int:
    setup = load_setup(config)
    analysis = analyze_setup(setup)
    report = RENDERERS[report_format](analysis)

    if output is None:
        sys.stdout.write(report)
    else:
        output.write_text(report, encoding="utf-8")
        print(f"WROTE: {output}")

    if diagram is not None:
        diagram.write_text(render_mermaid(setup, analysis), encoding="utf-8")
        stream = sys.stdout if output is not None else sys.stderr
        print(f"WROTE: {diagram}", file=stream)

    return 0 if analysis.status == "PASS" else 2


def _demo(output_dir: Path) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    setup_text = files("cablemancer.data").joinpath("one-cable-desk.json").read_text(
        encoding="utf-8"
    )
    setup_path = output_dir / "setup.json"
    setup_path.write_text(setup_text, encoding="utf-8")

    setup = load_setup(setup_path)
    analysis = analyze_setup(setup)
    (output_dir / "report.json").write_text(render_json(analysis), encoding="utf-8")
    (output_dir / "report.md").write_text(render_markdown(analysis), encoding="utf-8")
    (output_dir / "report.txt").write_text(render_text(analysis), encoding="utf-8")
    (output_dir / "topology.mmd").write_text(
        render_mermaid(setup, analysis), encoding="utf-8"
    )
    print(f"DEMO: {output_dir}")
    return 0 if analysis.status == "PASS" else 2
