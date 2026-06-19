"""Chat router - RAG-grounded answers about the Algerian IT job market."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter

from schemas import (
    ApiResponse,
    ChatReference,
    ChatRequest,
    ChatResponse,
    Meta,
    QuickPrompt,
)
from services import chat_service

router = APIRouter()


@router.post(
    "",
    response_model=ApiResponse[ChatResponse],
    response_model_by_alias=True,
    summary="Generate a grounded reply to the user's latest message.",
)
def chat(payload: ChatRequest) -> ApiResponse[ChatResponse]:
    messages = payload.messages
    last_user = next(
        (m.content for m in reversed(messages) if m.role.value == "user"),
        "",
    )
    if not last_user:
        body = ChatResponse(
            reply="Please ask a question about the Algerian IT market.",
            references=[],
        )
        return ApiResponse[ChatResponse](data=body)

    history = [m.model_dump() for m in messages[:-1]]
    reply, refs = chat_service.answer(last_user, history=history)
    references = [
        ChatReference(
            label=str(r.get("label") or r.get("id") or "source"),
            href=(str(r["href"]) if r.get("href") else None),
        )
        for r in (refs or [])
    ]
    body = ChatResponse(reply=reply, references=references)
    return ApiResponse[ChatResponse](data=body)


_SUGGESTIONS: list[QuickPrompt] = [
    QuickPrompt(label="Best company for Data Scientist",
                prompt="Give me the best company where I have a chance to work as a Data Scientist.",
                icon="Brain"),
    QuickPrompt(label="Skills for DevOps engineer",
                prompt="What skills do I need to be a DevOps engineer in Algeria?",
                icon="Sparkles"),
    QuickPrompt(label="Best wilaya for frontend dev",
                prompt="In which Algerian wilaya should I look for a frontend developer job?",
                icon="MapPin"),
    QuickPrompt(label="Companies hiring for Python",
                prompt="Which companies in the corpus hire for Python?",
                icon="Building2"),
    QuickPrompt(label="Cybersecurity market overview",
                prompt="Tell me about the cybersecurity market in Algeria.",
                icon="Globe"),
    QuickPrompt(label="Mobile dev locations",
                prompt="Where should I apply as a mobile developer in Algeria?",
                icon="MapPin"),
    QuickPrompt(label="Companies hiring AWS",
                prompt="What companies are hiring AWS engineers?",
                icon="Building2"),
    QuickPrompt(label="Web dev overview for grads",
                prompt="I am a fresh graduate - give me an overview of Web Development opportunities in Algeria.",
                icon="Globe"),
    QuickPrompt(label="Most demanded skills",
                prompt="Which IT skills are most demanded in Algeria right now?",
                icon="Sparkles"),
    QuickPrompt(label="Highest paying company",
                prompt="Which company pays the highest salary?",
                icon="Wallet"),
]


@router.get(
    "/suggestions",
    response_model=ApiResponse[List[QuickPrompt]],
    response_model_by_alias=True,
    summary="Quick-prompt buttons rendered above the chat composer.",
)
def suggestions() -> ApiResponse[List[QuickPrompt]]:
    return ApiResponse[List[QuickPrompt]](
        data=_SUGGESTIONS, meta=Meta(total=len(_SUGGESTIONS)),
    )
