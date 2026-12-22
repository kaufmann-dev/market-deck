"""Pydantic request/response models."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Symbol = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
HexColor = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]


class CurrentUser(BaseModel):
    role: Literal["admin", "demo"]
    subject: str | None = None
    display_name: str | None = None


class SettingUpdate(BaseModel):
    value: str


class WatchlistCreate(BaseModel):
    name: Name
    short_name: Name
    category: str = "Other"
    description: str = ""
    show_tag: bool = True


class WatchlistUpdate(BaseModel):
    name: Name | None = None
    short_name: Name | None = None
    category: str | None = None
    description: str | None = None
    show_tag: bool | None = None


class TickerCreate(BaseModel):
    symbol: Symbol
    tag: str = Field(
        default="", description="Group within the list, such as Technology; created on first use"
    )


class TickerUpdate(BaseModel):
    name: Name | None = None
    tag: str | None = None


class TagUpdate(BaseModel):
    color: HexColor


class OAuthDecision(BaseModel):
    request: str
    accept: bool
