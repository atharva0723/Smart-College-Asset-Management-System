from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    admin_id: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=1, max_length=256)
