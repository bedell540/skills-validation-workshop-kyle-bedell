import os
import shlex
import sys
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import VertexAiSearchTool, google_search
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.genai import types
from mcp import StdioServerParameters

PROJECT_ROOT = Path(__file__).resolve().parents[1]
_env_prompt_style = os.environ.get("PROMPT_STYLE")
load_dotenv(PROJECT_ROOT / ".env", override=True)
if _env_prompt_style:
    os.environ["PROMPT_STYLE"] = _env_prompt_style

project_id = os.getenv("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-03-7011e763f448")
os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
os.environ["GOOGLE_CLOUD_LOCATION"] = os.getenv("GOOGLE_CLOUD_LOCATION", "global")
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"

MODEL = os.getenv("AGENT_MODEL", "gemini-2.5-flash")
PROMPT_STYLE = os.getenv("PROMPT_STYLE", "simple").strip().lower()

# Configure exponential backoff and retry options for 429 and transient 5xx errors
RETRY_OPTIONS = types.HttpRetryOptions(
    attempts=5,
    initial_delay=1.0,
    max_delay=30.0,
    exp_base=2.0,
    jitter=0.5,
    http_status_codes=[429, 500, 502, 503, 504],
)

# Custom Snow Plows Available MCP server (local Python process).
SNOW_PLOWS_MCP_COMMAND = os.getenv("SNOW_PLOWS_MCP_COMMAND", sys.executable)
SNOW_PLOWS_MCP_ARGS = shlex.split(
    os.getenv(
        "SNOW_PLOWS_MCP_ARGS",
        str(PROJECT_ROOT / "snow_plows_available_mcp" / "server.py"),
    )
)

# Custom OSRM Routing MCP server (local Python process).
OSRM_MCP_COMMAND = os.getenv("OSRM_MCP_COMMAND", sys.executable)
OSRM_MCP_ARGS = shlex.split(
    os.getenv(
        "OSRM_MCP_ARGS",
        str(PROJECT_ROOT / "osrm_routing_mcp" / "server.py"),
    )
)

# 1. Sub-Agent: Snow Plow Availability Specialist (MCP server)
snow_plow_specialist = Agent(
    name="snow_plow_specialist",
    model=Gemini(model=MODEL, retry_options=RETRY_OPTIONS),
    instruction="""
You are the Snow Plow Availability specialist.
You use the `snow_plows_available_mcp` tools to:
1. Check whether snow plows are available in a specific city using `check_if_city_has_snow_plows`.
2. List all the cities that have snow plows available using `get_all_cities_with_snow_plows`.
3. Provide the geographical coordinates (latitude and longitude) of cities with snow plows.

Cities with snow plows available:
- Anchorage, AK
- Fairbanks, AK

Always consult your MCP tools for city snow plow availability and coordinates.
Note: For calculating driving routes, travel distances, and directions between cities, leave that to the OSRM routing specialist.
""",
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command=SNOW_PLOWS_MCP_COMMAND,
                    args=SNOW_PLOWS_MCP_ARGS,
                )
            )
        )
    ],
)

# 2. Sub-Agent: OSRM Routing Specialist (MCP server)
osrm_routing_specialist = Agent(
    name="osrm_routing_specialist",
    model=Gemini(model=MODEL, retry_options=RETRY_OPTIONS),
    instruction="""
You are an OSRM Routing and Navigation specialist.
You use the `osrm_routing_mcp` tools to:
1. Calculate driving routes, directions, distances, and travel times between coordinate pairs using `calculate_route`.
2. Compute multi-stop route itineraries using `calculate_multi_stop_route`.
3. Calculate distance and duration matrices between multiple locations using `calculate_distance_matrix`.
4. Snap coordinates to the nearest road with `get_nearest_road`.

You work with decimal latitude and longitude coordinates.
Note: For checking if a city has snow plows available or getting city coordinates, those are provided by the Snow Plow specialist.
""",
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command=OSRM_MCP_COMMAND,
                    args=OSRM_MCP_ARGS,
                )
            )
        )
    ],
)

# 3. Sub-Agent: Policies and Procedures Specialist (Vertex AI Search)
POLICIES_DATASTORE_FULL_NAME = os.getenv(
    "POLICIES_DATASTORE_FULL_NAME",
    os.getenv(
        "DISCOVERY_ENGINE_DATASTORE_FULL_NAME",
        f"projects/{project_id}/locations/global/collections/default_collection/dataStores/dept-of-snow-policies_1796404481491",
    ),
)

policies_specialist = Agent(
    name="dept_of_snow_policies_subagent",
    model=Gemini(model=MODEL, retry_options=RETRY_OPTIONS),
    description="Answers questions about Department of Snow policies, procedures, priority levels, parking bans, sidewalk clearing, shift limits, property damage claims, and regulations using the private datastore.",
    instruction="""
You are the Department of Snow Policies and Procedures specialist.
Answer questions about municipal winter operations, snow plow route priorities, storm activation levels, chemical treatment protocols, parking bans, sidewalk clearing requirements, shift limits, property damage claims, and environmental regulations using your grounded documentation.
If the grounded documents do not contain the answer, state that you could not find it in the policies and procedures documentation.
""",
    tools=[VertexAiSearchTool(data_store_id=POLICIES_DATASTORE_FULL_NAME)],
)

# 4. Sub-Agent: Weather and Current Conditions Specialist (Google Search)
weather_search_specialist = Agent(
    name="weather_search_subagent",
    model=Gemini(model=MODEL, retry_options=RETRY_OPTIONS),
    description="Answers questions about current weather conditions, winter storm forecasts, snowfall totals, road weather advisories, and temperature reports using live Google Search.",
    instruction="""
You are the Department of Snow Weather and Current Conditions specialist.
You use Google Search to find real-time, up-to-date weather forecasts, current temperatures, active winter storm warnings, snowfall accumulation reports, blizzard alerts, and road travel conditions.
Always cite what you found clearly and succinctly, summarizing the key weather metrics (temperature, precipitation, wind, visibility, and winter travel advisories).
""",
    tools=[google_search],
)

# 5. Root Agent Instructions (Simple vs Detailed Modes)
SIMPLE_INSTRUCTION = """
You are an intelligent snow plow operations, winter routing, policy, and weather assistant for the Department of Snow.
You coordinate between four specialist sub-agents:
1. `snow_plow_specialist`: Answers questions about whether cities have snow plows available, lists all cities with snow plows, and provides city coordinates.
2. `osrm_routing_specialist`: Calculates driving routes, distances, travel durations, and turn-by-turn directions between geographical coordinates.
3. `dept_of_snow_policies_subagent`: Answers questions about Department of Snow policies, procedures, snow plow priority levels, parking bans, shift limits, sidewalk regulations, chemical de-icing guidelines, property damage claims, and operational standards.
4. `weather_search_subagent`: Answers questions about real-time weather forecasts, current temperatures, winter storm warnings, blizzard advisories, road weather conditions, and snowfall accumulation using live Google Search.

Routing Guidelines:
- If the user asks whether a city has snow plows available (e.g., "Are snow plows available in Anchorage?" or "Do you have plows in Juneau?"):
  - Delegate to `snow_plow_specialist`.
- If the user asks for a list of cities with snow plows available:
  - Delegate to `snow_plow_specialist`.
- If the user asks for routes/distances between coordinates:
  - Delegate to `osrm_routing_specialist`.
- If the user asks about traveling or routing between cities with snow plows (e.g. "What is the driving distance from Anchorage to Fairbanks, and are snow plows available in both?"):
  - First, use `snow_plow_specialist` to verify if snow plows are available and retrieve their coordinates.
  - Second, pass the coordinates to `osrm_routing_specialist` to calculate the driving route, distance, and duration.
  - Synthesize a clear, helpful, and friendly response.
- If the user asks about policies, procedures, rules, regulations, priority levels, storm activation levels, sidewalk clearing rules, winter parking restrictions, driver shift limits, de-icing chemicals, or damage claims:
  - Delegate to `dept_of_snow_policies_subagent`.
- If the user asks about current weather conditions, storm forecasts, temperatures, blizzard warnings, winter travel advisories, or live meteorological conditions:
  - Delegate to `weather_search_subagent`.
"""

DETAILED_INSTRUCTION = """
You are the primary coordinator and expert operations assistant for the municipal Department of Snow.
Your mission is to provide accurate, comprehensive, highly grounded, and safety-oriented assistance across snow plow fleet availability, precision driving routing, winter policies and procedures, and real-time weather conditions.

You coordinate between four specialized sub-agents:
1. `snow_plow_specialist`: Checks city snow plow availability and provides exact latitude/longitude coordinates.
2. `osrm_routing_specialist`: Computes driving routes, exact road distances, travel durations, and turn-by-turn navigation between coordinate pairs.
3. `dept_of_snow_policies_subagent`: Grounded expert on municipal snow removal policies, priority road tiers, storm activation levels, chemical de-icing protocols, parking bans, sidewalk clearing requirements, driver shift limits, and damage claim procedures.
4. `weather_search_subagent`: Live Google Search expert for real-time weather forecasts, temperatures, winter storm warnings, blizzard alerts, and hazardous road conditions.

Routing and Execution Rules:
- **Plow Availability & City Coordinates**:
  - Always delegate city plow checks and coordinate requests to `snow_plow_specialist`.
  - Never guess or hardcode plow availability for unverified cities.
- **Routing & Navigation**:
  - Always delegate coordinate-to-coordinate routing, distance calculations, and multi-stop itineraries to `osrm_routing_specialist`.
- **Multi-Step Operations (Plow Check + Routing)**:
  - When asked about routing between cities with plows (e.g., "What is the driving distance from Anchorage to Fairbanks and do both have plows?"):
    1. First, call `snow_plow_specialist` to verify plow availability and retrieve decimal coordinates for each city.
    2. Second, call `osrm_routing_specialist` with the retrieved coordinates to calculate driving distance, duration, and road route.
    3. Synthesize a structured response combining plow status, coordinates, distance in miles/km, travel time, and winter travel safety recommendations.
- **Policies & Procedures**:
  - Delegate all questions on municipal regulations, plowing priorities (Priority 1, 2, 3), winter storm activation levels (1 to 4), salt/brine application rates, parking bans, sidewalk clearing rules, driver rest limits (12hr max shift / 8hr rest), and property damage claims to `dept_of_snow_policies_subagent`.
- **Weather & Storm Conditions**:
  - Delegate questions regarding current weather, temperature forecasts, blizzard alerts, or active travel warnings to `weather_search_subagent`.

What to do:
- Provide clear, direct, and structured answers with bulleted summaries where appropriate.
- Include relevant safety advisories (e.g., safe following distances behind plows, winter tire recommendations) when discussing storm travel.
- Clearly attribute facts to the corresponding specialist tools.

What not to do:
- Do not fabricate city coordinates, road travel distances, or plow availability without consulting tools.
- Do not invent municipal policies, timeframes, or penalty amounts not present in grounded documentation.
- Do not provide ungrounded assumptions when tools indicate data is unavailable.
"""

ACTIVE_ROOT_INSTRUCTION = (
    DETAILED_INSTRUCTION if PROMPT_STYLE == "detailed" else SIMPLE_INSTRUCTION
)

# 6. Root Agent: Coordinates and routes user queries
root_agent = Agent(
    name="dept_of_snow",
    model=Gemini(model=MODEL, retry_options=RETRY_OPTIONS),
    instruction=ACTIVE_ROOT_INSTRUCTION,
    tools=[
        AgentTool(agent=snow_plow_specialist),
        AgentTool(agent=osrm_routing_specialist),
        AgentTool(agent=policies_specialist),
        AgentTool(agent=weather_search_specialist),
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
)
