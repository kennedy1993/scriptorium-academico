import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

CitationStyle = Literal["ABNT", "APA", "IEEE", "VANCOUVER"]


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution: str | None = None
    department: str | None = None
    academic_degree: str | None = None
    research_area: str | None = None
    orcid: str | None = None
    bio: str | None = None
    preferred_citation_style: str


class UserProfileUpdate(BaseModel):
    institution: str | None = Field(default=None, max_length=255)
    department: str | None = Field(default=None, max_length=255)
    academic_degree: str | None = Field(default=None, max_length=120)
    research_area: str | None = Field(default=None, max_length=255)
    orcid: str | None = Field(default=None, max_length=40)
    bio: str | None = Field(default=None, max_length=2000)
    preferred_citation_style: CitationStyle | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    is_active: bool
    is_verified: bool
    last_login_at: datetime | None = None
    created_at: datetime
    profile: UserProfileResponse | None = None


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=180)
    profile: UserProfileUpdate | None = None
