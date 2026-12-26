# 90-Second Loom Video Script (RingFree GTM Engineer Application)

**Before recording:**
1. Terminal 1: `export GEMINI_API_KEY="your_key"` (optional) && `python3 backend/server.py`
2. Terminal 2: `npx n8n`
3. Browser Tab 1: `http://127.0.0.1:8787` (click **Reset Demo** so counts start at `0`)
4. Browser Tab 2: `http://localhost:5678` with `ringfree_outbound_enrichment` workflow open
5. Browser Tab 3 (optional): `revenuesensor.com` dashboard so you can briefly show your real production attribution work

---

## Word-for-Word Script (Keep under 90 seconds)

- **0:00 – 0:15 (Hook & Context):**
  > *"Hi David — I'm Darshan Shah, applying for the GTM Engineer role at RingFree. Instead of just sending a resume, I built a live n8n + Gemini outbound enrichment engine tailored to RingFree's US SMB telecom buyers. Let me run it live."*

- **0:15 – 0:40 (n8n Live Execution & Error Handling):**
  *(Switch to n8n tab, click **Execute Workflow**)*
  > *"Here's the n8n workflow: it pulls target multi-location US clinics, logistics, and CPA firms, scrapes each website via HTTP Request with a dedicated error-output branch—so broken sites like this 503 clinic get logged cleanly without stopping the batch. Then a JS Code node extracts Microsoft Teams, multi-location, and IT-hiring signals, sends them to Gemini for strict JSON scoring, validates the output, and routes leads scoring 70+ to our CRM/Smartlead webhook."*

- **0:40 – 1:05 (Live Command Center & SQL Analytics):**
  *(Switch to `http://127.0.0.1:8787` showing populated KPIs, SQL segment table, error monitor, and openers)*
  > *"Switching to the command center—it auto-updated in real time. You can see 4 qualified accounts synced to CRM, 1 low-fit bakery routed to nurture, and 1 unreachable site caught by the error monitor. Here is the SQL funnel by segment, and here are the grounded personalized cold openers referencing each company's exact offices and Teams setup."*

- **1:05 – 1:28 (Proof of Production Experience — Revenue Sensor & Availability):**
  *(Briefly show `revenuesensor.com` or summary)*
  > *"In my current role, I also built Revenue Sensor—pulling Google, Meta, TikTok, and Apple Ads APIs into PostgreSQL to compute multi-currency ROAS and automated daily anomaly alerts. I'm available early January with 4+ hours of daily US Eastern overlap and would welcome a paid micro-trial. Thanks!"*
