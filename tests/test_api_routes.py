"""API route tests using FastAPI TestClient against a throwaway SQLite database."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from jose import jwt  # type: ignore[import-untyped]

from app.core.settings import get_settings
from app.services.auth_service import create_access_token, create_refresh_token

API = "/api/v1"
PASSWORD = "Sup3rSecret"


def _run_sql(path: Path, *statements: str) -> None:
    conn = sqlite3.connect(path)
    try:
        for statement in statements:
            conn.execute(statement)
        conn.commit()
    finally:
        conn.close()


def _login(client: TestClient, email: str) -> dict[str, str]:
    """Register and log in a user; return the Authorization header."""
    creds = {"email": email, "password": PASSWORD}
    assert client.post(f"{API}/auth/register", json=creds).status_code == 201
    resp = client.post(f"{API}/auth/login", json=creds)
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _register_table(
    client: TestClient, headers: dict[str, str], source_db: Path
) -> tuple[str, str]:
    """Create a SQLite data source and monitor its `orders` table."""
    ds = client.post(
        f"{API}/datasources",
        headers=headers,
        json={
            "name": "warehouse",
            "type": "sqlite",
            "connection_string": f"sqlite:///{source_db.as_posix()}",
        },
    )
    assert ds.status_code == 201, ds.text
    tbl = client.post(
        f"{API}/tables",
        headers=headers,
        json={"data_source_id": ds.json()["id"], "table_name": "orders"},
    )
    assert tbl.status_code == 201, tbl.text
    return ds.json()["id"], tbl.json()["id"]


class TestAuthRoutes:
    def test_register_login_and_me(self, client: TestClient) -> None:
        headers = _login(client, "owner@example.com")

        resp = client.get(f"{API}/auth/me", headers=headers)

        assert resp.status_code == 200
        assert resp.json()["email"] == "owner@example.com"
        assert "password_hash" not in resp.json()

    def test_duplicate_email_is_rejected(self, client: TestClient) -> None:
        _login(client, "owner@example.com")

        resp = client.post(
            f"{API}/auth/register",
            json={"email": "owner@example.com", "password": PASSWORD},
        )

        assert resp.status_code == 409
        assert resp.json()["error"]["code"] == "RESOURCE_CONFLICT"

    def test_wrong_password_is_rejected(self, client: TestClient) -> None:
        _login(client, "owner@example.com")

        resp = client.post(
            f"{API}/auth/login",
            json={"email": "owner@example.com", "password": "Wr0ngPassword"},
        )

        assert resp.status_code == 401

    def test_refresh_exchanges_refresh_token_for_working_access_token(
        self, client: TestClient
    ) -> None:
        creds = {"email": "owner@example.com", "password": PASSWORD}
        client.post(f"{API}/auth/register", json=creds)
        tokens = client.post(f"{API}/auth/login", json=creds).json()

        resp = client.post(
            f"{API}/auth/refresh",
            headers={"Authorization": f"Bearer {tokens['refresh_token']}"},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["expires_in"] == get_settings().access_token_expire_minutes * 60
        me = client.get(
            f"{API}/auth/me",
            headers={"Authorization": f"Bearer {body['access_token']}"},
        )
        assert me.status_code == 200
        assert me.json()["email"] == "owner@example.com"

    def test_refresh_rejects_access_token(self, client: TestClient) -> None:
        headers = _login(client, "owner@example.com")

        resp = client.post(f"{API}/auth/refresh", headers=headers)

        assert resp.status_code == 401

    def test_refresh_requires_a_bearer_token(self, client: TestClient) -> None:
        assert client.post(f"{API}/auth/refresh").status_code == 403
        bad = {"Authorization": "Bearer not-a-jwt"}
        assert client.post(f"{API}/auth/refresh", headers=bad).status_code == 401

    def test_logout_returns_confirmation_and_requires_auth(
        self, client: TestClient
    ) -> None:
        headers = _login(client, "owner@example.com")

        resp = client.post(f"{API}/auth/logout", headers=headers)

        assert resp.status_code == 200
        assert resp.json() == {"message": "Logged out successfully"}
        assert client.post(f"{API}/auth/logout").status_code == 403

    def test_protected_route_requires_a_valid_token(self, client: TestClient) -> None:
        assert client.get(f"{API}/datasources").status_code == 403
        bad = {"Authorization": "Bearer not-a-jwt"}
        assert client.get(f"{API}/datasources", headers=bad).status_code == 401


class TestBearerTokenValidation:
    """get_current_user must only accept well-formed, unexpired access tokens."""

    @staticmethod
    def _me(client: TestClient, token: str) -> Any:
        return client.get(
            f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"}
        )

    @staticmethod
    def _sign(**claims: Any) -> str:
        settings = get_settings()
        return str(
            jwt.encode(claims, settings.secret_key, algorithm=settings.jwt_algorithm)
        )

    def test_refresh_token_is_not_accepted_as_access_token(
        self, client: TestClient
    ) -> None:
        creds = {"email": "refresh@example.com", "password": PASSWORD}
        client.post(f"{API}/auth/register", json=creds)
        tokens = client.post(f"{API}/auth/login", json=creds).json()
        me = client.get(
            f"{API}/auth/me",
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        ).json()
        refresh = create_refresh_token(UUID(me["id"]))
        resp = self._me(client, refresh)
        assert resp.status_code == 401
        assert "access token" in resp.text

    def test_expired_access_token_is_rejected(self, client: TestClient) -> None:
        token = create_access_token(uuid4(), expires=-1)
        assert self._me(client, token).status_code == 401

    def test_token_signed_with_another_key_is_rejected(
        self, client: TestClient
    ) -> None:
        exp = datetime.now(timezone.utc) + timedelta(minutes=5)
        forged = jwt.encode(
            {"sub": str(uuid4()), "type": "access", "exp": exp},
            "some-other-secret-key-of-32-chars!!",
            algorithm=get_settings().jwt_algorithm,
        )
        assert self._me(client, forged).status_code == 401

    def test_token_without_subject_is_rejected(self, client: TestClient) -> None:
        exp = datetime.now(timezone.utc) + timedelta(minutes=5)
        resp = self._me(client, self._sign(type="access", exp=exp))
        assert resp.status_code == 401

    def test_token_with_non_uuid_subject_is_rejected(self, client: TestClient) -> None:
        exp = datetime.now(timezone.utc) + timedelta(minutes=5)
        resp = self._me(client, self._sign(sub="not-a-uuid", type="access", exp=exp))
        assert resp.status_code == 401

    def test_valid_token_for_unknown_user_is_rejected(self, client: TestClient) -> None:
        resp = self._me(client, create_access_token(uuid4()))
        assert resp.status_code == 401


class TestDataSourceRoutes:
    def test_connection_string_is_never_returned(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_id, _ = _register_table(client, headers, source_db)

        resp = client.get(f"{API}/datasources/{ds_id}", headers=headers)

        assert resp.status_code == 200
        assert "connection_string" not in resp.json()
        tested = client.post(f"{API}/datasources/{ds_id}/test", headers=headers)
        assert tested.json()["status"] == "connected"

    def test_deleted_datasource_disappears(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_id, _ = _register_table(client, headers, source_db)

        url = f"{API}/datasources/{ds_id}"
        assert client.delete(url, headers=headers).status_code == 204

        assert client.get(url, headers=headers).status_code == 404
        listing = client.get(f"{API}/datasources", headers=headers).json()
        assert listing["total"] == 0

    def test_other_users_cannot_reach_resources(
        self, client: TestClient, source_db: Path
    ) -> None:
        owner = _login(client, "owner@example.com")
        ds_id, table_id = _register_table(client, owner, source_db)
        intruder = _login(client, "intruder@example.com")

        ds = client.get(f"{API}/datasources/{ds_id}", headers=intruder)
        assert ds.status_code == 404
        for url in (
            f"{API}/tables/{table_id}",
            f"{API}/schema/{table_id}",
            f"{API}/changes/table/{table_id}",
        ):
            assert client.get(url, headers=intruder).status_code == 403, url

    @staticmethod
    def _create(
        client: TestClient, headers: dict[str, str], name: str, conn: str
    ) -> Any:
        return client.post(
            f"{API}/datasources",
            headers=headers,
            json={"name": name, "type": "sqlite", "connection_string": conn},
        )

    def test_connection_string_is_encrypted_at_rest(
        self, client: TestClient, source_db: Path, tmp_path: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        conn_str = f"sqlite:///{source_db.as_posix()}"
        assert self._create(client, headers, "warehouse", conn_str).status_code == 201

        conn = sqlite3.connect(tmp_path / "app.db")
        try:
            stored = conn.execute(
                "SELECT connection_string FROM data_sources"
            ).fetchone()
        finally:
            conn.close()

        assert stored is not None
        assert stored[0] != conn_str
        assert str(source_db.name) not in stored[0]

    def test_duplicate_name_conflicts_only_within_one_user(
        self, client: TestClient
    ) -> None:
        owner = _login(client, "owner@example.com")
        other = _login(client, "other@example.com")

        assert (
            self._create(client, owner, "warehouse", "sqlite:///a.db").status_code
            == 201
        )
        dup = self._create(client, owner, "warehouse", "sqlite:///b.db")

        assert dup.status_code == 409
        assert dup.json()["error"]["code"] == "RESOURCE_CONFLICT"
        assert (
            self._create(client, other, "warehouse", "sqlite:///a.db").status_code
            == 201
        )

    def test_name_can_be_reused_after_delete(self, client: TestClient) -> None:
        headers = _login(client, "owner@example.com")
        first = self._create(client, headers, "warehouse", "sqlite:///a.db").json()
        client.delete(f"{API}/datasources/{first['id']}", headers=headers)

        again = self._create(client, headers, "warehouse", "sqlite:///a.db")

        assert again.status_code == 201

    def test_invalid_payloads_are_rejected(self, client: TestClient) -> None:
        headers = _login(client, "owner@example.com")
        url = f"{API}/datasources"
        good = {"name": "x", "type": "sqlite", "connection_string": "sqlite:///a.db"}

        assert (
            client.post(
                url, headers=headers, json={**good, "type": "mysql"}
            ).status_code
            == 422
        )
        assert (
            client.post(url, headers=headers, json={**good, "name": ""}).status_code
            == 422
        )
        bad_conn = client.post(
            url, headers=headers, json={**good, "connection_string": ""}
        )
        assert bad_conn.status_code == 422

    def test_update_changes_only_the_given_fields(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_id, _ = _register_table(client, headers, source_db)
        url = f"{API}/datasources/{ds_id}"

        renamed = client.put(url, headers=headers, json={"name": "renamed"})
        assert renamed.status_code == 200
        assert renamed.json()["name"] == "renamed"
        assert renamed.json()["is_active"] is True

        paused = client.put(url, headers=headers, json={"is_active": False})
        assert paused.json()["is_active"] is False
        assert paused.json()["name"] == "renamed"

    def test_update_connection_string_is_used_by_connection_test(
        self, client: TestClient, source_db: Path, tmp_path: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        ds_id, _ = _register_table(client, headers, source_db)
        moved = tmp_path / "moved.db"
        _run_sql(moved, "CREATE TABLE t (id INTEGER)")
        url = f"{API}/datasources/{ds_id}"

        resp = client.put(
            url,
            headers=headers,
            json={"connection_string": f"sqlite:///{moved.as_posix()}"},
        )
        assert resp.status_code == 200
        assert "connection_string" not in resp.json()
        tested = client.post(f"{url}/test", headers=headers)

        assert tested.json()["status"] == "connected"

    def test_update_or_test_unknown_datasource_is_not_found(
        self, client: TestClient
    ) -> None:
        headers = _login(client, "owner@example.com")
        url = f"{API}/datasources/{uuid4()}"

        assert client.put(url, headers=headers, json={"name": "x"}).status_code == 404
        assert client.post(f"{url}/test", headers=headers).status_code == 404
        assert client.delete(url, headers=headers).status_code == 404

    def test_other_users_cannot_modify_a_datasource(
        self, client: TestClient, source_db: Path
    ) -> None:
        owner = _login(client, "owner@example.com")
        ds_id, _ = _register_table(client, owner, source_db)
        intruder = _login(client, "intruder@example.com")
        url = f"{API}/datasources/{ds_id}"

        assert client.put(url, headers=intruder, json={"name": "x"}).status_code == 404
        assert client.delete(url, headers=intruder).status_code == 404
        assert client.post(f"{url}/test", headers=intruder).status_code == 404
        assert client.get(url, headers=owner).json()["name"] == "warehouse"

    def test_failed_connection_test_is_recorded(
        self, client: TestClient, tmp_path: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        missing = tmp_path / "does-not-exist" / "nope.db"
        created = self._create(
            client, headers, "broken", f"sqlite:///{missing.as_posix()}"
        )
        ds_id = created.json()["id"]
        assert created.json()["connection_status"] != "connected"

        tested = client.post(f"{API}/datasources/{ds_id}/test", headers=headers)

        assert tested.status_code == 200
        assert tested.json()["status"] == "failed"
        fetched = client.get(f"{API}/datasources/{ds_id}", headers=headers).json()
        assert fetched["connection_status"] == "failed"
        assert fetched["last_connected_at"] is not None

    def test_listing_is_paginated_newest_first(self, client: TestClient) -> None:
        headers = _login(client, "owner@example.com")
        for i in range(3):
            self._create(client, headers, f"ds-{i}", "sqlite:///a.db")

        first = client.get(f"{API}/datasources?page=1&limit=2", headers=headers).json()
        second = client.get(f"{API}/datasources?page=2&limit=2", headers=headers).json()

        assert first["total"] == 3
        assert first["has_next"] is True
        assert [d["name"] for d in first["items"]] == ["ds-2", "ds-1"]
        assert second["has_next"] is False
        assert [d["name"] for d in second["items"]] == ["ds-0"]


class TestSchemaDriftFlow:
    def test_check_now_reports_changes_and_raises_alerts(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _, table_id = _register_table(client, headers, source_db)
        check_url = f"{API}/tables/{table_id}/check-now"

        baseline = client.post(check_url, headers=headers)
        assert baseline.status_code == 200, baseline.text
        assert baseline.json()["changes_detected"] == 0

        _run_sql(
            source_db,
            "ALTER TABLE orders DROP COLUMN note",
            "ALTER TABLE orders ADD COLUMN currency TEXT",
        )
        drift = client.post(check_url, headers=headers)
        assert drift.json()["changes_detected"] == 2

        changes = client.get(f"{API}/changes", headers=headers).json()
        assert {(c["change_type"], c["column_name"]) for c in changes} == {
            ("removed", "note"),
            ("added", "currency"),
        }
        summary = client.get(
            f"{API}/changes/table/{table_id}/summary", headers=headers
        ).json()
        assert summary["total_changes"] == 2
        assert summary["summary"]["removed"] == 1
        assert summary["summary"]["added"] == 1

        alerts = client.get(f"{API}/alerts", headers=headers).json()
        assert alerts["total"] == alerts["unread_count"] == 2

        marked = client.put(f"{API}/alerts/mark-all-read", headers=headers)
        assert marked.json()["updated_count"] == 2
        unread = client.get(f"{API}/alerts/unread-count", headers=headers).json()
        assert unread["unread_count"] == 0


def _create_drift(client: TestClient, headers: dict[str, str], source_db: Path) -> str:
    """Baseline the `orders` table, then drift it: one removal and one addition."""
    _, table_id = _register_table(client, headers, source_db)
    check_url = f"{API}/tables/{table_id}/check-now"
    assert client.post(check_url, headers=headers).status_code == 200
    _run_sql(
        source_db,
        "ALTER TABLE orders DROP COLUMN note",
        "ALTER TABLE orders ADD COLUMN currency TEXT",
    )
    assert client.post(check_url, headers=headers).json()["changes_detected"] == 2
    return table_id


class TestChangeRoutes:
    def test_change_type_filter_and_pagination(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _create_drift(client, headers, source_db)

        removed = client.get(
            f"{API}/changes", headers=headers, params={"change_type": "removed"}
        ).json()
        assert [(c["change_type"], c["column_name"]) for c in removed] == [
            ("removed", "note")
        ]

        page_one = client.get(
            f"{API}/changes", headers=headers, params={"limit": 1}
        ).json()
        page_two = client.get(
            f"{API}/changes", headers=headers, params={"limit": 1, "offset": 1}
        ).json()
        assert len(page_one) == len(page_two) == 1
        assert page_one[0]["id"] != page_two[0]["id"]

    def test_recent_respects_limit_and_time_window(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _create_drift(client, headers, source_db)

        recent = client.get(f"{API}/changes/recent", headers=headers)
        assert len(recent.json()) == 2
        limited = client.get(
            f"{API}/changes/recent", headers=headers, params={"limit": 1}
        )
        assert len(limited.json()) == 1
        # A zero-hour window starts "now", so everything already detected is outside it.
        assert (
            client.get(f"{API}/changes", headers=headers, params={"hours": 0}).json()
            == []
        )

    def test_table_changes_and_summary(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        table_id = _create_drift(client, headers, source_db)

        changes = client.get(f"{API}/changes/table/{table_id}", headers=headers)
        assert changes.status_code == 200
        assert len(changes.json()) == 2
        summary = client.get(
            f"{API}/changes/table/{table_id}/summary", headers=headers
        ).json()
        assert summary["table_name"] == "orders"
        assert summary["summary"] == {
            "added": 1,
            "removed": 1,
            "type_changed": 0,
            "nullable_changed": 0,
        }

    def test_unknown_table_is_not_found(self, client: TestClient) -> None:
        headers = _login(client, "owner@example.com")

        for suffix in ("", "/summary"):
            resp = client.get(f"{API}/changes/table/{uuid4()}{suffix}", headers=headers)
            assert resp.status_code == 404, suffix

    def test_changes_are_scoped_to_the_owner(
        self, client: TestClient, source_db: Path
    ) -> None:
        owner = _login(client, "owner@example.com")
        _create_drift(client, owner, source_db)
        intruder = _login(client, "intruder@example.com")

        assert client.get(f"{API}/changes", headers=intruder).json() == []
        assert client.get(f"{API}/changes/recent", headers=intruder).json() == []


class TestAlertRoutes:
    def _alert_ids(self, client: TestClient, headers: dict[str, str]) -> list[str]:
        items = client.get(f"{API}/alerts", headers=headers).json()["items"]
        return [a["id"] for a in items]

    def test_pagination_and_read_filters(
        self, client: TestClient, source_db: Path
    ) -> None:
        headers = _login(client, "owner@example.com")
        _create_drift(client, headers, source_db)
        first, second = self._alert_ids(client, headers)

        page = client.get(
            f"{API}/alerts", headers=headers, params={"limit": 1, "page": 1}
        ).json()
        assert len(page["items"]) == 1
        assert page["total"] == 2
        assert page["has_next"] is True
        last = client.get(
            f"{API}/alerts", headers=headers, params={"limit": 1, "page": 2}
        ).json()
        assert last["has_next"] is False

        client.put(f"{API}/alerts/{first}", headers=headers, json={"is_read": True})
        unread = client.get(
            f"{API}/alerts", headers=headers, params={"is_read": "false"}
        ).json()
        read = client.get(
            f"{API}/alerts", headers=headers, params={"is_read": "true"}
        ).json()
        assert [a["id"] for a in unread["items"]] == [second]
        assert [a["id"] for a in read["items"]] == [first]

    def test_mark_read_then_unread(self, client: TestClient, source_db: Path) -> None:
        headers = _login(client, "owner@example.com")
        _create_drift(client, headers, source_db)
        alert_id = self._alert_ids(client, headers)[0]
        url = f"{API}/alerts/{alert_id}"

        read = client.put(url, headers=headers, json={"is_read": True}).json()
        assert read["is_read"] is True

        unread = client.put(url, headers=headers, json={"is_read": False}).json()
        assert unread["is_read"] is False
        count = client.get(f"{API}/alerts/unread-count", headers=headers).json()
        assert count["unread_count"] == 2

    def test_delete_alert(self, client: TestClient, source_db: Path) -> None:
        headers = _login(client, "owner@example.com")
        _create_drift(client, headers, source_db)
        alert_id = self._alert_ids(client, headers)[0]

        assert (
            client.delete(f"{API}/alerts/{alert_id}", headers=headers).status_code
            == 204
        )

        assert alert_id not in self._alert_ids(client, headers)
        assert (
            client.delete(f"{API}/alerts/{alert_id}", headers=headers).status_code
            == 404
        )

    def test_other_users_alerts_are_not_reachable(
        self, client: TestClient, source_db: Path
    ) -> None:
        owner = _login(client, "owner@example.com")
        _create_drift(client, owner, source_db)
        alert_id = self._alert_ids(client, owner)[0]
        intruder = _login(client, "intruder@example.com")
        url = f"{API}/alerts/{alert_id}"

        assert client.get(f"{API}/alerts", headers=intruder).json()["total"] == 0
        for body in ({"is_read": True}, {"is_read": False}):
            assert client.put(url, headers=intruder, json=body).status_code == 404
        assert client.delete(url, headers=intruder).status_code == 404
        assert alert_id in self._alert_ids(client, owner)
