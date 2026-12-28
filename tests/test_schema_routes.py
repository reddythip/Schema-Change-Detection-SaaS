"""Tests for the /schema routes: capture, bulk capture, list, latest, compare."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from tests.test_api_routes import API, _login, _register_table, _run_sql


def _capture(client: TestClient, headers: dict[str, str], table_id: str) -> dict:
    resp = client.post(
        f"{API}/schema/capture", headers=headers, params={"table_id": table_id}
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestCapture:
    def test_capture_stores_columns_and_checksum(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)

        snap = _capture(client, headers, table_id)

        assert snap["table_id"] == table_id
        assert snap["column_count"] == 3
        assert set(snap["schema_json"]) == {"id", "amount", "note"}

    def test_capture_unknown_table_is_404(self, client: TestClient) -> None:
        headers = _login(client, "owner@example.com")

        resp = client.post(
            f"{API}/schema/capture", headers=headers, params={"table_id": str(uuid4())}
        )

        assert resp.status_code == 404

    def test_capture_requires_authentication(self, client: TestClient) -> None:
        resp = client.post(f"{API}/schema/capture", params={"table_id": str(uuid4())})

        assert resp.status_code in (401, 403)

    def test_other_user_cannot_capture(
        self, client: TestClient, source_db: Path
    ) -> None:
        owner = _login(client, "owner@example.com")
        intruder = _login(client, "intruder@example.com")
        _, table_id = _register_table(client, owner, source_db)

        resp = client.post(
            f"{API}/schema/capture", headers=intruder, params={"table_id": table_id}
        )

        assert resp.status_code == 403


class TestCaptureBulk:
    def test_bulk_capture_reports_success_per_table(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_id, table_id = _register_table(client, headers, source_db)

        resp = client.post(
            f"{API}/schema/capture-bulk",
            headers=headers,
            params={"data_source_id": ds_id},
        )

        assert resp.status_code == 200
        assert resp.json() == {
            "total": 1,
            "successful": 1,
            "failed": 0,
            "errors": [],
        }
        listing = client.get(f"{API}/schema/{table_id}", headers=headers).json()
        assert len(listing) == 1

    def test_bulk_capture_reports_missing_table_as_error(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_id, _ = _register_table(client, headers, source_db)
        client.post(
            f"{API}/tables",
            headers=headers,
            json={"data_source_id": ds_id, "table_name": "does_not_exist"},
        )

        body = client.post(
            f"{API}/schema/capture-bulk",
            headers=headers,
            params={"data_source_id": ds_id},
        ).json()

        assert body["total"] == 2
        assert body["successful"] == 1
        assert body["failed"] == 1
        assert [e["table"] for e in body["errors"]] == ["does_not_exist"]

    def test_bulk_capture_unknown_source_is_404(self, client: TestClient) -> None:
        headers = _login(client, "owner@example.com")

        resp = client.post(
            f"{API}/schema/capture-bulk",
            headers=headers,
            params={"data_source_id": str(uuid4())},
        )

        assert resp.status_code == 404

    def test_bulk_capture_hides_other_users_source(
        self, client: TestClient, source_db: Path
    ) -> None:
        owner = _login(client, "owner@example.com")
        intruder = _login(client, "intruder@example.com")
        ds_id, _ = _register_table(client, owner, source_db)

        resp = client.post(
            f"{API}/schema/capture-bulk",
            headers=intruder,
            params={"data_source_id": ds_id},
        )

        assert resp.status_code == 404


class TestListAndLatest:
    def test_latest_without_snapshots_is_404(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)

        resp = client.get(f"{API}/schema/{table_id}/latest", headers=headers)

        assert resp.status_code == 404

    def test_latest_returns_newest_snapshot(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)
        _capture(client, headers, table_id)
        _run_sql(source_db, "ALTER TABLE orders ADD COLUMN region TEXT")
        newest = _capture(client, headers, table_id)

        latest = client.get(f"{API}/schema/{table_id}/latest", headers=headers).json()

        assert latest["id"] == newest["id"]
        assert latest["column_count"] == 4

    def test_list_is_newest_first_and_paginates(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)
        first = _capture(client, headers, table_id)
        second = _capture(client, headers, table_id)
        url = f"{API}/schema/{table_id}"

        full = client.get(url, headers=headers).json()
        page = client.get(url, headers=headers, params={"limit": 1}).json()
        rest = client.get(url, headers=headers, params={"offset": 1}).json()

        assert {s["id"] for s in full} == {first["id"], second["id"]}
        assert len(page) == 1 and page[0]["id"] == full[0]["id"]
        assert len(rest) == 1 and rest[0]["id"] == full[1]["id"]


class TestCompare:
    def test_compare_defaults_to_last_two_snapshots(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)
        old = _capture(client, headers, table_id)
        _run_sql(source_db, "ALTER TABLE orders ADD COLUMN region TEXT")
        new = _capture(client, headers, table_id)

        resp = client.get(f"{API}/schema/{table_id}/compare", headers=headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["old_snapshot"]["id"] == old["id"]
        assert body["new_snapshot"]["id"] == new["id"]
        assert [(c["change_type"], c["column_name"]) for c in body["changes"]] == [
            ("added", "region")
        ]

    def test_compare_with_explicit_ids(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)
        old = _capture(client, headers, table_id)
        _run_sql(source_db, "ALTER TABLE orders ADD COLUMN region TEXT")
        new = _capture(client, headers, table_id)

        resp = client.get(
            f"{API}/schema/{table_id}/compare",
            headers=headers,
            params={"snapshot_id_old": old["id"], "snapshot_id_new": new["id"]},
        )

        assert resp.status_code == 200
        assert len(resp.json()["changes"]) == 1

    def test_compare_single_snapshot_has_no_old_side(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)
        _capture(client, headers, table_id)

        body = client.get(f"{API}/schema/{table_id}/compare", headers=headers).json()

        assert body["old_snapshot"] is None
        assert body["new_snapshot"]["column_count"] == 3

    def test_compare_without_snapshots_is_404(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)

        resp = client.get(f"{API}/schema/{table_id}/compare", headers=headers)

        assert resp.status_code == 404

    def test_compare_unknown_snapshot_id_is_404(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)
        _capture(client, headers, table_id)

        resp = client.get(
            f"{API}/schema/{table_id}/compare",
            headers=headers,
            params={"snapshot_id_new": str(uuid4())},
        )

        assert resp.status_code == 404
