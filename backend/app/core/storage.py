import hashlib
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import BadRequestError, NotFoundError


class StorageBackend(ABC):
    @abstractmethod
    def save_bytes(
        self,
        *,
        namespace: str,
        extension: str,
        content: bytes,
    ) -> tuple[str, str]:
        """Salva bytes e retorna (storage_key, sha256_hex)."""
        raise NotImplementedError

    @abstractmethod
    def read_bytes(self, storage_key: str) -> bytes:
        raise NotImplementedError

    @abstractmethod
    def resolve_path(self, storage_key: str) -> Path:
        raise NotImplementedError

    @abstractmethod
    def delete(self, storage_key: str) -> None:
        raise NotImplementedError


class LocalStorageBackend(StorageBackend):
    def __init__(self, base_dir: str | None = None) -> None:
        settings = get_settings()
        self.base_path = Path(base_dir or settings.storage_dir).resolve()
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _safe_resolve(self, storage_key: str) -> Path:
        candidate = (self.base_path / storage_key).resolve()
        if not str(candidate).startswith(str(self.base_path)):
            raise BadRequestError("Caminho de armazenamento invalido.")
        return candidate

    def save_bytes(
        self,
        *,
        namespace: str,
        extension: str,
        content: bytes,
    ) -> tuple[str, str]:
        clean_ext = extension.lower().lstrip(".")
        if clean_ext not in {"pdf", "docx", "txt"}:
            raise BadRequestError("Extensao de arquivo nao permitida.")

        sha256_hex = hashlib.sha256(content).hexdigest()
        storage_key = f"{namespace}/{uuid.uuid4()}.{clean_ext}"
        target = self._safe_resolve(storage_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        return storage_key, sha256_hex

    def resolve_path(self, storage_key: str) -> Path:
        target = self._safe_resolve(storage_key)
        if not target.exists() or not target.is_file():
            raise NotFoundError("Arquivo fisico nao encontrado no armazenamento.")
        return target

    def read_bytes(self, storage_key: str) -> bytes:
        return self.resolve_path(storage_key).read_bytes()

    def delete(self, storage_key: str) -> None:
        target = self._safe_resolve(storage_key)
        if target.exists() and target.is_file():
            target.unlink()


def get_storage_backend() -> StorageBackend:
    return LocalStorageBackend()
