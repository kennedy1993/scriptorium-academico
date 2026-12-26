from abc import ABC, abstractmethod
import hashlib
from pathlib import Path
import uuid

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
    def delete(self, storage_key: str) -> None:
        raise NotImplementedError


def _build_safe_storage_key(namespace: str, extension: str) -> str:
    clean_ext = extension.lower().lstrip(".")
    if clean_ext not in {"pdf", "docx", "txt"}:
        raise BadRequestError("Extensao de arquivo nao permitida.")
    clean_ns = namespace.strip("/").replace("..", "")
    return f"{clean_ns}/{uuid.uuid4()}.{clean_ext}"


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
        sha256_hex = hashlib.sha256(content).hexdigest()
        storage_key = _build_safe_storage_key(namespace, extension)
        target = self._safe_resolve(storage_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        return storage_key, sha256_hex

    def read_bytes(self, storage_key: str) -> bytes:
        target = self._safe_resolve(storage_key)
        if not target.exists() or not target.is_file():
            raise NotFoundError("Arquivo fisico nao encontrado no armazenamento.")
        return target.read_bytes()

    def delete(self, storage_key: str) -> None:
        target = self._safe_resolve(storage_key)
        if target.exists() and target.is_file():
            target.unlink()


class AzureBlobStorageBackend(StorageBackend):
    """Persistencia em nuvem via Azure Blob Storage para Container Apps."""

    def __init__(self, connection_string: str, container_name: str) -> None:
        from azure.storage.blob import BlobServiceClient

        if not connection_string:
            raise ValueError("AZURE_STORAGE_CONNECTION_STRING obrigatoria para storage azure_blob.")
        self._service = BlobServiceClient.from_connection_string(connection_string)
        self._container = self._service.get_container_client(container_name)
        self._container_checked = False

    def _ensure_container(self) -> None:
        if not self._container_checked:
            if not self._container.exists():
                self._container.create_container()
            self._container_checked = True

    def save_bytes(
        self,
        *,
        namespace: str,
        extension: str,
        content: bytes,
    ) -> tuple[str, str]:
        self._ensure_container()
        sha256_hex = hashlib.sha256(content).hexdigest()
        storage_key = _build_safe_storage_key(namespace, extension)
        blob = self._container.get_blob_client(storage_key)
        blob.upload_blob(content, overwrite=True)
        return storage_key, sha256_hex

    def read_bytes(self, storage_key: str) -> bytes:
        from azure.core.exceptions import ResourceNotFoundError

        blob = self._container.get_blob_client(storage_key)
        try:
            return blob.download_blob().readall()
        except ResourceNotFoundError as exc:
            raise NotFoundError("Arquivo nao encontrado no Azure Blob Storage.") from exc

    def delete(self, storage_key: str) -> None:
        from azure.core.exceptions import ResourceNotFoundError

        blob = self._container.get_blob_client(storage_key)
        try:
            blob.delete_blob()
        except ResourceNotFoundError:
            pass


def get_storage_backend() -> StorageBackend:
    settings = get_settings()
    if settings.storage_backend == "azure_blob":
        return AzureBlobStorageBackend(
            connection_string=settings.azure_storage_connection_string,
            container_name=settings.azure_storage_container,
        )
    return LocalStorageBackend()
