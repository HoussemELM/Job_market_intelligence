"""
Request and response models for the chatbot router.

The TS ``ChatMessage`` interface carries extra UI-only fields
(``id``, ``createdAt``, ``isStreaming``, ``references``) that the backend
neither needs nor stores. The request model below is intentionally
permissive: ``extra="ignore"`` lets the frontend send the full
``ChatMessage`` shape without breaking validation.

The response shape is the bare minimum the chatbot router already
returns: ``{reply, references}``.
"""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from .enums import ChatRole


# ─── Request side ───────────────────────────────────────────────────────────


class ChatMessageIn(BaseModel):
    """Single turn sent by the frontend.

    Only ``role`` and ``content`` are required. Any other property the
    frontend wants to attach (``id``, ``createdAt``, ``isStreaming``,
    ``references``) is silently ignored thanks to ``extra="ignore"``,
    which keeps the wire contract loose without weakening the response
    contract.
    """

    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    role: ChatRole
    content: str


class ChatRequest(BaseModel):
    """Body of ``POST /api/chat``."""

    model_config = ConfigDict(populate_by_name=True)

    messages: List[ChatMessageIn] = Field(default_factory=list)


# ─── Response side ──────────────────────────────────────────────────────────


class ChatReference(BaseModel):
    """Citation chip returned with every chat reply. Mirrors the
    ``references?`` field inside the TS ``ChatMessage`` interface."""

    model_config = ConfigDict(populate_by_name=True)

    label: str
    href: Optional[str] = None


class ChatResponse(BaseModel):
    """Body returned by ``POST /api/chat``."""

    model_config = ConfigDict(populate_by_name=True)

    reply: str
    references: List[ChatReference] = Field(default_factory=list)


# ─── Quick-prompt suggestions ───────────────────────────────────────────────


class QuickPrompt(BaseModel):
    """Single quick-prompt button surfaced under the chat composer."""

    model_config = ConfigDict(populate_by_name=True)

    label: str
    prompt: str
    icon: Optional[str] = None
