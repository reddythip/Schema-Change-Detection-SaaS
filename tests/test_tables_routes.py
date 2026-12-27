"""Tests for the /tables routes: register, list, get, update, delete, ownership."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from tests.test_api_routes import API, _login, _register_table


def _make_source(client: TestClient, headers: dict[str, str], path: Path) -> str:
    resp = client.post(
        f"{API}/datasources",
        headers=headers,
        json={
            "name": "extra",
            "type": "sqlite",
            "connection_string": f"sqlite:///{path.as_posix()}",
        },
    )
    assert resp.status_code == 201, resp.text
    return str(resp.json()["id"])


class TestRegisterTable:
    def test_register_returns_active_table(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_id, table_id = _register_table(client, headers, source_db)

        resp = client.get(f"{API}/tables/{table_id}", headers=headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["table_name"] == "orders"
        assert body["data_source_id"] == ds_id
        assert body["is_active"] is True

    def test_duplicate_table_in_same_source_conflicts(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_id, _ = _register_table(client, headers, source_db)

        resp = client.post(
            f"{API}/tables",
            headers=headers,
            json={"data_source_id": ds_id, "table_name": "orders"},
        )

        assert resp.status_code == 409
        assert resp.json()["error"]["code"] == "RESOURCE_CONFLICT"

    def test_unknown_data_source_is_404(self, client: TestClient) -> None:
        headers = _login(client, "owner@example.com")

        resp = client.post(
            f"{API}/tables",
            headers=headers,
            json={"data_source_id": str(uuid4()), "table_name": "orders"},
        )

        assert resp.status_code == 404

    def test_cannot_register_under_another_users_source(
        self, client: TestClient, source_db: Path
    ) -> None:
        owner = _login(client, "owner@example.com")
        intruder = _login(client, "intruder@example.com")
        ds_id, _ = _register_table(client, owner, source_db)

        resp = client.post(
            f"{API}/tables",
            headers=intruder,
            json={"data_source_id": ds_id, "table_name": "other"},
        )

        assert resp.status_code == 404

    def test_empty_table_name_fails_validation(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_id, _ = _register_table(client, headers, source_db)

        resp = client.post(
            f"{API}/tables",
            headers=headers,
            json={"data_source_id": ds_id, "table_name": ""},
        )

        assert resp.status_code == 422

    def test_requires_authentication(self, client: TestClient) -> None:
        resp = client.post(
            f"{API}/tables",
            json={"data_source_id": str(uuid4()), "table_name": "orders"},
        )

        assert resp.status_code in (401, 403)


class TestListTables:
    def test_lists_only_own_tables(self, client: TestClient, source_db: Path) -> None:
        owner = _login(client, "owner@example.com")
        other = _login(client, "other@example.com")
        _register_table(client, owner, source_db)

        mine = client.get(f"{API}/tables", headers=owner).json()
        theirs = client.get(f"{API}/tables", headers=other).json()

        assert mine["total"] == 1
        assert mine["items"][0]["table_name"] == "orders"
        assert theirs["total"] == 0
        assert theirs["items"] == []

    def test_filters_by_data_source_and_paginates(
        self, client: TestClient, source_db: Path, tmp_path: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_a, _ = _register_table(client, headers, source_db)
        ds_b = _make_source(client, headers, tmp_path / "second.db")
        for name in ("t1", "t2"):
            resp = client.post(
                f"{API}/tables",
                headers=headers,
                json={"data_source_id": ds_b, "table_name": name},
            )
            assert resp.status_code == 201

        only_a = client.get(
            f"{API}/tables", headers=headers, params={"data_source_id": ds_a}
        ).json()
        page_one = client.get(
            f"{API}/tables",
            headers=headers,
            params={"data_source_id": ds_b, "page": 1, "limit": 1},
        ).json()
        page_two = client.get(
            f"{API}/tables",
            headers=headers,
            params={"data_source_id": ds_b, "page": 2, "limit": 1},
        ).json()

        assert only_a["total"] == 1
        assert page_one["total"] == 2
        assert page_one["has_next"] is True
        assert page_two["has_next"] is False
        assert len(page_one["items"]) == len(page_two["items"]) == 1
        assert page_one["items"][0]["id"] != page_two["items"][0]["id"]


class TestGetUpdateDeleteTable:
    def test_unknown_table_is_404(self, client: TestClient) -> None:
        headers = _login(client, "owner@example.com")

        resp = client.get(f"{API}/tables/{uuid4()}", headers=headers)

        assert resp.status_code == 404

    def test_other_users_table_is_forbidden(
        self, client: TestClient, source_db: Path
    ) -> None:
        owner = _login(client, "owner@example.com")
        intruder = _login(client, "intruder@example.com")
        _, table_id = _register_table(client, owner, source_db)

        for method in ("get", "put", "delete"):
            kwargs = {"json": {"description": "x"}} if method == "put" else {}
            resp = getattr(client, method)(
                f"{API}/tables/{table_id}", headers=intruder, **kwargs
            )
            assert resp.status_code == 403, method
            assert resp.json()["error"]["code"] == "AUTHORIZATION_ERROR"

    def test_update_changes_only_provided_fields(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)

        resp = client.put(
            f"{API}/tables/{table_id}",
            headers=headers,
            json={"check_interval": 600, "description": "orders feed"},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["check_interval"] == 600
        assert body["table_name"] == "orders"

    def test_update_rejects_too_short_interval(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)

        resp = client.put(
            f"{API}/tables/{table_id}", headers=headers, json={"check_interval": 10}
        )

        assert resp.status_code == 422

    def test_delete_is_soft_and_hides_table(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)

        assert (
            client.delete(f"{API}/tables/{table_id}", headers=headers).status_code
            == 204
        )

        assert (
            client.get(f"{API}/tables/{table_id}", headers=headers).status_code == 404
        )
        assert client.get(f"{API}/tables", headers=headers).json()["total"] == 0

    def test_deleted_table_name_can_be_registered_again(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_id, table_id = _register_table(client, headers, source_db)
        client.delete(f"{API}/tables/{table_id}", headers=headers)

        resp = client.post(
            f"{API}/tables",
            headers=headers,
            json={"data_source_id": ds_id, "table_name": "orders"},
        )

        assert resp.status_code == 201
        assert resp.json()["id"] != table_id
