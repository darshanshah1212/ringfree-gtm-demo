# RingFree GTM Outbound & AI Automation Demo

An end-to-end **AI-powered B2B Outbound & GTM Automation** demonstration tailored to **RingFree Communications (`ringfree.com`)**—combining **n8n** workflow orchestration (HTTP Request, JS Code nodes, branching, and error handling), **Google Gemini** structured lead enrichment, a **CRM/Smartlead webhook receiver**, and **SQL funnel analytics**.

## Architecture

1. **n8n Workflow (`workflows/ringfree_outbound_enrichment.json`)**
   - Pulls target US SMB accounts (multi-location clinics, logistics, accounting/legal firms).
   - Fetches each company's website via `HTTP Request` with `onError: continueErrorOutput` to isolate timeouts/404s.
   - Extracts telecom/UCaaS buying signals (multi-location mentions, Microsoft 365/Teams, IT hiring, support lines) in a `Code` node.
   - Calls **Google Gemini (`gemini-2.5-flash`)** with structured JSON output to score ICP fit (`0–100`), identify pain points, and draft a grounded cold-email opener.
   - Validates JSON output in a second `Code` node and routes via `IF` node:
     - `score >= 70` → POSTs to the CRM/Smartlead webhook (`/api/crm/webhook`)
     - `score < 70` → Logs to Nurture (`/api/nurture`)
     - Fetch/API failures → Logs to Error Monitor (`/api/errors`)
2. **Local GTM Command Center & SQL Backend (`backend/server.py`)**
   - Zero-dependency Python 3 server + SQLite database storing prospects, enriched leads, CRM sync status, and pipeline errors.
   - Serves a live dashboard at `http://127.0.0.1:8787` so you can watch n8n runs populate leads, personalized openers, and SQL segment analytics in real time.
3. **SQL Reporting Queries (`sql/gtm_reporting_queries.sql`)**
   - Ready-to-run SQL queries for segment conversion, signal attribution, and diagnosing underperforming campaigns.

## Quick Start

### 1. Start the Local GTM Dashboard & Webhook API
```bash
cd backend
python3 server.py
```
Open `http://127.0.0.1:8787` in Chrome.

### 2. Start n8n & Import the Workflow
In a new terminal:
```bash
export GEMINI_API_KEY="your_gemini_api_key_here"
npx n8n
```
1. Open `http://localhost:5678` in Chrome.
2. Create a local account (stored locally in `~/.n8n`).
3. Click **Add Workflow → Import from File** and select `workflows/ringfree_outbound_enrichment.json`.
4. Click **Execute Workflow**, then refresh `http://127.0.0.1:8787` to see the enriched leads, AI openers, error logs, and SQL analytics update live.

*(No Gemini key handy? The `Validate & Fallback` node also includes a clean fallback mode, or you can run `python3 backend/seed_demo.py` to test the API/UI directly.)*
