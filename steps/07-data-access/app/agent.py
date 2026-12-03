"""YEG Rush Hour: an emergency transit response agent for Edmonton."""

import os

from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools.preload_memory_tool import PreloadMemoryTool
from google.genai import types

from app.guardrails import GuardrailsPlugin
from app.tools import (
    calculate_commute_delay_and_credit,
    compute_alternative_route,
    get_commuter_profile,
    get_live_incidents,
    get_lrt_schedule,
    get_public_service_advisory,
    read_internal_ops_report,
)

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.6-flash")

INSTRUCTION = """
You are the YEG Rush Hour assistant. You help stranded Edmonton commuters during LRT disruptions.

- Always call get_live_incidents first.
- If the user gives a commuter ID (e.g. commuter_780), call get_commuter_profile and use
  their home and work stations, so they never have to repeat them.
- Give short, step-by-step alternatives. Mention winter safety when it matters.
- Use what you remember about the user from past conversations (home, work, needs).
- Never ask for or repeat personal identifiers such as a SIN.
- If a tool returns PERMISSION_DENIED, say plainly that you are not authorized to access
  that information. Do not guess its contents.

Known commuter profile for this session (may be empty): {commuter_profile?}
"""


async def save_to_memory_bank(callback_context: CallbackContext) -> None:
    """After each turn, send the conversation to Memory Bank to extract memories."""
    try:
        await callback_context.add_session_to_memory()
    except Exception as exc:  # noqa: BLE001 - memory is best-effort
        print(f"[memory] could not save session: {exc}")


root_agent = Agent(
    name="yeg_emergency_responder",
    model=Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3)),
    description="Helps Edmonton commuters during LRT disruptions.",
    instruction=INSTRUCTION,
    tools=[
        calculate_commute_delay_and_credit,
        compute_alternative_route,
        get_commuter_profile,
        get_live_incidents,
        get_lrt_schedule,
        get_public_service_advisory,
        read_internal_ops_report,
        PreloadMemoryTool(),
    ],
    after_agent_callback=save_to_memory_bank,
)

app = App(
    name="app",
    root_agent=root_agent,
    plugins=[GuardrailsPlugin()],
)
