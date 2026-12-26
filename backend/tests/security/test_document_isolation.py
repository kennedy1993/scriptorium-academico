import fitz
import pytest
from httpx import AsyncClient


def _tiny_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Documento sigiloso de pesquisa inedita.")
    raw = doc.tobytes()
    doc.close()
    return raw


@pytest.mark.asyncio
async def test_document_download_and_notes_isolated_between_users(
    client: AsyncClient,
) -> None:
    reg_a = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Autora A", "email": "autoraa@uni.br", "password": "Password123"},
    )
    headers_a = {"Authorization": f"Bearer {reg_a.json()['token']['access_token']}"}

    reg_b = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Usuario B", "email": "usuariob@uni.br", "password": "Password123"},
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['token']['access_token']}"}

    proj_id = (
        await client.post("/api/v1/projects", headers=headers_a, json={"title": "Dados Restritos"})
    ).json()["id"]

    # Upload malicioso rejeitado com 400
    bad_up = await client.post(
        f"/api/v1/projects/{proj_id}/documents",
        headers=headers_a,
        files={"file": ("fake.pdf", b"<html>not pdf</html>", "application/pdf")},
    )
    assert bad_up.status_code == 400

    # Upload valido pela Autora A
    ok_up = await client.post(
        f"/api/v1/projects/{proj_id}/documents",
        headers=headers_a,
        files={"file": ("sigiloso.pdf", _tiny_pdf(), "application/pdf")},
    )
    assert ok_up.status_code == 201
    doc_id = ok_up.json()["id"]

    # Usuario B bloqueado em todas as rotas do arquivo/documento/fichamentos/referencias
    assert (
        await client.get(f"/api/v1/projects/{proj_id}/documents/{doc_id}/file", headers=headers_b)
    ).status_code == 404
    assert (
        await client.get(f"/api/v1/projects/{proj_id}/documents/{doc_id}/chunks", headers=headers_b)
    ).status_code == 404
    assert (
        await client.get(f"/api/v1/projects/{proj_id}/literature-notes", headers=headers_b)
    ).status_code == 404
    assert (
        await client.get(f"/api/v1/projects/{proj_id}/references", headers=headers_b)
    ).status_code == 404
