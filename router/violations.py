from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from auth import require_admin, require_login
from database.student_mutations import (
    create_student,
    delete_student,
    delete_student_violation,
    update_student,
)
from router.get_all_student import get_all_students, get_student_by_name
from database.get_student import get_student_by_id
from database.add import add_violation

router = APIRouter(
    prefix="/students",
    tags=["Students & Violations"],
    dependencies=[Depends(require_login)],
)


class ViolationCreate(BaseModel):
    violation_id: int | None = Field(default=None, gt=0)
    violations_id: int = Field(..., gt=0)
    violation_description: str | None = Field(default=None, max_length=250)
    penalty: str | None = Field(default=None, max_length=100)
    teacher_name: str | None = Field(default=None, max_length=100)
    violation_date: datetime | None = None


class StudentWrite(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    class_id: int = Field(..., gt=0)
    ssin: int | None = Field(default=None, ge=0, le=99999999999999)
    image_url: str | None = Field(default=None, max_length=200)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Student name cannot be blank")
        return normalized


@router.post("/", status_code=201, dependencies=[Depends(require_admin)])
def create_student_record(payload: StudentWrite):
    result = create_student(
        name=payload.name.strip(),
        class_id=payload.class_id,
        ssin=payload.ssin,
        image_url=payload.image_url,
    )
    if result.get("status") != "success":
        raise HTTPException(status_code=400, detail=result.get("message", "Could not add student"))
    return result


@router.get("/")
def read_students():
    result = get_all_students()
    if result.get("status") != "success":
        if result.get("message") == "No students found":
            return {"status": "success", "students": []}
        raise HTTPException(status_code=404, detail=result.get("message", "No students found"))
    return result


@router.put("/{student_id}", dependencies=[Depends(require_admin)])
def update_student_record(student_id: int, payload: StudentWrite):
    result = update_student(
        student_id=student_id,
        name=payload.name.strip(),
        class_id=payload.class_id,
        ssin=payload.ssin,
        image_url=payload.image_url,
    )
    if result.get("status") != "success":
        raise HTTPException(status_code=404, detail=result.get("message", "Student not found"))
    return result


@router.delete("/{student_id}", dependencies=[Depends(require_admin)])
def delete_student_record(student_id: int):
    if not delete_student(student_id):
        raise HTTPException(status_code=404, detail="Student not found")
    return {"status": "success"}


@router.get("/search")
def search_students(name: str):
    result = get_student_by_name(name)
    if result.get("status") != "success":
        if result.get("message") == "No matching students found":
            return {"status": "success", "students": []}
        raise HTTPException(status_code=404, detail=result.get("message", "No matching students found"))
    return result


@router.get("/{student_id}")
def read_student_details(student_id: int):
    result = get_student_by_id(student_id)
    if result.get("status") != "success":
        raise HTTPException(status_code=404, detail=result.get("message", "Student not found"))
    return result


@router.post("/{student_id}/violations", status_code=201)
def create_student_violation(student_id: int, payload: ViolationCreate):
    result = add_violation(
        violation_id=payload.violation_id,
        student_id=student_id,
        violations_id=payload.violations_id,
        violation_description=payload.violation_description,
        penalty=payload.penalty,
        teacher_name=payload.teacher_name,
        violation_date=payload.violation_date,
    )
    if result.get("status") != "success":
        raise HTTPException(status_code=400, detail=result.get("message", "Could not add violation"))
    return result


@router.delete("/{student_id}/violations/{violation_id}")
def delete_student_violation_record(student_id: int, violation_id: int):
    if not delete_student_violation(student_id, violation_id):
        raise HTTPException(status_code=404, detail="Violation not found")
    return {"status": "success"}