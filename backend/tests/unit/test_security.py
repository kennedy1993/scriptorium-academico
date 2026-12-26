import uuid
from datetime import timedelta

import jwt
import pytest
from cryptography.fernet import Fernet

from app.core.encryption import SecretCipher
from app.core.logging import redact_sensitive
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    hash_token,
    verify_password,
)


def test_argon2_password_hash_and_verify() -> None:
    hashed = hash_password("SenhaForte123")
    assert hashed != "SenhaForte123"
    assert hashed.startswith("$argon2id$")
    assert verify_password("SenhaForte123", hashed) is True
    assert verify_password("SenhaErrada123", hashed) is False


def test_jwt_create_decode_and_expiration() -> None:
    user_id = uuid.uuid4()
    session_id = uuid.uuid4()
    token, expires_in = create_access_token(user_id, session_id)
    assert expires_in > 0

    payload = decode_access_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["sid"] == str(session_id)
    assert payload["type"] == "access"

    expired_token, _ = create_access_token(
        user_id, session_id, expires_delta=timedelta(seconds=-5)
    )
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(expired_token)


def test_secret_cipher_roundtrip_and_mask() -> None:
    key = Fernet.generate_key().decode("utf-8")
    cipher = SecretCipher(key=key)
    secret = "sk-proj-1234567890abcdef"
    encrypted = cipher.encrypt(secret)
    assert encrypted != secret
    assert cipher.decrypt(encrypted) == secret
    assert SecretCipher.mask_secret(secret) == "sk-p...cdef"
    assert SecretCipher.mask_secret("short") == "****"


def test_token_hash_is_deterministic_and_non_reversible() -> None:
    raw = "opaque-refresh-token-value"
    h1 = hash_token(raw)
    h2 = hash_token(raw)
    assert h1 == h2
    assert len(h1) == 64
    assert raw not in h1


def test_logging_redacts_sensitive_fields() -> None:
    payload = {
        "email": "pesquisador@uni.edu",
        "password": "my-secret-password",
        "nested": {"api_key": "sk-123", "title": "Tese"},
    }
    sanitized = redact_sensitive(payload)
    assert sanitized["email"] == "pesquisador@uni.edu"
    assert sanitized["password"] == "[REDACTED]"
    assert sanitized["nested"]["api_key"] == "[REDACTED]"
    assert sanitized["nested"]["title"] == "Tese"
