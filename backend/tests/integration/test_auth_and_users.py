import re

import pytest
from httpx import AsyncClient

from app.core.email import LocalOutboxEmailSender


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "X-Request-ID" in response.headers


@pytest.mark.asyncio
async def test_register_login_profile_and_change_password_flow(client: AsyncClient) -> None:
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Dra. Ana Silva",
            "email": "Ana.Silva@Universidade.edu.br",
            "password": "Pesquisa2026",
            "institution": "Universidade Federal",
            "academic_degree": "Doutorado",
        },
    )
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["user"]["email"] == "ana.silva@universidade.edu.br"
    assert reg_data["user"]["profile"]["institution"] == "Universidade Federal"
    access_token = reg_data["token"]["access_token"]

    # Duplicidade de e-mail
    dup_res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Outra Ana",
            "email": "ana.silva@universidade.edu.br",
            "password": "Pesquisa2026",
        },
    )
    assert dup_res.status_code == 409

    # Leitura e atualizacao do perfil
    headers = {"Authorization": f"Bearer {access_token}"}
    me_res = await client.get("/api/v1/users/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Dra. Ana Silva"

    patch_res = await client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={
            "full_name": "Profa. Dra. Ana Silva",
            "profile": {
                "department": "Ciencia da Computacao",
                "research_area": "Inteligencia Artificial Aplicada",
                "orcid": "0000-0002-1825-0097",
                "preferred_citation_style": "APA",
            },
        },
    )
    assert patch_res.status_code == 200
    patched = patch_res.json()
    assert patched["full_name"] == "Profa. Dra. Ana Silva"
    assert patched["profile"]["department"] == "Ciencia da Computacao"
    assert patched["profile"]["preferred_citation_style"] == "APA"

    # Alteracao de senha
    change_res = await client.post(
        "/api/v1/users/me/change-password",
        headers=headers,
        json={
            "current_password": "Pesquisa2026",
            "new_password": "NovaSenha2027",
        },
    )
    assert change_res.status_code == 200

    # Senha antiga falha, nova funciona
    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "ana.silva@universidade.edu.br", "password": "Pesquisa2026"},
    )
    assert bad_login.status_code == 401

    good_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "ana.silva@universidade.edu.br", "password": "NovaSenha2027"},
    )
    assert good_login.status_code == 200


@pytest.mark.asyncio
async def test_refresh_rotation_and_reuse_detection(client: AsyncClient) -> None:
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Carlos Pesquisador",
            "email": "carlos@pesquisa.org",
            "password": "Password123",
        },
    )
    assert reg_res.status_code == 201
    initial_cookie = reg_res.cookies.get("scriptorium_refresh_token")
    assert initial_cookie is not None

    # Refresh valido rotaciona token
    client.cookies.set("scriptorium_refresh_token", initial_cookie)
    ref_res = await client.post("/api/v1/auth/refresh")
    assert ref_res.status_code == 200
    rotated_cookie = ref_res.cookies.get("scriptorium_refresh_token")
    rotated_access = ref_res.json()["token"]["access_token"]
    assert rotated_cookie is not None
    assert rotated_cookie != initial_cookie

    # Reuso do refresh antigo aciona protecao e revoga todas as sessoes do usuario
    client.cookies.set("scriptorium_refresh_token", initial_cookie)
    reuse_res = await client.post("/api/v1/auth/refresh")
    assert reuse_res.status_code == 401

    # Access token recem emitido tambem foi revogado pela deteccao de reuso
    me_after_reuse = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {rotated_access}"},
    )
    assert me_after_reuse.status_code == 401


@pytest.mark.asyncio
async def test_forgot_and_reset_password_end_to_end(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Mariana Costa",
            "email": "mariana@acad.br",
            "password": "Original123",
        },
    )

    forgot_res = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "mariana@acad.br"},
    )
    assert forgot_res.status_code == 200
    assert len(LocalOutboxEmailSender.outbox) == 1
    email_body = LocalOutboxEmailSender.outbox[0].body
    match = re.search(r"Token de redefinicao:\s*(\S+)", email_body)
    assert match is not None
    reset_token = match.group(1)

    reset_res = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "Redefinida456"},
    )
    assert reset_res.status_code == 200

    # Reuso do mesmo token falha
    replay_res = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "OutraSenha789"},
    )
    assert replay_res.status_code == 400

    # Login com a nova senha funciona
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "mariana@acad.br", "password": "Redefinida456"},
    )
    assert login_res.status_code == 200
