---
name: refresh-data
description: Periodic dataset staleness audit and refresh workflow for Med Machina focusing on robot regulatory approvals, lifecycle transitions, installations, and company status/relationships.
---

# Refreshing Med Machina Data

Use this workflow to keep existing company and robot records fresh, prioritizing fast-moving entities (`Tier 1`) before periodic sweeps (`Tier 2`).

## Tiers
- **Tier 1 (High churn — monthly / quarterly):** `premarket` robots, robots missing both `lifecycle` and `regulatory` entries, companies in `restructuring`, companies owning `premarket` robots, and active companies whose homepage is `DEAD` or `REDIRECT`.
- **Tier 2 (Medium churn — semi-annual):** Remaining `active` companies and active/commercial robots.
- **Tier 3 (Terminal — skip by default):** `discontinued` / `development_halted` robots and `acquired` / `merged` / `defunct` / `liquidated` companies.

Freshness timestamps are tracked separately in `scripts/refresh_state.json` (never bundled into `public/` or the UI) so confirming "no change" never dirties entity JSONs.

---

## Phase 1: Deterministic Pre-Pass

1. **Refresh FDA 510(k), De Novo, and PMA filings:**
   ```bash
   python3 scripts/download_fda_data.py --force
   ```
   Review proposed matches carefully before accepting (`--yes` only after verifying applicant/device match).

2. **Check Europe PMC literature for new country installations:**
   ```bash
   python3 scripts/discover_installations.py --list-missing
   python3 scripts/discover_installations.py --all --include-unconfigured
   ```
   Run as a dry run first, inspect any proposed `+new` countries for false positives, then re-run with `--write` (or `--robot <id> --include-unconfigured --write`) for verified matches.

3. **Generate the staleness & domain-health queue:**
   ```bash
   # Tier 1 with concurrent domain liveness/redirect check:
   python3 scripts/audit_staleness.py --tier 1 --check-domains

   # Tier 2 periodic batch (oldest-checked first, e.g. >90 days stale):
   python3 scripts/audit_staleness.py --tier 2 --older-than-days 90 --limit 20
   ```

---

## Phase 2: Targeted Web Research & JSON Updates (Batched)

For batches larger than 5 entities, delegate research in parallel using `research` subagents or `run_workflow` (collecting URLs, regulatory events, M&A news, and installations before editing).

### Robot Updates (`public/robots/<id>.json`)
- **Regulatory clearances:** Check FDA (510(k), De Novo `?ID=DENxxxxxx`, PMA, IDE / Breakthrough), CE MDR, China NMPA, Japan PMDA, and South Korea MFDS. Append verified entries to `regulatory` with full `url` and `"last_verified": "YYYY-MM-DD"`.
- **Lifecycle transitions:**
  - `premarket` -> `active` upon commercial clearance/launch (add `"Commercial"` tag when marketed).
  - `premarket` or `active` -> `development_halted` or `discontinued` if paused, wound down, or retired.
  - Populate missing `lifecycle` objects on active systems when factual status/year/source URL is verified.
- **Installations:** Add verified first-in-country commercial, clinical-trial, or research deployments (`year >= introduction_year`, uppercase ISO 3166-1 alpha-2 `country_code`, full `url`; keep only the earliest per country).

### Company Updates (`public/companies/<id>.json` & `public/relationships/`)
- **Corporate `status`:** Verify whether any active or restructuring company (especially flagged `DEAD` / `REDIRECT` domains) was `acquired`, `merged`, `liquidated`, `restructuring`, or `defunct`. Set `status.state`, `year`, `successor` (when applicable), `note`, and mandatory `source_url`.
- **Relationships (`public/relationships/<source>_<target>.json`):** Record new M&A events, OEM supply integrations, or strategic distribution/investment partnerships with a non-empty `sources` array (`["https://..."]`).
- **Prose ↔ Relationship Consistency:** Always cross-link participating companies and robots using snake_case internal links (`[Company Name](/company/company_id)`, `[Robot Name](/robot/robot_id)`) in `description` fields, following `AGENTS.md` (neutral factual tone, concise <=3-sentence descriptions, no superlatives or precision claims).

---

## Phase 3: Build, Stamp State & Report

1. **Validate schemas, cross-links, and relationship consistency:**
   ```bash
   npm run build
   ```
   Confirm exit code `0` with zero schema errors or prose/relationship drift warnings.

2. **Stamp all verified entities (changed or confirmed unchanged) in `scripts/refresh_state.json`:**
   ```bash
   python3 scripts/audit_staleness.py --mark-checked company:<id> robot:<id> --note "Tier 1 Q4 2026 refresh"
   ```

3. **Report summary:** Present a concise table of updated entities, verified transitions, and any dead/redirecting domains requiring follow-up. Do **not** commit unless requested.
