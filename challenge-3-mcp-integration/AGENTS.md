# Challenge 3: External Systems with MCP Integration

## Agent Architecture Overview

This project implements an ADK multi-agent system integrating two custom MCP servers:

```mermaid
graph TD
    User([User]) --> RootAgent[Root Agent: travel_routing_root_agent]
    RootAgent -->|Check Visited Cities & Coordinates| TravelAgent[Kyle Travel Specialist: kyle_travel_specialist]
    RootAgent -->|Compute Driving Routes & Distances| OSRMAgent[OSRM Routing Specialist: osrm_routing_specialist]
    TravelAgent -->|Stdio Process| TravelMCP[Custom FastMCP Server<br/>kyle_travel_mcp/server.py]
    OSRMAgent -->|Stdio Process| CustomOSRMMCP[Custom FastMCP Server<br/>osrm_routing_mcp/server.py]
    CustomOSRMMCP -->|HTTP REST| OSRMService[OSRM API Service<br/>https://project-osrm.org/docs/v26.6.1/http]
```

### Agents

1. **`travel_routing_root_agent` (Root Agent)**
   - **Role**: Routes and coordinates questions between the travel history specialist and the routing specialist.
   - **Tools**: `AgentTool(agent=kyle_travel_specialist)` and `AgentTool(agent=osrm_routing_specialist)`.

2. **`kyle_travel_specialist` (Sub-Agent)**
   - **Role**: Tracks and queries whether Kyle has visited specific cities and returns city details & coordinates.
   - **MCP Server**: `kyle_travel_mcp/server.py` (Stdio).
   - **Visited Cities**: Grand Rapids, MI; Holland, MI; Traverse City, MI; Detroit, MI.
   - **Tools**: `check_if_kyle_visited_city`, `get_all_cities_kyle_visited`.

3. **`osrm_routing_specialist` (Sub-Agent)**
   - **Role**: Computes driving directions, travel durations, and distances between geographic coordinates.
   - **MCP Server**: `osrm_routing_mcp/server.py` (Stdio).
   - **Tools**: `calculate_route`, `calculate_multi_stop_route`, `calculate_distance_matrix`, `get_nearest_road`.
