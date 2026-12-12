"""Unit tests for SchemaComparator, the diff engine behind change detection."""

from __future__ import annotations

import pytest

from app.services.schema_comparator import SchemaComparator as SC


class TestNormalizeType:
    @pytest.mark.parametrize(
        "raw, expected",
        [
            ("VARCHAR(255)", "varchar"),
            ("character varying(50)", "varchar"),
            ("  Integer ", "int"),
            ("int4", "int"),
            ("int8", "bigint"),
            ("int2", "smallint"),
            ("double precision", "float"),
            ("NUMERIC(10, 2)", "decimal"),
            ("boolean", "bool"),
            ("timestamp without time zone", "timestamp"),
            ("timestamp with time zone", "timestamptz"),
            ("jsonb", "jsonb"),
        ],
    )
    def test_aliases_and_qualifiers(self, raw: str, expected: str) -> None:
        assert SC.normalize_type(raw) == expected


class TestCompareSchemas:
    def test_identical_schemas_have_no_changes(self) -> None:
        schema = {"id": "integer", "name": "varchar(50)"}
        assert SC.compare_schemas(schema, dict(schema)) == []

    def test_length_change_is_not_a_change(self) -> None:
        assert (
            SC.compare_schemas({"name": "varchar(50)"}, {"name": "varchar(255)"}) == []
        )

    def test_alias_change_is_not_a_change(self) -> None:
        assert SC.compare_schemas({"id": "integer"}, {"id": "int4"}) == []

    def test_first_snapshot_reports_everything_as_added(self) -> None:
        changes = SC.compare_schemas(None, {"id": "int", "name": "text"})
        assert {c["column_name"] for c in changes} == {"id", "name"}
        assert all(c["change_type"] == "added" for c in changes)
        assert all(c["old_value"] is None for c in changes)

    def test_added_column(self) -> None:
        (change,) = SC.compare_schemas({"id": "int"}, {"id": "int", "email": "text"})
        assert change == {
            "change_type": "added",
            "column_name": "email",
            "old_value": None,
            "new_value": "text",
            "impact_level": "low",
        }

    def test_removed_column_is_critical(self) -> None:
        (change,) = SC.compare_schemas({"id": "int", "email": "text"}, {"id": "int"})
        assert change["change_type"] == "removed"
        assert change["old_value"] == "text"
        assert change["new_value"] is None
        assert change["impact_level"] == "critical"

    def test_type_change_records_normalised_values(self) -> None:
        (change,) = SC.compare_schemas(
            {"amount": "integer"}, {"amount": "NUMERIC(10,2)"}
        )
        assert change["change_type"] == "type_changed"
        assert (change["old_value"], change["new_value"]) == ("int", "decimal")

    def test_multiple_changes_in_one_pass(self) -> None:
        old = {"id": "int", "legacy": "text", "price": "int"}
        new = {"id": "int", "price": "float", "created_at": "timestamp"}
        by_type = {
            c["change_type"]: c["column_name"] for c in SC.compare_schemas(old, new)
        }
        assert by_type == {
            "added": "created_at",
            "removed": "legacy",
            "type_changed": "price",
        }


class TestImpactLevel:
    @pytest.mark.parametrize("old", ["varchar", "text", "char"])
    @pytest.mark.parametrize("new", ["int", "bigint", "smallint", "bool"])
    def test_text_to_numeric_is_critical(self, old: str, new: str) -> None:
        change = {"change_type": "type_changed", "old_value": old, "new_value": new}
        assert SC.get_impact_level(change) == "critical"

    def test_other_type_changes_are_high(self) -> None:
        change = {
            "change_type": "type_changed",
            "old_value": "int",
            "new_value": "bigint",
        }
        assert SC.get_impact_level(change) == "high"

    def test_nullable_change_is_medium(self) -> None:
        assert SC.get_impact_level({"change_type": "nullable_changed"}) == "medium"

    def test_added_is_low(self) -> None:
        assert SC.get_impact_level({"change_type": "added"}) == "low"


class TestFormatMessage:
    def test_no_changes(self) -> None:
        assert SC.format_message("orders", []) == "No schema changes in orders"

    def test_lists_every_change_type(self) -> None:
        changes = [
            {"change_type": "added", "column_name": "a", "new_value": "int"},
            {"change_type": "removed", "column_name": "b", "old_value": "text"},
            {
                "change_type": "type_changed",
                "column_name": "c",
                "old_value": "int",
                "new_value": "float",
            },
            {"change_type": "nullable_changed", "column_name": "d"},
        ]
        lines = SC.format_message("orders", changes).splitlines()
        assert lines[0] == "Schema changes in orders:"
        assert lines[1:] == [
            "  + Added: a (int)",
            "  - Removed: b (was text)",
            "  ~ Type changed: c (int → float)",
            "  ~ Nullable changed: d",
        ]
