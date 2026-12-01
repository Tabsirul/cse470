"""F3: study material storage and versioning."""

import uuid
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.course import Course
from app.models.material import Material, MaterialVersion
from app.models.user import User
from app.services import material_rules as rules
from app.services.errors import NotFoundError

# backend/uploads -- this file is backend/app/services/material_service.py
UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads"
MATERIALS_FOLDER = "materials"


#  files on disk 

def read_upload(upload: UploadFile) -> bytes:
    # read one byte more than allowed, so we can tell when a file is too big
    return upload.file.read(rules.MAX_FILE_SIZE + 1)


def _save_file(file_name: str, data: bytes) -> str:
    """Save under a random name (so two 'notes.pdf' never clash) and return the saved path."""
    folder = UPLOAD_ROOT / MATERIALS_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    saved_name = f"{uuid.uuid4().hex}{rules.file_extension(file_name)}"
    (folder / saved_name).write_bytes(data)
    return f"{MATERIALS_FOLDER}/{saved_name}"


def _delete_file(file_path: str) -> None:
    (UPLOAD_ROOT / file_path).unlink(missing_ok=True)


# checks 

def _bad_request(problem: str | None) -> None:
    if problem is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=problem)


def _find_material(db: Session, material_id: int, lock: bool = False) -> Material:
    query = select(Material).where(Material.id == material_id)
    if lock:
        # lock the row, so two uploads at once cannot both become the same version
        query = query.with_for_update()
    material = db.scalar(query)
    if material is None:
        raise NotFoundError("Material not found")
    return material


def _check_can_manage(user: User, material: Material) -> None:
    if not rules.can_manage(user.role, user.id, material.uploader_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the uploader or an admin can change this material",
        )


# turning rows into answers

def _summary(material: Material, course: Course, uploader: User, user: User) -> dict:
    newest = material.versions[-1]
    return {
        "id": material.id,
        "title": material.title,
        "category": material.category,
        "course_id": course.id,
        "course_code": course.code,
        "course_title": course.title,
        "uploader_id": uploader.id,
        "uploader_name": uploader.name,
        "current_version": newest.version_number,
        "file_name": newest.file_name,
        "file_type": newest.file_type,
        "uploaded_at": material.uploaded_at,
        "updated_at": material.updated_at,
        "can_manage": rules.can_manage(user.role, user.id, material.uploader_id),
    }


# reading 

def list_courses(db: Session) -> list[dict]:
    courses = db.scalars(select(Course).order_by(Course.code)).all()
    return [{"id": c.id, "code": c.code, "title": c.title} for c in courses]


def list_materials(
    db: Session, user: User, course_id: int | None = None, category: str | None = None
) -> list[dict]:
    query = (
        select(Material, Course, User)
        .join(Course, Course.id == Material.course_id)
        .join(User, User.id == Material.uploader_id)
        .options(selectinload(Material.versions))
        .order_by(Material.updated_at.desc(), Material.id.desc())
    )
    if course_id is not None:
        query = query.where(Material.course_id == course_id)
    if category is not None:
        query = query.where(Material.category == category)
    rows = db.execute(query).all()
    return [_summary(material, course, uploader, user) for material, course, uploader in rows]


def get_material(db: Session, user: User, material_id: int) -> dict:
    material = _find_material(db, material_id)
    course = db.get(Course, material.course_id)
    uploader = db.get(User, material.uploader_id)

    names = dict(
        db.execute(
            select(User.id, User.name).where(
                User.id.in_({v.uploaded_by_id for v in material.versions if v.uploaded_by_id})
            )
        ).all()
    )
    detail = _summary(material, course, uploader, user)
    detail["versions"] = [
        {
            "version_number": v.version_number,
            "file_name": v.file_name,
            "file_type": v.file_type,
            "file_size": v.file_size,
            "uploaded_by_name": names.get(v.uploaded_by_id),
            "uploaded_at": v.uploaded_at,
        }
        for v in reversed(material.versions)  # newest first
    ]
    return detail


def version_file(db: Session, material_id: int, version_number: int) -> tuple[Path, str, str]:
    """Where one version's file is on disk, plus its type and original name."""
    version = db.scalar(
        select(MaterialVersion).where(
            MaterialVersion.material_id == material_id,
            MaterialVersion.version_number == version_number,
        )
    )
    if version is None:
        raise NotFoundError("Version not found")
    path = UPLOAD_ROOT / version.file_path
    if not path.is_file():
        raise NotFoundError("The file for this version is missing on the server")
    return path, version.file_type, version.file_name


# changing

def create_material(
    db: Session, user: User, title: str, category: str, course_id: int, file_name: str, data: bytes
) -> dict:
    _bad_request(rules.title_problem(title))
    _bad_request(rules.category_problem(category))
    if db.get(Course, course_id) is None:
        raise NotFoundError("Course not found")
    _bad_request(rules.file_problem(file_name, data))

    file_path = _save_file(file_name, data)
    try:
        material = Material(
            title=title.strip(), category=category, course_id=course_id, uploader_id=user.id
        )
        material.versions.append(
            MaterialVersion(
                version_number=1,
                file_name=file_name,
                file_path=file_path,
                file_type=rules.file_type_for(file_name),
                file_size=len(data),
                uploaded_by_id=user.id,
            )
        )
        db.add(material)
        db.commit()
    except Exception:
        db.rollback()
        _delete_file(file_path)  # do not leave a file behind with no database row
        raise
    return get_material(db, user, material.id)


def update_details(db: Session, user: User, material_id: int, title: str, category: str) -> dict:
    material = _find_material(db, material_id)
    _check_can_manage(user, material)
    material.title = title
    material.category = category
    db.commit()
    return get_material(db, user, material_id)


def add_version(db: Session, user: User, material_id: int, file_name: str, data: bytes) -> dict:
    material = _find_material(db, material_id, lock=True)
    _check_can_manage(user, material)
    _bad_request(rules.file_problem(file_name, data))

    number = rules.next_version_number([v.version_number for v in material.versions])
    file_path = _save_file(file_name, data)
    try:
        material.versions.append(
            MaterialVersion(
                version_number=number,
                file_name=file_name,
                file_path=file_path,
                file_type=rules.file_type_for(file_name),
                file_size=len(data),
                uploaded_by_id=user.id,
            )
        )
        material.updated_at = datetime.now()
        db.commit()
    except Exception:
        db.rollback()
        _delete_file(file_path)
        raise
    return get_material(db, user, material_id)


def delete_material(db: Session, user: User, material_id: int) -> dict:
    material = _find_material(db, material_id)
    _check_can_manage(user, material)
    file_paths = [v.file_path for v in material.versions]
    db.delete(material)  # its versions are deleted with it
    db.commit()
    for file_path in file_paths:
        _delete_file(file_path)
    return {"deleted": material_id}