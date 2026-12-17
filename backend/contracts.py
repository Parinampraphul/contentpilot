from typing import Annotated, Literal
from urllib.parse import urlsplit
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from .feeds import normalize_url

Short = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Weight = Annotated[int, Field(strict=True, ge=1, le=5)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Source(Input):
    source_name: str = Field(min_length=1, max_length=200)
    source_type: Literal["RSS", "API", "WEB"] = "RSS"
    source_url: str
    description: str | None = Field(None, max_length=1000)
    priority_level: Weight = 3
    is_active: bool = True

    @field_validator("source_name")
    @classmethod
    def clean_name(cls, value):
        if not value.strip():
            raise ValueError("Name required")
        return value.strip()

    @field_validator("source_url")
    @classmethod
    def check_url(cls, value):
        return normalize_url(value)


class Settings(Input):
    interests: dict[Short, Weight] = Field(max_length=40)
    style: str = Field(max_length=2000)
    presets: dict[Short, Annotated[str, StringConstraints(max_length=1500)]] = Field(
        min_length=1, max_length=20
    )


class Idea(Input):
    title: str = Field(default="", max_length=500)
    story_id: int | None = Field(None, gt=0)


class Revision(Input):
    revision: int = Field(gt=0)


class Edit(Revision):
    angle: str = Field(max_length=200)
    body: str = Field(max_length=30000)
    observation: str = Field(max_length=8000)
    topic: str = Field(max_length=100)


class Confirmation(Revision):
    published_url: str | None = Field(default=None, max_length=2048)

    @field_validator("published_url")
    @classmethod
    def linkedin_only(cls, url):
        if not url:
            return None
        parts = urlsplit(url)
        if (
            parts.scheme != "https"
            or parts.hostname not in {"linkedin.com", "www.linkedin.com"}
            or parts.username is not None
        ):
            raise ValueError("Use a LinkedIn post link")
        return url
