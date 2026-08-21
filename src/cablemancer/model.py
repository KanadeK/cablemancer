from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import ConfigError

MAX_CONFIG_BYTES = 1_000_000
MAX_JSON_DEPTH = 256
CHANNELS = frozenset({"power", "data", "display"})
DIRECTIONS = frozenset({"both", "a_to_b", "b_to_a"})
TOKEN_PATTERN = re.compile(r"^[a-z][a-z0-9._/-]{0,63}$")


@dataclass(frozen=True)
class Component:
    id: str
    label: str
    kind: str


@dataclass(frozen=True)
class Port:
    id: str
    component: str
    label: str


@dataclass(frozen=True)
class ChannelSpec:
    channel: str
    capacity: float
    unit: str
    direction: str
    features: tuple[str, ...]


@dataclass(frozen=True)
class Link:
    id: str
    label: str
    a: str
    b: str
    channels: tuple[ChannelSpec, ...]


@dataclass(frozen=True)
class Requirement:
    id: str
    label: str
    channel: str
    source: str
    target: str
    minimum: float
    unit: str
    features: tuple[str, ...]


@dataclass(frozen=True)
class Setup:
    schema_version: int
    name: str
    components: tuple[Component, ...]
    ports: tuple[Port, ...]
    links: tuple[Link, ...]
    requirements: tuple[Requirement, ...]


def load_setup(path: str | Path) -> Setup:
    config_path = Path(path)
    with config_path.open("rb") as stream:
        payload = stream.read(MAX_CONFIG_BYTES + 1)
    if len(payload) > MAX_CONFIG_BYTES:
        raise ConfigError(
            "CONFIG_TOO_LARGE",
            "$",
            f"configuration exceeds {MAX_CONFIG_BYTES} bytes",
        )
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ConfigError("INVALID_ENCODING", "$", "configuration must be UTF-8") from error
    try:
        data = json.loads(text, object_pairs_hook=_unique_json_object)
    except json.JSONDecodeError as error:
        raise ConfigError(
            "INVALID_JSON",
            "$",
            f"invalid JSON at line {error.lineno}, column {error.colno}",
        ) from error
    except RecursionError as error:
        raise ConfigError("INVALID_JSON", "$", "JSON nesting is too deep") from error
    _validate_json_depth(data)
    return parse_setup(data)


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ConfigError("DUPLICATE_FIELD", "$", f"duplicate JSON field {key!r}")
        value[key] = item
    return value


def _validate_json_depth(value: Any) -> None:
    pending = [(value, 1)]
    while pending:
        current, depth = pending.pop()
        if depth > MAX_JSON_DEPTH:
            raise ConfigError("INVALID_JSON", "$", "JSON nesting is too deep")
        if isinstance(current, dict):
            pending.extend((item, depth + 1) for item in current.values())
        elif isinstance(current, list):
            pending.extend((item, depth + 1) for item in current)


def parse_setup(data: object) -> Setup:
    root = _object(data, "$")
    _fields(
        root,
        ("schema_version", "name", "components", "ports", "links", "requirements"),
        (),
        "$",
    )
    if root["schema_version"] != 1 or isinstance(root["schema_version"], bool):
        _fail("$.schema_version", "must be integer 1")
    name = _text(root["name"], "$.name")

    components_data = _nonempty_list(root["components"], "$.components")
    components: list[Component] = []
    component_ids: set[str] = set()
    for index, value in enumerate(components_data):
        path = f"$.components[{index}]"
        item = _object(value, path)
        _fields(item, ("id", "label", "kind"), (), path)
        identifier = _token(item["id"], f"{path}.id")
        _add_unique(component_ids, identifier, f"{path}.id")
        components.append(
            Component(identifier, _text(item["label"], f"{path}.label"), _token(item["kind"], f"{path}.kind"))
        )

    ports_data = _nonempty_list(root["ports"], "$.ports")
    ports: list[Port] = []
    port_ids: set[str] = set()
    for index, value in enumerate(ports_data):
        path = f"$.ports[{index}]"
        item = _object(value, path)
        _fields(item, ("id", "component", "label"), (), path)
        identifier = _token(item["id"], f"{path}.id")
        _add_unique(port_ids, identifier, f"{path}.id")
        component = _token(item["component"], f"{path}.component")
        _reference(component, component_ids, f"{path}.component")
        ports.append(Port(identifier, component, _text(item["label"], f"{path}.label")))

    links_data = _nonempty_list(root["links"], "$.links")
    links: list[Link] = []
    link_ids: set[str] = set()
    for index, value in enumerate(links_data):
        path = f"$.links[{index}]"
        item = _object(value, path)
        _fields(item, ("id", "label", "a", "b", "channels"), (), path)
        identifier = _token(item["id"], f"{path}.id")
        _add_unique(link_ids, identifier, f"{path}.id")
        a = _token(item["a"], f"{path}.a")
        b = _token(item["b"], f"{path}.b")
        _reference(a, port_ids, f"{path}.a")
        _reference(b, port_ids, f"{path}.b")
        if a == b:
            _fail(f"{path}.b", "link endpoints must be different")
        channels = _parse_channels(item["channels"], f"{path}.channels")
        links.append(Link(identifier, _text(item["label"], f"{path}.label"), a, b, channels))

    requirements_data = _nonempty_list(root["requirements"], "$.requirements")
    requirements: list[Requirement] = []
    requirement_ids: set[str] = set()
    for index, value in enumerate(requirements_data):
        path = f"$.requirements[{index}]"
        item = _object(value, path)
        _fields(
            item,
            ("id", "label", "channel", "from", "to", "minimum", "unit", "features"),
            (),
            path,
        )
        identifier = _token(item["id"], f"{path}.id")
        _add_unique(requirement_ids, identifier, f"{path}.id")
        channel = _channel(item["channel"], f"{path}.channel")
        source = _token(item["from"], f"{path}.from")
        target = _token(item["to"], f"{path}.to")
        _reference(source, port_ids, f"{path}.from")
        _reference(target, port_ids, f"{path}.to")
        if source == target:
            _fail(f"{path}.to", "requirement endpoints must be different")
        requirements.append(
            Requirement(
                identifier,
                _text(item["label"], f"{path}.label"),
                channel,
                source,
                target,
                _positive_number(item["minimum"], f"{path}.minimum"),
                _token(item["unit"], f"{path}.unit"),
                _features(item["features"], f"{path}.features"),
            )
        )

    return Setup(
        schema_version=1,
        name=name,
        components=tuple(components),
        ports=tuple(ports),
        links=tuple(links),
        requirements=tuple(requirements),
    )


def _parse_channels(value: object, path: str) -> tuple[ChannelSpec, ...]:
    items = _nonempty_list(value, path)
    channels: list[ChannelSpec] = []
    seen: set[str] = set()
    for index, value in enumerate(items):
        item_path = f"{path}[{index}]"
        item = _object(value, item_path)
        _fields(
            item,
            ("channel", "capacity", "unit", "direction", "features"),
            (),
            item_path,
        )
        channel = _channel(item["channel"], f"{item_path}.channel")
        if channel in seen:
            raise ConfigError(
                "DUPLICATE_CHANNEL",
                f"{item_path}.channel",
                f"duplicate channel {channel!r}",
            )
        seen.add(channel)
        direction = item["direction"]
        if direction not in DIRECTIONS or not isinstance(direction, str):
            _fail(f"{item_path}.direction", f"must be one of {sorted(DIRECTIONS)}")
        channels.append(
            ChannelSpec(
                channel,
                _positive_number(item["capacity"], f"{item_path}.capacity"),
                _token(item["unit"], f"{item_path}.unit"),
                direction,
                _features(item["features"], f"{item_path}.features"),
            )
        )
    return tuple(channels)


def _object(value: object, path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        _fail(path, "must be an object")
    return value


def _nonempty_list(value: object, path: str) -> list[Any]:
    if not isinstance(value, list) or not value:
        _fail(path, "must be a non-empty array")
    return value


def _fields(
    value: dict[str, Any], required: tuple[str, ...], optional: tuple[str, ...], path: str
) -> None:
    for field in required:
        if field not in value:
            _fail(f"{path}.{field}", "is required")
    unknown = sorted(set(value) - set(required) - set(optional))
    if unknown:
        _fail(f"{path}.{unknown[0]}", "unknown field")


def _text(value: object, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        _fail(path, "must be a non-empty string")
    if not value.isprintable():
        _fail(path, "must not contain control or formatting characters")
    return value


def _token(value: object, path: str) -> str:
    if not isinstance(value, str) or TOKEN_PATTERN.fullmatch(value) is None:
        _fail(path, "must be a lowercase token (letters, digits, '.', '_', '/', '-')")
    return value


def _channel(value: object, path: str) -> str:
    if not isinstance(value, str) or value not in CHANNELS:
        _fail(path, f"must be one of {sorted(CHANNELS)}")
    return value


def _positive_number(value: object, path: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _fail(path, "must be a positive finite number")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        _fail(path, "must be a positive finite number")
    return number


def _features(value: object, path: str) -> tuple[str, ...]:
    items = value if isinstance(value, list) else None
    if items is None:
        _fail(path, "must be an array")
    features: list[str] = []
    seen: set[str] = set()
    for index, value in enumerate(items):
        feature_path = f"{path}[{index}]"
        feature = _token(value, feature_path)
        if feature in seen:
            raise ConfigError(
                "DUPLICATE_FEATURE", feature_path, f"duplicate feature {feature!r}"
            )
        seen.add(feature)
        features.append(feature)
    return tuple(sorted(features))


def _add_unique(seen: set[str], identifier: str, path: str) -> None:
    if identifier in seen:
        raise ConfigError("DUPLICATE_ID", path, f"duplicate id {identifier!r}")
    seen.add(identifier)


def _reference(value: str, known: set[str], path: str) -> None:
    if value not in known:
        raise ConfigError("UNKNOWN_REFERENCE", path, f"unknown reference {value!r}")


def _fail(path: str, message: str) -> Any:
    raise ConfigError("INVALID_CONFIG", path, message)
