"""Pydantic request/response models."""
from typing import Literal

from pydantic import BaseModel, Field


class CurrentUser(BaseModel):
    role: Literal["admin", "demo"]
    display_name: str | None = None


class SettingUpdate(BaseModel):
    value: str


class WatchlistCreate(BaseModel):
    name: str = Field(min_length=1)
    short_name: str = Field(min_length=1)
    category: str = "Other"
    description: str = ""
    show_tag: bool = True


class WatchlistUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    short_name: str | None = Field(default=None, min_length=1)
    category: str | None = None
    description: str | None = None
    show_tag: bool | None = None


class TickerCreate(BaseModel):
    symbol: str = Field(min_length=1, max_length=40)
    tag: str = ""


class TickerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    tag: str | None = None


class TagUpdate(BaseModel):
    bg: str
    text: str
    border: str
