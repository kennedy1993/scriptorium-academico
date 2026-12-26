import pytest
from httpx import AsyncClient


async def _auth_headers(client: AsyncClient, email: str) -> dict[str, str]:
    res = await client.post(
        "/api/v1/auth/register",
        json={"full_name": email.split("@")[0], "email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['token']['access_token']}"}


@pytest.mark.asyncio
async def test_user_cannot_access_or_modify_another_users_project_resources(
    client: AsyncClient,
) -> None:
    headers_a = await _auth_headers(client, "owner@uni.edu")
    headers_b = await _auth_headers(client, "intruder@uni.edu")

    proj_res = await client.post(
        "/api/v1/projects",
        headers=headers_a,
        json={"title": "Tese Confidencial de Pesquisa"},
    )
    assert proj_res.status_code == 201
    project_id = proj_res.json()["id"]

    sections = (
        await client.get(f"/api/v1/projects/{project_id}/sections", headers=headers_a)
    ).json()
    section_id = sections[0]["id"]

    # Usuario B nao consegue ver, editar, apagar ou ler recursos internos do projeto de A
    assert (await client.get(f"/api/v1/projects/{project_id}", headers=headers_b)).status_code == 404
    assert (
        await client.patch(
            f"/api/v1/projects/{project_id}",
            headers=headers_b,
            json={"title": "Tentativa de sequestro"},
        )
    ).status_code == 404
    assert (
        await client.get(f"/api/v1/projects/{project_id}/sections", headers=headers_b)
    ).status_code == 404
    assert (
        await client.patch(
            f"/api/v1/projects/{project_id}/sections/{section_id}",
            headers=headers_b,
            json={"title": "Invasao"},
        )
    ).status_code == 404
    assert (
        await client.get(f"/api/v1/projects/{project_id}/methodology", headers=headers_b)
    ).status_code == 404
    assert (
        await client.get(f"/api/v1/projects/{project_id}/notes", headers=headers_b)
    ).status_code == 404

    # Dashboard de B mostra 0 projetos
    dash_b = (await client.get("/api/v1/dashboard/summary", headers=headers_b)).json()
    assert dash_b["total_projects"] == 0
