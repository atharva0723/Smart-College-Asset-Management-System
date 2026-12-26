from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.controllers import asset_controller, auth_controller
from app.database import get_db
from app.models import Asset
from app.schemas.asset import (
    AssetCondition,
    AssetCreate,
    AssetPage,
    AssetPublicRead,
    AssetRead,
    AssetUpdate,
)

router = APIRouter(prefix="/api", tags=["assets"])


@router.get(
    "/dashboard",
    dependencies=[Depends(auth_controller.require_admin)],
)
def dashboard(db: Session = Depends(get_db)) -> dict:
    return asset_controller.dashboard_summary(db)


@router.get(
    "/admin/assets",
    response_model=AssetPage,
    dependencies=[Depends(auth_controller.require_admin)],
)
def list_admin_assets(
    department_id: int | None = Query(default=None, gt=0),
    category_id: int | None = Query(default=None, gt=0),
    subcategory_id: int | None = Query(default=None, gt=0),
    search: str | None = Query(default=None, max_length=200),
    building: str | None = Query(default=None, max_length=200),
    room: str | None = Query(default=None, max_length=100),
    condition_status: AssetCondition | None = None,
    include_inactive: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict:
    return asset_controller.list_admin_assets(
        db,
        department_id=department_id,
        category_id=category_id,
        subcategory_id=subcategory_id,
        search=search,
        building=building,
        room=room,
        condition_status=condition_status,
        include_inactive=include_inactive,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/admin/assets/{asset_id}",
    response_model=AssetRead,
    dependencies=[Depends(auth_controller.require_admin)],
)
def get_admin_asset(asset_id: int, db: Session = Depends(get_db)) -> Asset:
    return asset_controller.get_admin_asset(db, asset_id)


@router.get("/assets", response_model=list[AssetPublicRead])
def list_assets(
    department_id: int | None = Query(default=None, gt=0),
    category_id: int | None = Query(default=None, gt=0),
    subcategory_id: int | None = Query(default=None, gt=0),
    category: str | None = Query(default=None, min_length=1, max_length=120),
    subcategory: str | None = Query(default=None, min_length=1, max_length=120),
    building: str | None = Query(default=None, max_length=200),
    room: str | None = Query(default=None, max_length=100),
    condition_status: AssetCondition | None = None,
    db: Session = Depends(get_db),
) -> list[Asset]:
    return asset_controller.list_assets(
        db,
        department_id=department_id,
        category_id=category_id,
        subcategory_id=subcategory_id,
        category=category,
        subcategory=subcategory,
        building=building,
        room=room,
        condition_status=condition_status,
    )


@router.get("/assets/{asset_id}", response_model=AssetPublicRead)
def get_asset(asset_id: int, db: Session = Depends(get_db)) -> Asset:
    return asset_controller.get_asset(db, asset_id)


@router.get("/assets/{asset_id}/qr")
def get_asset_qr(asset_id: int, db: Session = Depends(get_db)) -> Response:
    return Response(
        content=asset_controller.asset_qr_code(db, asset_id), media_type="image/png"
    )


@router.post(
    "/assets",
    response_model=AssetRead,
    status_code=201,
    dependencies=[Depends(auth_controller.require_admin)],
)
def create_asset(fields: AssetCreate, db: Session = Depends(get_db)) -> Asset:
    return asset_controller.create_asset(db, fields)


@router.put(
    "/assets/{asset_id}",
    response_model=AssetRead,
    dependencies=[Depends(auth_controller.require_admin)],
)
def update_asset(
    asset_id: int, fields: AssetUpdate, db: Session = Depends(get_db)
) -> Asset:
    return asset_controller.update_asset(db, asset_id, fields)


@router.delete(
    "/assets/{asset_id}",
    dependencies=[Depends(auth_controller.require_admin)],
)
def delete_asset(asset_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    return asset_controller.delete_asset(db, asset_id)
