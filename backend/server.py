#!/usr/bin/env python3
"""Local GTM Command Center, Mock US SMB Sites, Gemini Enricher, CRM Webhook, and SQL Analytics API."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import json
import os
import re
import sqlite3
import urllib.error
import urllib.request

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(__file__).resolve().parent / "gtm_demo.db"
FRONTEND_PATH = BASE_DIR / "frontend" / "index.html"
PORT = int(os.environ.get("GTM_DEMO_PORT", "8787"))

MOCK_SITES = {
    "carolina-dental": {
        "company_name": "Carolina Smile Partners",
        "domain": "carolinasmilepartners.example",
        "segment": "Multi-Location Healthcare",
        "employee_count": 85,
        "contact_name": "Rachel Bennett",
        "contact_title": "Director of Operations",
        "contact_email": "rachel.bennett@carolinasmilepartners.example",
        "state": "NC",
        "html": """<!doctype html><html><head><title>Carolina Smile Partners | 6 Dental Clinics Across NC & SC</title></head>
<body><h1>Family & Cosmetic Dentistry Across 6 Carolina Locations</h1>
<p>Visit our offices in Charlotte, Raleigh, Durham, Cary, Greensboro, and Rock Hill.</p>
<p>Our patient scheduling desk handles 1,200+ weekly calls across front-desk teams using Microsoft 365 and Microsoft Teams.</p>
<p>Careers: Now hiring IT &amp; Office Operations Coordinator to standardize multi-clinic phone routing and call reporting.</p>
</body></html>""",
    },
    "piedmont-freight": {
        "company_name": "Piedmont Freight & Cold Chain",
        "domain": "piedmontfreight.example",
        "segment": "Logistics & Warehousing",
        "employee_count": 140,
        "contact_name": "Marcus Vance",
        "contact_title": "VP of IT & Dispatch",
        "contact_email": "mvance@piedmontfreight.example",
        "state": "GA",
        "html": """<!doctype html><html><head><title>Piedmont Freight | Southeast Dispatch & Cold Storage</title></head>
<body><h1>24/7 Dispatch &amp; Cold Chain Logistics</h1>
<p>Operating hubs in Atlanta, Woodstock, Savannah, and Greenville with 24/7 dispatch phone lines.</p>
<p>Our dispatchers coordinate with carriers over Microsoft Teams and legacy PBX desk phones—experiencing dropped handoffs between warehouse extensions.</p>
<p>Hiring: Systems Administrator (Microsoft Teams &amp; Network Support).</p>
</body></html>""",
    },
    "summit-cpa": {
        "company_name": "Summit Ridge CPA Group",
        "domain": "summitridgecpa.example",
        "segment": "Accounting & Advisory",
        "employee_count": 48,
        "contact_name": "David Morales",
        "contact_title": "Managing Partner",
        "contact_email": "dmorales@summitridgecpa.example",
        "state": "NC",
        "html": """<!doctype html><html><head><title>Summit Ridge CPA Group | Tax & Advisory</title></head>
<body><h1>Tax &amp; Fractional CFO Advisory</h1>
<p>Offices in Asheville, Charlotte, and Greenville. Hybrid remote staff working on Microsoft 365.</p>
<p>Clients call our main reception line and expect warm transfers to remote tax advisors during peak Q1–Q2 filing season.</p>
</body></html>""",
    },
    "blueridge-ortho": {
        "company_name": "Blue Ridge Orthopedic Associates",
        "domain": "blueridgeortho.example",
        "segment": "Multi-Location Healthcare",
        "employee_count": 115,
        "contact_name": "Karen Patel",
        "contact_title": "Practice Administrator",
        "contact_email": "kpatel@blueridgeortho.example",
        "state": "SC",
        "html": """<!doctype html><html><head><title>Blue Ridge Ortho | 4 Surgical & Rehab Centers</title></head>
<body><h1>Orthopedic &amp; Sports Medicine</h1>
<p>Four regional clinics across Greenville, Spartanburg, Anderson, and Asheville.</p>
<p>Need reliable call queues, voicemail-to-email, and centralized analytics across clinic reception desks.</p>
</body></html>""",
    },
    "solo-bakery": {
        "company_name": "Hearthstone Artisan Bakery",
        "domain": "hearthstonebakery.example",
        "segment": "Local Retail",
        "employee_count": 7,
        "contact_name": "Samira Brooks",
        "contact_title": "Owner",
        "contact_email": "hello@hearthstonebakery.example",
        "state": "GA",
        "html": """<!doctype html><html><head><title>Hearthstone Artisan Bakery | Single Neighborhood Cafe</title></head>
<body><h1>Fresh Sourdough Daily</h1>
<p>One neighborhood storefront in Decatur. Walk-in counter service only; no multi-office routing or IT team.</p>
</body></html>""",
    },
    "legacy-clinic-error": {
        "company_name": "Unreachable Legacy Clinic",
        "domain": "legacyclinic-timeout.example",
        "segment": "Multi-Location Healthcare",
        "employee_count": 62,
        "contact_name": "Tom Henderson",
        "contact_title": "Operations Lead",
        "contact_email": "tom@legacyclinic-timeout.example",
        "state": "TN",
        "status_code": 503,
        "html": "Service Unavailable",
    },
}


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS enriched_leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT UNIQUE NOT NULL,
                company_name TEXT NOT NULL,
                segment TEXT NOT NULL,
                state TEXT,
                employee_count INTEGER,
                contact_name TEXT,
                contact_title TEXT,
                contact_email TEXT,
                icp_fit_score INTEGER NOT NULL,
                buying_signals TEXT NOT NULL,
                telecom_pain_point TEXT NOT NULL,
                personalized_opener TEXT NOT NULL,
                recommended_sequence TEXT NOT NULL,
                status TEXT NOT NULL,
                ai_provider TEXT NOT NULL,
                crm_record_id TEXT,
                updated_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS pipeline_errors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT,
                company_name TEXT,
                stage TEXT NOT NULL,
                error_message TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );
            """
        )


def rule_based_enrich(payload: dict) -> dict:
    """Deterministic fallback when GEMINI_API_KEY is absent, so demo runs offline reliably."""
    signals = payload.get("detected_signals", [])
    emp = int(payload.get("employee_count") or 0)
    segment = payload.get("segment", "SMB")
    company = payload.get("company_name", "your team")
    contact_first = (payload.get("contact_name") or "there").split()[0]

    score = 30
    if emp >= 30:
        score += 20
    if "multi_location" in signals:
        score += 20
    if "microsoft_teams" in signals:
        score += 15
    if "hiring_it_ops" in signals:
        score += 10
    if "high_call_volume" in signals:
        score += 10
    score = min(score, 98)

    if score >= 70:
        pain = (
            "Coordinating multi-location call routing and Microsoft Teams voice handoffs "
            "without dropped transfers or fragmented extension reporting."
        )
        seq = "US-SMB-MultiLocation-TeamsVoice"
    else:
        pain = "Single-site small team with minimal multi-office routing complexity."
        seq = "Low-Fit-Nurture"

    signal_phrase = ", ".join(s.replace("_", " ") for s in signals[:2]) or "your recent growth"
    opener = (
        f"Hi {contact_first} — noticed {company} is managing {signal_phrase} across {payload.get('state', 'your offices')}. "
        f"Teams in {segment.lower()} often lose inbound calls between locations and Microsoft Teams extensions; "
        f"RingFree unifies multi-site cloud VoIP and Teams voice with US-based support. Open to a quick 10-min look?"
    )

    return {
        "icp_fit_score": score,
        "buying_signals": signals,
        "telecom_pain_point": pain,
        "personalized_opener": opener,
        "recommended_sequence": seq,
        "ai_provider": "deterministic-fallback",
    }


def call_gemini_enrich(payload: dict) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return rule_based_enrich(payload)

    prompt = (
        "You are a B2B GTM AI assistant for RingFree Communications (ringfree.com), "
        "a US managed business VoIP, UCaaS, and Microsoft Teams voice provider.\n"
        "Evaluate this US SMB prospect and return ONLY valid JSON with keys:\n"
        "- icp_fit_score (integer 0-100; >=70 only for multi-location/25+ staff/Teams/call-heavy SMBs)\n"
        "- buying_signals (array of short strings)\n"
        "- telecom_pain_point (1 concise sentence)\n"
        "- personalized_opener (2-3 crisp cold email sentences referencing observed company signals, <= 55 words)\n"
        "- recommended_sequence (string)\n\n"
        f"Prospect metadata: {json.dumps({k: v for k, v in payload.items() if k != 'page_text'})}\n"
        f"Website text excerpt:\n{payload.get('page_text', '')[:1800]}"
    )

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={api_key}"
    )
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
    ).encode("utf-8")

    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        text = raw["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        parsed["ai_provider"] = "gemini-2.5-flash"
        return parsed
    except (urllib.error.URLError, KeyError, ValueError, TimeoutError):
        fallback = rule_based_enrich(payload)
        fallback["ai_provider"] = "gemini-error-fallback"
        return fallback


class GTMHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, data: dict | list) -> None:
        raw = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, code: int, html: str) -> None:
        raw = html.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._send_html(200, FRONTEND_PATH.read_text(encoding="utf-8"))
            return

        if path.startswith("/sites/"):
            slug = path.split("/sites/", 1)[1].strip("/")
            site = MOCK_SITES.get(slug)
            if not site:
                self._send_html(404, "<h1>Not Found</h1>")
                return
            status_code = site.get("status_code", 200)
            self._send_html(status_code, site["html"])
            return

        if path == "/api/prospects":
            base_url = f"http://127.0.0.1:{PORT}"
            prospects = [
                {
                    "slug": slug,
                    "company_name": s["company_name"],
                    "domain": s["domain"],
                    "segment": s["segment"],
                    "employee_count": s["employee_count"],
                    "contact_name": s["contact_name"],
                    "contact_title": s["contact_title"],
                    "contact_email": s["contact_email"],
                    "state": s["state"],
                    "website_url": f"{base_url}/sites/{slug}",
                }
                for slug, s in MOCK_SITES.items()
            ]
            self._send_json(200, {"prospects": prospects})
            return

        if path == "/api/analytics":
            with get_conn() as conn:
                summary = dict(
                    conn.execute(
                        """
                        SELECT
                            COUNT(*) AS total_processed,
                            COALESCE(SUM(CASE WHEN status = 'crm_synced' THEN 1 ELSE 0 END), 0) AS qualified_crm,
                            COALESCE(SUM(CASE WHEN status = 'nurture' THEN 1 ELSE 0 END), 0) AS nurture_count,
                            COALESCE(ROUND(AVG(icp_fit_score), 1), 0) AS avg_score
                        FROM enriched_leads
                        """
                    ).fetchone()
                )
                error_count = conn.execute("SELECT COUNT(*) AS c FROM pipeline_errors").fetchone()["c"]
                summary["errors_caught"] = error_count

                by_segment = [
                    dict(r)
                    for r in conn.execute(
                        """
                        SELECT
                            segment,
                            COUNT(*) AS leads,
                            SUM(CASE WHEN status = 'crm_synced' THEN 1 ELSE 0 END) AS qualified,
                            ROUND(AVG(icp_fit_score), 1) AS avg_score
                        FROM enriched_leads
                        GROUP BY segment
                        ORDER BY qualified DESC, avg_score DESC
                        """
                    ).fetchall()
                ]

                leads = [
                    dict(r)
                    for r in conn.execute(
                        """
                        SELECT * FROM enriched_leads
                        ORDER BY icp_fit_score DESC, id DESC
                        """
                    ).fetchall()
                ]
                for row in leads:
                    try:
                        row["buying_signals"] = json.loads(row["buying_signals"])
                    except ValueError:
                        row["buying_signals"] = []

                errors = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT * FROM pipeline_errors ORDER BY id DESC LIMIT 20"
                    ).fetchall()
                ]

            self._send_json(
                200,
                {
                    "summary": summary,
                    "by_segment": by_segment,
                    "leads": leads,
                    "errors": errors,
                    "gemini_configured": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
                },
            )
            return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        data = self._read_json()

        if path == "/api/reset":
            with get_conn() as conn:
                conn.execute("DELETE FROM enriched_leads")
                conn.execute("DELETE FROM pipeline_errors")
            self._send_json(200, {"ok": True})
            return

        if path == "/api/llm/enrich":
            result = call_gemini_enrich(data)
            merged = {**data, **result}
            merged.pop("page_text", None)
            self._send_json(200, merged)
            return

        if path in ("/api/crm/webhook", "/api/nurture"):
            status = "crm_synced" if path == "/api/crm/webhook" else "nurture"
            domain = data.get("domain") or "unknown.example"
            crm_id = f"RF-{re.sub(r'[^a-z0-9]', '', domain)[:8].upper()}" if status == "crm_synced" else None
            signals_json = json.dumps(data.get("buying_signals") or [])
            with get_conn() as conn:
                conn.execute(
                    """
                    INSERT INTO enriched_leads (
                        domain, company_name, segment, state, employee_count,
                        contact_name, contact_title, contact_email,
                        icp_fit_score, buying_signals, telecom_pain_point,
                        personalized_opener, recommended_sequence, status, ai_provider, crm_record_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(domain) DO UPDATE SET
                        icp_fit_score = excluded.icp_fit_score,
                        buying_signals = excluded.buying_signals,
                        telecom_pain_point = excluded.telecom_pain_point,
                        personalized_opener = excluded.personalized_opener,
                        recommended_sequence = excluded.recommended_sequence,
                        status = excluded.status,
                        ai_provider = excluded.ai_provider,
                        crm_record_id = excluded.crm_record_id,
                        updated_at = datetime('now')
                    """,
                    (
                        domain,
                        data.get("company_name", "Unknown"),
                        data.get("segment", "SMB"),
                        data.get("state", ""),
                        int(data.get("employee_count") or 0),
                        data.get("contact_name", ""),
                        data.get("contact_title", ""),
                        data.get("contact_email", ""),
                        int(data.get("icp_fit_score") or 0),
                        signals_json,
                        data.get("telecom_pain_point", ""),
                        data.get("personalized_opener", ""),
                        data.get("recommended_sequence", ""),
                        status,
                        data.get("ai_provider", "unknown"),
                        crm_id,
                    ),
                )
            self._send_json(200, {"ok": True, "status": status, "crm_record_id": crm_id})
            return

        if path == "/api/errors":
            with get_conn() as conn:
                conn.execute(
                    "INSERT INTO pipeline_errors (domain, company_name, stage, error_message) VALUES (?, ?, ?, ?)",
                    (
                        data.get("domain", "unknown"),
                        data.get("company_name", "Unknown"),
                        data.get("stage", "http_scrape"),
                        str(data.get("error_message", "Unknown upstream error"))[:500],
                    ),
                )
            self._send_json(200, {"ok": True, "logged": True})
            return

        self._send_json(404, {"error": "Not found"})

    def log_message(self, format: str, *args) -> None:
        return


def main() -> None:
    init_db()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), GTMHandler)
    gemini_status = "LIVE Gemini 2.5 Flash" if os.environ.get("GEMINI_API_KEY", "").strip() else "Deterministic fallback (set GEMINI_API_KEY for live LLM)"
    print(f"RingFree GTM Command Center running at http://127.0.0.1:{PORT}")
    print(f"AI Enricher mode: {gemini_status}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
