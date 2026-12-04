from fastapi import APIRouter, Depends

from auth import require_login
from database.lookups import get_classes, get_violation_types

router = APIRouter(
    tags=["School lookups"],
    dependencies=[Depends(require_login)],
)


@router.get("/classes")
def read_classes():
    return get_classes()


@router.get("/violation-types")
def read_violation_types():
    return get_violation_types()
