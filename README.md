# GST-Memory AI — Intelligent GST Compliance Memory Agent

> **HackWithHyderabad 4.0 Project** | Built with **Hindsight by Vectorize**, **Groq (`openai/gpt-oss-120b`)**, **Python**, **Streamlit**, **Pandas**, and **Plotly**.

---

## 1. Problem Statement & Core Innovation

Indian Chartered Accountants (CAs) manage monthly and annual GST compliance (GSTR-1, GSTR-3B, GSTR-9, ITC reconciliations, e-way bills, RCM, and notices) across dozens of SME clients. Traditional AI chatbots are **stateless**: they only reason over the active chat window and forget what happened three filing periods ago or whether a previous vendor follow-up actually worked.

**GST-Memory AI** gives the CA assistant **persistent, client-isolated, outcome-aware memory** powered by **Hindsight by Vectorize**:

1. **Remembers client-specific compliance history** in isolated per-client Hindsight memory banks (`gst-memory-ai-<client_id>`).
2. **Retrieves only relevant historical memories** via Hindsight's `recall()` (TEMPR multi-strategy semantic, keyword, entity-graph, and temporal retrieval) before generating recommendations.
3. **Detects repeating root causes** (e.g., the same supplier repeatedly delaying GSTR-1 filings) while refusing to flag clean or single-incident clients as recurring.
4. **Learns from resolution outcomes**: when a CA records that a previous corrective action failed or proved insufficient, Hindsight retains that outcome and subsequent analyses automatically escalate to stronger operational controls—without modifying LLM weights.
5. **Exposes memory transparency** through a dedicated **Memory Explorer** showing stored memories, retrieved memories, relevance scores, and cross-client bank isolation checks.

---

## 2. System Architecture

```text
Streamlit CA Dashboard & Memory Explorer (app.py, components/)
        |
        v
GST Compliance Agent (agent/gst_agent.py)
        |
        +------------------------------+------------------------------+
        |                                                             |
        v                                                             v
HindsightMemoryManager (agent/memory_manager.py)         GroqLLMService (services/llm_service.py)
  - Isolated bank per client (create_bank)                 - Model: openai/gpt-oss-120b
  - Historical retain / retain_batch                       - Grounded GST reasoning & next steps
  - Contextual recall (TEMPR) + trace + scores             - Strict no-hallucination prompt rules
  - Outcome feedback updates (retain)
  - Live unit inspection (list_memories)
        |                                                             |
        +------------------------------+------------------------------+
                                       |
                                       v
                     GSTRiskAnalyzer (agent/risk_analyzer.py)
                       - Recurring vs Isolated vs New issue
                       - Failed-resolution escalation detection
                                       |
                                       v
                          Grounded Agent Response
```

### Where & How Hindsight Is Used

All Hindsight operations live in [`agent/memory_manager.py`](agent/memory_manager.py) using the official `hindsight-client` Python SDK (`hindsight_client.Hindsight`):

| Operation | SDK Method | Purpose in GST-Memory AI |
|---|---|---|
| Health Check | `client.get_version()` | Verifies live Hindsight server / Cloud connectivity |
| Bank Isolation | `client.create_bank(bank_id=..., mission=..., retain_mission=..., enable_observations=True)` | Creates an isolated memory bank per SME client (`gst-memory-ai-clt-001`, etc.) |
| History Ingestion | `client.retain_batch(bank_id=..., items=[...])` | Stores historical GSTR-1 / GSTR-3B / GSTR-9 records with `document_id`, `timestamp`, `tags`, and `metadata` |
| Single Filing Retain | `client.retain(bank_id=..., content=..., document_id=..., metadata=..., tags=...)` | Retains newly observed filing events idempotently |
| Outcome Learning | `client.retain(...)` via `retain_outcome_feedback()` | Persists whether a CA's corrective action succeeded or failed (`effective:false` / `effective:true`) |
| Contextual Retrieval | `client.recall(bank_id=..., query=..., budget=..., max_tokens=..., trace=True, include_entities=True)` | Retrieves relevant historical facts, root causes, and scores before LLM reasoning |
| Memory Explorer | `client.list_memories(bank_id=..., limit=100)` | Lists live stored memory units directly from Hindsight for inspection |

---

## 3. Project Structure

```text
gst-memory-ai/
├── app.py                          # Streamlit entrypoint, styling, sidebar config & demo flow
├── generate_data.py                # Deterministic generator for 12 synthetic SME clients
├── synthetic_clients.json          # Generated dataset (12 SMEs, 58 filing records)
├── repeating_patterns_summary.md   # Summary of 5 recurring-pattern vs 7 clean/isolated clients
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── agent/
│   ├── gst_agent.py                # Main compliance agent orchestrating Hindsight + Groq
│   ├── memory_manager.py           # Official Hindsight SDK integration & bank isolation
│   ├── risk_analyzer.py            # Recurring issue & failed-resolution detector
│   └── prompt_templates.py         # Grounded GST compliance prompt templates
├── services/
│   ├── client_service.py           # Client dataset loader & dashboard KPI aggregations
│   ├── gst_service.py              # Synthetic GSTIN checks, taxonomy, memory document builders
│   └── llm_service.py              # Groq API wrapper (llama-3.3-70b-versatile)
├── components/
│   ├── dashboard.py                # Practice overview KPIs, Plotly charts & client table
│   ├── client_view.py              # Client timeline, mock notices & detected patterns
│   ├── analysis_view.py            # AI filing analysis, recalled evidence & outcome form
│   └── memory_explorer.py          # Live Hindsight memory inspector & isolation probe
└── tests/
    ├── test_data.py                # Dataset, GSTIN, period & pattern validation tests
    ├── test_memory.py              # Hindsight memory retain/recall/list/isolation tests
    └── test_agent.py               # Agent reasoning, contrast case & outcome-learning tests
```

---

## 4. Setup & Execution Instructions

### Step 1: Create virtual environment and install dependencies

```powershell
cd C:\Users\Personal\.gemini\antigravity\scratch\gst-memory-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Step 2: Configure Environment Variables

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Set your credentials in `.env`:

- **Option A — Hindsight Cloud (Recommended if you have an API key):**
  ```env
  HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io
  HINDSIGHT_API_KEY=<your-hindsight-api-key>
  ```
- **Option B — Local Self-Hosted Hindsight Server (Docker):**
  ```bash
  docker run --rm -it --pull always -p 8888:8888 -p 9999:9999 \
    -e HINDSIGHT_API_LLM_API_KEY=<your-llm-key> \
    -v hindsight-data:/home/hindsight/.pg0 \
    ghcr.io/vectorize-io/hindsight:latest
  ```
  Then set:
  ```env
  HINDSIGHT_BASE_URL=http://localhost:8888
  HINDSIGHT_API_KEY=
  ```
- **Groq API Key:**
  ```env
  GROQ_API_KEY=<your-groq-api-key>
  GROQ_MODEL=openai/gpt-oss-120b
  ```

### Step 3: Regenerate Synthetic Data (Optional — already generated)

```powershell
python generate_data.py
```

### Step 4: Run Automated Tests

```powershell
pytest -v
```

### Step 5: Launch the Streamlit Dashboard

```powershell
streamlit run app.py
```

---

## 5. Hackathon 6-Step Demonstration Script

Inside the app, open **Hackathon Demo Script** in the sidebar (or follow manually across pages):

1. **First Interaction (`CLT-001` — Sri Lakshmi Electrical Traders):**
   Sync `CLT-001` filings into Hindsight (`gst-memory-ai-clt-001`) showing prior ITC mismatches caused by supplier *Deccan Copper & Switchgear Pvt Ltd*.
2. **Second Interaction:**
   Analyze a new `2026-12` `GSTR-3B` **ITC mismatch** for `CLT-001`. Observe Hindsight retrieving earlier periods (`2026-01`, `2026-05`, `2026-07`).
3. **Recurring Pattern Detection:**
   Show the evidence panel classifying the pattern as **Recurring Issue** / **Escalated Recurring Issue** with the specific supplier delay root cause.
4. **Learning from Resolution Outcome:**
   Submit an outcome note indicating that routine email reminders did **not** permanently resolve the vendor delay (`resolution_effective=False`). Hindsight retains this outcome in the client bank.
5. **Final Interaction:**
   Re-run the `2026-12` analysis. The agent recalls the failed follow-up and recommends escalated controls (e.g., GST payout hold until GSTR-2B reflection).
6. **Contrast Case (`CLT-006` — Narmada Food Processing Co.):**
   Run an `ITC mismatch` query for `CLT-006` (clean history). Verify the agent reports **New Issue (LOW risk)** and does **not** fabricate recurring warnings.

---

## 6. GST Domain Accuracy & Compliance Notice

- All 12 clients, business names, supplier names, 15-character GSTINs, and mock notices (`ASMT-10`, `DRC-01A`) are **100% synthetic**.
- GST-Memory AI **never** files GST returns, connects to the GST portal, invents statutory sections/penalties/rates, or makes autonomous legal determinations.
- All outputs are decision-support recommendations requiring Chartered Accountant verification.

## 7. Hackathon Tooling Note (Band AI Desktop Tool)

This repository implements the Python application, synthetic dataset, Groq integration, and Hindsight memory layer. The **Band AI desktop tool** (`band.ai`) is an external desktop workspace/agent-coordination application and is **not** embedded inside this Python codebase; if required by the HackWithHyderabad 4.0 submission rules, launch and coordinate your project workflow inside the Band Desktop client directly.
