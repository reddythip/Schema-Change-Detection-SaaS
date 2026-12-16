from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# ── Impact rules ─────────────────────────────────────────────────────────────
_REMOVAL_IMPACT = "critical"
_TYPE_NARROW_IMPACT = "critical"  # e.g. varchar→int
_TYPE_EXPAND_IMPACT = "low"
_ADDITION_IMPACT = "low"
_NULLABLE_CHANGE_IMPACT = "medium"


class SchemaComparator:
    """Static methods for comparing two column-schema dicts."""

    @staticmethod
    def normalize_type(db_type: str) -> str:
        """Return canonical type string, stripping length qualifiers and aliases."""
        _ALIASES = {
            "character varying": "varchar",
            "character": "char",
            "integer": "int",
            "int4": "int",
            "int8": "bigint",
            "int2": "smallint",
            "double precision": "float",
            "real": "float",
            "numeric": "decimal",
            "boolean": "bool",
            "timestamp without time zone": "timestamp",
            "timestamp with time zone": "timestamptz",
        }
        base = db_type.lower().strip().split("(")[0].strip()
        return _ALIASES.get(base, base)

    @staticmethod
    def compare_schemas(
        old_schema: dict[str, Any] | None,
        new_schema: dict[str, Any],
        old_nullable: dict[str, bool] | None = None,
        new_nullable: dict[str, bool] | None = None,
    ) -> list[dict[str, Any]]:
        """Compare old vs new {col: type} dicts and return a list of change records.

        Nullability is compared only for columns present in both schemas and in
        both {col: is_nullable} maps, so unknown nullability is never reported.
        """
        changes: list[dict[str, Any]] = []
        old_data: dict[str, Any] = old_schema or {}
        old = {k: SchemaComparator.normalize_type(str(v)) for k, v in old_data.items()}
        new = {
            k: SchemaComparator.normalize_type(str(v)) for k, v in new_schema.items()
        }

        old_nulls = old_nullable or {}
        new_nulls = new_nullable or {}

        change: dict[str, Any]
        for col in new:
            if col not in old:
                change = {
                    "change_type": "added",
                    "column_name": col,
                    "old_value": None,
                    "new_value": new[col],
                }
                change["impact_level"] = SchemaComparator.get_impact_level(change)
                changes.append(change)
                continue

            if old[col] != new[col]:
                change = {
                    "change_type": "type_changed",
                    "column_name": col,
                    "old_value": old[col],
                    "new_value": new[col],
                }
                change["impact_level"] = SchemaComparator.get_impact_level(change)
                changes.append(change)

            # Independent of the type check: one column can change both.
            if (
                col in old_nulls
                and col in new_nulls
                and old_nulls[col] != new_nulls[col]
            ):
                change = {
                    "change_type": "nullable_changed",
                    "column_name": col,
                    "old_value": "NULL" if old_nulls[col] else "NOT NULL",
                    "new_value": "NULL" if new_nulls[col] else "NOT NULL",
                    "old_nullable": old_nulls[col],
                    "new_nullable": new_nulls[col],
                }
                change["impact_level"] = SchemaComparator.get_impact_level(change)
                changes.append(change)

        for col in old:
            if col not in new:
                change = {
                    "change_type": "removed",
                    "column_name": col,
                    "old_value": old[col],
                    "new_value": None,
                }
                change["impact_level"] = SchemaComparator.get_impact_level(change)
                changes.append(change)

        logger.info("Schema comparison: %d change(s) detected", len(changes))
        return changes

    @staticmethod
    def get_impact_level(change: dict[str, Any]) -> str:
        """Map a change record to critical | high | medium | low."""
        ct = change.get("change_type")
        if ct == "removed":
            return "critical"
        if ct == "type_changed":
            # Type narrowing is critical; widening is low
            old, new = change.get("old_value", ""), change.get("new_value", "")
            narrowing = {"varchar", "text", "char"}
            if new in {"int", "bigint", "smallint", "bool"} and old in narrowing:
                return "critical"
            return "high"
        if ct == "nullable_changed":
            return "medium"
        return "low"  # added

    @staticmethod
    def format_message(table: str, changes: list[dict[str, Any]]) -> str:
        """Produce a human-readable summary of all changes for a table."""
        if not changes:
            return f"No schema changes in {table}"
        lines = [f"Schema changes in {table}:"]
        for c in changes:
            ct = c["change_type"]
            col = c["column_name"]
            if ct == "added":
                lines.append(f"  + Added: {col} ({c['new_value']})")
            elif ct == "removed":
                lines.append(f"  - Removed: {col} (was {c['old_value']})")
            elif ct == "type_changed":
                lines.append(
                    f"  ~ Type changed: {col} ({c['old_value']} → {c['new_value']})"
                )
            elif ct == "nullable_changed":
                detail = ""
                if c.get("old_value") and c.get("new_value"):
                    detail = f" ({c['old_value']} → {c['new_value']})"
                lines.append(f"  ~ Nullable changed: {col}{detail}")
        return "\n".join(lines)
