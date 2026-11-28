"""Grounded text answers (RAG) used by Test Chat, Messenger and WhatsApp."""

import logging
from dataclasses import dataclass, field

from django.conf import settings
from google.genai import errors as genai_errors
from google.genai import types

from ai.clients.gemini_client import get_gemini_client
from ai.exceptions import AIServiceError
from ai.prompts.text_prompt import build_text_system_prompt
from ai.services.retrieval_service import retrieve

logger = logging.getLogger(__name__)

FALLBACK_ANSWER = "Sorry, I'm having trouble answering right now. Please try again shortly."
ROLE_USER = "user"
ROLE_ASSISTANT = "assistant"
MAX_QUESTION_CHARS = 2000
MAX_HISTORY_TEXT_CHARS = MAX_QUESTION_CHARS


@dataclass
class AnswerResult:
    text: str
    sources: list[str] = field(default_factory=list)
    used_fallback: bool = False
    error_code: str = ""


def answer_question(*, user_id, question, business_name, history=None):
    """Answer ``question`` from the user's knowledge base.

    ``history`` is a list of ``{"role": "user"|"assistant", "text": str}`` in
    chronological order (excluding the current question). This function never
    raises: on any provider failure it returns ``FALLBACK_ANSWER``.
    """
    question = (question or "").strip()[:MAX_QUESTION_CHARS]
    if not question:
        return AnswerResult(text=FALLBACK_ANSWER, used_fallback=True, error_code="invalid_input")

    try:
        chunks = retrieve(user_id, question)
        reply = _generate(
            system_prompt=build_text_system_prompt(business_name, chunks),
            history=history or [],
            question=question,
        )
    except AIServiceError as exc:
        logger.warning("RAG answer failed for user %s: %s (%s)", user_id, exc, exc.code)
        return AnswerResult(text=FALLBACK_ANSWER, used_fallback=True, error_code=exc.code)
    except Exception:
        logger.exception("Unexpected RAG failure for user %s", user_id)
        return AnswerResult(text=FALLBACK_ANSWER, used_fallback=True, error_code="ai_error")

    sources = list(dict.fromkeys(chunk.filename for chunk in chunks))
    return AnswerResult(text=reply, sources=sources)


def _generate(*, system_prompt, history, question):
    contents = _build_contents(history, question)
    config_kwargs = {
        "system_instruction": system_prompt,
        "temperature": settings.GEMINI_CHAT_TEMPERATURE,
        "max_output_tokens": settings.GEMINI_CHAT_MAX_OUTPUT_TOKENS,
    }
    if settings.GEMINI_CHAT_THINKING_BUDGET is not None:
        config_kwargs["thinking_config"] = types.ThinkingConfig(
            thinking_budget=settings.GEMINI_CHAT_THINKING_BUDGET
        )
    try:
        response = get_gemini_client().models.generate_content(
            model=settings.GEMINI_CHAT_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(**config_kwargs),
        )
    except genai_errors.APIError as exc:
        raise AIServiceError(f"Gemini request failed ({exc.code}).", "llm_failed") from exc

    text = (getattr(response, "text", None) or "").strip()
    if not text:
        raise AIServiceError("Gemini returned an empty response.", "llm_empty")
    return text


def _build_contents(history, question):
    """Build Gemini contents: alternating turns, starting and ending with the user."""
    recent = history[-settings.RAG_HISTORY_MESSAGES:] if settings.RAG_HISTORY_MESSAGES else []
    turns = []  # list of [role, [texts]]
    for item in [*recent, {"role": ROLE_USER, "text": question}]:
        text = str(item.get("text") or "").strip()[:MAX_HISTORY_TEXT_CHARS]
        if not text:
            continue
        role = "model" if item.get("role") == ROLE_ASSISTANT else "user"
        if not turns and role == "model":
            continue  # Gemini expects the conversation to start with the user.
        if turns and turns[-1][0] == role:
            turns[-1][1].append(text)  # merge consecutive messages from the same side
        else:
            turns.append([role, [text]])
    if not turns or turns[-1][0] != "user":
        turns.append(["user", [question]])
    return [
        types.Content(role=role, parts=[types.Part(text="\n".join(texts))])
        for role, texts in turns
    ]
