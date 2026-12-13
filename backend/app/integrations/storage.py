"""Object storage abstraction supporting local disk and S3-compatible backends."""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings


class ObjectStorage(Protocol):
    """Storage protocol so PostgreSQL never stores large binary blobs."""

    def put_bytes(self, *, key_prefix: str, filename: str, content: bytes) -> tuple[str, str]: ...

    def resolve_local_path(self, storage_key: str) -> Path | None: ...

    def delete(self, storage_key: str) -> None: ...


class LocalObjectStorage:
    """Safe local filesystem storage backend mirroring S3 key semantics."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir.resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def put_bytes(self, *, key_prefix: str, filename: str, content: bytes) -> tuple[str, str]:
        safe_name = Path(filename).name.replace(" ", "_")
        unique_key = f"{key_prefix.strip('/')}/{uuid.uuid4().hex}_{safe_name}"
        target_path = (self.base_dir / unique_key).resolve()
        if not str(target_path).startswith(str(self.base_dir)):
            raise ValueError("Invalid storage key path traversal attempt.")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(content)
        checksum = hashlib.sha256(content).hexdigest()
        return unique_key, checksum

    def resolve_local_path(self, storage_key: str) -> Path | None:
        target = (self.base_dir / storage_key).resolve()
        if not str(target).startswith(str(self.base_dir)) or not target.exists():
            return None
        return target

    def delete(self, storage_key: str) -> None:
        target = self.resolve_local_path(storage_key)
        if target and target.is_file():
            target.unlink(missing_ok=True)


def get_object_storage() -> ObjectStorage:
    """Return configured storage adapter (local disk in Prompt 01; S3-compatible ready)."""
    settings = get_settings()
    return LocalObjectStorage(settings.local_storage_path)
