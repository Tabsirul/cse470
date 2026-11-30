from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

Category = Literal["practice_exam", "lecture_summary", "handwritten_notes"]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=150)]


class MaterialUpdateRequest(BaseModel):
    title: Title
    category: Category


class MaterialCourseResponse(BaseModel):
    id: int
    code: str
    title: str


class VersionResponse(BaseModel):
    version_number: int
    file_name: str
    file_type: str
    file_size: int
    uploaded_by_name: str | None
    uploaded_at: datetime


class MaterialResponse(BaseModel):
    id: int
    title: str
    category: str
    course_id: int
    course_code: str
    course_title: str
    uploader_id: int
    uploader_name: str
    current_version: int  # the newest version number
    file_name: str  # file name of the newest version
    file_type: str  # file type of the newest version
    uploaded_at: datetime
    updated_at: datetime
    can_manage: bool  # True if the person asking may edit or delete it


class MaterialDetailResponse(MaterialResponse):
    versions: list[VersionResponse]  # newest first