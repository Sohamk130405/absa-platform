"""
Upload route — handles multipart file upload and triggers async processing.
"""
import os
import uuid
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.core.config import settings
from app.models.user import User
from app.models.investigation import Investigation
from app.models.statement import Statement, FileType
from sqlalchemy import select

router = APIRouter()


def detect_file_type(filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower()
    mapping = {
        "pdf": FileType.PDF,
        "png": FileType.IMAGE, "jpg": FileType.IMAGE, "jpeg": FileType.IMAGE, "tiff": FileType.IMAGE,
        "csv": FileType.CSV,
        "xlsx": FileType.EXCEL, "xls": FileType.EXCEL,
    }
    return mapping.get(ext, FileType.PDF)


@router.post("")
async def upload_statement(
    investigation_id: UUID = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    # Validate investigation ownership
    result = await db.execute(
        select(Investigation).where(
            Investigation.id == investigation_id,
            Investigation.user_id == current_user.id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Investigation not found")

    # Validate file type
    ext = file.filename.rsplit(".", 1)[-1].lower() if file.filename else ""
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File type .{ext} not supported")

    # Save file
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    stored_name = f"{uuid.uuid4()}.{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, stored_name)
    content = await file.read()

    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large")

    with open(file_path, "wb") as f:
        f.write(content)

    # Create statement record
    statement = Statement(
        investigation_id=investigation_id,
        filename=stored_name,
        original_filename=file.filename or stored_name,
        file_type=detect_file_type(file.filename or ""),
        file_path=file_path,
        file_size_bytes=len(content),
    )
    db.add(statement)
    await db.flush()
    await db.refresh(statement)

    # TODO: Trigger Celery task: process_upload.delay(str(statement.id))

    return {
        "statement_id": str(statement.id),
        "filename": file.filename,
        "status": "uploaded",
        "message": "File uploaded successfully. Processing will begin shortly.",
    }
