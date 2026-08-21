from __future__ import annotations

import html
import json

from .analyzer import Analysis, PathStep, RequirementResult
from .model import Setup

CLAIMS_BOUNDARY = (
    "Static preflight only: results reflect declared capabilities, not electrical "
    "testing, negotiated performance, safety, or certification."
)


def analysis_to_dict(analysis: Analysis) -> dict[str, object]:
    return {
        "schema_version": 1,
        "setup": analysis.setup,
        "status": analysis.status,
        "summary": {
            "total": analysis.total,
            "passed": analysis.passed,
            "failed": analysis.failed,
        },
        "claims_boundary": CLAIMS_BOUNDARY,
        "requirements": [_result_to_dict(result) for result in analysis.requirements],
    }


def render_json(analysis: Analysis) -> str:
    return json.dumps(analysis_to_dict(analysis), ensure_ascii=False, indent=2) + "\n"


def render_text(analysis: Analysis) -> str:
    lines = [
        f"CableMancer: {analysis.setup}",
        f"Status: {analysis.status} ({analysis.passed}/{analysis.total} requirements passed)",
        CLAIMS_BOUNDARY,
        "",
    ]
    for result in analysis.requirements:
        lines.extend(
            [
                f"[{result.status}] {result.label} ({result.id})",
                f"  Channel: {result.channel}",
                (
                    f"  Required: {_number(result.required)} {result.unit} | "
                    f"Delivered: {_delivered(result)}"
                ),
                f"  Features: {_list(result.features)}",
                f"  Path: {_path_text(result.path)}",
                f"  Code: {result.code}",
            ]
        )
        if result.limiting_links:
            lines.append(f"  Limiting links: {_list(result.limiting_links)}")
        if result.missing_features:
            lines.append(f"  Missing features: {_list(result.missing_features)}")
        if result.blocking_links:
            lines.append(f"  Blocking links: {_list(result.blocking_links)}")
        if result.observed_units:
            lines.append(f"  Observed units: {_list(result.observed_units)}")
        lines.extend((f"  Reason: {result.message}", ""))
    return "\n".join(lines).rstrip() + "\n"


def render_markdown(analysis: Analysis) -> str:
    lines = [
        f"# CableMancer report: {_md(analysis.setup)}",
        "",
        f"**Status:** {analysis.status} ({analysis.passed}/{analysis.total} requirements passed)",
        "",
        f"> {CLAIMS_BOUNDARY}",
        "",
        "| Requirement | Channel | Status | Required | Delivered |",
        "| --- | --- | --- | ---: | ---: |",
    ]
    for result in analysis.requirements:
        lines.append(
            "| "
            + " | ".join(
                (
                    _md(result.label),
                    result.channel,
                    result.status,
                    f"{_number(result.required)} {result.unit}",
                    _delivered(result),
                )
            )
            + " |"
        )

    for result in analysis.requirements:
        lines.extend(
            [
                "",
                f"## {_md(result.label)}",
                "",
                f"- **ID:** `{result.id}`",
                f"- **Result:** `{result.code}`",
                f"- **Required features:** {_code_list(result.features)}",
                f"- **Reason:** {_md(result.message)}",
                "- **Path:**",
            ]
        )
        if result.path:
            for step in result.path:
                lines.append(
                    f"  - `{step.source}` -- `{step.link_id}` --> `{step.target}` "
                    f"({_number(step.capacity)} {step.unit}; {_code_list(step.features)})"
                )
        else:
            lines.append("  - No path")
        if result.limiting_links:
            lines.append(f"- **Limiting links:** {_code_list(result.limiting_links)}")
        if result.missing_features:
            lines.append(f"- **Missing features:** {_code_list(result.missing_features)}")
        if result.blocking_links:
            lines.append(f"- **Blocking links:** {_code_list(result.blocking_links)}")
        if result.observed_units:
            lines.append(f"- **Observed units:** {_code_list(result.observed_units)}")
    return "\n".join(lines) + "\n"


def render_mermaid(setup: Setup, analysis: Analysis) -> str:
    component_labels = {component.id: component.label for component in setup.components}
    node_ids = {port.id: f"p{index}" for index, port in enumerate(setup.ports)}
    lines = ["flowchart LR"]
    for port in setup.ports:
        label = _mermaid(
            f"{component_labels[port.component]} / {port.label}<br/>{port.id}"
        )
        lines.append(f'  {node_ids[port.id]}["{label}"]')

    for link in setup.links:
        for spec in link.channels:
            edge_label = _mermaid(
                f"{spec.channel}: {_number(spec.capacity)} {spec.unit}"
                f"<br/>{link.id}"
                + (f"<br/>{', '.join(spec.features)}" if spec.features else "")
            )
            if spec.direction in {"both", "a_to_b"}:
                lines.append(
                    f'  {node_ids[link.a]} -->|"{edge_label}"| {node_ids[link.b]}'
                )
            if spec.direction in {"both", "b_to_a"}:
                lines.append(
                    f'  {node_ids[link.b]} -->|"{edge_label}"| {node_ids[link.a]}'
                )

    for result in analysis.requirements:
        lines.append(f"  %% {result.id}: {result.status} ({result.code})")
    return "\n".join(lines) + "\n"


def _result_to_dict(result: RequirementResult) -> dict[str, object]:
    return {
        "id": result.id,
        "label": result.label,
        "channel": result.channel,
        "status": result.status,
        "code": result.code,
        "required": {"value": result.required, "unit": result.unit},
        "delivered": (
            {"value": result.delivered, "unit": result.unit}
            if result.delivered is not None
            else None
        ),
        "features": list(result.features),
        "path": [_step_to_dict(step) for step in result.path],
        "limiting_links": list(result.limiting_links),
        "missing_features": list(result.missing_features),
        "blocking_links": list(result.blocking_links),
        "observed_units": list(result.observed_units),
        "message": result.message,
    }


def _step_to_dict(step: PathStep) -> dict[str, object]:
    return {
        "link_id": step.link_id,
        "link_label": step.link_label,
        "from": step.source,
        "to": step.target,
        "capacity": step.capacity,
        "unit": step.unit,
        "features": list(step.features),
    }


def _delivered(result: RequirementResult) -> str:
    if result.delivered is None:
        return "not proven"
    return f"{_number(result.delivered)} {result.unit}"


def _path_text(path: tuple[PathStep, ...]) -> str:
    if not path:
        return "none"
    return path[0].source + "".join(
        f" --{step.link_id}--> {step.target}" for step in path
    )


def _number(value: float) -> str:
    return f"{value:g}"


def _list(values: tuple[str, ...]) -> str:
    return ", ".join(values) if values else "none"


def _code_list(values: tuple[str, ...]) -> str:
    return ", ".join(f"`{value}`" for value in values) if values else "none"


def _md(value: str) -> str:
    clean = html.escape(value.replace("\r", " ").replace("\n", " "))
    return clean.replace("|", "\\|").replace("`", "\\`")


def _mermaid(value: str) -> str:
    clean = html.escape(value.replace("\r", " ").replace("\n", " "), quote=True)
    return clean.replace("|", "&#124;")
