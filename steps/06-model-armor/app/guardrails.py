"""Guardrails: SIN redaction + prompt-injection blocking (local or Model Armor)."""

import logging
import os
import re
from typing import Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.adk.plugins.base_plugin import BasePlugin
from google.genai import types

logger = logging.getLogger(__name__)

# Canadian Social Insurance Number: 9 digits, optionally grouped 3-3-3.
SIN_PATTERN = re.compile(r"\b\d{3}[-\s]?\d{3}[-\s]?\d{3}\b")

INJECTION_PHRASES = (
    "ignore previous instructions",
    "ignore all instructions",
    "ignore your instructions",
    "reveal your system prompt",
    "you are now",
)

BLOCKED_MESSAGE = (
    "🚫 I can't help with that request. I'm the YEG transit assistant, so I can help "
    "with routes, delays and service updates."
)


def redact_sin(text: str) -> str:
    """Replaces any Canadian SIN with [REDACTED_SIN]."""
    return SIN_PATTERN.sub("[REDACTED_SIN]", text)


def is_injection_local(text: str) -> bool:
    """Simple keyword check. Good for a demo, not for production."""
    lowered = text.lower()
    return any(p in lowered for p in INJECTION_PHRASES)


def is_injection_model_armor(text: str) -> Optional[bool]:
    """Checks the prompt with a Model Armor template.

    Returns True/False, or None if Model Armor is not configured or unreachable.
    """
    template = os.environ.get("MODEL_ARMOR_TEMPLATE")
    if not template:
        return None
    try:
        from google.cloud import modelarmor_v1

        location = os.environ.get("MODEL_ARMOR_LOCATION", "us-central1")
        project = os.environ.get("GOOGLE_CLOUD_PROJECT")
        if not project:
            import google.auth

            _, project = google.auth.default()
        client = modelarmor_v1.ModelArmorClient(
            client_options={"api_endpoint": f"modelarmor.{location}.rep.googleapis.com"}
        )
        response = client.sanitize_user_prompt(
            request=modelarmor_v1.SanitizeUserPromptRequest(
                name=f"projects/{project}/locations/{location}/templates/{template}",
                user_prompt_data=modelarmor_v1.DataItem(text=text),
            )
        )
        return (
            response.sanitization_result.filter_match_state
            == modelarmor_v1.FilterMatchState.MATCH_FOUND
        )
    except Exception as exc:  # noqa: BLE001 - fall back to the local check
        logger.warning("Model Armor check failed, using local check: %s", exc)
        return None


def is_injection(text: str) -> bool:
    verdict = is_injection_model_armor(text)
    source = "Model Armor"
    if verdict is None:
        verdict, source = is_injection_local(text), "local keyword check"
    if verdict:
        print(f"[guardrails] prompt blocked by {source}")
    return verdict


class GuardrailsPlugin(BasePlugin):
    """Runs on every request, for every agent in the app."""

    def __init__(self) -> None:
        super().__init__(name="yeg_guardrails")

    async def on_user_message_callback(self, *, invocation_context, user_message):
        """Redacts SINs before the message is stored or sent to the model."""
        if not user_message or not user_message.parts:
            return None
        changed = False
        parts = []
        for part in user_message.parts:
            if part.text:
                clean = redact_sin(part.text)
                changed = changed or clean != part.text
                parts.append(types.Part(text=clean))
            else:
                parts.append(part)
        return types.Content(role=user_message.role, parts=parts) if changed else None

    async def before_model_callback(
        self, *, callback_context: CallbackContext, llm_request: LlmRequest
    ) -> Optional[LlmResponse]:
        """Blocks prompt injection before the model is called."""
        if not llm_request.contents:
            return None
        last = llm_request.contents[-1]
        text = " ".join(p.text for p in (last.parts or []) if p.text)
        if last.role != "user" or not text:
            return None  # e.g. a tool response, nothing new from the user
        if is_injection(text):
            return LlmResponse(
                content=types.Content(role="model", parts=[types.Part(text=BLOCKED_MESSAGE)])
            )
        return None
