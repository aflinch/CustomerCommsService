"""Pydantic request/response models for the HTTP API."""

from __future__ import annotations

import enum
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Channel(enum.StrEnum):
    email = "email"
    sms = "sms"
    push = "push"


class TemplateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    channel: Channel
    subject: str | None = Field(default=None, max_length=255)
    body: str = Field(min_length=1)


class TemplateRead(TemplateCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class MessageCreate(BaseModel):
    template: str = Field(min_length=1)
    channel: Channel
    to: str = Field(min_length=1)
    vars: dict[str, str] = Field(default_factory=dict)


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    template_id: int
    channel: str
    recipient: str
    status: str
    error: str | None = None
    created_at: datetime
    updated_at: datetime


class WebhookEvent(BaseModel):
    message_id: str
    event_type: str
    status: str
    recipient: str | None = None


class DailyReport(BaseModel):
    generated_at: datetime
    by_channel: dict[str, dict[str, int]]
    totals: dict[str, int]
