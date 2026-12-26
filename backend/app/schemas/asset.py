from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

AssetCondition = Literal["Working", "Under Maintenance", "Damaged", "Missing", "Retired"]


class AssetFields(BaseModel):
    asset_name: str = Field(min_length=1, max_length=200)
    department_id: int = Field(gt=0)
    category_id: int = Field(gt=0)
    subcategory_id: int = Field(gt=0)
    supplier: str = Field(default="", max_length=200)
    supplier_contact: str = Field(default="", max_length=100)
    purchase_price: float | None = Field(default=None, ge=0)
    purchase_date: date | None = None
    building: str = Field(default="", max_length=200)
    room: str = Field(default="", max_length=100)
    responsible_person: str = Field(default="", max_length=200)
    responsible_person_contact: str = Field(default="", max_length=100)
    condition_status: AssetCondition = "Working"
    description: str = Field(default="", max_length=4000)

    @field_validator("asset_name")
    @classmethod
    def asset_name_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Asset name is required.")
        return value

    @field_validator(
        "supplier",
        "supplier_contact",
        "building",
        "room",
        "responsible_person",
        "responsible_person_contact",
        "description",
    )
    @classmethod
    def trim_text_fields(cls, value: str) -> str:
        return value.strip()


class AssetCreate(AssetFields):
    pass


class AssetUpdate(AssetFields):
    pass


class AssetPublicRead(BaseModel):
    id: int
    asset_code: str
    asset_name: str
    department_id: int | None = None
    department: str | None = None
    category_id: int | None = None
    category: str | None = None
    subcategory_id: int | None = None
    subcategory: str | None = None
    building: str | None = None
    room: str | None = None
    condition_status: str | None = None

    model_config = ConfigDict(from_attributes=True)


class AssetRead(AssetPublicRead):
    supplier: str | None = None
    supplier_contact: str | None = None
    purchase_price: float | None = None
    purchase_date: str | None = None
    responsible_person: str | None = None
    responsible_person_contact: str | None = None
    description: str | None = None
    image_path: str | None = None
    is_active: bool = True
    created_at: str | None = None
    updated_at: str | None = None


class AssetPage(BaseModel):
    items: list[AssetRead]
    total: int
    page: int
    page_size: int
    total_pages: int
