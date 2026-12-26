from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


class SecretCipher:
    """Cifragem simetrica para proteger chaves de API de provedores de IA em repouso."""

    def __init__(self, key: str | None = None) -> None:
        raw_key = key or get_settings().encryption_key
        self._fernet = Fernet(raw_key.encode("utf-8"))

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")

    def decrypt(self, ciphertext: str) -> str:
        try:
            return self._fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Nao foi possivel decifrar o segredo armazenado.") from exc

    @staticmethod
    def mask_secret(secret: str) -> str:
        if len(secret) <= 8:
            return "****"
        return f"{secret[:4]}...{secret[-4:]}"
