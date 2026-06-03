"""
MinIO storage service for file uploads and presigned URLs.
"""
from __future__ import annotations

import logging
from datetime import timedelta
from pathlib import Path

from minio import Minio
from minio.error import S3Error

from app.core.config import settings

logger = logging.getLogger(__name__)


class MinIOStorage:
    """
    MinIO object storage client.
    
    Handles file uploads, downloads, deletion, and presigned URL generation.
    Auto-creates bucket on first use.
    """
    
    def __init__(self):
        """Initialize MinIO client with settings."""
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ROOT_USER,
            secret_key=settings.MINIO_ROOT_PASSWORD,
            secure=settings.MINIO_SECURE,
        )
        self.bucket = settings.MINIO_BUCKET
        self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self) -> None:
        """Create bucket if it does not exist."""
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
                logger.info(f"Created MinIO bucket: {self.bucket}")
        except S3Error as e:
            logger.error(f"Failed to ensure bucket exists: {e}")
            raise
    
    def upload_file(self, local_path: str, object_name: str) -> str:
        """
        Upload a file to MinIO.
        
        Args:
            local_path: Path to local file
            object_name: Name/path in MinIO bucket (e.g., "statements/file123.pdf")
            
        Returns:
            Object name (path) in bucket
            
        Raises:
            FileNotFoundError: If local file does not exist
            S3Error: If MinIO operation fails
        """
        if not Path(local_path).exists():
            raise FileNotFoundError(f"File not found: {local_path}")
        
        try:
            file_size = Path(local_path).stat().st_size
            with open(local_path, "rb") as f:
                self.client.put_object(
                    self.bucket,
                    object_name,
                    f,
                    file_size,
                )
            logger.info(f"Uploaded file to MinIO: {object_name}")
            return object_name
        except S3Error as e:
            logger.error(f"Failed to upload file: {e}")
            raise
    
    def download_file(self, object_name: str, local_path: str) -> None:
        """
        Download a file from MinIO.
        
        Args:
            object_name: Name/path in MinIO bucket
            local_path: Local destination path
            
        Raises:
            S3Error: If MinIO operation fails
        """
        try:
            response = self.client.get_object(self.bucket, object_name)
            with open(local_path, "wb") as f:
                for data in response.stream(32 * 1024):
                    f.write(data)
            response.close()
            response.release_conn()
            logger.info(f"Downloaded file from MinIO: {object_name}")
        except S3Error as e:
            logger.error(f"Failed to download file: {e}")
            raise
    
    def delete_file(self, object_name: str) -> None:
        """
        Delete a file from MinIO.
        
        Args:
            object_name: Name/path in MinIO bucket
            
        Raises:
            S3Error: If MinIO operation fails
        """
        try:
            self.client.remove_object(self.bucket, object_name)
            logger.info(f"Deleted file from MinIO: {object_name}")
        except S3Error as e:
            logger.error(f"Failed to delete file: {e}")
            raise
    
    def get_presigned_url(self, object_name: str, expires_hours: int = 24) -> str:
        """
        Generate a presigned URL for temporary access to a file.
        
        Args:
            object_name: Name/path in MinIO bucket
            expires_hours: URL expiration time in hours (default 24)
            
        Returns:
            Presigned URL string
            
        Raises:
            S3Error: If MinIO operation fails
        """
        try:
            url = self.client.get_presigned_download_url(
                self.bucket,
                object_name,
                expires=timedelta(hours=expires_hours),
            )
            logger.info(f"Generated presigned URL for: {object_name}")
            return url
        except S3Error as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            raise


# Global instance
_storage_instance: MinIOStorage | None = None


def get_storage() -> MinIOStorage:
    """Lazy-initialize and return MinIO storage singleton."""
    global _storage_instance
    if _storage_instance is None:
        _storage_instance = MinIOStorage()
    return _storage_instance
