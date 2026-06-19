"""
chat_service - the public API the chatbot router uses.

answer(question, history) -> (reply_markdown, references[])

The orchestration pipeline:

    1. Run query_analyzer.analyze() — does the question look like an
       advisor-style multi-step question ("best company for X")?
    2. If yes: call the matching corpus_tools function and render the
       result as a synthetic [tool:computed] chunk that's prepended to
       the RAG context. The LLM sees this chunk first and treats it as
       authoritative.
    3. Always: run the dense retriever for additional grounding chunks.
    4. Pass the combined context to the generator (Ollama / rule fallback).

For purely descriptive questions the analyzer returns None and the
pipeline degenerates to the original RAG-only path — no regression on
the existing benchmark.
"""
from __future__ import annotations

from services.chatbot import generator as gen
from services.chatbot import query_analyzer as qa
from services.chatbot import corpus_tools as ct


def _try_retrieve(query: str, k: int = 8) -> list[dict]:
    try:
        from services.chatbot import retriever
        return retriever.retrieve(query, k=k)
    except Exception as e:
        print(f"[chat] retriever unavailable: {e!r}")
        return []


def _build_tool_chunk(intent: dict) -> dict | None:
    """Dispatch an analyzed intent to corpus_tools and render the result
    as a chunk dict compatible with generator._assemble_prompt."""
    try:
        kind = intent["intent"]
        if kind == "best_company_for_role":
            role = intent["role"]
            rows = ct.companies_for_role(role, limit=8)
            text = ct.render_companies_for_role(role, rows)
        elif kind == "skills_for_role":
            role = intent["role"]
            rows = ct.skills_for_role(role, limit=15)
            text = ct.render_skills_for_role(role, rows)
        elif kind == "cities_for_role":
            role = intent["role"]
            rows = ct.cities_for_role(role, limit=8)
            text = ct.render_cities_for_role(role, rows)
        elif kind == "role_summary":
            role = intent["role"]
            text = ct.render_role_summary(ct.role_summary(role))
        elif kind == "companies_for_skill":
            skill = intent["skill"]
            rows = ct.companies_for_skill(skill, limit=10)
            text = ct.render_companies_for_skill(skill, rows)
        elif kind == "most_demanded_skills":
            rows = ct.top_skills_overall(limit=12)
            text = ct.render_top_skills_overall(rows)
        elif kind == "salary_info":
            stats = ct.salary_data_status()
            text = ct.render_salary_status(stats)
        else:
            return None
    except Exception as e:
        print(f"[chat] tool '{intent.get('intent')}' failed: {e!r}")
        return None

    return {
        "id": f"tool:{intent['intent']}",
        "kind": "computed",
        "text": text,
        "title": f"Direct corpus count - {intent['intent']}",
        "score": 1.0,
        "source_url": None,
    }


def answer(question: str, history: list[dict] | None = None) -> tuple[str, list[dict]]:
    # 1) Tool-augmented step: detect intent + compute structured answer.
    intent = qa.analyze(question)
    tool_chunk = _build_tool_chunk(intent) if intent else None

    # 2) Dense retrieval (skill-aware) over the index.
    rag_chunks = _try_retrieve(question, k=8)

    # 3) Assemble final chunk list: tool chunk FIRST so the generator's
    #    "most relevant first" ordering treats it as primary.
    chunks: list[dict] = []
    if tool_chunk is not None:
        chunks.append(tool_chunk)
    chunks.extend(rag_chunks)

    reply = gen.generate(question, chunks, history=history)

    # 4) Build the references list shown in the UI.
    refs: list[dict] = []
    if tool_chunk is not None:
        refs.append({"label": tool_chunk["title"], "href": None})
    refs.extend(
        {"label": c.get("title") or c["id"], "href": c.get("source_url")}
        for c in rag_chunks[:4]
        if c.get("kind") in ("job", "fact")
    )
    return reply, refs
