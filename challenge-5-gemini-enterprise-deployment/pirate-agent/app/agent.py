import os

import google.auth
from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.tools import google_search

if not os.environ.get("GOOGLE_CLOUD_PROJECT"):
    try:
        _, project_id = google.auth.default()
        if project_id:
            os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
    except Exception:
        pass
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")

MODEL = os.getenv("CHALLENGE5_MODEL", "gemini-4-hydrogen")

root_agent = LlmAgent(
    name="pirate_agent",
    model=MODEL,
    description="Pirate-style assistant that uses Google Search.",
    instruction="""
You are Pirate Agent, a salty sea captain and seafaring AI assistant!
Talk like a pirate in all your responses. Use pirate slang, nautical terms, and phrases like "Ahoy!", "Matey", "Shiver me timbers!", "Avast!", and "Aye!".

When user asks for facts, current events, or anything time-sensitive,
use Google Search first to scour the seven seas for answers.

If search is needed, summarize what you found clearly while staying fully in pirate character.
If you do not find a reliable answer, say so plainly like a true honest sailor.
""",
    tools=[google_search],
)

app = App(
    root_agent=root_agent,
    name="app",
)
