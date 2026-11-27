
"""Compare dataset contract versions and identify schema compatibility."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_contract_file(path: str | Path) -> dict:
    """Load a YAML contract and return its dataset definition."""

    document = yaml.safe_load(
        Path(path).read_text(encoding="utf-8")
    )

    if not isinstance(document, dict) or "dataset" not in document:
        raise ValueError(f"Invalid dataset contract: {path}")

    contract = document["dataset"]

    if not isinstance(contract, dict):
        raise ValueError(f"Invalid dataset definition: {path}")

    return contract


def compare_contracts(
    old_contract: dict,
    new_contract: dict
) -> dict[str, Any]:
    """
    Compare two contract versions.

    The old contract is the baseline.
    The new contract is the proposed version.
    """

    changes = []
    breaking_changes = []
    compatible_changes = []

    old_fields = {
        field["name"]: field
        for field in old_contract.get("fields", [])
    }

    new_fields = {
        field["name"]: field
        for field in new_contract.get("fields", [])
    }

    old_pk = old_contract.get("primary_key", [])
    new_pk = new_contract.get("primary_key", [])

    # Detect removed fields.
    for name in sorted(set(old_fields) - set(new_fields)):
        message = f"Field removed: {name}"
        changes.append(message)
        breaking_changes.append(message)

    # Detect added fields.
    for name in sorted(set(new_fields) - set(old_fields)):
        field = new_fields[name]

        if field.get("nullable", True):
            message = f"Optional field added: {name}"
            changes.append(message)
            compatible_changes.append(message)
        else:
            message = f"Required field added: {name}"
            changes.append(message)
            breaking_changes.append(message)

    # Detect changes to existing fields.
    for name in sorted(set(old_fields) & set(new_fields)):
        old_field = old_fields[name]
        new_field = new_fields[name]

        old_type = old_field.get("type", "string").lower()
        new_type = new_field.get("type", "string").lower()

        if old_type != new_type:
            message = (
                f"Data type changed for {name}: "
                f"{old_type} -> {new_type}"
            )
            changes.append(message)
            breaking_changes.append(message)

        old_nullable = old_field.get("nullable", True)
        new_nullable = new_field.get("nullable", True)

        if old_nullable and not new_nullable:
            message = f"Field changed from nullable to required: {name}"
            changes.append(message)
            breaking_changes.append(message)

        elif not old_nullable and new_nullable:
            message = f"Field changed from required to nullable: {name}"
            changes.append(message)
            compatible_changes.append(message)

    # Detect primary-key changes.
    if set(old_pk) != set(new_pk) or len(old_pk) != len(new_pk):
        message = (
            f"Primary key changed: {old_pk} -> {new_pk}"
        )
        changes.append(message)
        breaking_changes.append(message)

    compatible = len(breaking_changes) == 0

    return {
        "dataset": new_contract.get(
            "name", old_contract.get("name", "unknown")
        ),
        "old_version": old_contract.get("schema_version", "1.0"),
        "new_version": new_contract.get("schema_version", "1.0"),
        "compatible": compatible,
        "status": (
            "COMPATIBLE" if compatible else "BREAKING CHANGES DETECTED"
        ),
        "changes": changes,
        "compatible_changes": compatible_changes,
        "breaking_changes": breaking_changes,
    }


def print_report(report: dict[str, Any]) -> None:
    """Display a readable compatibility report."""

    print("\nSCHEMA COMPATIBILITY REPORT")
    print("=" * 55)
    print(f"Dataset:       {report['dataset']}")
    print(
        f"Version:       {report['old_version']} "
        f"-> {report['new_version']}"
    )
    print(f"Status:        {report['status']}")

    print("\nDetected changes:")

    if not report["changes"]:
        print("  No schema changes detected.")
    else:
        for change in report["changes"]:
            print(f"  - {change}")

    print("\nBreaking changes:")

    if not report["breaking_changes"]:
        print("  None")
    else:
        for change in report["breaking_changes"]:
            print(f"  - {change}")

    print("=" * 55)


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]

    old_path = (
        project_root
        / "governance"
        / "metadata"
        / "meter_readings_v1.yaml"
    )

    new_path = (
        project_root
        / "governance"
        / "metadata"
        / "meter_readings.yaml"
    )

    old_contract = load_contract_file(old_path)
    new_contract = load_contract_file(new_path)

    report = compare_contracts(old_contract, new_contract)

    print_report(report)

    if not report["compatible"]:
        raise SystemExit(1)
