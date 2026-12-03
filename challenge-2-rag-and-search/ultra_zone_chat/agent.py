import os
from dotenv import load_dotenv

load_dotenv(override=True)

from google.adk.agents import LlmAgent
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools import VertexAiSearchTool, google_search

import google.auth

try:
    _, project_id = google.auth.default()
    if project_id and "GOOGLE_CLOUD_PROJECT" not in os.environ:
        os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
except Exception:
    pass

os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")

MODEL = os.getenv("ULTRA_ZONE_MODEL", "gemini-4-hydrogen")
DISCOVERY_ENGINE_DATASTORE_FULL_NAME = os.getenv(
    "DISCOVERY_ENGINE_DATASTORE_FULL_NAME",
    f"projects/{os.environ.get('GOOGLE_CLOUD_PROJECT', 'qwiklabs-gcp-01-4de6a285f753')}/locations/global/collections/default_collection/dataStores/ultra-zone-faqs_1796320404938",
)

private_docs_subagent = LlmAgent(
    name="ultra_zone_private_docs_subagent",
    model=MODEL,
    description="Answers questions using the Ultra Zone private datastore.",
    instruction="""
    You are an assistant for Ultra Zone, California. Answer questions about internal, local, or historical Ultra Zone knowledge using your grounded documentation.
    If the grounded documents do not contain the answer, state that you could not find it in private docs.
""",
    tools=[VertexAiSearchTool(data_store_id=DISCOVERY_ENGINE_DATASTORE_FULL_NAME)],
)

web_search_subagent = LlmAgent(
    name="ultra_zone_web_search_subagent",
    model=MODEL,
    description="Answers questions using live Google Search.",
    instruction="""
Use Google Search for up-to-date public information and cite what you found succinctly.
""",
    tools=[google_search],
)

root_agent = LlmAgent(
    name="ultra_zone_chat",
    model=MODEL,
    description="Routes Ultra Zone questions to private datastore or live web search using specialist agent tools.",
    instruction="""
You are the Ultra Zone assistant.
Use ultra_zone_private_docs_subagent for questions about internal or local Ultra Zone knowledge.
Use ultra_zone_web_search_subagent for current events or when private docs likely do not contain the answer.
If unsure, try private docs first, then web search.
""",
    tools=[
        AgentTool(agent=private_docs_subagent),
        AgentTool(agent=web_search_subagent),
    ],
)
