"""
Upload route — handles multipart file upload and triggers async processing.
"""
import os
import uuid
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.core.config import settings
from app.models.user import User
from app.models.investigation import Investigation, InvestigationStatus
from app.models.statement import Statement, FileType
from app.workers.celery_app import celery_app
from app.workers.tasks.process_upload import process_upload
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


class UploadResponse(BaseModel):
    statement_id: str
    task_id: str
    filename: str
    status: str
    message: str


class UploadStatusResponse(BaseModel):
    task_id: str
    state: str
    step: Optional[str] = None
    statement_id: Optional[str] = None
    error: Optional[str] = None


@router.post("", response_model=UploadResponse)
async def upload_statement(
    investigation_id: UUID = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Upload a bank statement file for processing.
    
    Supports: PDF, images (PNG/JPG/TIFF), CSV, Excel
    Triggers async pipeline: format detection → parsing → normalization → fraud detection → ML analysis
    
    Returns:
        - statement_id: Database record ID
        - task_id: Celery task ID for polling progress
        - status: "uploaded" (processing in progress)
    """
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

    # Update investigation status
    inv = await db.execute(select(Investigation).where(Investigation.id == investigation_id))
    investigation = inv.scalar_one()
    investigation.status = InvestigationStatus.PROCESSING
    await db.flush()

    # Trigger Celery task
    task = process_upload.delay(str(statement.id))

    await db.commit()

    return UploadResponse(
        statement_id=str(statement.id),
        task_id=task.id,
        filename=file.filename or stored_name,
        status="uploaded",
        message="File uploaded successfully. Processing has begun.",
    )


@router.get("/{task_id}/status", response_model=UploadStatusResponse)
async def get_upload_status(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Poll the status of a file processing task.
    
    Args:
        task_id: Celery task ID returned from upload endpoint
        
    Returns:
        - state: PENDING | PROGRESS | SUCCESS | FAILURE
        - step: Current processing step (if state == PROGRESS)
        - statement_id: Associated statement ID (on success)
        - error: Error message (if state == FAILURE)
    """
    result = celery_app.AsyncResult(task_id)
    
    response: dict = {
        "task_id": task_id,
        "state": result.state,
    }
    
    if result.state == "PROGRESS":
        meta = result.info or {}
        response["step"] = meta.get("step")
    elif result.state == "SUCCESS":
        meta = result.result or {}
        response["statement_id"] = meta.get("statement_id")
    elif result.state == "FAILURE":
        response["error"] = str(result.info)
    
    return UploadStatusResponse(**response)
