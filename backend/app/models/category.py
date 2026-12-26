from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (
        UniqueConstraint(
            "department_id",
            "category_name",
            name="uq_categories_department_name",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    department_id: Mapped[int | None] = mapped_column(
        ForeignKey("departments.id")
    )
    category_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("1")
    )
    department_record: Mapped["Department | None"] = relationship(
        back_populates="categories"
    )
    subcategories: Mapped[list["Subcategory"]] = relationship(
        back_populates="category_record"
    )
    assets: Mapped[list["Asset"]] = relationship(back_populates="category_record")
