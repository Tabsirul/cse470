from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.models.user import User
from app.schemas.material import (
    Category,
    MaterialCourseResponse,
    MaterialDetailResponse,
    MaterialResponse,
    MaterialUpdateRequest,
)
from app.services import material_service

router = APIRouter(prefix="/api/materials", tags=["Study materials"])


@router.get("/courses", response_model=list[MaterialCourseResponse])
def list_courses(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return material_service.list_courses(db)


@router.get("", response_model=list[MaterialResponse])
def list_materials(
    course_id: int | None = Query(default=None),
    category: Category | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return material_service.list_materials(db, user, course_id, category)


@router.post("", response_model=MaterialDetailResponse, status_code=status.HTTP_201_CREATED)
def upload_material(
    title: str = Form(...),
    category: str = Form(...),
    course_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_role("student", "tutor")),
):
    data = material_service.read_upload(file)
    return material_service.create_material(
        db, user, title, category, course_id, file.filename, data
    )


@router.get("/{material_id}", response_model=MaterialDetailResponse)
def get_material(
    material_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return material_service.get_material(db, user, material_id)


@router.patch("/{material_id}", response_model=MaterialDetailResponse)
def update_material(
    material_id: int,
    data: MaterialUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return material_service.update_details(db, user, material_id, data.title, data.category)


@router.post(
    "/{material_id}/versions",
    response_model=MaterialDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_new_version(
    material_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = material_service.read_upload(file)
    return material_service.add_version(db, user, material_id, file.filename, data)


@router.delete("/{material_id}")
def delete_material(
    material_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return material_service.delete_material(db, user, material_id)


@router.get("/{material_id}/versions/{version_number}/file")
def version_file(
    material_id: int,
    version_number: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    path, file_type, file_name = material_service.version_file(db, material_id, version_number)
    # "inline" lets the browser preview instead of only downloading it
    return FileResponse(
        path, media_type=file_type, filename=file_name, content_disposition_type="inline"
    )