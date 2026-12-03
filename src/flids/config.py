from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class ConfigurationError(ValueError):
    """Raised when an experiment configuration is invalid."""


def _merge_config(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in overrides.items():
        if isinstance(merged.get(key), dict) and isinstance(value, dict):
            merged[key] = _merge_config(merged[key], value)
        else:
            merged[key] = value
    return merged


def _read_config(path: Path, ancestry: tuple[Path, ...] = ()) -> dict[str, Any]:
    config_path = path.resolve()
    if config_path in ancestry:
        chain = " -> ".join(str(item) for item in (*ancestry, config_path))
        raise ConfigurationError(f"Configuration inheritance cycle: {chain}")
    if not config_path.is_file():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        overlay = yaml.safe_load(handle)
    if not isinstance(overlay, dict):
        raise ConfigurationError("The YAML configuration root must be a mapping.")
    base_name = overlay.pop("extends", None)
    if base_name is None:
        return overlay
    base_path = Path(base_name)
    if not base_path.is_absolute():
        base_path = config_path.parent / base_path
    base = _read_config(base_path, (*ancestry, config_path))
    return _merge_config(base, overlay)


def load_config(path: str | Path, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    config_path = Path(path)
    config = _read_config(config_path)
    spec_name = config["datasets"].get("spec_file")
    if spec_name:
        spec_path = Path(spec_name)
        if not spec_path.is_absolute():
            spec_path = config_path.parent / spec_path
        if not spec_path.is_file():
            raise FileNotFoundError(f"Dataset specification file not found: {spec_path}")
        with spec_path.open("r", encoding="utf-8") as handle:
            dataset_specs = yaml.safe_load(handle) or {}
        entries = config["datasets"].setdefault("entries", {})
        for name, spec in dataset_specs.get("datasets", {}).items():
            entry = entries.setdefault(name, {})
            entry.setdefault("source", spec.get("source"))
            entry.setdefault("label_columns", spec.get("label_candidates", []))
            entry.setdefault("numeric_label_map", spec.get("numeric_label_map", {}))
            entry.setdefault(
                "label_from_parent_directory",
                spec.get("label_from_parent_directory", False),
            )
            entry["label_rules"] = {
                "benign_values": spec.get("benign_values", []),
                "attack_values": spec.get("attack_values", []),
            }
    for dotted_key, value in (overrides or {}).items():
        target = config
        parts = dotted_key.split(".")
        for part in parts[:-1]:
            child = target.setdefault(part, {})
            if not isinstance(child, dict):
                raise ConfigurationError(f"Cannot override {dotted_key}: {part} is not a mapping.")
            target = child
        target[parts[-1]] = value
    validate_config(config)
    return config


def validate_config(config: dict[str, Any]) -> None:
    required = ("project", "environment", "datasets", "data", "model", "training", "federated")
    missing = [key for key in required if key not in config]
    if missing:
        raise ConfigurationError(f"Missing configuration sections: {missing}")
    if not config["datasets"].get("enabled"):
        raise ConfigurationError("datasets.enabled must contain at least one dataset.")
    data = config["data"]
    for key in ("test_size", "validation_size"):
        value = float(data[key])
        if not 0.0 < value < 1.0:
            raise ConfigurationError(f"data.{key} must be between 0 and 1.")
    if data["test_size"] + data["validation_size"] >= 1.0:
        raise ConfigurationError("Test and validation fractions must sum to less than one.")
    clients = int(config.get("clients", {}).get("num_clients", 1))
    if clients < 2:
        raise ConfigurationError("At least two simulated clients are required.")
    if float(config["clients"]["dirichlet_alpha"]) <= 0:
        raise ConfigurationError("clients.dirichlet_alpha must be positive.")
    if int(config["federated"]["rounds"]) < 1:
        raise ConfigurationError("federated.rounds must be positive.")
    if int(config["training"]["batch_size"]) < 1:
        raise ConfigurationError("training.batch_size must be positive.")
    if config["classification"]["unknown_label_policy"] not in {"error", "drop"}:
        raise ConfigurationError("unknown_label_policy must be 'error' or 'drop'.")
