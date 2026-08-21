from __future__ import annotations

import heapq
import math
from dataclasses import dataclass

from .model import ChannelSpec, Link, Requirement, Setup


@dataclass(frozen=True)
class PathStep:
    link_id: str
    link_label: str
    source: str
    target: str
    capacity: float
    unit: str
    features: tuple[str, ...]


@dataclass(frozen=True)
class RequirementResult:
    id: str
    label: str
    channel: str
    status: str
    code: str
    required: float
    delivered: float | None
    unit: str
    features: tuple[str, ...]
    path: tuple[PathStep, ...]
    limiting_links: tuple[str, ...] = ()
    missing_features: tuple[str, ...] = ()
    blocking_links: tuple[str, ...] = ()
    observed_units: tuple[str, ...] = ()
    message: str = ""


@dataclass(frozen=True)
class Analysis:
    setup: str
    status: str
    requirements: tuple[RequirementResult, ...]

    @property
    def passed(self) -> int:
        return sum(result.status == "PASS" for result in self.requirements)

    @property
    def failed(self) -> int:
        return len(self.requirements) - self.passed

    @property
    def total(self) -> int:
        return len(self.requirements)


@dataclass(frozen=True)
class _Edge:
    link: Link
    spec: ChannelSpec
    source: str
    target: str


def analyze_setup(setup: Setup) -> Analysis:
    results = tuple(
        analyze_requirement(setup, requirement) for requirement in setup.requirements
    )
    return Analysis(
        setup=setup.name,
        status="PASS" if all(result.status == "PASS" for result in results) else "FAIL",
        requirements=results,
    )


def analyze_requirement(setup: Setup, requirement: Requirement) -> RequirementResult:
    channel_path = _widest_path(setup, requirement)
    if channel_path is None:
        return _result(
            requirement,
            code="NO_PATH",
            message=(
                f"No directed {requirement.channel} path exists from "
                f"{requirement.source} to {requirement.target}."
            ),
        )

    unit_path = _widest_path(setup, requirement, unit=requirement.unit)
    if unit_path is None:
        units = tuple(sorted({step.unit for step in channel_path[1]}))
        return _result(
            requirement,
            code="UNIT_MISMATCH",
            path=channel_path[1],
            observed_units=units,
            message=(
                f"A {requirement.channel} path exists, but its units "
                f"({', '.join(units)}) do not match {requirement.unit}."
            ),
        )

    viable_path = _widest_path(
        setup,
        requirement,
        unit=requirement.unit,
        features=frozenset(requirement.features),
    )
    if viable_path is None:
        path = unit_path[1]
        missing = tuple(
            sorted(
                feature
                for feature in requirement.features
                if any(feature not in step.features for step in path)
            )
        )
        blockers = tuple(
            sorted(
                step.link_id
                for step in path
                if any(feature not in step.features for feature in requirement.features)
            )
        )
        return _result(
            requirement,
            code="FEATURE_MISSING",
            delivered=unit_path[0],
            path=path,
            missing_features=missing,
            blocking_links=blockers,
            message=(
                f"No path declares every required feature; missing "
                f"{', '.join(missing)} on {', '.join(blockers)}."
            ),
        )

    delivered, path = viable_path
    limiting = tuple(
        sorted(step.link_id for step in path if step.capacity == delivered)
    )
    if delivered < requirement.minimum:
        return _result(
            requirement,
            code="CAPACITY_SHORTFALL",
            delivered=delivered,
            path=path,
            limiting_links=limiting,
            message=(
                f"Declared path provides {_number(delivered)} {requirement.unit}; "
                f"requirement needs {_number(requirement.minimum)} {requirement.unit}."
            ),
        )

    return _result(
        requirement,
        status="PASS",
        code="PASS",
        delivered=delivered,
        path=path,
        limiting_links=limiting,
        message=(
            f"Declared path provides {_number(delivered)} {requirement.unit}; "
            f"requirement needs {_number(requirement.minimum)} {requirement.unit}."
        ),
    )


def _widest_path(
    setup: Setup,
    requirement: Requirement,
    *,
    unit: str | None = None,
    features: frozenset[str] = frozenset(),
) -> tuple[float, tuple[PathStep, ...]] | None:
    adjacency: dict[str, list[_Edge]] = {}
    for link in setup.links:
        for spec in link.channels:
            if spec.channel != requirement.channel:
                continue
            if unit is not None and spec.unit != unit:
                continue
            if not features.issubset(spec.features):
                continue
            if spec.direction in {"both", "a_to_b"}:
                adjacency.setdefault(link.a, []).append(_Edge(link, spec, link.a, link.b))
            if spec.direction in {"both", "b_to_a"}:
                adjacency.setdefault(link.b, []).append(_Edge(link, spec, link.b, link.a))

    for edges in adjacency.values():
        edges.sort(key=lambda edge: (edge.link.id, edge.target))

    start_rank: tuple[float, int, tuple[str, ...]] = (-math.inf, 0, ())
    best: dict[str, tuple[float, int, tuple[str, ...]]] = {
        requirement.source: start_rank
    }
    paths: dict[str, tuple[PathStep, ...]] = {requirement.source: ()}
    queue: list[tuple[float, int, tuple[str, ...], str]] = [
        (*start_rank, requirement.source)
    ]

    while queue:
        negative_capacity, hops, link_ids, port = heapq.heappop(queue)
        rank = (negative_capacity, hops, link_ids)
        if best.get(port) != rank:
            continue
        if port == requirement.target:
            return -negative_capacity, paths[port]

        current_capacity = -negative_capacity
        for edge in adjacency.get(port, ()):
            capacity = min(current_capacity, edge.spec.capacity)
            next_ids = link_ids + (edge.link.id,)
            next_rank = (-capacity, hops + 1, next_ids)
            if edge.target in best and best[edge.target] <= next_rank:
                continue
            best[edge.target] = next_rank
            paths[edge.target] = paths[port] + (
                PathStep(
                    link_id=edge.link.id,
                    link_label=edge.link.label,
                    source=edge.source,
                    target=edge.target,
                    capacity=edge.spec.capacity,
                    unit=edge.spec.unit,
                    features=edge.spec.features,
                ),
            )
            heapq.heappush(queue, (*next_rank, edge.target))
    return None


def _result(
    requirement: Requirement,
    *,
    status: str = "FAIL",
    code: str,
    delivered: float | None = None,
    path: tuple[PathStep, ...] = (),
    limiting_links: tuple[str, ...] = (),
    missing_features: tuple[str, ...] = (),
    blocking_links: tuple[str, ...] = (),
    observed_units: tuple[str, ...] = (),
    message: str,
) -> RequirementResult:
    return RequirementResult(
        id=requirement.id,
        label=requirement.label,
        channel=requirement.channel,
        status=status,
        code=code,
        required=requirement.minimum,
        delivered=delivered,
        unit=requirement.unit,
        features=requirement.features,
        path=path,
        limiting_links=limiting_links,
        missing_features=missing_features,
        blocking_links=blocking_links,
        observed_units=observed_units,
        message=message,
    )


def _number(value: float) -> str:
    return f"{value:g}"
