---
name: add-robot
description: Step-by-step procedure to add a new surgical robot and its manufacturer to Med Machina, fetch FDA regulatory filings, and rebuild data bundles.
---

# Adding a New Robot to Med Machina

Follow these steps to add a new surgical robot and maintain database integrity:

## 1. Create Individual Robot JSON File
- Create `public/robots/<robot_id>.json` (e.g. `public/robots/company_robotname.json`).
- Set a clear `name`, unique snake_case `id`, and `"db_added": "YYYY-MM-DD"` (today's date).
- Use `search_web` to locate official product pages, manufacturer announcements, and aim for **3–5 verified, high-resolution product or clinical photos** (covering a full-system overview, manipulator/end-effector close-up, and console or operating-room views when available).
- Assign appropriate `categories` (matching `public/robots.schema.json`), `usages`, and mechanical/clinical `tags`.
- Draft a concise, neutral, factual `description` of **up to three sentences**, following `AGENTS.md`:
  - Focus on the core mechanism, how the system is controlled or guided, and its primary clinical indications. Include technical details only when they help explain how it works.
  - **No superlatives or PR copy** (e.g., avoid *"first"*, *"pioneering"*, *"next-generation"*, *"leading"*).
  - **Do not report precision, accuracy, or repeatability claims** (e.g., omit bench-tested or clinical positional/angular error figures and pose repeatability numbers), and avoid verbose spec dumps, vendor compatibility lists, or regulatory timelines already captured in structured fields.
- Cross-link related platforms or manufacturers using snake_case router URLs (`[Company Name](/company/company_id)`).
- **Lineage (Optional):** If the new system succeeds an earlier generation (`successor`), builds on acquired/licensed hardware or IP (`derived_from`), or adopts a defining mechanism of an older platform in the database (`architectural_precedent`), add `lineage` entries on the **new** robot pointing to the older `robot_id`, with a neutral one-sentence mechanism-based `note`. Never add forward links on older robots.
- **Installations (Optional):** When verified first-in-country installation announcements or clinical papers are available, add `{ "country_code": "US", "year": 2024, "url": "https://..." }` entries to `installations` (at most one earliest entry per ISO 3166-1 alpha-2 `country_code`, with `year >= introduction_year`; optional `type`: `"commercial"`, `"clinical_trial"`, or `"research"`).
- **Publications (Optional):** Only add `publications` entries if you have verified that the study directly uses or evaluates the specific robot/system in research or clinical practice (avoid generic review papers or keyword false positives).

## 2. Update or Create Company Entry & Ecosystem Relationships
- Check if manufacturer exists in `public/companies/<company_id>.json`.
- If existing: append the new robot's `id` to its `robots` array.
- If new: create `public/companies/<company_id>.json` with `id`, `name`, standardized full `country` name, `location` (`{ "city": "...", "lat": ..., "lng": ... }`), `founded_year` (integer), `"db_added": "YYYY-MM-DD"` (today's date), official `urls`, `description`, and initialize `robots: ["<robot_id>"]`.
- Source the company location from its official contact page or a registry record. Omit GeoNames links and standalone coordinate references from `urls`.
- **Keep Prose and `public/relationships/` Synchronized:** If the robot or company uses OEM components from another company in the database (e.g. Force Dimension master controllers, KUKA/Stäubli/Kinova robot arms, KARL STORZ/Schölly optics) or involves an acquisition, merger, spin-off, or distribution partnership, you must **both**:
  1. Cross-link the partner/OEM company in the `description` text (`[Company Name](/company/company_id)`), and
  2. Create or update the corresponding `public/relationships/<source>_<target>.json` file (including a non-empty `"sources": ["https://..."]` array of full source URLs) so the Company Time Graph stays in sync with the prose.
- **Full Source URLs Required:** Keep at least one full source URL (`https://...`) for every piece of information added to the database (`urls`, `status.source_url`, `sources` in `public/relationships/*.json`, `regulatory[].url`, `units_deployed.source_url`).

## 3. Fetch Regulatory Data
- Query FDA CDRH databases for 510(k), De Novo, or PMA clearances:
  ```bash
  python3 scripts/download_fda_data.py --robot <robot_id> --yes
  ```
- If manually adding De Novo entries, always use the `?ID=DENxxxxxx` parameter format.

## 4. Rebuild & Verify
- Run the full build command to aggregate JSON bundles, verify schemas, and update pre-rendered SEO pages:
  ```bash
  npm run build
  ```
- Inspect changes with `git status` and `git diff` to ensure clean formatting.

