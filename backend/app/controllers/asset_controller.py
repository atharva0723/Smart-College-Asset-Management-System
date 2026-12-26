from sqlalchemy.orm import Session

from app.models import Asset
from app.schemas.asset import AssetCreate, AssetUpdate
from app.services import asset_service


def list_assets(db: Session, **filters) -> list[Asset]:
    return asset_service.list_assets(db, **filters)


def list_admin_assets(db: Session, **filters) -> dict:
    return asset_service.list_admin_assets(db, **filters)


def get_asset(db: Session, asset_id: int) -> Asset:
    return asset_service.get_asset(db, asset_id)


def get_admin_asset(db: Session, asset_id: int) -> Asset:
    return asset_service.get_asset(db, asset_id, include_inactive=True)


def create_asset(db: Session, fields: AssetCreate) -> Asset:
    return asset_service.create_asset(db, fields)


def update_asset(db: Session, asset_id: int, fields: AssetUpdate) -> Asset:
    return asset_service.update_asset(db, asset_id, fields)


def asset_qr_code(db: Session, asset_id: int) -> bytes:
    asset_service.get_asset(db, asset_id)
    return asset_service.asset_qr_code(asset_id)


def dashboard_summary(db: Session) -> dict:
    return asset_service.dashboard_summary(db)


def delete_asset(db: Session, asset_id: int) -> dict[str, bool]:
    asset_service.deactivate_asset(db, asset_id)
    return {"deleted": True}
