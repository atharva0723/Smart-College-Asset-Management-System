from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Asset, Category, Department, Subcategory
from app.schemas.taxonomy import (
    CategoryCreate,
    CategoryUpdate,
    DepartmentCreate,
    DepartmentUpdate,
    SubcategoryCreate,
    SubcategoryUpdate,
)


def _commit(db: Session, conflict_message: str) -> None:
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail=conflict_message) from error


def _department(db: Session, department_id: int) -> Department:
    department = db.get(Department, department_id)
    if department is None:
        raise HTTPException(status_code=404, detail="Department not found.")
    return department


def _category(db: Session, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found.")
    return category


def _subcategory(db: Session, subcategory_id: int) -> Subcategory:
    subcategory = db.get(Subcategory, subcategory_id)
    if subcategory is None:
        raise HTTPException(status_code=404, detail="Subcategory not found.")
    return subcategory


def _name_conflict(
    db: Session,
    model: type[Department] | type[Category] | type[Subcategory],
    field_name: str,
    name: str,
    parent_field: str | None,
    parent_id: int | None,
    exclude_id: int | None = None,
) -> bool:
    field = getattr(model, field_name)
    statement = select(model.id).where(func.lower(field) == name.casefold())
    if parent_field:
        parent = getattr(model, parent_field)
        statement = statement.where(
            parent.is_(None) if parent_id is None else parent == parent_id
        )
    if exclude_id is not None:
        statement = statement.where(model.id != exclude_id)
    return db.scalar(statement.limit(1)) is not None


def list_departments(db: Session, include_inactive: bool = False) -> list[dict]:
    statement = select(Department).order_by(Department.department_name)
    if not include_inactive:
        statement = statement.where(Department.is_active.is_(True))
    departments = db.scalars(statement).all()
    counts = dict(
        db.execute(
            select(Asset.department_id, func.count())
            .where(Asset.is_active.is_(True))
            .group_by(Asset.department_id)
        ).all()
    )
    return [
        {
            "id": department.id,
            "department_name": department.department_name,
            "department_code": department.department_code,
            "is_active": department.is_active,
            "asset_count": counts.get(department.id, 0),
        }
        for department in departments
    ]


def create_department(db: Session, fields: DepartmentCreate) -> Department:
    if _name_conflict(db, Department, "department_name", fields.department_name, None, None):
        raise HTTPException(status_code=409, detail="Department name already exists.")
    if _name_conflict(db, Department, "department_code", fields.department_code, None, None):
        raise HTTPException(status_code=409, detail="Department code already exists.")
    department = Department(
        department_name=fields.department_name,
        department_code=fields.department_code,
        is_active=True,
    )
    db.add(department)
    _commit(db, "Department name or code already exists.")
    db.refresh(department)
    return department


def update_department(
    db: Session, department_id: int, fields: DepartmentUpdate
) -> Department:
    department = _department(db, department_id)
    if _name_conflict(
        db, Department, "department_name", fields.department_name, None, None, department_id
    ):
        raise HTTPException(status_code=409, detail="Department name already exists.")
    if _name_conflict(
        db, Department, "department_code", fields.department_code, None, None, department_id
    ):
        raise HTTPException(status_code=409, detail="Department code already exists.")
    old_name = department.department_name
    department.department_name = fields.department_name
    department.department_code = fields.department_code
    department.is_active = fields.is_active
    if old_name != fields.department_name:
        db.query(Asset).filter(Asset.department_id == department_id).update(
            {Asset.department: fields.department_name}, synchronize_session=False
        )
    _commit(db, "Department name or code already exists.")
    db.refresh(department)
    return department


def deactivate_department(db: Session, department_id: int) -> Department:
    department = _department(db, department_id)
    department.is_active = False
    _commit(db, "Unable to deactivate department.")
    return department


def list_categories(
    db: Session,
    department_id: int | None = None,
    search: str | None = None,
    include_inactive: bool = False,
) -> list[dict]:
    statement = (
        select(Category, Department.department_name)
        .outerjoin(Department, Category.department_id == Department.id)
        .order_by(Department.department_name, Category.category_name)
    )
    if department_id is not None:
        statement = statement.where(Category.department_id == department_id)
    if search:
        statement = statement.where(Category.category_name.ilike(f"%{search.strip()}%"))
    if not include_inactive:
        statement = statement.where(Category.is_active.is_(True))

    rows = db.execute(statement).all()
    category_ids = [category.id for category, _ in rows]
    asset_counts = {}
    subcategory_counts = {}
    if category_ids:
        asset_counts = dict(
            db.execute(
                select(Asset.category_id, func.count())
                .where(
                    Asset.category_id.in_(category_ids),
                    Asset.is_active.is_(True),
                )
                .group_by(Asset.category_id)
            ).all()
        )
        subcategory_counts = dict(
            db.execute(
                select(Asset.subcategory_id, func.count())
                .where(
                    Asset.subcategory_id.is_not(None),
                    Asset.is_active.is_(True),
                )
                .group_by(Asset.subcategory_id)
            ).all()
        )

    result = []
    for category, department_name in rows:
        subcategories = db.scalars(
            select(Subcategory)
            .where(Subcategory.category_id == category.id)
            .order_by(Subcategory.subcategory_name)
        ).all()
        if not include_inactive:
            subcategories = [item for item in subcategories if item.is_active]
        result.append(
            {
                "id": category.id,
                "department_id": category.department_id,
                "department_name": department_name,
                "category_name": category.category_name,
                "is_active": category.is_active,
                "asset_count": asset_counts.get(category.id, 0),
                "subcategories": [
                    {
                        "id": item.id,
                        "category_id": item.category_id,
                        "subcategory_name": item.subcategory_name,
                        "is_active": item.is_active,
                        "asset_count": subcategory_counts.get(item.id, 0),
                    }
                    for item in subcategories
                ],
            }
        )
    return result


def create_category(db: Session, fields: CategoryCreate) -> Category:
    department = _department(db, fields.department_id)
    if not department.is_active:
        raise HTTPException(status_code=422, detail="Select an active department.")
    if _name_conflict(
        db,
        Category,
        "category_name",
        fields.category_name,
        "department_id",
        fields.department_id,
    ):
        raise HTTPException(
            status_code=409, detail="This category already exists in the department."
        )
    category = Category(
        department_id=fields.department_id,
        category_name=fields.category_name,
        is_active=True,
    )
    db.add(category)
    _commit(db, "This category already exists in the department.")
    db.refresh(category)
    return category


def update_category(
    db: Session, category_id: int, fields: CategoryUpdate
) -> Category:
    category = _category(db, category_id)
    if fields.department_id is not None:
        department = _department(db, fields.department_id)
        if not department.is_active:
            raise HTTPException(status_code=422, detail="Select an active department.")
    if _name_conflict(
        db,
        Category,
        "category_name",
        fields.category_name,
        "department_id",
        fields.department_id,
        category_id,
    ):
        raise HTTPException(
            status_code=409, detail="This category already exists in the department."
        )
    conflicting_assets = db.scalar(
        select(func.count())
        .select_from(Asset)
        .where(
            Asset.category_id == category_id,
            Asset.department_id.is_not(None),
            Asset.department_id != fields.department_id,
        )
    )
    if fields.department_id is not None and conflicting_assets:
        raise HTTPException(
            status_code=409,
            detail="Move linked assets to this department before assigning the category.",
        )
    old_name = category.category_name
    category.department_id = fields.department_id
    category.category_name = fields.category_name
    category.is_active = fields.is_active
    if old_name != fields.category_name:
        db.query(Asset).filter(Asset.category_id == category_id).update(
            {Asset.category: fields.category_name}, synchronize_session=False
        )
    _commit(db, "This category already exists in the department.")
    db.refresh(category)
    return category


def deactivate_category(db: Session, category_id: int) -> Category:
    category = _category(db, category_id)
    category.is_active = False
    _commit(db, "Unable to deactivate category.")
    return category


def list_subcategories(
    db: Session, category_id: int, include_inactive: bool = False
) -> list[dict]:
    category = _category(db, category_id)
    statement = (
        select(Subcategory)
        .where(Subcategory.category_id == category.id)
        .order_by(Subcategory.subcategory_name)
    )
    if not include_inactive:
        statement = statement.where(Subcategory.is_active.is_(True))
    rows = db.scalars(statement).all()
    counts = dict(
        db.execute(
            select(Asset.subcategory_id, func.count())
            .where(
                Asset.subcategory_id.is_not(None),
                Asset.is_active.is_(True),
            )
            .group_by(Asset.subcategory_id)
        ).all()
    )
    return [
        {
            "id": item.id,
            "category_id": item.category_id,
            "subcategory_name": item.subcategory_name,
            "is_active": item.is_active,
            "asset_count": counts.get(item.id, 0),
        }
        for item in rows
    ]


def create_subcategory(db: Session, fields: SubcategoryCreate) -> Subcategory:
    category = _category(db, fields.category_id)
    if not category.is_active:
        raise HTTPException(status_code=422, detail="Select an active category.")
    if category.department_id is None:
        raise HTTPException(
            status_code=422,
            detail="Assign this category to a department before adding subcategories.",
        )
    if _name_conflict(
        db,
        Subcategory,
        "subcategory_name",
        fields.subcategory_name,
        "category_id",
        fields.category_id,
    ):
        raise HTTPException(
            status_code=409, detail="This subcategory already exists in the category."
        )
    subcategory = Subcategory(
        category_id=fields.category_id,
        subcategory_name=fields.subcategory_name,
        is_active=True,
    )
    db.add(subcategory)
    _commit(db, "This subcategory already exists in the category.")
    db.refresh(subcategory)
    return subcategory


def update_subcategory(
    db: Session, subcategory_id: int, fields: SubcategoryUpdate
) -> Subcategory:
    subcategory = _subcategory(db, subcategory_id)
    if _name_conflict(
        db,
        Subcategory,
        "subcategory_name",
        fields.subcategory_name,
        "category_id",
        subcategory.category_id,
        subcategory_id,
    ):
        raise HTTPException(
            status_code=409, detail="This subcategory already exists in the category."
        )
    old_name = subcategory.subcategory_name
    subcategory.subcategory_name = fields.subcategory_name
    subcategory.is_active = fields.is_active
    if old_name != fields.subcategory_name:
        db.query(Asset).filter(Asset.subcategory_id == subcategory_id).update(
            {Asset.subcategory: fields.subcategory_name}, synchronize_session=False
        )
    _commit(db, "This subcategory already exists in the category.")
    db.refresh(subcategory)
    return subcategory


def deactivate_subcategory(db: Session, subcategory_id: int) -> Subcategory:
    subcategory = _subcategory(db, subcategory_id)
    subcategory.is_active = False
    _commit(db, "Unable to deactivate subcategory.")
    return subcategory
