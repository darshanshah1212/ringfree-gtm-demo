-- RingFree Communications GTM Reporting & Diagnostic Queries
-- Compatible with SQLite (local demo) and PostgreSQL / BigQuery with minor syntax adjustments.

-- 1. Segment Conversion Funnel: Which US SMB segments qualify highest for RingFree VoIP/Teams Voice?
SELECT
    segment,
    COUNT(*) AS prospects_enriched,
    SUM(CASE WHEN status = 'crm_synced' THEN 1 ELSE 0 END) AS crm_qualified,
    ROUND(100.0 * SUM(CASE WHEN status = 'crm_synced' THEN 1 ELSE 0 END) / COUNT(*), 1) AS qualification_rate_pct,
    ROUND(AVG(icp_fit_score), 1) AS avg_icp_score
FROM enriched_leads
GROUP BY segment
ORDER BY crm_qualified DESC, avg_icp_score DESC;

-- 2. Signal-Based Attribution: Compare performance of Microsoft Teams vs Multi-Location accounts
SELECT
    CASE
        WHEN buying_signals LIKE '%microsoft_teams%' AND buying_signals LIKE '%multi_location%' THEN 'Teams + Multi-Location'
        WHEN buying_signals LIKE '%microsoft_teams%' THEN 'Microsoft Teams Only'
        WHEN buying_signals LIKE '%multi_location%' THEN 'Multi-Location Only'
        ELSE 'Other Signals'
    END AS signal_cohort,
    COUNT(*) AS accounts,
    ROUND(AVG(icp_fit_score), 1) AS avg_score
FROM enriched_leads
GROUP BY signal_cohort
ORDER BY avg_score DESC;

-- 3. Pipeline Reliability & Error Diagnostics (Isolating Scraping/API Failures)
SELECT
    stage,
    COUNT(*) AS failure_count,
    GROUP_CONCAT(domain, ', ') AS affected_domains
FROM pipeline_errors
GROUP BY stage
ORDER BY failure_count DESC;
