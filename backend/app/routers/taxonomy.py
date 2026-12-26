from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.controllers import auth_controller
from app.database import get_db
from app.models import Department, Subcategory
from app.schemas.taxonomy import (
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
    SubcategoryCreate,
    SubcategoryRead,
    SubcategoryUpdate,
)
from app.services import taxonomy_service

router = APIRouter(
    prefix="/api",
    tags=["department and category management"],
    dependencies=[Depends(auth_controller.require_admin)],
)


@router.get("/departments", response_model=list[DepartmentRead])
def list_departments(
    include_inactive: bool = False, db: Session = Depends(get_db)
) -> list[dict]:
    return taxonomy_service.list_departments(db, include_inactive)


@router.post(
    "/departments",
    response_model=DepartmentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_department(
    fields: DepartmentCreate, db: Session = Depends(get_db)
) -> Department:
    return taxonomy_service.create_department(db, fields)


@router.put("/departments/{department_id}", response_model=DepartmentRead)
def update_department(
    department_id: int,
    fields: DepartmentUpdate,
    db: Session = Depends(get_db),
) -> Department:
    return taxonomy_service.update_department(db, department_id, fields)


@router.delete("/departments/{department_id}", response_model=DepartmentRead)
def deactivate_department(
    department_id: int, db: Session = Depends(get_db)
) -> Department:
    return taxonomy_service.deactivate_department(db, department_id)


@router.get("/categories", response_model=list[CategoryRead])
def list_categories(
    department_id: int | None = Query(default=None, gt=0),
    search: str | None = Query(default=None, max_length=120),
    include_inactive: bool = False,
    db: Session = Depends(get_db),
) -> list[dict]:
    return taxonomy_service.list_categories(
        db, department_id, search, include_inactive
    )


@router.post(
    "/categories",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    fields: CategoryCreate, db: Session = Depends(get_db)
) -> dict:
    category = taxonomy_service.create_category(db, fields)
    rows = taxonomy_service.list_categories(db, include_inactive=True)
    return next(row for row in rows if row["id"] == category.id)


@router.put("/categories/{category_id}", response_model=CategoryRead)
def update_category(
    category_id: int, fields: CategoryUpdate, db: Session = Depends(get_db)
) -> dict:
    category = taxonomy_service.update_category(db, category_id, fields)
    rows = taxonomy_service.list_categories(db, include_inactive=True)
    return next(row for row in rows if row["id"] == category.id)


@router.delete("/categories/{category_id}", response_model=CategoryRead)
def deactivate_category(category_id: int, db: Session = Depends(get_db)) -> dict:
    category = taxonomy_service.deactivate_category(db, category_id)
    rows = taxonomy_service.list_categories(db, include_inactive=True)
    return next(row for row in rows if row["id"] == category.id)


@router.get("/subcategories", response_model=list[SubcategoryRead])
def list_subcategories(
    category_id: int = Query(gt=0),
    include_inactive: bool = False,
    db: Session = Depends(get_db),
) -> list[dict]:
    return taxonomy_service.list_subcategories(db, category_id, include_inactive)


@router.post(
    "/subcategories",
    response_model=SubcategoryRead,
    status_code=status.HTTP_201_CREATED,
)
def create_subcategory(
    fields: SubcategoryCreate, db: Session = Depends(get_db)
) -> Subcategory:
    return taxonomy_service.create_subcategory(db, fields)


@router.put("/subcategories/{subcategory_id}", response_model=SubcategoryRead)
def update_subcategory(
    subcategory_id: int,
    fields: SubcategoryUpdate,
    db: Session = Depends(get_db),
) -> Subcategory:
    return taxonomy_service.update_subcategory(db, subcategory_id, fields)


@router.delete("/subcategories/{subcategory_id}", response_model=SubcategoryRead)
def deactivate_subcategory(
    subcategory_id: int, db: Session = Depends(get_db)
) -> Subcategory:
    return taxonomy_service.deactivate_subcategory(db, subcategory_id)
