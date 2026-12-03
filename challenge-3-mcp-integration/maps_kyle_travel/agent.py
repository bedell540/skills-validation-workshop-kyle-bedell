import os
import shlex
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.genai import types
from mcp import StdioServerParameters

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env", override=True)

project_id = os.getenv("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-4de6a285f753")
os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
os.environ["GOOGLE_CLOUD_LOCATION"] = os.getenv("GOOGLE_CLOUD_LOCATION", "global")
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"

MODEL = os.getenv("CHALLENGE3_MODEL", "gemini-2.5-flash")

# Configure exponential backoff and retry options for 429 and transient 5xx errors
RETRY_OPTIONS = types.HttpRetryOptions(
    attempts=5,
    initial_delay=1.0,
    max_delay=30.0,
    exp_base=2.0,
    jitter=0.5,
    http_status_codes=[429, 500, 502, 503, 504],
)

# Custom Kyle Travel MCP server (local Python process).
KYLE_TRAVEL_MCP_COMMAND = os.getenv("KYLE_TRAVEL_MCP_COMMAND", "python3")
KYLE_TRAVEL_MCP_ARGS = shlex.split(
    os.getenv("KYLE_TRAVEL_MCP_ARGS", "kyle_travel_mcp/server.py")
)

# Custom OSRM Routing MCP server (local Python process).
OSRM_MCP_COMMAND = os.getenv("OSRM_MCP_COMMAND", "python3")
OSRM_MCP_ARGS = shlex.split(
    os.getenv("OSRM_MCP_ARGS", "osrm_routing_mcp/server.py")
)

# 1. Sub-Agent: Kyle's Travel History Specialist (MCP server)
kyle_travel_specialist = Agent(
    name="kyle_travel_specialist",
    model=Gemini(model=MODEL, retry_options=RETRY_OPTIONS),
    instruction="""
You are Kyle's Travel History specialist.
You use the `kyle_travel_mcp` tools to:
1. Check whether Kyle has visited a specific city using `check_if_kyle_visited_city`.
2. List all the cities Kyle has visited using `get_all_cities_kyle_visited`.
3. Provide the geographical coordinates (latitude and longitude) of visited cities.

Kyle has visited:
- Grand Rapids, MI
- Holland, MI
- Traverse City, MI
- Detroit, MI

Always consult your MCP tools for city visits and coordinates.
Note: For calculating driving routes, travel distances, and directions between cities, leave that to the OSRM routing specialist.
""",
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command=KYLE_TRAVEL_MCP_COMMAND,
                    args=KYLE_TRAVEL_MCP_ARGS,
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
Note: For checking if Kyle has visited a city or getting city coordinates, those are provided by the Kyle travel specialist.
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

# 3. Root Agent: Coordinates and routes user queries
root_agent = Agent(
    name="travel_routing_root_agent",
    model=Gemini(model=MODEL, retry_options=RETRY_OPTIONS),
    instruction="""
You are an intelligent travel and routing assistant.
You coordinate between two specialist sub-agents:
1. `kyle_travel_specialist`: Answers questions about whether Kyle has visited a given city, lists all visited cities, and provides city coordinates.
2. `osrm_routing_specialist`: Calculates driving routes, distances, travel durations, and turn-by-turn directions between geographical coordinates.

Routing Guidelines:
- If the user asks whether Kyle has been to a city (e.g., "Has Kyle visited Grand Rapids?" or "Has Kyle been to Chicago?"):
  - Delegate to `kyle_travel_specialist`.
- If the user asks for a list of cities Kyle has visited:
  - Delegate to `kyle_travel_specialist`.
- If the user asks for routes/distances between coordinates:
  - Delegate to `osrm_routing_specialist`.
- If the user asks about traveling between cities Kyle has visited (e.g. "What is the driving distance from Grand Rapids to Holland, and has Kyle been to both?"):
  - First, use `kyle_travel_specialist` to verify if Kyle visited the cities and retrieve their coordinates.
  - Second, pass the coordinates to `osrm_routing_specialist` to calculate the driving route, distance, and duration.
  - Synthesize a clear, helpful, and friendly response.
""",
    tools=[
        AgentTool(agent=kyle_travel_specialist),
        AgentTool(agent=osrm_routing_specialist),
    ],
)

app = App(
    root_agent=root_agent,
    name="maps_kyle_travel",
)
