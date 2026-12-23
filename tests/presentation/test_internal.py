from httpx import AsyncClient


async def _create_ad(client: AsyncClient, auth_headers: dict[str, str]) -> dict:
    resp = await client.post(
        "/ads",
        headers=auth_headers,
        json={
            "title": "T",
            "description": "d",
            "price": 100,
            "category": "c",
            "city": "x",
        },
    )
    assert resp.status_code == 201
    return resp.json()


async def test_internal_get_returns_active(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    created = await _create_ad(client, auth_headers)

    resp = await client.get(f"/internal/ads/{created['id']}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == created["id"]
    assert data["status"] == "active"


async def test_internal_get_returns_archived(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    created = await _create_ad(client, auth_headers)

    del_resp = await client.delete(f"/ads/{created['id']}", headers=auth_headers)
    assert del_resp.status_code == 204

    resp = await client.get(f"/internal/ads/{created['id']}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == created["id"]
    assert data["status"] == "archived"


async def test_internal_get_not_found(client: AsyncClient) -> None:
    resp = await client.get("/internal/ads/999")
    assert resp.status_code == 404


async def test_internal_get_requires_no_auth(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    created = await _create_ad(client, auth_headers)

    resp = await client.get(f"/internal/ads/{created['id']}")
    assert resp.status_code == 200


async def test_internal_block_sets_reason_and_hides_public_ad(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    created = await _create_ad(client, auth_headers)
    reason = "Объявление заблокировано: обнаружены признаки мошенничества."

    resp = await client.post(
        f"/internal/ads/{created['id']}/block",
        json={"reason": reason},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "blocked"
    assert data["reason"] == reason

    internal = await client.get(f"/internal/ads/{created['id']}")
    assert internal.status_code == 200
    assert internal.json()["status"] == "blocked"

    public = await client.get(f"/ads/{created['id']}")
    assert public.status_code == 404

    public_list = await client.get("/ads")
    assert public_list.json()["total"] == 0


async def test_internal_block_is_idempotent(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    created = await _create_ad(client, auth_headers)
    first = await client.post(
        f"/internal/ads/{created['id']}/block",
        json={"reason": "reason-1"},
    )
    second = await client.post(
        f"/internal/ads/{created['id']}/block",
        json={"reason": "reason-2"},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["reason"] == "reason-1"


async def test_internal_block_archived_returns_conflict(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    created = await _create_ad(client, auth_headers)
    await client.delete(f"/ads/{created['id']}", headers=auth_headers)

    resp = await client.post(
        f"/internal/ads/{created['id']}/block",
        json={"reason": "reason"},
    )
    assert resp.status_code == 409
