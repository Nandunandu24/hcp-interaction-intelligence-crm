# AI-First CRM – HCP Interaction Intelligence

An AI-first CRM module for Healthcare Professional (HCP) interaction management. Built for pharmaceutical or life-sciences field sales representatives to quickly and cleanly log interactions with doctors. 

The application supports logging through two modes: a manual structured form and a conversational AI assistant.

---

## Business Problem & Context
Sales representatives frequently meet with Healthcare Professionals (HCPs) and must log details including topics discussed (e.g. products, patient adherence), sentiment, materials shared (brochures, studies), samples distributed, and follow-up activities. Manual form entry can be tedious and prone to incomplete entries. This module provides a conversational AI assistant that extracts structured fields from natural language text, populates the CRM form automatically for review, and logs it upon confirmation.

---

## Tech Stack
* **Frontend**: React (Vite), Redux Toolkit (state management), Axios (API client), Lucide React (icons), Vanilla CSS (premium styling).
* **Backend**: Python 3.12, FastAPI, SQLAlchemy, PostgreSQL (JSONB columns for lists/samples).
* **AI Engine**: LangGraph StateGraph (agent workflow), LangChain (integrations), Groq API (`llama-3.1-8b-instant`), with **Hybrid Lexical BM25 + LLM Semantic Search**.

---

## Role of the LangGraph Agent in HCP Interaction Management

The LangGraph agent serves as the core orchestrator of the conversational CRM flow, acting as a bridge between unstructured natural language input from sales representatives and the structured database schema. 

Specifically, it manages:
1. **State Preservation (Session Memory)**: Through a SQLite/Memory saver checkpointer, the agent remembers the context of the conversation, such as the currently active interaction ID (`interaction_id`) and the HCP being discussed (`hcp_id`).
2. **Intent Classification & Routing**: Classifies user queries (searching, logging, editing, scheduling followups) and routes them through a state-controlled workflow.
3. **Safety Confirmation Gates**: Uses a conditional edge to intercept logging actions, forcing a confirmation step (`requires_confirmation`) where the user reviews extracted fields before any database writes are committed.

---

## Detailed Specification of the Five LangGraph Tools

All tools are implemented as LangChain-compatible `@tool` definitions:

1. **`log_interaction` (Log Interaction)**:
   * **Capture & Extraction**: Captured from the rep's description. The agent uses the `EXTRACTION_SYSTEM_PROMPT` to extract key CRM entities (HCP Name, Interaction Type, Topics, Materials Shared, Samples Distributed, Sentiment, Outcomes, Follow-up).
   * **Date & Time Resolution**: Normalizes temporal references (e.g. "today at 3:30 PM" ➔ `2026-07-15`, `15:30:00`).
   * **Entity Validation & Mapping**: Searches the database for matching HCPs to map the name to a valid `hcp_id`.
   * **AI Summarization**: Automatically invokes the `summarize_interaction` tool at the database layer to write a professional, concise executive summary into the record's `ai_summary` field.

2. **`edit_interaction` (Edit Interaction)**:
   * **Context-Aware Modification**: Allows modifications to an existing logged interaction. If the user does not specify an ID, the tool retrieves the latest `interaction_id` from the session state memory.
   * **Delta Updates**: Parses the requested changes (e.g. `"change the sentiment to neutral"` ➔ `{"sentiment": "Neutral"}`) and updates only those specific columns.
   * **JSONB Mutability Safeguard**: Since columns like `samples_distributed` and `materials_shared` are stored as `JSONB`, the tool utilizes SQLAlchemy's `flag_modified` wrapper to force a database write on mutable fields.
   * **Capitalization Normalization**: Normalizes categories (e.g., converts `"positive"` or `"neutral"` to `"Positive"` or `"Neutral"`).

3. **`search_hcp` (HCP Search - Hybrid BM25 & Semantic Search)**:
   * **Lexical BM25**: Tokenizes the query and ranks matching HCPs using a pure Python Best Matching 25 scoring algorithm (calculating term frequency, document frequency, and document length).
   * **LLM Semantic Ranker**: Sends the query and a list of candidate HCPs to the LLM to score semantic matching (e.g. mapping `"heart doctor"` ➔ Specialty: `Cardiology`).
   * **Relative Thresholding**: Filters out low-scoring noise using a relative threshold (matches must score at least 35% of the top-ranking match).

4. **`create_followup` (Schedule Follow-up)**:
   * **Relative Date Parsing**: Leverages Python's datetime utilities to resolve relative date descriptions (e.g. `"next week"` ➔ system date + 7 days) and stores the absolute resolved date in PostgreSQL.
   * **Database Linking**: Links the followup task directly to the active interaction ID and HCP.

5. **`summarize_interaction` (Summarize Interaction)**:
   * **Groq Synthesis**: Takes the structured interaction details and prompts the LLM to write a professional 2-3 sentence executive summary for medical/sales directors.

---

## Project Structure

```
LogExtraction/
│
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   │   ├── graph.py
│   │   │   ├── prompts.py
│   │   │   └── state.py
│   │   ├── api/
│   │   │   ├── agent_routes.py
│   │   │   ├── followup_routes.py
│   │   │   ├── hcp_routes.py
│   │   │   └── interaction_routes.py
│   │   ├── models/
│   │   │   ├── followup.py
│   │   │   ├── hcp.py
│   │   │   └── interaction.py
│   │   ├── schemas/
│   │   │   ├── agent.py
│   │   │   ├── followup.py
│   │   │   ├── hcp.py
│   │   │   └── interaction.py
│   │   ├── services/
│   │   │   └── llm_service.py
│   │   ├── tools/
│   │   │   ├── create_followup.py
│   │   │   ├── edit_interaction.py
│   │   │   ├── log_interaction.py
│   │   │   ├── search_hcp.py
│   │   │   └── summarize_interaction.py
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── .env.example
│   ├── .env
│   ├── requirements.txt
│   └── verify_agent_flow.py
│
└── frontend/
    ├── src/
    │   ├── components/
    │   │   ├── AIAssistant.jsx
    │   │   └── InteractionForm.jsx
    │   ├── redux/
    │   │   ├── chatSlice.js
    │   │   ├── interactionSlice.js
    │   │   └── store.js
    │   ├── App.jsx
    │   ├── index.css
    │   └── main.jsx
    ├── .env.example
    ├── .env
    ├── index.html
    ├── package.json
    └── vite.config.js
```

---

## Installation & Setup

### 1. PostgreSQL Database Setup
Ensure PostgreSQL is running locally on port 5432. Connect to it and verify or create the `hcp_crm` database.
Default credentials used:
* **Host**: `localhost:5432`
* **Username**: `postgres`
* **Password**: `postgres`
* **Database**: `hcp_crm`

*Note: The database tables and seed data will be initialized automatically on backend startup.*

### 2. Backend Setup
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Populate the `.env` file (copy from `.env.example`) with your Groq API Key:
   ```env
   GROQ_API_KEY=gsk_your_actual_groq_api_key_here
   GROQ_MODEL=gemma2-9b-it
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/hcp_crm
   FRONTEND_URL=http://localhost:5173
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### 3. Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Ensure the `.env` file matches:
   ```env
   VITE_API_BASE_URL=http://localhost:8000
   ```
3. Install dependencies:
   ```bash
   npm install
   ```

---

## How to Run

### Run Backend
In the `backend` directory, run:
```bash
python -m app.main
```
The server will start at `http://localhost:8000`.

### Run Frontend
In the `frontend` directory, run:
```bash
npm run dev
```
The application will start at `http://localhost:5173`.

---

## API Endpoints

* **`GET /health`**: Returns system configuration state.
* **`GET /api/hcps`**: Lists all seeded HCP records.
* **`GET /api/hcps/search?query=`**: Searches HCPs.
* **`POST /api/interactions`**: Logs a manual interaction.
* **`GET /api/interactions`**: Fetches alllogged interactions.
* **`PUT /api/interactions/{id}`**: Updates fields of a specific interaction.
* **`POST /api/followups`**: Schedules a follow-up action.
* **`POST /api/agent/chat`**: Calls the LangGraph agent for chat conversations.

---

## Demo Flow & Verification Sequence

To verify the agent works, you can run the automated script in the `backend` folder:
```bash
python verify_agent_flow.py
```

It validates this exact sequence:
1. **HCP Search**: Send `"Find Dr. Rajesh"` ➔ routes to `search_hcp`.
2. **AI Extraction**: Send `"Met Dr. Rajesh today. Discussed CardioPlus and patient adherence. He was positive about the product. Shared the CardioPlus brochure and distributed 2 samples. Follow up next week."` ➔ returns structured extraction and requests confirmation (no database insert yet).
3. **Confirm & Log**: Send `"Confirm log"` ➔ executes `log_interaction`, inserts record in PostgreSQL, and saves the interaction ID in the session context.
4. **Edit Sentiment**: Send `"Change the sentiment to neutral"` ➔ automatically edits the current interaction (updates sentiment in DB to Neutral).
5. **Schedule Follow-up**: Send `"Schedule a follow up next week"` ➔ schedules followup task in PostgreSQL linked to the current interaction.
6. **Summarize**: Send `"Summarize my last interaction"` ➔ calls `summarize_interaction` using Groq model for a sales report.
