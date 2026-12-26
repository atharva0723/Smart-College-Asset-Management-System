from datetime import datetime, timezone
from io import BytesIO
from math import ceil
from uuid import uuid4

import qrcode
from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Asset, Category, Department, Subcategory
from app.schemas.asset import AssetCreate, AssetUpdate


def _asset_filters(
    *,
    department_id: int | None = None,
    category_id: int | None = None,
    subcategory_id: int | None = None,
    category: str | None = None,
    subcategory: str | None = None,
    search: str | None = None,
    building: str | None = None,
    room: str | None = None,
    condition_status: str | None = None,
    include_inactive: bool = False,
    include_private_search: bool = False,
) -> list:
    filters = []
    if not include_inactive:
        filters.append(Asset.is_active.is_(True))
    if department_id is not None:
        filters.append(Asset.department_id == department_id)
    if category_id is not None:
        filters.append(Asset.category_id == category_id)
    if subcategory_id is not None:
        filters.append(Asset.subcategory_id == subcategory_id)
    if category:
        filters.append(Asset.category == category)
    if subcategory:
        filters.append(Asset.subcategory == subcategory)
    if building:
        filters.append(Asset.building == building)
    if room:
        filters.append(Asset.room == room)
    if condition_status:
        filters.append(Asset.condition_status == condition_status)
    if search and search.strip():
        term = f"%{search.strip()}%"
        search_fields = [
            Asset.asset_code,
            Asset.asset_name,
            Asset.department,
            Asset.category,
            Asset.subcategory,
            Asset.building,
            Asset.room,
        ]
        if include_private_search:
            search_fields.append(Asset.responsible_person)
        filters.append(or_(*(field.ilike(term) for field in search_fields)))
    return filters


def list_assets(
    db: Session,
    *,
    department_id: int | None = None,
    category_id: int | None = None,
    subcategory_id: int | None = None,
    category: str | None = None,
    subcategory: str | None = None,
    search: str | None = None,
    building: str | None = None,
    room: str | None = None,
    condition_status: str | None = None,
    include_inactive: bool = False,
) -> list[Asset]:
    filters = _asset_filters(
        department_id=department_id,
        category_id=category_id,
        subcategory_id=subcategory_id,
        category=category,
        subcategory=subcategory,
        search=search,
        building=building,
        room=room,
        condition_status=condition_status,
        include_inactive=include_inactive,
    )
    statement = select(Asset).where(*filters).order_by(Asset.id.desc())
    return list(db.scalars(statement).all())


def list_admin_assets(
    db: Session,
    *,
    department_id: int | None = None,
    category_id: int | None = None,
    subcategory_id: int | None = None,
    search: str | None = None,
    building: str | None = None,
    room: str | None = None,
    condition_status: str | None = None,
    include_inactive: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    filters = _asset_filters(
        department_id=department_id,
        category_id=category_id,
        subcategory_id=subcategory_id,
        search=search,
        building=building,
        room=room,
        condition_status=condition_status,
        include_inactive=include_inactive,
        include_private_search=True,
    )
    total = db.scalar(select(func.count()).select_from(Asset).where(*filters)) or 0
    items = db.scalars(
        select(Asset)
        .where(*filters)
        .order_by(Asset.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": list(items),
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, ceil(total / page_size)),
    }


def get_asset(
    db: Session, asset_id: int, *, include_inactive: bool = False
) -> Asset:
    asset = db.get(Asset, asset_id)
    if asset is None or (not include_inactive and not asset.is_active):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found."
        )
    return asset


def asset_qr_code(asset_id: int) -> bytes:
    asset_url = f"{get_settings().public_app_url.rstrip('/')}/assets/{asset_id}"
    image = qrcode.make(asset_url)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _resolve_taxonomy(
    db: Session, fields: AssetCreate | AssetUpdate
) -> tuple[Department, Category, Subcategory]:
    department = db.get(Department, fields.department_id)
    category = db.get(Category, fields.category_id)
    subcategory = db.get(Subcategory, fields.subcategory_id)
    if department is None or not department.is_active:
        raise HTTPException(status_code=422, detail="Select an active department.")
    if category is None or not category.is_active:
        raise HTTPException(status_code=422, detail="Select an active category.")
    if category.department_id != department.id:
        raise HTTPException(
            status_code=422,
            detail="The selected category does not belong to this department.",
        )
    if subcategory is None or not subcategory.is_active:
        raise HTTPException(status_code=422, detail="Select an active subcategory.")
    if subcategory.category_id != category.id:
        raise HTTPException(
            status_code=422,
            detail="The selected subcategory does not belong to this category.",
        )
    return department, category, subcategory


def _apply_fields(
    asset: Asset,
    fields: AssetCreate | AssetUpdate,
    department: Department,
    category: Category,
    subcategory: Subcategory,
) -> None:
    values = fields.model_dump()
    for key in ("department_id", "category_id", "subcategory_id"):
        values.pop(key)
    purchase_date = values.pop("purchase_date")
    for key, value in values.items():
        setattr(asset, key, value)
    asset.purchase_date = purchase_date.isoformat() if purchase_date else ""
    asset.department_id = department.id
    asset.department = department.department_name
    asset.category_id = category.id
    asset.category = category.category_name
    asset.subcategory_id = subcategory.id
    asset.subcategory = subcategory.subcategory_name
    asset.updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_asset(db: Session, fields: AssetCreate) -> Asset:
    department, category, subcategory = _resolve_taxonomy(db, fields)
    asset = Asset(asset_code=f"PENDING-{uuid4().hex}", asset_name=fields.asset_name)
    _apply_fields(asset, fields, department, category, subcategory)
    db.add(asset)
    db.flush()
    asset.asset_code = f"ASSET-{asset.id:04d}"
    db.commit()
    db.refresh(asset)
    return asset


def update_asset(db: Session, asset_id: int, fields: AssetUpdate) -> Asset:
    asset = get_asset(db, asset_id, include_inactive=True)
    department, category, subcategory = _resolve_taxonomy(db, fields)
    _apply_fields(asset, fields, department, category, subcategory)
    db.commit()
    db.refresh(asset)
    return asset


def deactivate_asset(db: Session, asset_id: int) -> None:
    asset = get_asset(db, asset_id, include_inactive=True)
    asset.is_active = False
    asset.updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db.commit()


def dashboard_summary(db: Session) -> dict:
    category_counts = db.execute(
        select(Asset.category, func.count())
        .where(
            Asset.is_active.is_(True),
            Asset.category.is_not(None),
            Asset.category != "",
        )
        .group_by(Asset.category)
        .order_by(Asset.category)
    ).all()
    return {
        "total_assets": db.scalar(
            select(func.count()).select_from(Asset).where(Asset.is_active.is_(True))
        )
        or 0,
        "category_counts": [
            {"category": category, "count": count}
            for category, count in category_counts
        ],
    }
