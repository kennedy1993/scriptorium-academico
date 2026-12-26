import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_user_cannot_revoke_another_users_session(client: AsyncClient) -> None:
    user_a = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Pesquisador A",
            "email": "usera@lab.edu",
            "password": "Password123",
        },
    )
    token_a = user_a.json()["token"]["access_token"]
    sessions_a = await client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert sessions_a.status_code == 200
    session_id_a = sessions_a.json()[0]["id"]

    user_b = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Pesquisador B",
            "email": "userb@lab.edu",
            "password": "Password123",
        },
    )
    token_b = user_b.json()["token"]["access_token"]

    # Usuario B tenta revogar sessao do Usuario A
    revoke_attempt = await client.delete(
        f"/api/v1/auth/sessions/{session_id_a}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert revoke_attempt.status_code == 404

    # Sessao do Usuario A continua valida
    me_a = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert me_a.status_code == 200


@pytest.mark.asyncio
async def test_logout_immediately_invalidates_access_token(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Logout Test",
            "email": "logout@lab.edu",
            "password": "Password123",
        },
    )
    token = reg.json()["token"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    logout_res = await client.post("/api/v1/auth/logout", headers=headers)
    assert logout_res.status_code == 200

    # Mesmo antes da expiracao do JWT, a sessao revogada bloqueia o acesso
    me_after = await client.get("/api/v1/users/me", headers=headers)
    assert me_after.status_code == 401


@pytest.mark.asyncio
async def test_unauthenticated_and_tampered_token_rejected(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/users/me")).status_code == 401
    assert (
        await client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        )
    ).status_code == 401
