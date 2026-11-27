
import pytest

from src.ingestion.schema_compatibility import compare_contracts


@pytest.fixture
def baseline_contract():
    return {
        "name": "meter_readings",
        "schema_version": "1.0",
        "fields": [
            {
                "name": "meter_id",
                "type": "string",
                "nullable": False,
            },
            {
                "name": "reading_timestamp",
                "type": "timestamp",
                "nullable": False,
            },
            {
                "name": "consumption_kwh",
                "type": "decimal",
                "nullable": False,
            },
        ],
        "primary_key": ["meter_id", "reading_timestamp"],
    }


def test_optional_field_addition_is_compatible(baseline_contract):
    new_contract = {
        **baseline_contract,
        "schema_version": "2.0",
        "fields": baseline_contract["fields"] + [
            {
                "name": "voltage_v",
                "type": "decimal",
                "nullable": True,
            }
        ],
    }

    result = compare_contracts(baseline_contract, new_contract)

    assert result["compatible"] is True
    assert result["breaking_changes"] == []


def test_required_field_addition_is_breaking(baseline_contract):
    new_contract = {
        **baseline_contract,
        "fields": baseline_contract["fields"] + [
            {
                "name": "new_required_field",
                "type": "string",
                "nullable": False,
            }
        ],
    }

    result = compare_contracts(baseline_contract, new_contract)

    assert result["compatible"] is False


def test_field_removal_is_breaking(baseline_contract):
    new_contract = {
        **baseline_contract,
        "fields": baseline_contract["fields"][1:],
    }

    result = compare_contracts(baseline_contract, new_contract)

    assert result["compatible"] is False
    assert any(
        "Field removed: meter_id" in change
        for change in result["breaking_changes"]
    )


def test_data_type_change_is_breaking(baseline_contract):
    new_fields = [
        {**field}
        for field in baseline_contract["fields"]
    ]

    new_fields[2]["type"] = "string"

    new_contract = {
        **baseline_contract,
        "fields": new_fields,
    }

    result = compare_contracts(baseline_contract, new_contract)

    assert result["compatible"] is False


def test_primary_key_change_is_breaking(baseline_contract):
    new_contract = {
        **baseline_contract,
        "primary_key": ["reading_timestamp"],
    }

    result = compare_contracts(baseline_contract, new_contract)

    assert result["compatible"] is False


def test_nullable_to_required_is_breaking(baseline_contract):
    old_fields = [
        {**field}
        for field in baseline_contract["fields"]
    ]
    old_fields[2]["nullable"] = True

    new_fields = [
        {**field}
        for field in old_fields
    ]
    new_fields[2]["nullable"] = False

    old_contract = {
        **baseline_contract,
        "fields": old_fields,
    }

    new_contract = {
        **baseline_contract,
        "fields": new_fields,
        "schema_version": "2.1",
    }

    result = compare_contracts(old_contract, new_contract)

    assert result["compatible"] is False