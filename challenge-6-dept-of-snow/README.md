# Challenge 6: Department of Snow Multi-Agent System

An intelligent winter operations, snow plow routing, municipal policy, and live weather conditions assistant built with Google ADK (Agent Development Kit v2), custom Model Context Protocol (MCP) servers, Vertex AI Search (Discovery Engine) RAG grounding, and Google Search.

---

## Project Overview

The **Department of Snow** agent serves as a centralized operations coordinator for municipal winter storm management. It intelligently routes user requests across specialized sub-agents to handle equipment availability, turn-by-turn driving navigation, and policy inquiries.

### Key Capabilities

- **Snow Plow Availability**: Checks whether snow plows and winter fleet units are available in specific municipalities (e.g., Anchorage, Fairbanks) and retrieves city coordinates.
- **OSRM Routing & Navigation**: Calculates driving routes, travel durations, multi-stop itineraries, and distance matrices between coordinate pairs using Open Source Routing Machine (OSRM).
- **Policies & Procedures RAG Grounding**: Answers questions regarding snow removal priority classifications, storm activation levels, chemical de-icing guidelines, parking restrictions, driver shift limits, sidewalk obligations, and damage claim procedures.
- **Live Weather & Storm Conditions**: Retrieves real-time weather forecasts, current temperatures, active winter storm warnings, blizzard advisories, and road weather conditions using Google Search.

---

## Agent Architecture

```
                                      ┌─────────────────────────────────────────┐
                                      │      Root Agent: dept_of_snow           │
                                      │  (Coordinates & routes user queries)    │
                                      └────────────────────┬────────────────────┘
                                                           │
        ┌──────────────────────────────────┬───────────────┴───────────────┬──────────────────────────────────┐
        ▼                                  ▼                               ▼                                  ▼
┌─────────────────────────┐  ┌─────────────────────────┐  ┌─────────────────────────────┐  ┌─────────────────────────────┐
│  snow_plow_specialist   │  │ osrm_routing_specialist │  │dept_of_snow_policies_subagent│  │   weather_search_subagent   │
│                         │  │                         │  │                             │  │                             │
│ • Custom MCP Server:    │  │ • Custom MCP Server:    │  │ • Vertex AI Search Tool     │  │ • Google Search Tool        │
│   snow_plows_available  │  │   osrm_routing_mcp      │  │ • Discovery Engine Datastore│  │   (google_search)           │
│ • Checks city plows     │  │ • Driving routes        │  │ • Grounded Policy RAG       │  │ • Live storm advisories     │
│ • Coordinates lookup    │  │ • Distance matrices     │  │ • 40 Policy & Procedure docs│  │ • Current weather & temps   │
└─────────────────────────┘  └─────────────────────────┘  └─────────────────────────────┘  └─────────────────────────────┘
```

1. **Root Routing Agent (`dept_of_snow`)**:
   - Routes city equipment questions to `snow_plow_specialist`.
   - Routes route, distance, and duration calculations to `osrm_routing_specialist`.
   - Routes multi-step requests (e.g., "Check plows in Anchorage and Fairbanks and get the driving route between them") by orchestrating both specialists.
   - Routes policy, procedure, parking, and regulatory questions to `dept_of_snow_policies_subagent`.
   - Routes real-time weather forecasts, current temperatures, blizzard warnings, and road weather conditions to `weather_search_subagent`.

2. **Specialist Sub-Agent 1 (`snow_plow_specialist`)**:
   - Communicates via stdio with the custom `snow_plows_available_mcp` server.
   - Tools: `check_if_city_has_snow_plows`, `get_all_cities_with_snow_plows`.

3. **Specialist Sub-Agent 2 (`osrm_routing_specialist`)**:
   - Communicates via stdio with the custom `osrm_routing_mcp` server.
   - Tools: `calculate_route`, `calculate_multi_stop_route`, `calculate_distance_matrix`, `get_nearest_road`.

4. **Specialist Sub-Agent 3 (`dept_of_snow_policies_subagent`)**:
   - Grounded via `VertexAiSearchTool` with the Department of Snow policies and procedures datastore.
   - Covers 40 structured policy and procedure documents stored in `rag-data-store/dept-of-snow-policies-and-procedures/`.

5. **Specialist Sub-Agent 4 (`weather_search_subagent`)**:
   - Grounded via `google_search` for live web search.
   - Answers questions regarding real-time temperatures, winter storm warnings, blizzard alerts, and live road conditions.

---

## Directory Structure

```
challenge-6-dept-of-snow/
├── README.md                                # Project documentation and setup guide
├── dept-of-snow/                            # ADK Agent Application
│   ├── app/
│   │   ├── agent.py                         # Root agent and specialist sub-agents
│   │   ├── fast_api_app.py                  # FastAPI / A2A backend server
│   │   └── app_utils/                       # A2A and telemetry helpers
│   ├── osrm_routing_mcp/                    # OSRM Navigation MCP Server
│   │   └── server.py
│   ├── snow_plows_available_mcp/            # Snow Plow Availability MCP Server
│   │   └── server.py
│   ├── tests/
│   │   ├── unit/                            # Unit tests
│   │   └── integration/                     # Agent & server integration tests
│   ├── .env.example                         # Example environment variables
│   └── pyproject.toml                       # Python dependencies
└── rag-data-store/
    └── dept-of-snow-policies-and-procedures/ # Grounded RAG document library (policy-01 to policy-40)
```

---

## Prerequisites

1. **Python**: Python `>=3.11,<3.14` managed via [uv](https://docs.astral.sh/uv/).
2. **Google Cloud SDK**:
   ```bash
   gcloud auth application-default login
   gcloud config set project <YOUR_PROJECT_ID>
   ```
3. **Required Google Cloud APIs**:
   ```bash
   gcloud services enable discoveryengine.googleapis.com \
                          storage.googleapis.com \
                          aiplatform.googleapis.com
   ```

---

## Cloud Bucket & RAG Data Store Setup Instructions

Follow these steps to upload the policies and procedures documents to Google Cloud Storage and index them in a Vertex AI Search (Discovery Engine) Data Store.

### Step 1: Create a Cloud Storage Bucket and Upload Policy Documents

1. Set your environment variables:

   ```bash
   export PROJECT_ID=$(gcloud config get-value project)
   export BUCKET_NAME="dept-of-snow-policies-${PROJECT_ID}"
   export REGION="us-central1"
   export DATA_STORE_ID="dept-of-snow-policies"
   ```

2. Create the Cloud Storage bucket:

   ```bash
   gcloud storage buckets create "gs://${BUCKET_NAME}" --location="${REGION}" --uniform-bucket-level-access
   ```

3. Upload the 40 policy and procedure documents to the bucket:
   ```bash
   # From the challenge-6-dept-of-snow directory
   gcloud storage cp rag-data-store/dept-of-snow-policies-and-procedures/*.txt "gs://${BUCKET_NAME}/dept-of-snow-policies-and-procedures/"
   ```

---

### Step 2: Create Vertex AI Search (Discovery Engine) Data Store

#### Option A: Via Google Cloud Console (Visual / Recommended)

1. Open [Vertex AI Search & Conversation (Agent Builder)](https://console.cloud.google.com/gen-app-builder/data-stores) in the Google Cloud Console.
2. Click **New Data Store**.
3. Select **Cloud Storage** as the data source.
4. Configure the source:
   - Folder URI: `gs://<YOUR_BUCKET_NAME>/dept-of-snow-policies-and-procedures/*`
   - Document type: **Unstructured documents** (`text/plain`).
5. Specify Data Store details:
   - Data Store name / ID: `dept-of-snow-policies`
   - Industry vertical: **Generic**
6. Click **Create**.
7. In the Data Store's **Data** tab, verify that all 40 documents import and index successfully.

#### Option B: Via REST / gcloud API

1. Create the unstructured generic data store:

   ```bash
   TOKEN=$(gcloud auth application-default print-access-token)

   curl -X POST \
     -H "Authorization: Bearer ${TOKEN}" \
     -H "Content-Type: application/json" \
     "https://discoveryengine.googleapis.com/v1/projects/${PROJECT_ID}/locations/global/collections/default_collection/dataStores?dataStoreId=${DATA_STORE_ID}" \
     -d '{
       "displayName": "Department of Snow Policies and Procedures",
       "industryVertical": "GENERIC",
       "contentConfig": "CONTENT_REQUIRED",
       "solutionTypes": ["SOLUTION_TYPE_SEARCH"]
     }'
   ```

2. Import the policy files from Cloud Storage into branch 0:
   ```bash
   curl -X POST \
     -H "Authorization: Bearer ${TOKEN}" \
     -H "Content-Type: application/json" \
     "https://discoveryengine.googleapis.com/v1/projects/${PROJECT_ID}/locations/global/collections/default_collection/dataStores/${DATA_STORE_ID}/branches/0/documents:import" \
     -d '{
       "gcsSource": {
         "inputUris": ["gs/'"${BUCKET_NAME}"'/dept-of-snow-policies-and-procedures/*.txt"],
         "dataSchema": "content"
       },
       "reconciliationMode": "FULL"
     }'
   ```

---

### Step 3: Configure Environment Variables

In `challenge-6-dept-of-snow/dept-of-snow/.env`:

```bash
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT="<YOUR_PROJECT_ID>"
GOOGLE_CLOUD_LOCATION="global"
AGENT_MODEL="gemini-2.5-flash"
PROMPT_STYLE="simple" # Options: "simple" (baseline) or "detailed" (improved grounding)
POLICIES_DATASTORE_FULL_NAME="projects/<YOUR_PROJECT_ID>/locations/global/collections/default_collection/dataStores/dept-of-snow-policies_1796404481491"
```

---

## General Setup & Running the Agent

### 1. Install Dependencies

```bash
cd challenge-6-dept-of-snow/dept-of-snow
agents-cli install
# or using uv:
uv sync
```

### 2. Run Test Suite

```bash
uv run pytest tests/unit tests/integration
```

### 3. Launch Interactive Playground

```bash
agents-cli playground
```

### 4. Sample Queries to Test

| Query Type                     | Example Prompt                                                                                               | Routed Sub-Agent                                                    |
| :----------------------------- | :----------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------ |
| **Equipment Availability**     | _"Are snow plows available in Anchorage and Fairbanks?"_                                                     | `snow_plow_specialist`                                              |
| **Route & Distance**           | _"What is the driving distance and route from latitude 61.2181, longitude -149.9003 to 64.8378, -147.7164?"_ | `osrm_routing_specialist`                                           |
| **Multi-Agent Coordination**   | _"Check if Anchorage and Fairbanks have snow plows, and calculate the driving route between them."_          | Root coordinates `snow_plow_specialist` → `osrm_routing_specialist` |
| **Policy Inquiries**           | _"What is the priority system for snow plowing across municipal roads?"_                                     | `dept_of_snow_policies_subagent`                                    |
| **Parking & Towing Rules**     | _"What are the parking restrictions and towing rules during a declared snow emergency?"_                     | `dept_of_snow_policies_subagent`                                    |
| **Driver Shift Limits**        | _"What are the maximum work hours and mandatory rest periods for snow plow drivers?"_                        | `dept_of_snow_policies_subagent`                                    |
| **Current Weather Conditions** | _"What is the current weather forecast and temperature in Anchorage, Alaska today?"_                         | `weather_search_subagent`                                           |
| **Winter Storm Warnings**      | _"Are there any active winter storm or blizzard warnings in Fairbanks right now?"_                           | `weather_search_subagent`                                           |

---

## Prompt Modes & Evaluation Workflow

The agent supports two prompt modes controlled by the `PROMPT_STYLE` environment variable:

- `PROMPT_STYLE=simple` (Baseline): Extremely terse, minimal instructions ("Answer questions about plows, routes, policies, and weather using your tools") providing a baseline without routing constraints.
- `PROMPT_STYLE=detailed` (Improved): Rigorous coordinator instructions with explicit specialist delegation, sequential multi-hop orchestration (verifying plows first, then calculating routes), grounded policy constraints, and strict negative rules ("What not to do") designed to score significantly higher during evaluation.

### Datasets Available for Evaluation

- **Storm-Response Test Dataset** (`tests/eval/datasets/storm-response-dataset.json`): 15 comprehensive evaluation cases covering severe blizzard response, storm activation levels, hospital emergency corridors, brine pre-treatment, bridge freeze prevention, driver fatigue limits, inter-city routing between Anchorage and Fairbanks, and live weather advisories.
- **Basic Dataset** (`tests/eval/datasets/basic-dataset.json`): 10 standard functional test cases.

---

### Running Agent Evaluation with the Storm-Response Test Dataset

#### 1. Baseline Evaluation (`PROMPT_STYLE=simple`)

Generate evaluation traces and grade against the storm-response dataset:

```bash
cd challenge-6-dept-of-snow/dept-of-snow

export PROMPT_STYLE=simple

# Step 1: Generate baseline response traces (limit concurrency to avoid 429 quota rate limits)
agents-cli eval generate \
  --dataset tests/eval/datasets/storm-response-dataset.json \
  --concurrency 1 \
  --output artifacts/traces_simple

# Step 2: Grade the baseline traces (throttle qps to respect Gemini API limits)
agents-cli eval grade \
  --traces artifacts/traces_simple \
  --config tests/eval/eval_config.yaml \
  --qps 1.0 \
  --output artifacts/grade_results_simple
```

#### 2. Improved Evaluation (`PROMPT_STYLE=detailed`)

Re-evaluate the agent using the detailed instructions:

```bash
cd challenge-6-dept-of-snow/dept-of-snow

export PROMPT_STYLE=detailed

# Step 1: Generate improved response traces (limit concurrency to avoid 429 quota rate limits)
agents-cli eval generate \
  --dataset tests/eval/datasets/storm-response-dataset.json \
  --concurrency 1 \
  --output artifacts/traces_detailed

# Step 2: Grade the improved traces (throttle qps to respect Gemini API limits)
agents-cli eval grade \
  --traces artifacts/traces_detailed \
  --config tests/eval/eval_config.yaml \
  --qps 1.0 \
  --output artifacts/grade_results_detailed
```

#### 3. Compare Evaluation Results

Compare the baseline and improved evaluation grade outputs to measure gains:

```bash
agents-cli eval compare \
  artifacts/grade_results_simple/results_<timestamp>.json \
  artifacts/grade_results_detailed/results_<timestamp>.json
```

---

## Deployment & Gemini Enterprise Registration

Follow these steps to deploy the Department of Snow agent to **Agent Runtime** (Gemini Enterprise Agent Platform) and register it in the Gemini Enterprise workspace (based on Challenge 5 workflow).

### Prerequisites

- `uv` installed
- `agents-cli` installed (`uv tool install google-agents-cli`)
- `gcloud` installed and authenticated (`gcloud auth login` and `gcloud auth application-default login`)
- Access to a Gemini Enterprise app in your Google Cloud project

---

### Step 1: Deploy to Agent Runtime (Agent Platform Deployments)

```bash
cd challenge-6-dept-of-snow/dept-of-snow

# Ensure the active GCP project is set
gcloud config set project $(gcloud config get-value project)

# Deploy to Agent Runtime
agents-cli deploy --region us-central1 --no-confirm-project
```

> **Note:** This command packages the agent, provisions/updates the Agent Runtime deployment on Google Cloud, and outputs `deployment_metadata.json`.
>
> If you wish to check the status of a pending deployment:
>
> ```bash
> agents-cli deploy --status
> ```

---

### Step 2: Register in Gemini Enterprise

1. Identify or list your Gemini Enterprise App ID in the Cloud Console or CLI:

   ```bash
   agents-cli publish gemini-enterprise --list
   ```

   The App ID format is:
   `projects/<PROJECT_NUMBER>/locations/global/collections/default_collection/engines/<APP_ID>`

2. Register the deployed agent (ensure `--registration-type adk` and an explicit `--tool-description` are provided so Gemini Enterprise routes prompts correctly):
   ```bash
   agents-cli publish gemini-enterprise \
     --registration-type adk \
     --gemini-enterprise-app-id "projects/736317422944/locations/global/collections/default_collection/engines/gemini-enterprise-17964186_1796418659714" \
     --display-name "Department of Snow Operations Agent" \
     --description "Municipal winter storm operations assistant that answers questions about snow plow fleet availability, OSRM driving routes and distances between cities, municipal snow removal policies, priority road classifications, parking bans, sidewalk clearing, shift limits, property damage claims, and live weather conditions." \
     --tool-description "Handles queries about municipal winter operations, snow plow availability in cities (Anchorage, Fairbanks), driving navigation and route distances between coordinates, snow removal policies, priority road tiers, parking restrictions, and current weather advisories."
   ```

Because this is an Agent Runtime deployment, `agents-cli` auto-detects the deployment metadata from `deployment_metadata.json` and completes ADK registration automatically.

---

### Step 3: Verify in Gemini Enterprise Workspace

1. Open your **Gemini Enterprise workspace** in the Google Cloud Console or Gemini portal.
2. Select the **Department of Snow Operations Agent** from your app launcher / agent list.
3. Verify end-to-end functionality across all capabilities:
   - **Plow Availability**: _"Are snow plows available in Anchorage and Fairbanks?"_
   - **Routing & Travel**: _"Calculate the driving route and travel time from Anchorage to Fairbanks."_
   - **Policy RAG**: _"What are the parking restrictions during a snow emergency?"_
   - **Live Weather**: _"What is the current winter storm forecast and temperature in Fairbanks?"_

---

## Observability & CI/CD

Built-in OpenTelemetry instrumentation exports traces and metrics to Cloud Trace, BigQuery, and Cloud Logging:

- **Cloud Trace**: View end-to-end agent execution traces and tool call spans.
- **Logs**: Inspect detailed event logs in Google Cloud Logging.
- **CI/CD & Terraform**: To enhance your project with automated CI/CD pipelines and Terraform infrastructure:
  ```bash
  agents-cli scaffold enhance
  ```
