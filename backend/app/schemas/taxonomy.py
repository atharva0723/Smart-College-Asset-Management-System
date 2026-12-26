from pydantic import BaseModel, ConfigDict, Field, field_validator


class DepartmentCreate(BaseModel):
    department_name: str = Field(min_length=1, max_length=100)
    department_code: str = Field(min_length=1, max_length=20)

    @field_validator("department_name", "department_code")
    @classmethod
    def trim_values(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Department name and code are required.")
        return value


class DepartmentUpdate(DepartmentCreate):
    is_active: bool


class DepartmentRead(BaseModel):
    id: int
    department_name: str
    department_code: str
    is_active: bool
    asset_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class CategoryCreate(BaseModel):
    department_id: int = Field(gt=0)
    category_name: str = Field(min_length=1, max_length=120)

    @field_validator("category_name")
    @classmethod
    def trim_category_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Category name is required.")
        return value


class CategoryUpdate(BaseModel):
    department_id: int | None = Field(gt=0)
    category_name: str = Field(min_length=1, max_length=120)
    is_active: bool

    @field_validator("category_name")
    @classmethod
    def trim_category_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Category name is required.")
        return value


class SubcategoryCreate(BaseModel):
    category_id: int = Field(gt=0)
    subcategory_name: str = Field(min_length=1, max_length=120)

    @field_validator("subcategory_name")
    @classmethod
    def trim_subcategory_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Subcategory name is required.")
        return value


class SubcategoryUpdate(BaseModel):
    subcategory_name: str = Field(min_length=1, max_length=120)
    is_active: bool

    @field_validator("subcategory_name")
    @classmethod
    def trim_subcategory_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Subcategory name is required.")
        return value


class SubcategoryRead(BaseModel):
    id: int
    category_id: int
    subcategory_name: str
    is_active: bool
    asset_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class CategoryRead(BaseModel):
    id: int
    department_id: int | None = None
    department_name: str | None = None
    category_name: str
    is_active: bool
    asset_count: int = 0
    subcategories: list[SubcategoryRead] = Field(default_factory=list)
