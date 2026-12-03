# Challenge 2: RAG + Google Search with ADK (Ultra Zone, California)

This project extends an ADK v2 agent with grounding tools:
- **Private RAG pipeline**: Searches internal/local documents about the fictional enclave of **Ultra Zone, California** using Vertex AI Search (Discovery Engine).
- **Google Search**: Live web search for up-to-date public information, travel advisories, and current events.

---

## Agent Architecture: `ultra_zone_chat`

- **Root agent (`ultra_zone_chat`)**:
  - Directs questions about internal, local, or historical Ultra Zone knowledge to `ultra_zone_private_docs_subagent`.
  - Directs current events, public news, or external questions to `ultra_zone_web_search_subagent`.
  - Uses `AgentTool` wrappers for specialist subagents to avoid built-in tool delegation limits.
- **Specialist agent 1 (`ultra_zone_private_docs_subagent`)**:
  - Uses Discovery Engine datastore tool (`VertexAiSearchTool`) connected to the Ultra Zone FAQ datastore.
- **Specialist agent 2 (`ultra_zone_web_search_subagent`)**:
  - Uses Google Search tool (`google_search`).

---

## Prerequisites

1. Python virtual environment with ADK installed (`>=3.11,<3.14`).
2. Google Cloud project with billing and Application Default Credentials (ADC) configured:
   ```bash
   gcloud auth application-default login
   gcloud config set project <YOUR_PROJECT_ID>
   ```
3. Enabled APIs:
   ```bash
   gcloud services enable discoveryengine.googleapis.com \
                          storage.googleapis.com \
                          aiplatform.googleapis.com
   ```

---

## Cloud Bucket & RAG Setup Instructions

Follow these steps to set up your Google Cloud Storage bucket and Vertex AI Search (Discovery Engine) Data Store:

### Step 1: Create a Cloud Storage Bucket and Upload FAQs

1. Choose a unique bucket name and set environment variables:
   ```bash
   export PROJECT_ID=$(gcloud config get-value project)
   export BUCKET_NAME="ultra-zone-faqs-${PROJECT_ID}"
   export REGION="us-central1"
   export DATA_STORE_ID="ultra-zone-faqs"
   ```

2. Create the Cloud Storage bucket:
   ```bash
   gcloud storage buckets create "gs://${BUCKET_NAME}" --location="${REGION}" --uniform-bucket-level-access
   ```

3. Upload the 50 Ultra Zone FAQ documents into the bucket:
   ```bash
   # From the challenge-2-rag-and-search directory
   gcloud storage cp rag-data-store/ultra-zone-california-faqs/*.txt "gs://${BUCKET_NAME}/ultra-zone-california-faqs/"
   ```

---

### Step 2: Create Vertex AI Search (Discovery Engine) Data Store

#### Option A: Via Google Cloud Console (Recommended & Visual)

1. Open [Vertex AI Search & Conversation (Agent Builder)](https://console.cloud.google.com/gen-app-builder/data-stores) in the Google Cloud Console.
2. Click **New Data Store**.
3. Select **Cloud Storage** as the data source.
4. Set the source configuration:
   - Folder URI: `gs://<YOUR_BUCKET_NAME>/ultra-zone-california-faqs/*`
   - Document type: **Unstructured documents** (text/plain).
5. Specify Data Store details:
   - Data Store name / ID: `ultra-zone-faqs`
   - Industry vertical: **Generic**
6. Click **Create**.
7. In the Data Store's **Data** tab, monitor the document import until the 50 documents show as imported and indexed.

#### Option B: Via REST / gcloud API

1. Create the generic unstructured data store:
   ```bash
   TOKEN=$(gcloud auth application-default print-access-token)

   curl -X POST \
     -H "Authorization: Bearer ${TOKEN}" \
     -H "Content-Type: application/json" \
     "https://discoveryengine.googleapis.com/v1/projects/${PROJECT_ID}/locations/global/collections/default_collection/dataStores?dataStoreId=${DATA_STORE_ID}" \
     -d '{
       "displayName": "Ultra Zone California FAQs",
       "industryVertical": "GENERIC",
       "contentConfig": "CONTENT_REQUIRED",
       "solutionTypes": ["SOLUTION_TYPE_SEARCH"]
     }'
   ```

2. Import the FAQ files from Cloud Storage:
   ```bash
   curl -X POST \
     -H "Authorization: Bearer ${TOKEN}" \
     -H "Content-Type: application/json" \
     "https://discoveryengine.googleapis.com/v1/projects/${PROJECT_ID}/locations/global/collections/default_collection/dataStores/${DATA_STORE_ID}/branches/0/documents:import" \
     -d '{
       "gcsSource": {
         "inputUris": ["gs/'"${BUCKET_NAME}"'/ultra-zone-california-faqs/*.txt"],
         "dataSchema": "content"
       },
       "reconciliationMode": "FULL"
     }'
   ```

---

### Step 3: Configure Environment Variables

Construct the full Discovery Engine resource name:
```bash
export GOOGLE_GENAI_USE_VERTEXAI=true
export GOOGLE_CLOUD_PROJECT="${PROJECT_ID}"
export GOOGLE_CLOUD_LOCATION="global"
export DISCOVERY_ENGINE_DATASTORE_FULL_NAME="projects/${PROJECT_ID}/locations/global/collections/default_collection/dataStores/${DATA_STORE_ID}"
```

*(Optional) Override model (default is `gemini-4-hydrogen` or another Gemini model such as `gemini-2.5-flash`):*
```bash
export ULTRA_ZONE_MODEL="gemini-2.5-flash"
```

---

## Running and Testing the Agent

### Using `agents-cli`

1. Install package dependencies:
   ```bash
   agents-cli install
   ```

2. Test private document queries (handled by `ultra_zone_private_docs_subagent`):
   ```bash
   agents-cli run "What is Ultra Zone famous for?" --app-name ultra_zone_chat
   agents-cli run "What are the Lumina Geothermal Biodomes?" --app-name ultra_zone_chat
   ```

3. Test live web search queries (handled by `ultra_zone_web_search_subagent`):
   ```bash
   agents-cli run "What is the current weather forecast for Inyo County California this week?" --app-name ultra_zone_chat
   ```

4. Launch interactive playground:
   ```bash
   agents-cli playground
   ```
