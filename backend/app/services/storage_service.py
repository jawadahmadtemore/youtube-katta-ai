"""Storage abstraction: local filesystem by default, S3/R2 when configured."""
import os, shutil
from pathlib import Path
from ..core.config import settings

class StorageService:
    def __init__(self, backend: str | None = None, local_path: str | None = None):
        self.backend = backend or settings.storage_backend
        self.local_path = Path(local_path or settings.storage_local_path)
        self.local_path.mkdir(parents=True, exist_ok=True)
        if self.backend == "s3" and not settings.s3_bucket:
            raise ValueError("S3 storage selected but S3_BUCKET is not set")
    def _s3_client(self):
        import boto3
        return boto3.client("s3", endpoint_url=settings.s3_endpoint_url or None,
            aws_access_key_id=settings.s3_access_key_id or None,
            aws_secret_access_key=settings.s3_secret_access_key or None,
            region_name=settings.s3_region)
    def save_file(self, src_path: str, key: str) -> str:
        if self.backend == "s3":
            self._s3_client().upload_file(src_path, settings.s3_bucket, key)
            return f"s3://{settings.s3_bucket}/{key}"
        dest = self.local_path / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src_path, dest)
        return str(dest)
    def save_bytes(self, data: bytes, key: str) -> str:
        if self.backend == "s3":
            self._s3_client().put_object(Bucket=settings.s3_bucket, Key=key, Body=data)
            return f"s3://{settings.s3_bucket}/{key}"
        dest = self.local_path / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return str(dest)
    def get_url(self, key: str) -> str:
        if key.startswith(("s3://", "http")):
            return key
        return str(self.local_path / key)
    def delete(self, key: str) -> None:
        if self.backend == "s3":
            self._s3_client().delete_object(Bucket=settings.s3_bucket, Key=key)
        else:
            p = Path(key)
            if p.exists(): p.unlink()
