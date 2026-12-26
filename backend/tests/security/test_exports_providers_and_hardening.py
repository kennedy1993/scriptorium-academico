import pytest
from httpx import AsyncClient

from app.core.config import Settings
from app.core.exceptions import RateLimitError
from app.core.rate_limit import InMemoryRateLimiter
from app.document_processing.exporters.pdf_exporter import build_pdf_html
from app.document_processing.exporters.template import ExportTemplateConfig
from app.models.project import AcademicProject
from app.models.user import User


@pytest.mark.asyncio
async def test_exports_and_ai_providers_are_strictly_isolated(client: AsyncClient) -> None:
    reg_a = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Pesquisadora A", "email": "sec_a@uni.br", "password": "Password123"},
    )
    headers_a = {"Authorization": f"Bearer {reg_a.json()['token']['access_token']}"}

    reg_b = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Pesquisador B", "email": "sec_b@uni.br", "password": "Password123"},
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['token']['access_token']}"}

    # A cria provedor de IA e projeto com exportacao DOCX
    prov_id = (
        await client.post(
            "/api/v1/ai/providers",
            headers=headers_a,
            json={
                "name": "Privado A",
                "provider_type": "OPENAI",
                "model_name": "gpt-4o-mini",
                "api_key": "sk-private-a-123456",
            },
        )
    ).json()["id"]

    proj_id = (
        await client.post(
            "/api/v1/projects",
            headers=headers_a,
            json={"title": "Manuscrito Confidencial A"},
        )
    ).json()["id"]

    exp_res = await client.post(
        f"/api/v1/projects/{proj_id}/exports",
        headers=headers_a,
        json={"export_format": "DOCX"},
    )
    assert exp_res.status_code == 201
    export_id = exp_res.json()["id"]

    # Usuario B nao consegue acessar, baixar ou apagar exportacao de A
    assert (
        await client.get(f"/api/v1/projects/{proj_id}/exports", headers=headers_b)
    ).status_code == 404
    assert (
        await client.get(
            f"/api/v1/projects/{proj_id}/exports/{export_id}/download",
            headers=headers_b,
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"/api/v1/projects/{proj_id}/exports/{export_id}",
            headers=headers_b,
        )
    ).status_code == 404

    # Usuario B nao consegue alterar ou apagar provedor de IA de A
    assert (
        await client.patch(
            f"/api/v1/ai/providers/{prov_id}",
            headers=headers_b,
            json={"name": "Sequestrado"},
        )
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/ai/providers/{prov_id}", headers=headers_b)
    ).status_code == 404


def test_pdf_html_escapes_script_injection() -> None:
    proj = AcademicProject(
        title='<script>alert("xss")</script> Titulo Seguro',
        work_type="TCC",
        institution='<img src=x onerror="alert(1)">',
    )
    user = User(email="a@b.com", password_hash="x", full_name="<b>Autor</b>")
    rendered = build_pdf_html(
        project=proj,
        author=user,
        ordered_sections=[],
        formatted_references=[],
        template=ExportTemplateConfig(),
    )
    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered
    assert 'onerror="alert(1)"' not in rendered


def test_rate_limiter_enforces_window_threshold() -> None:
    limiter = InMemoryRateLimiter()
    for _ in range(3):
        limiter.check("ip:login", max_requests=3, window_seconds=60)
    with pytest.raises(RateLimitError):
        limiter.check("ip:login", max_requests=3, window_seconds=60)


def test_production_readiness_rejects_default_secrets() -> None:
    insecure = Settings(
        environment="production",
        jwt_secret_key="CHANGE_ME_123456789012345678901234567890",
        encryption_key="MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=",
        cookie_secure=True,
    )
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        insecure.validate_production_readiness()
