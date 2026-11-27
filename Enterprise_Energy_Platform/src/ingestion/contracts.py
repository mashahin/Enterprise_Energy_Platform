
"""Load YAML dataset contracts and validate records against declared fields."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml


def load_contract(path: str | Path) -> dict:
    """Load a dataset contract and apply the default schema version."""
    document = yaml.safe_load(Path(path).read_text(encoding="utf-8"))

    if not isinstance(document, dict) or "dataset" not in document:
        raise ValueError(f"Invalid dataset contract: {path}")

    contract = document["dataset"]
    contract.setdefault("schema_version", "1.0")
    return contract


def validate_frame(
    frame: pd.DataFrame,
    contract: dict
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate source records, allowing absent nullable contract fields."""

    fields = contract.get("fields", [])
    declared = [field["name"] for field in fields]

    # Only missing required columns are structural errors.
    missing_required = [
        field["name"]
        for field in fields
        if field.get("nullable", True) is False
        and field["name"] not in frame.columns
    ]

    if missing_required:
        raise ValueError(
            f"{contract.get('name')}: source is missing required columns "
            f"{missing_required}"
        )

    # Add absent optional columns as missing values.
    clean = frame.reindex(columns=declared).copy()

    valid = pd.Series(True, index=clean.index)
    reasons = pd.Series("", index=clean.index, dtype="string")

    def reject(mask: pd.Series, message: str):
        nonlocal valid, reasons
        mask = mask.fillna(False)
        reasons.loc[mask & valid] = message
        valid &= ~mask

    for field in fields:
        name = field["name"]
        kind = field.get("type", "string").lower()
        nullable = field.get("nullable", True)

        values = clean[name]

        if kind in ("string", "text"):
            clean[name] = values.astype("string").str.strip()
            bad = clean[name].isna() | clean[name].eq("")

        elif kind in ("integer", "int"):
            converted = pd.to_numeric(values, errors="coerce")
            bad = converted.isna() | (converted % 1 != 0)
            clean[name] = converted.where(~bad).astype("Int64")

        elif kind in ("decimal", "numeric", "float"):
            clean[name] = pd.to_numeric(values, errors="coerce")
            bad = clean[name].isna()

        elif kind in ("timestamp", "datetime"):
            clean[name] = pd.to_datetime(
                values, errors="coerce", utc=True
            )
            bad = clean[name].isna()

        elif kind in ("boolean", "bool"):
            mapping = {
                "true": True,
                "false": False,
                "1": True,
                "0": False,
            }
            converted = (
                values.astype("string").str.lower().map(mapping)
            )
            bad = converted.isna()
            clean[name] = converted

        else:
            raise ValueError(
                f"Unsupported contract type '{kind}' for field '{name}'"
            )

        if not nullable:
            reject(bad, f"{name}: required value missing or invalid")
        else:
            supplied = (
                values.notna()
                & values.astype("string").str.strip().ne("").fillna(False)
            )
            reject(
                bad & supplied,
                f"{name}: invalid {kind} value"
            )

    # Domain-specific quality rule for electricity consumption.
    if "consumption_kwh" in clean.columns:
        numeric = pd.to_numeric(
            clean["consumption_kwh"], errors="coerce"
        )
        reject(
            numeric.lt(0),
            "consumption_kwh: value must be >= 0"
        )

    accepted = clean.loc[valid].copy()
    rejected = frame.loc[~valid].copy()
    rejected["rejection_reason"] = reasons.loc[~valid]

    return accepted, rejected
