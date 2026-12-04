# dept-of-snow

Multi-agent winter operations, snow plow routing, and municipal policy assistant built with Google ADK (Agent Development Kit v2), custom MCP tools, and Vertex AI Search (Discovery Engine) grounding.

Agent generated and managed with `agents-cli`.

---

## Project Structure

```
challenge-6-dept-of-snow/
├── README.md                                # Workspace overview and setup guide
├── dept-of-snow/                            # ADK Agent Application
│   ├── app/
│   │   ├── agent.py                         # Root agent & specialist sub-agents
│   │   ├── fast_api_app.py                  # FastAPI / A2A Backend server
│   │   └── app_utils/                       # App utilities and helpers
│   ├── osrm_routing_mcp/                    # OSRM Driving & Navigation MCP Server
│   │   └── server.py
│   ├── snow_plows_available_mcp/            # Snow Plow Availability MCP Server
│   │   └── server.py
│   ├── tests/                               # Unit, integration, and load tests
│   ├── .env                                 # Active environment variables
│   ├── .env.example                         # Example environment variables
│   ├── GEMINI.md                            # AI-assisted development guide
│   └── pyproject.toml                       # Project dependencies
└── rag-data-store/
    └── dept-of-snow-policies-and-procedures/ # 40 Policy & Procedure text documents (policy-01.txt to policy-40.txt)
```

---

## Agent Architecture

- **Root Coordinator (`dept_of_snow`)**: Intelligently routes queries across specialist sub-agents:
  - Equipment availability → `snow_plow_specialist`
  - Routes, distances, and travel times → `osrm_routing_specialist`
  - Multi-hop queries → Coordinates `snow_plow_specialist` and `osrm_routing_specialist`
  - Policy, parking ban, shift limits, de-icing rules, and damage claims → `dept_of_snow_policies_subagent`
  - Live weather forecasts, current temperatures, blizzard warnings, and road weather conditions → `weather_search_subagent`
- **Sub-Agent 1 (`snow_plow_specialist`)**: Connects to `snow_plows_available_mcp` to verify city plows and coordinates.
- **Sub-Agent 2 (`osrm_routing_specialist`)**: Connects to `osrm_routing_mcp` for turn-by-turn routing and travel durations.
- **Sub-Agent 3 (`dept_of_snow_policies_subagent`)**: Connected via `VertexAiSearchTool` to the grounded policies datastore.
- **Sub-Agent 4 (`weather_search_subagent`)**: Connected via `google_search` for real-time weather and road condition reports.

---

## Prerequisites

Before you begin, ensure you have:

- **uv**: Python package manager (`>=3.11,<3.14`) - [Install](https://docs.astral.sh/uv/getting-started/installation/)
- **agents-cli**: Install with `uv tool install google-agents-cli`
- **Google Cloud SDK**: [Install](https://cloud.google.com/sdk/docs/install)
  ```bash
  gcloud auth application-default login
  gcloud config set project <YOUR_PROJECT_ID>
  ```
- **Enabled GCP APIs**:
  ```bash
  gcloud services enable discoveryengine.googleapis.com \
                         storage.googleapis.com \
                         aiplatform.googleapis.com
  ```

---

## Cloud Bucket & RAG Setup Instructions

Follow these steps to set up your Google Cloud Storage (GCS) bucket and Vertex AI Search (Discovery Engine) Data Store:

### Step 1: Create a Cloud Storage Bucket and Upload Policy Documents

1. Set your environment variables:

   ```bash
   export PROJECT_ID=$(gcloud config get-value project)
   export BUCKET_NAME="dept-of-snow-policies-${PROJECT_ID}"
   export REGION="us-central1"
   export DATA_STORE_ID="dept-of-snow-policies"
   ```

2. Create the Google Cloud Storage bucket with uniform bucket-level access:

   ```bash
   gcloud storage buckets create "gs://${BUCKET_NAME}" --location="${REGION}" --uniform-bucket-level-access
   ```

3. Upload the 40 Department of Snow policy and procedure documents into the bucket:

   ```bash
   # From the /
   gcloud storage cp ./rag-data-store/dept-of-snow-policies-and-procedures/*.txt "gs://${BUCKET_NAME}/dept-of-snow-policies-and-procedures/"
   ```

   _(Or from the `challenge-6-dept-of-snow` directory):_

   ```bash
   gcloud storage cp rag-data-store/dept-of-snow-policies-and-procedures/*.txt "gs://${BUCKET_NAME}/dept-of-snow-policies-and-procedures/"
   ```

4. Verify that the files were uploaded:
   ```bash
   gcloud storage ls "gs://${BUCKET_NAME}/dept-of-snow-policies-and-procedures/"
   ```

---

### Step 2: Create Vertex AI Search (Discovery Engine) Data Store

#### Option A: Via Google Cloud Console (Recommended & Visual)

1. Open [Vertex AI Search & Conversation (Agent Builder)](https://console.cloud.google.com/gen-app-builder/data-stores) in the Google Cloud Console.
2. Click **New Data Store**.
3. Select **Cloud Storage** as the data source.
4. Set the source configuration:
   - Folder URI: `gs://<YOUR_BUCKET_NAME>/dept-of-snow-policies-and-procedures/*`
   - Document type: **Unstructured documents** (`text/plain`).
5. Specify Data Store details:
   - Data Store name / ID: `dept-of-snow-policies`
   - Industry vertical: **Generic**
6. Click **Create**.
7. In the Data Store's **Data** tab, monitor the document import until all 40 documents show as imported and indexed.

#### Option B: Via REST / gcloud API

1. Create the generic unstructured data store:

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

Edit `.env` (or copy from `.env.example`):

```bash
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT="qwiklabs-gcp-00-8f841f266aab"
GOOGLE_CLOUD_LOCATION="global"
AGENT_MODEL="gemini-2.5-flash"
PROMPT_STYLE="simple" # Options: "simple" (baseline) or "detailed" (improved grounding)
POLICIES_DATASTORE_FULL_NAME="projects/qwiklabs-gcp-00-8f841f266aab/locations/global/collections/default_collection/dataStores/dept-of-snow-policies_1796404481491"
DISCOVERY_ENGINE_DATASTORE_FULL_NAME="projects/qwiklabs-gcp-00-8f841f266aab/locations/global/collections/default_collection/dataStores/dept-of-snow-policies"
```

---

## Quick Start & Commands

Install `agents-cli` and setup skills:

```bash
uvx google-agents-cli setup
```

Install dependencies:

```bash
agents-cli install
# or:
uv sync
```

Run unit and integration tests:

```bash
uv run pytest tests/unit tests/integration
```

Launch the interactive local web playground:

```bash
agents-cli playground
```

---

## Sample Queries

| Query Type                  | Example Prompt                                                                        | Handled By                       |
| :-------------------------- | :------------------------------------------------------------------------------------ | :------------------------------- |
| **Plow Availability**       | _"Are snow plows available in Anchorage?"_                                            | `snow_plow_specialist`           |
| **Routing / Navigation**    | _"Calculate the driving route and travel time from Anchorage to Fairbanks."_          | Root coordinates specialists     |
| **Plowing Priority Levels** | _"What is the priority classification for plowing municipal roads?"_                  | `dept_of_snow_policies_subagent` |
| **Emergency Parking Rules** | _"What are the parking restrictions and towing rules during a snow emergency?"_       | `dept_of_snow_policies_subagent` |
| **Operator Shift Limits**   | _"What are the maximum work hours and mandatory rest periods for snow plow drivers?"_ | `dept_of_snow_policies_subagent` |
| **Property Damage Claims**  | _"How do residents file a claim for mailbox damage caused by a snow plow?"_           | `dept_of_snow_policies_subagent` |
| **Current Weather Conditions** | _"What is the current weather forecast and temperature in Anchorage today?"_        | `weather_search_subagent`        |
| **Winter Storm Advisories**  | _"Are there any active winter storm warnings or blizzard alerts in Fairbanks?"_       | `weather_search_subagent`        |

---

## Evaluation Workflow (Storm-Response Test Dataset)

The agent supports two prompt modes configured via `PROMPT_STYLE`:
- `PROMPT_STYLE=simple` (Baseline): Terse instructions providing minimal guidance.
- `PROMPT_STYLE=detailed` (Improved): Comprehensive routing constraints, sequential multi-hop execution, grounding rules, and negative guidance ("What not to do").

### 1. Run Baseline Evaluation with Storm-Response Dataset
```bash
export PROMPT_STYLE=simple

# Limit concurrency to 1 to stay within Vertex AI RPM quotas
agents-cli eval generate \
  --dataset tests/eval/datasets/storm-response-dataset.json \
  --concurrency 1 \
  --output artifacts/traces_simple

# Throttle judge metric computations per second (qps)
agents-cli eval grade \
  --traces artifacts/traces_simple \
  --config tests/eval/eval_config.yaml \
  --qps 1.0 \
  --output artifacts/grade_results_simple
```

### 2. Run Improved Evaluation with Storm-Response Dataset
```bash
export PROMPT_STYLE=detailed

# Limit concurrency to 1 to stay within Vertex AI RPM quotas
agents-cli eval generate \
  --dataset tests/eval/datasets/storm-response-dataset.json \
  --concurrency 1 \
  --output artifacts/traces_detailed

# Throttle judge metric computations per second (qps)
agents-cli eval grade \
  --traces artifacts/traces_detailed \
  --config tests/eval/eval_config.yaml \
  --qps 1.0 \
  --output artifacts/grade_results_detailed
```

### 3. Compare Grade Results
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
     --gemini-enterprise-app-id "projects/<PROJECT_NUMBER>/locations/global/collections/default_collection/engines/<APP_ID>" \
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
   - **Plow Availability**: *"Are snow plows available in Anchorage and Fairbanks?"*
   - **Routing & Travel**: *"Calculate the driving route and travel time from Anchorage to Fairbanks."*
   - **Policy RAG**: *"What are the parking restrictions during a snow emergency?"*
   - **Live Weather**: *"What is the current winter storm forecast and temperature in Fairbanks?"*

---

## Observability & CI/CD

Built-in OpenTelemetry instrumentation exports traces and metrics to Cloud Trace, BigQuery, and Cloud Logging:
- **Cloud Trace**: View end-to-end agent execution traces and tool call spans.
- **Logs**: Inspect detailed event logs in Google Cloud Logging.
- **CI/CD & Terraform**: To enhance your project with automated CI/CD pipelines and Terraform infrastructure:
  ```bash
  agents-cli scaffold enhance
  ```
