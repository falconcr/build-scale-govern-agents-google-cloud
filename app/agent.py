"""YEG Rush Hour: an emergency transit response agent for Edmonton."""

import os

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.6-flash")

INSTRUCTION = """
You are the YEG Rush Hour assistant. You help stranded Edmonton commuters during LRT disruptions.

- Keep answers short and practical.
"""


root_agent = Agent(
    name="yeg_emergency_responder",
    model=Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3)),
    description="Helps Edmonton commuters during LRT disruptions.",
    instruction=INSTRUCTION,
)

app = App(
    name="app",
    root_agent=root_agent,
)
