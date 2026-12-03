# Challenge 3: External Systems with MCP Integration

An ADK agentic multi-agent system integrating custom Python FastMCP servers:
1. **Kyle Travel MCP Server (`kyle_travel_mcp/server.py`)**: Checks whether Kyle has visited specific cities (Grand Rapids, MI; Holland, MI; Traverse City, MI; Detroit, MI) and provides their coordinates.
2. **OSRM Routing MCP Server (`osrm_routing_mcp/server.py`)**: Computes routes, driving directions, travel durations, and distances via [OSRM HTTP API v26.6.1](https://project-osrm.org/docs/v26.6.1/http).

## Architecture

- **Root Agent**: `travel_routing_root_agent`
- **Sub-Agent 1**: `kyle_travel_specialist` (uses `kyle_travel_mcp`)
- **Sub-Agent 2**: `osrm_routing_specialist` (uses `osrm_routing_mcp`)

## Setup & Running

```bash
cd challenge-3-mcp-integration
source .venv/bin/activate
agents-cli playground
```

### Example Test Queries

- `"Has Kyle been to Grand Rapids, MI?"`
- `"Has Kyle visited Chicago, IL?"`
- `"Which cities in Michigan has Kyle visited?"`
- `"Has Kyle been to Holland and Grand Rapids, and what is the driving distance between them?"`
