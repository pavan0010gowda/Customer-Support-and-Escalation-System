# NovaTech Gadgets — Customer Support & Escalation System

A Docker-first, multi-agent **Customer Support & Escalation System** built with **CrewAI**, **LangGraph**, **A2A Protocol (`a2a-sdk`)**, **ChromaDB**, **Groq (`llama-3.3-70b-versatile`)**, **FastAPI**, **n8n**, and **Streamlit**.

---

## 1. Problem & Core Goals

Customer support automation often hallucinates answers or repeats outdated FAQ claims that violate official company policies. This system solves that with grounded RAG retrieval, strict authority resolution, and human-in-the-loop email approval:

- **Strict Grounding (No Guessing):** Answers are generated strictly from NovaTech company documents with `[File Name, Page X / Section Y]` citations.
- **Authority Hierarchy (`Policy > Manual > FAQ`):** Automatically detects and rewrites policy/manual violations (e.g., an FAQ promising a `30-day refund` is rewritten to `14-day refund with original receipt`, and an FAQ claiming NovaWatch X is `safe for swimming` is rewritten to `IPX4 splash-resistant only — NOT swim-proof`).
- **Safe Escalation:** Missing evidence (e.g., *international corporate bulk tax exemptions*) or unresolved conflicts trigger `status = "exception"` with a clear `escalation_reason`.
- **Human-in-the-Loop Gate:** No customer email is sent until a human supervisor reviews the draft, citations, and conflict rewrite log via email and clicks **Approve** in **n8n**.

---

## 2. Three Agents & Shared State

1. **Query Classifier (`CrewAI` — inside `langgraph-app`)**
   - Labels incoming support tickets strictly as `product`, `billing`, or `exception`.
2. **Support Specialist (`a2a-sdk` — standalone `a2a-specialist` container on port `8001`)**
   - Exposes standard A2A Agent Card (`/.well-known/agent.json` and `/.well-known/agent-card.json`) and A2A JSON-RPC endpoint (`/`).
   - Queries **ChromaDB** (`all-MiniLM-L6-v2` embeddings) across Policy, Manual, and FAQ PDFs.
   - Returns grounded draft + exact citations + `conflict_flag` + `missing_evidence`.
3. **Policy Reviewer (`CrewAI` — inside `langgraph-app`)**
   - Enforces **`Policy > Manual > FAQ`**.
   - Rewrites any policy- or manual-violating promises and logs exact edits in `changes_made`.
   - Escalates missing evidence or unresolved conflicts (`status = "exception"`).

All three operate over LangGraph's shared `SupportState`:
`ticket`, `label`, `evidence`, `draft`, `status`, `citations`, `conflict_flag`, `changes_made`, `escalation_reason`.

---

## 3. Architecture

![NovaTech Customer Support Architecture](docs/architecture_diagram.png)

```mermaid
flowchart LR
    UI["streamlit-ui (:8501)"] -->|POST /process-ticket| LG
    UI -->|POST /webhook/support-ticket| N8N
    N8N["n8n (:5678)<br/>Webhook + Email + Wait + Branch"] -->|POST /process-ticket| LG

    subgraph LG["langgraph-app (:8000) — FastAPI + LangGraph"]
        C["1. Query Classifier<br/>(CrewAI + Groq)"] -->|product / billing| A2AC["2. A2A Client<br/>(a2a-sdk)"]
        C -->|exception| ESC["Escalate Node"]
        A2AC --> PR["3. Policy Reviewer<br/>(CrewAI: Policy > Manual > FAQ)"]
        PR -->|exception| ESC
        PR -->|ready_for_approval| FIN["Finalize Node"]
    end

    A2AC <-->|A2A JSON-RPC<br/>http://a2a-specialist:8001| A2AS["a2a-specialist (:8001)<br/>a2a-sdk + ChromaDB + MiniLM"]
    N8N -->|Approve -> Email Customer + POST /log-outcome| CSV["logs/ticket_outcomes.csv"]
    N8N -->|Reject -> No Customer Email + POST /log-outcome| CSV
```

---

## 4. Project Structure

```text
├── Dockerfile                       # Shared Python 3.11 image + pre-cached all-MiniLM-L6-v2
├── docker-compose.yml               # 4 services on support-net: a2a-specialist, langgraph-app, n8n, streamlit-ui
├── requirements.txt
├── .env.example
├── a2a_specialist/                  # Standalone A2A server + ChromaDB RAG
│   ├── entrypoint.py                # Auto-runs scripts/ingest_docs.py if chroma_db is empty
│   ├── server.py                    # A2A Agent Card + JSON-RPC routes
│   ├── agent_executor.py            # SupportSpecialistExecutor + Groq grounded drafting
│   └── rag.py                       # ChromaDB cosine retrieval with citation metadata
├── app/                             # FastAPI + LangGraph + CrewAI backend
│   ├── state.py                     # SupportState TypedDict + Pydantic API schemas
│   ├── crew_agents.py               # CrewAI Query Classifier & Policy Reviewer
│   ├── a2a_client.py                # a2a-sdk ClientFactory client
│   ├── graph.py                     # LangGraph StateGraph orchestration
│   ├── outcome_logger.py            # CSV logger -> logs/ticket_outcomes.csv
│   └── main.py                      # /health, /process-ticket, /log-outcome, /outcomes
├── shared/groq_config.py            # Groq key validation, model fallback, transient retries
├── data/docs/                       # NovaTech PDF & Markdown docs (Policy, Manual, FAQ)
├── n8n/customer_support_workflow.json
├── ui/streamlit_app.py              # Viva demo GUI
├── scripts/
│   ├── generate_sample_docs.py
│   ├── ingest_docs.py
│   ├── generate_diagram.py
│   └── run_demo_cases.py            # Executes 4 verification scenarios -> evidence/
└── evidence/SCREENSHOT_CHECKLIST.md
```

---

## 5. Docker Setup & Quick Start

### Step 1: Configure `.env`
```bash
cp .env.example .env
```
Edit `.env` and fill in your `GROQ_API_KEY` (and Gmail credentials when testing real email approvals):
- `GROQ_API_KEY=...`
- `GROQ_MODEL=llama-3.3-70b-versatile` *(if unavailable on your Groq key, [`shared/groq_config.py`](shared/groq_config.py) automatically falls back to an active model on your key such as `qwen/qwen3.8-27b`)*
- `SUPERVISOR_EMAIL=...`
- `TEST_CUSTOMER_EMAIL=...`
- `GMAIL_USER=...`
- `GMAIL_APP_PASSWORD=...`

### Step 2: Build & Boot All 4 Containers
```bash
docker compose up --build -d
docker compose ps
```
Expected health & startup sequence:
1. `a2a-specialist` (`:8001`) auto-ingests `data/docs/*.pdf` into `./chroma_db` if empty and turns `healthy` (`/.well-known/agent.json`).
2. `langgraph-app` (`:8000`) boots once `a2a-specialist` is `healthy`.
3. `n8n` (`:5678`) and `streamlit-ui` (`:8501`) boot once `langgraph-app` is `healthy`.

### Step 3: Run the 4 Verification Scenarios
```bash
docker compose exec langgraph-app python scripts/run_demo_cases.py
```
Outputs are saved to `evidence/demo_results.json` and `evidence/demo_summary.md`.

### Step 4: Live Viva Demo UI
Open **http://localhost:8501** in your browser to test the 4 demo presets, inspect `changes_made` and RAG citations, or trigger the n8n workflow.

---

## 6. n8n Import & Gmail App Password Setup

1. **Create a Gmail App Password:**
   - Enable **2-Step Verification** on your Google account.
   - Visit Google Account > Security > **App passwords**, create one for `"Mail"` / `"n8n Support"`, and copy the 16-character password into `.env` (`GMAIL_APP_PASSWORD`).
2. **Import the Workflow into n8n (`http://localhost:5678`):**
   - Open `http://localhost:5678` and complete initial owner setup if prompted.
   - Click **Workflows > Add workflow > Import from File** and select `n8n/customer_support_workflow.json`.
3. **Create the Gmail SMTP Credential in n8n:**
   - Open **Credentials > Add Credential > SMTP**:
     - **User:** your `GMAIL_USER` email
     - **Password:** your 16-character `GMAIL_APP_PASSWORD`
     - **Host:** `smtp.gmail.com`
     - **Port:** `465` (with **SSL/TLS** enabled)
   - Select this credential on both **Email Supervisor for Approval** and **Send Approved Email to Customer**.
4. **Activate & Test:**
   - Toggle the workflow **Active** (top-right switch).
   - Send a ticket via Streamlit (`Trigger n8n Email Flow`) or `curl`:
     ```bash
     curl -X POST http://localhost:5678/webhook/support-ticket \
       -H "Content-Type: application/json" \
       -d '{"customer_email":"customer@example.com","subject":"Refund request","message":"Can I return opened NovaBuds Pro ear tips after 20 days without a receipt?"}'
     ```
   - Check the **Supervisor** inbox, click **Approve & Send to Customer** (or **Reject Draft**), and inspect `logs/ticket_outcomes.csv`.

---

## 7. Evidence & Verified Outputs

Verified live via `docker compose up --build -d` and `docker compose exec -T langgraph-app python scripts/run_demo_cases.py`:

- **All 4 Docker services healthy/running:**
  - `a2a-specialist` (`:8001`, healthy; auto-ingested 12 section chunks into `chroma_db`; serves `/.well-known/agent.json` & `/.well-known/agent-card.json`)
  - `langgraph-app` (`:8000`, healthy; depends on `a2a-specialist` healthy)
  - `n8n` (`:5678`, running)
  - `streamlit-ui` (`:8501`, running)
- **Verified 4 Demo Case Results** (saved in [evidence/demo_results.json](evidence/demo_results.json) & [evidence/demo_summary.md](evidence/demo_summary.md)):
  1. **`CASE_1_STANDARD_PRODUCT` (`DEMO-001`):** `label=product`, `status=ready_for_approval`, `conflict_flag=False`, `changes_made=[]`, grounded in `[product_manual.pdf, Page 1 / Section 1.1 & 1.2]`.
  2. **`CASE_2_POLICY_VS_FAQ_REFUND` (`DEMO-002`):** `label=billing`, `status=ready_for_approval`, `conflict_flag=True`, `changes_made` (4 edits) — overrode FAQ's `30-day` / `no receipt` / `opened accessories` claims with `14-day refund with original receipt` and `non-refundable opened accessories` citing `[company_policy.pdf, Page 1 / Section 1.1 & 1.2]`.
  3. **`CASE_3_MANUAL_VS_FAQ_SWIMMING` (`DEMO-003`):** `label=product`, `status=ready_for_approval`, `conflict_flag=True`, `changes_made` (3 edits) — overrode FAQ's `safe for swimming` claim with `IPX4 splash-resistant only — NOT waterproof or swim-proof` and liquid-damage warranty exclusion citing `[product_manual.pdf, Page 2 / Section 2.2]` and `[company_policy.pdf, Page 2 / Section 2.1]`.
  4. **`CASE_4_MISSING_EVIDENCE` (`DEMO-004`):** `label=billing`, `status=exception`, `conflict_flag=False`, `citations=[]`, `escalation_reason="No retrieved passage meets the relevance threshold for this topic."` (ChromaDB max cosine similarity `0.2387 < 0.28`).

See [evidence/SCREENSHOT_CHECKLIST.md](evidence/SCREENSHOT_CHECKLIST.md) for the exact viva & report screenshots to attach.
