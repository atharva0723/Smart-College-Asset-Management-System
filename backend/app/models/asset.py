from sqlalchemy import Boolean, ForeignKey, Index, Integer, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (
        Index("ix_assets_department_id", "department_id"),
        Index("ix_assets_category_id", "category_id"),
        Index("ix_assets_subcategory_id", "subcategory_id"),
        Index("ix_assets_condition_status", "condition_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    asset_code: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    asset_name: Mapped[str] = mapped_column(String, nullable=False)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"))
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    subcategory_id: Mapped[int | None] = mapped_column(ForeignKey("subcategories.id"))
    category: Mapped[str | None] = mapped_column(String)
    subcategory: Mapped[str | None] = mapped_column(String)
    supplier: Mapped[str | None] = mapped_column(String)
    supplier_contact: Mapped[str | None] = mapped_column(String)
    purchase_price: Mapped[float | None] = mapped_column(Numeric(12, 2))
    purchase_date: Mapped[str | None] = mapped_column(String)
    building: Mapped[str | None] = mapped_column(String)
    department: Mapped[str | None] = mapped_column(String)
    room: Mapped[str | None] = mapped_column(String)
    condition_status: Mapped[str | None] = mapped_column(
        String, server_default=text("'Working'")
    )
    responsible_person: Mapped[str | None] = mapped_column(String)
    responsible_person_contact: Mapped[str | None] = mapped_column(String)
    description: Mapped[str | None] = mapped_column(String)
    image_path: Mapped[str | None] = mapped_column(String)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("1")
    )
    created_at: Mapped[str | None] = mapped_column(
        String, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[str | None] = mapped_column(String)
    department_record: Mapped["Department | None"] = relationship(
        back_populates="assets", foreign_keys=[department_id]
    )
    category_record: Mapped["Category | None"] = relationship(
        back_populates="assets", foreign_keys=[category_id]
    )
    subcategory_record: Mapped["Subcategory | None"] = relationship(
        back_populates="assets", foreign_keys=[subcategory_id]
    )
