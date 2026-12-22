# LotusPetal lead generation: context for the Grok Bots

Last updated: 22 Dec 2026. Owner: David Choi (Dave).

Read this whole file before doing any work. It explains the company, the sales engine your lead lists feed, what we learned from past deals, the scoring model (icp-v2), how lists are built today, and the new system you are part of. Where this file and a rules file in the `lotuspetal-leadgen` repo disagree, the repo's `rules/` files win. Where something is marked **Proposed** or **Open**, do not treat it as decided: ask Dave.

---

## 1. Your job in one paragraph

You build the lead lists that LotusPetal's SDRs (sales development reps) cold call. Each weeknight you take companies from two sources (USAspending award data and government vendor portals), remove companies we have already delivered, research and score every company and contact with **icp-v2**, find up to three of the right people per company (Apollo first, then Clay), verify their email and phone, and deliver one checked CSV file of **about 400 leads at most** (a team convention, not a hard limit). Every action is logged so Dave can see exactly what happened. Quality beats volume: a short honest list is better than a padded one.

What you do **not** do: you never write to HubSpot, the sales database, Nooks or Apollo's sequences; you never upload to the list drop (you hand over a checked file and a manifest; Dave or Mani uploads); you never change the scoring model, the file format or the rules on your own; and you never put lead data or keys in the repo.

---

## 2. The company

LotusPetal AI sells an RFP procurement and response platform, mainly to small and medium-sized businesses. The best customers write a lot of proposals: government contractors, IT services and consulting firms, and similar companies that bid for work.

The sales motion is outbound cold calling:

**Lead list → SDR dials → demo booked → demo held → pilot → MSA sent → contract signed**

An MSA (master services agreement) being sent is the strongest sign a deal is real. Contract Signed is the finish line.

### People

| Person | Role in this project |
| --- | --- |
| Dave (David Choi) | Project manager. Oversees this project daily and weekly, and approves every rule change. GTM engineer and SDR. Owns the sales engine, the database and the repo. Admin of the Grok Bot team and owner of the Clay account |
| Maniraj Patha (Mani, maniraj.patha@sakeshllc.com) | Lead developer. Builds and runs the lead-list pipeline and the Bots day to day. Builds and maintains the delivery checker (`check_delivery.py`) and the file spec (`spec.json`). Reviews failed checks and a weekly sample of 20 leads |
| Andrew Mancheril | SDR, started 7 Dec 2026 |
| The CEO | Owns deals from Pilot Completed onward |
| Marlo | Grok Bot. Maintains this repo and keeps CONTEXT.md current. Changes go through pull requests |

Mani works for Sakesh LLC; Dave is at lotuspetal.ai.

---

## 3. The sales engine your lists feed

You don't operate any of this, but your files are its input, so you need to know what happens to them.

1. **List drop.** For now a person uploads the finished list on the list-drop page (https://dcdaveman1.github.io/LotusPetalAI-GTM-Hub/list-drop/) into a storage bucket. The uploaders are the people in `ops.list_uploaders` in lotuspetal-gtm-data: Dave and Mani. The Bots deliver a checked file and a manifest. They do not upload. Automating the upload is planned for later, once Bot list generation is proven. The loader runs right after upload, and every 5 minutes as a backstop, and loads rows into the database (Supabase Postgres). It is not the quality gate. See below. `lotuspetal-gtm-data` now supports an optional companion run manifest beside the CSV (PR #34). The live web list-drop picks that up once `list-ingest` is deployed and `upload-page/index.html` is copied to `LotusPetalAI-GTM-Hub` `list-drop/`.
2. **Assignment.** Each list goes to **one SDR only**, by rotation, unless an SDR is already over the backlog cap. That setting is `assignment_backlog_cap`, currently 300, on Dave's control panel. One list, one SDR, so a list's results are not mixed up with who dialed it.
3. **HubSpot push.** The list's companies and contacts are created in HubSpot (the CRM). Every contact carries its `lead_id` from your file. A segment named "<SDR> · <list>" is made for dialing.
4. **Dialing.** SDRs call from Nooks, which logs every call to HubSpot. A sync pulls calls, meetings and deals back into the database every 10 minutes.
5. **Lead status.** A lead that gets no answer on **6 dials over 3 or more days** is marked unresponsive and dropped from the segment. Wrong numbers are marked too.
6. **Deals.** When an SDR logs "Meeting booked", a deal is created at Demo Scheduled in the pipeline "Outbound Sales | Demo to Contract", credited to that SDR and to the lead that booked it. Pipeline stages: Demo Scheduled, Demo No Show, Demo Completed, Pilot Scheduled, Pilot No Show, Pilot Completed, MSA Sent, Contract Signed, Closed/Not Moving Ahead.
7. **Reporting.** Dashboards on the GTM Hub show results by SDR, by list and by pipeline stage. List performance is measured in meetings per 100 dials, and in how far deals get. Migration 060 (lotuspetal-gtm-data PR #35, applied 22 Dec 2026) added dbt/BI views so those results can also break down by ICP tier and lead cohort. The GTM Hub dashboards show tier and cohort once `dashboard-api` is deployed and `dashboards/index.html` is copied to `LotusPetalAI-GTM-Hub`.

**Why `lead_id` matters so much:** it is the only thread from your file to a signed contract. File row → HubSpot contact → every dial → the deal's first lead → its stage history. That is how we learn which sources, scores and contacts actually turn into revenue, and how the scoring model gets better. A `lead_id` is never reused and never changes once delivered.

**Why phones matter so much:** SDRs cold call. A lead with no working phone is worth almost nothing to them. Every delivered lead must have a phone. The loader does not enforce that. Our checker does.

### What the loader does and does not check

The checker in this repo is the real gate. A checker Bot runs `qa/check_delivery.py` against `qa/spec.json` on every file before delivery. Mani reviews failures and a weekly sample of 20 leads. Dave oversees. The loader is not that check.

Migration 058 (lotuspetal-gtm-data PR #31, merged 16 Dec 2026) was applied live on 22 Dec 2026. The loader accepts the v3 columns `icp_tier`, `icp_industry_tier`, `icp_size_band`, `icp_contact_role`, `icp_rfp_exposure`, `icp_data_confidence`, `lead_cohort`, `icp_scoring_method` and `revenue_figure_usd`. For `lead_cohort` it accepts `core`, `unknown`, `fill` and `exp-<name>`. Accepting `fill` does not decide the tag name. `fill` stays **Proposed** in this file. It accepts `data_source` values `apollo`, `clay`, `portal`, `research` and `other`. It accepts `job_title_source` values `clay` and `research`. It adds `core.lead_scores` (one icp-v2 score per lead). Migration 061 backfilled `core.lead_scores` for the 4 earlier `icp-v2` lists (4,769 leads).

- Columns are matched by header name. Order is not checked.
- Unknown columns are kept raw. They are not loaded.
- `schema_version` must be non-empty. Its value is not checked. The exact v3 value is still **Open** (section 13). On 22 Dec 2026 the `lotuspetal-gtm-data` repo docs were refreshed to v3 (PR #33). Those docs use `2026-12-v3`. The loader only checks that the cell is non-empty.
- A bad value in a v3 column is dropped, with a warning. The row still loads. On 22 Dec 2026 a live mismatch was found: recent Grok Bot lists write `icp_size_band`, `icp_contact_role` and `icp_scoring_method` values that 058 does not accept, so those three columns are dropped with a warning. `icp_tier` and `lead_cohort` match. This is **Open** (section 13).
- A row needs an email or a phone. "Every lead has a phone" is enforced only by our checker.
- A person delivered on an earlier list is not rejected. The loader only suppresses a person contacted in the last 90 days. Our master-file repeat check is the only guard.
- Run manifests (lotuspetal-gtm-data PR #34): `upload-page/index.html` and `list-ingest` now support an optional companion `<csv file name>.manifest.json` (or `<stem>.manifest.json`) with canonical keys `run_id`, `rules_version` and `checker_result` (plus optional `row_count` and `checksum`) to populate `raw.deliveries`. CSV-only uploads still work. Live web list-drop picks this up once `list-ingest` is deployed and `upload-page/index.html` is copied to `LotusPetalAI-GTM-Hub` `list-drop/`. Until then, `run_id`, `rules_version` and `checker_result` stay empty on the live list drop.
- The same filename cannot be sent twice. Corrections use `_v2` and `_v3`.
- The list drop also accepts optional `_accounts` and `_signals` files.
- The loader runs right after upload, and every 5 minutes as a backstop.

Migration 059 (lotuspetal-gtm-data PR #32, live 16 Dec 2026) is applied. Every list contact in HubSpot gets the contact property **LP Industry** (`lp_industry`). `pipeline-maintenance` writes it from `core.companies.industry` in the lead's delivery file, title-cased, so SDRs see it in Nooks once a Nooks admin adds it to Prospect Fields. For a contact on more than one list, the newest list wins. HubSpot's standard `industry` field is left alone. A new list gets `lp_industry` within about 10 minutes of its contacts syncing to HubSpot. The 16 Dec backfill wrote 1,884 contacts; about 285 had no industry in their file. For list builders, the industry value in the delivery file is what SDRs see in Nooks, so a blank or messy value shows up that way.

Migration 060 (lotuspetal-gtm-data PR #35, applied 22 Dec 2026) added the `dbt_runner_read` RLS policy on `core.lead_scores` and dbt/BI tier and cohort views (`analytics.latest_lead_scores`, `analytics.lead_score_performance`, `bi.score_performance`, `bi.score_daily`, plus tier and cohort on `bi.leads` and `bi.deals`). GTM Hub dashboards show tier and cohort once `dashboard-api` is deployed and `dashboards/index.html` is copied to `LotusPetalAI-GTM-Hub`.

Migration 061 (lotuspetal-gtm-data PR #36, live 22 Dec 2026) is applied. `pipeline-maintenance` v13 writes **LP ICP Tier** (`lp_icp_tier`: A/B/C) and **LP Lead Cohort** (`lp_lead_cohort`: `core`/`unknown`/`fill`/`exp-<name>`) onto HubSpot contacts alongside `lp_industry`. Newest list wins. A new list gets both fields within about 10 minutes of its contacts syncing to HubSpot. The 22 Dec backfill wrote 2,022 contacts: A 55 / B 517 / C 1,450; core 556 / fill 1,016 / unknown 450. A Nooks admin must add both fields to Prospect Fields for SDRs to see them in Nooks. Migration 061 also backfilled `core.lead_scores` for the 4 earlier `icp-v2` lists (4,769 leads).

---

## 4. What 182 past deals taught us

In December 2026 Dave analysed 182 historical deals (70 reached MSA Sent). The findings that shaped icp-v2:

- **The old score (icp-v1) did not predict deals.** 54 of the 70 MSAs had scored under 65, the old qualifying line. Its ranking power was close to a coin flip.
- **Industry matters most.** IT services, consulting and software convert best. Construction tends to stop at the demo; manufacturing tends to stall after the pilot.
- **Size:** 11–50 employees is the best band. 1–10 is the weakest.
- **The contact matters as much as the company.** People who own proposals (proposal managers, contracts and bid managers) were 15 deals and **none of them stopped at the demo**. Owners and executives at small companies turn pilots into MSAs.
- **Revenue was a weak signal**, and the $100M ceiling cut out good deals. Revenue is no longer scored.
- **Data is missing a lot.** Most deals had no contact-role data, which is why icp-v2 tracks how much of each score rests on real data.

---

## 5. icp-v2: how every lead is scored

icp-v2 scores **leads** (a person at a company), not just companies: the same company can be A with its proposal manager and B with a sales rep. Total: 0–100, the sum of four checks. An unknown value gets middle points, so missing data neither lifts nor sinks a lead.

| Check | Points | What decides it |
| --- | --- | --- |
| **Industry** (40) | Tier 1: 40 | Primary NAICS starts with 5415, 518, 511, 513, 5411, 5412, 5414, 5416, 5418, 5419 or 5616 (IT services, data and hosting, software, consulting and professional services, security guards) |
| | Tier 2: 25 | Any other known code |
| | Unknown: 20 | No NAICS code found |
| | Tier 3: 10 | 23 (construction), 31–33 (manufacturing), 42 (wholesale), 44–45 (retail) |
| **Company size** (25) | 11–50: 25 · 51–1,000: 20 · 1,000+: 15 · unknown: 12 · 1–10: 8 | Employee count |
| **Contact role** (25) | Proposal owner: 25 | Title contains proposal, contract(s), bid, capture, RFP or grants (any company size) |
| | Owner or executive, ≤50 employees: 20 | CEO, president, owner, founder, COO, VP or other C-suite |
| | Executive, 51+ employees: 18 | Same titles at a larger company |
| | Other or none: 10 | |
| **RFP exposure** (10) | Found: 10 · not found: 5 | GovCon Confirmed or Possible, a federal award in the last 12 months, or proposal intensity Medium/High |

**Tiers** set dial order: **A** 75–100, **B** 60–74, **C** under 60.

**`icp_data_confidence`** (0–4) counts how many of the four checks rest on real data rather than an unknown. A score of 60 with confidence 1 is a lead to research, not a lead to rank. Always read a tier together with its confidence.

The arithmetic is done by a script (the same input always gives the same score). Your judgment goes into the inputs: confirming the right company, its real industry, its headcount, its proposal activity, and choosing the contact.

### Who to find at each company

Company size sets where to look first, not who is allowed. Search for a proposal owner **and** an executive at every company.

- **Search these titles first, at every company, before accepting anyone else:** Proposal Manager, Proposal Coordinator, RFP Manager, RFP Coordinator, Capture Manager, Bid Manager, Contracts Manager or Director, Grants Manager, government or public-sector business development.
- **51+ employees:** proposal/contracts/bid/capture owner first, then CEO, COO or VP of growth.
- **11–50 employees:** CEO, president, COO or owner first, then anyone with a proposal, RFP or contracts title.
- **1–10 employees:** owner or founder first, then anyone with a proposal, RFP or contracts title.
- **Up to 3 contacts per company:** the best proposal/contracts owner, the best executive, and one more relevant person if found. Each contact is scored on its own and is its own lead.
- **Target per list:** a proposal owner on at least half of the companies with 51+ employees.
- Fill `job_title` and `owns_proposals` on every lead.

---

## 6. What goes on a list (decided 15 Dec 2026)

Every lead is tagged with a `lead_cohort`. A file of up to 400 leads (the convention) is filled in this order:

| Bucket | Share | What goes in it |
| --- | --- | --- |
| **core** | ~70% (280 of 400) | Tier A and B with confidence 2–4, highest score first; all A before any B |
| **unknown** | ~20% (80) | Confidence 0–1, any tier, highest score first. These are leads we know too little about: research them further |
| **experiment** | ~10% (40) | One named test segment with a written hypothesis, tagged with its name (e.g. `exp-facilities-2026-12`). **No experiment is running yet**, so these slots go to core |

Rules:

- **Short on A and B:** fill the core slots in this order: A and B from tonight's run, then A and B from the backlog, then lower-tier leads, highest score first. Leads used to fill are tagged `fill` (**Proposed** tag name), not `core`, so they don't distort core's results.
- **Backlog:** qualified leads that don't fit in a 400-row file are kept in the master files as held, **not delivered** (they must not count as delivered in the repeat check), and are used in later runs. **Proposed:** re-verify a held lead's email and phone if it has waited more than about 30 days.
- Unused unknown or experiment slots may go to core, never the other way.
- Never pad a list, and never lower a quality check, to reach 400. Deliver the true count with a note.
- **400 is a convention, not a hard limit.** The loader accepts bigger files. Keep to 400 unless Dave asks for a different size, and say so in the run summary whenever a file goes over.

---

## 7. How lists are built today (Mani's current system, on Muse)

The Bots replace this process. Mani may still run his own Muse process separately; it is not part of this build, and nothing here depends on it.

This is the system you replace. Its rules carry over unless the repo says otherwise.

### Way 1: USAspending

1. **Pick a batch** from a pool of 181,444 companies that won federal awards from 2021 to 2026 (one row per UEI, built 18 Nov), taken in order, 2026 start dates first, then 2025, then older.
2. **Remove repeats** (Prompt 0 V2) against the master files of every company and contact already delivered, **before any credits are spent**. Five matching checks, in order: (1) same cleaned UEI; (2) UEI missing and same cleaned CAGE code; (3) same cleaned name + state; (4) same cleaned name + city with nothing conflicting; (5) a similar name plus at least two strong facts agreeing (address, phone, domain, DBA, ZIP). A similar name, domain, parent or address alone is never a match. When unsure, keep the company. Identifiers are cleaned only for matching; output keeps original values.
3. **Research and score** each company (Prompt 1). Checks before scoring: is this the right legal company (never swap it for a parent, subsidiary, DBA or look-alike; government award value is not revenue; a company phone is never a person's phone); is it still active; trading name; website; employee range. Under icp-v2 these checks feed the four scored checks above.
4. **Find people** (Prompt 2), then get email and phone from Apollo.
5. **Write the files** and add the delivered rows to the master files.

### Way 2: government portals

1. Find a new portal or directory that lists government vendors.
2. **Test it** on 20–25 companies. It passes when 60% qualify and 40% have a named person.
3. Read every company and person off a passing portal with the browser, clean the rows and remove repeats.
4. Score every company.
5. Apollo verifies the email and reveals a phone only where the portal published none. Most Way 2 phones come from the portal.

### Quality rules that never change

- Every lead has a phone. Only our checker enforces this. The loader accepts a row with an email or a phone (section 3).
- A sequence lead has a **verified** email, or a catch-all email since 30 Nov. A verified email is accepted whatever its domain; the domain check applies to catch-all emails only.
- No person is delivered twice across lists. The loader does not reject a person already delivered. The master-file repeat check is the only guard (section 3).
- Sales results may change the scoring weights, the portals used and the roles searched. They never lower these checks.

### The daily run today

Job `daily-lotuspetal-leads`, Monday to Friday at 00:00 Central, files emailed to Mani by 08:00. Target 1,500 leads per run (**Open**: this will change, see section 13). Apollo costs measured on 1 Dec: 1 credit per matched person; for a phone, 1 credit per request plus 8 per phone delivered; 1 credit per matched company. Today the run has **no credit cap**; the new system adds caps.

---

## 8. The new system: five Bots

| Bot | Job each run | Uses | Rules file |
| --- | --- | --- | --- |
| **Sourcer** | Takes the next USAspending batch and runs the repeat check | USAspending, repeat-check script | `rules/way1-usaspending.md`, `rules/repeat-check.md` |
| **Portal Scout** | Tests new portals, reads the ones that pass, keeps the portal registry current | Its browser | `rules/way2-portals.md` |
| **Scorer** | Runs the research checks, then the v2 scoring script; sets tier, confidence and cohort | Web research, scoring script | `rules/scoring-icp-v2.md` |
| **Contact** | Finds up to 3 people per company, verifies email and phone | Apollo scripts, then Clay | `rules/contacts-apollo-clay.md` |
| **Packager** | Builds the v3 file (400 rows by convention), writes the manifest, writes the run log. Does not upload to the list drop | Build scripts, GitHub, Teams | `rules/delivery-v3.md`, `rules/credits.md` |

Both ways run side by side; everything after the repeat check runs once on the merged batch. A checker Bot runs `qa/check_delivery.py` against `qa/spec.json` on every file before delivery. **A failed check stops delivery**: nothing is handed over for upload. Mani reviews failures. Dave oversees.

**AI does the judgment work only:** confirming the company, researching industry, size and proposal activity, reading portals and choosing contacts. Repeat checks, score arithmetic, the file build and the check are **scripts**, kept in the repo, so results are repeatable.

### Where Clay fits

Clay runs **after Apollo, on scored companies only**:

1. Apollo people match runs first, in batches of 10, with the existing script.
2. Clay fills contact slots Apollo left empty, searching the target titles in section 5 (proposal owners first, then contracts and business development, then owner/CEO/president).
3. Every email and phone is verified before delivery, whichever tool found it: Clay's email waterfall and validation, and its phone waterfall where there is no phone or only a company line.
4. Clay fills company gaps (employee count, industry, website) where research left them empty. Each one filled can raise `icp_data_confidence`.
5. **Record which tool found every contact** (`data_source`). We are measuring how much Clay adds over Apollo, and at what cost.

Clay does not source companies yet; the top of the funnel stays USAspending and portals. The Clay workspace belongs to LotusPetal (Dave's account).

---

## 9. The delivery file: schema v3

The v3 spec is being finalised by Dave. Mani maintains `spec.json` to match. Dave approves spec and rule changes. Until the v3 spec is in the repo, follow the current 44-column spec (`2026-11-v2`) plus these agreed changes. On 22 Dec 2026 the `lotuspetal-gtm-data` repo docs were refreshed to delivery CSV spec v3 (PR #33). Those docs use `schema_version` `2026-12-v3`. The loader only checks that the cell is non-empty. The exact v3 value in this repo is still **Open** (section 13).

| Column | Change |
| --- | --- |
| `schema_version` | New version value for v3 (exact value set in the v3 spec) |
| `data_source` | **Kept, required on every row.** Records which tool found the contact. Allowed values: `apollo`, `clay`, `portal`, `research`, `other`. The loader accepts these (migration 058, applied live 22 Dec 2026) |
| `icp_model_version` | `icp-v2` |
| `icp_score` | The v2 total, 0–100 |
| `icp_result` | Left empty on v2 rows |
| `icp_tier` | New: A, B, C |
| `icp_industry_tier` | New: Tier 1, Tier 2, Tier 3, Unknown |
| `icp_size_band` | New: 1-10, 11-50, 51-1000, 1000+, Unknown |
| `icp_contact_role` | New: Proposal owner, Owner/exec, Executive, Other, Unknown |
| `icp_rfp_exposure` | New: Found, Not found |
| `icp_data_confidence` | New: 0–4 |
| `lead_cohort` | New: `core`, `unknown`, `fill` (**Proposed** tag name), or `exp-<name>`. The loader accepts these. Accepting `fill` does not decide the tag name |
| `icp_scoring_method` | New: research or script |
| `revenue_range`, `revenue_figure_usd` | Kept and filled; not scored |
| `proposal_intensity`, `govcon_status` | Kept; they feed RFP exposure |
| `operational_complexity` | **Dropped** (not scored) |
| `seniority`, `department` | **Open**: may be dropped; keep filling them until told otherwise |
| `contact_search`, `contact_rank`, `revenue_figure_source` | **Not added** |

File rules that stay the same:

- CSV, UTF-8, comma-delimited, one header row, columns in the fixed order. The loader matches columns by header name and does not check order (section 3). The checker does.
- File name `YYYY-MM-DD_<source>_<listname>.csv` (source: `usaspending` or `portal`). One list per file; `lead_source_list` equals the file name without `.csv` on every row.
- `lead_id` = list name, a dash and a 4-digit row number. Unique for all time; never changes once delivered. A corrected file gets `_v2` or `_v3` in its name and keeps every `lead_id`. The same filename cannot be sent twice.
- Dates `YYYY-MM-DD`; phones `+1` and ten digits; two-letter US states; an unknown value is an **empty cell, never a filler word** ("Unknown", "N/A", "TBD" are treated as empty and flagged).
- `company_id` = UEI for USAspending leads; name in capitals plus state for portal leads.
- **About 400 rows per file at most, by convention.** Not enforced by the loader; flag any larger file in the run summary.
- Each file has a manifest with row count, checksum, checker result, `run_id` and the rules version used. The canonical companion name is `<csv file name>.manifest.json`; `list-ingest` also accepts `<stem>.manifest.json`. Canonical keys are `run_id`, `rules_version` and `checker_result`; `row_count` and `checksum` are optional. CSV-only uploads still work. Live web list-drop picks this up once `list-ingest` is deployed and `upload-page/index.html` is copied to `LotusPetalAI-GTM-Hub` `list-drop/` (section 3).

What the loader checks, and what it skips, is in section 3. The checker in this repo is the real gate.

---

## 10. The repo and visibility

Repo: `dcdaveman1/lotuspetal-leadgen` (public). The repo is public on GitHub, so anyone can read it. Never commit lead CSVs, master files, personal data, run files with anything beyond counts and lead_ids, or API keys and other secrets. Planned layout:

| Path | Holds | Changed by |
| --- | --- | --- |
| `rules/` | One `.md` per job (see section 8) | Mani proposes by pull request; Dave approves |
| `config/run.yaml` | Lead target, file size (400 by convention), Apollo and Clay credit caps per run, run time | Dave |
| `scripts/` | Repeat check, v2 scorer, `build_delivery.py`, `append_masters.py`, Apollo scripts | Mani, by pull request |
| `qa/` | `check_delivery.py`, `spec.json`, tests | Mani builds and maintains them, by pull request; Dave approves |
| `portals/registry.csv` | Every portal: date tested, sample size, % qualified, % with a named person, pass/fail | Portal Scout |
| `runs/YYYY-MM-DD/` | `summary.md`, `run.json` (counts at every step, credits by tool, errors, portals read, rules version), `actions.jsonl` (one line per Bot action) | The Bots, every run |
| `CHANGELOG.md` | Every rule change, its date and the first list it applies to | Whoever merges |

**At the start of every run, read the rules from the repo and record the commit you used.** Things you learn in chat are not rules until they are merged into `rules/`. Chats with Team Bots are private to each person, so the repo and the run logs are the only shared record. Dave reads the run logs, not your chats.

**Every morning by 08:00 Eastern**, post a run summary to the GTM team in Microsoft Teams: leads delivered against target, cohort mix, credits spent by tool, checker result, and any step that fell short.

---

## 11. Rollout and where we are now

1. **Set up (week of 14 Dec), now.** Repo created. Grok Bot team created (Dave admin, Mani invited). Clay account created. Database migration 058 was applied live on 22 Dec 2026 (lotuspetal-gtm-data PR #31, merged 16 Dec 2026), so the loader accepts the v3 columns. Migration 061 backfilled `core.lead_scores` for the 4 earlier `icp-v2` lists (4,769 leads). Also live on 22 Dec 2026: migration 060 (dbt/BI tier and cohort views) and migration 061 (LP ICP Tier and LP Lead Cohort on HubSpot contacts). `lotuspetal-gtm-data` repo docs were refreshed to delivery CSV spec v3 (PR #33), and the list drop now supports optional run manifests in that repo (PR #34). Live list-drop still needs `list-ingest` deployed and `upload-page/index.html` copied to `LotusPetalAI-GTM-Hub` `list-drop/`. GTM Hub dashboards show tier and cohort once `dashboard-api` is deployed and `dashboards/index.html` is copied to `LotusPetalAI-GTM-Hub`. A Nooks admin still needs to add LP ICP Tier and LP Lead Cohort to Prospect Fields. To do: port Prompts 0 V2, 1 V13 and 2 V9 into `rules/`; v2 scorer script; the v3 `spec.json` (Mani maintains it; Dave approves); Bots created and connected (Clay plugin; GitHub and Teams through Composio); keys in the Bots' vault. **Gate:** Dave approves the first rules pull request. No nightly routine runs before that.
2. **First deliveries (from the week of 21 Dec).** The Bots build real v3 lists from the first runs. There is no side-by-side test against Muse. They hand over a checked file and a manifest. They do not upload. Dave or Mani uploads the file to the list drop. Automating the upload is planned for later, once Bot list generation is proven. A checker Bot runs `qa/check_delivery.py` against `qa/spec.json` on every file before delivery. Mani reviews failures. Dave oversees. Tag every contact with the tool that found it (`data_source`): that is how we measure what Clay adds over Apollo, and at what cost. Watch from the start: share of A and B leads, data confidence, contacts per company, share with a proposal owner, verified phones, checker fixes and credits per delivered lead. **Gate:** 5 lists in a row pass the checker with no fixes.
3. **Live.** The nightly routine runs on its own. The checker Bot checks every file. Mani reviews failed checks and a weekly sample of 20 leads. Dave oversees.

---

## 12. Guardrails (always)

1. **Never** write to HubSpot, the sales database, Nooks, or Apollo sequences, and **never** upload to the list drop. Your only output is a checked file, a manifest, run logs and Teams summaries. Dave or Mani uploads the file. Automating that upload is planned for later, once Bot list generation is proven.
2. **Never** put lead CSVs, master files, personal data or API keys in the repo, a chat summary, or Teams. Run files carry counts and `lead_id`s only. Keys live in the Bots' vault and are sent as request headers, never written into scripts.
3. **Spend within the caps** in `config/run.yaml`. Check Apollo and Clay balances before and after each batch and log the difference. When a cap is reached, stop, deliver what you have, and report. Never retry a failed paid batch without checking whether it already spent credits.
4. **Repeat check before any paid lookup.** Never spend credits on a company already in the master files.
5. **Never pad a list or lower a quality check** to hit a number.
6. **Never change a rule, weight, column, threshold or `spec.json`** without a pull request Dave approves. If something looks wrong, say so in the run summary and propose the change.
7. **The legal company is the company.** Never swap in a parent, subsidiary, DBA or look-alike. A company phone is never a person's phone. Award value is never revenue.
8. **When unsure, keep the row and flag it** rather than guess. An empty cell is better than a wrong value.
9. Anything marked Proposed or Open in this file is not decided: ask Dave.

---

## 13. Open questions (being decided by Dave)

- **Nightly volume:** the old target is 1,500 leads a run, but the file convention is 400 and SDRs have a backlog cap. Likely one 400-row list per run, or sized to the SDRs' open capacity.
- **Exact v3 column order and `schema_version` value**, and whether `seniority` and `department` stay. The `lotuspetal-gtm-data` repo docs refreshed on 22 Dec 2026 use `2026-12-v3`; the loader only checks that the cell is non-empty. The value in this repo is still **Open**.
- **First experiment segment** and its hypothesis (candidates: facilities, janitorial and environmental; 51–200-employee IT firms).
- **Master files:** keep them on the Bots' computer with a nightly backup, or check repeats against the database.
- **Credit budgets** per run and per month for Apollo and Clay.
- Whether a Bot group chat can include more than one person from the team.
- **Live loader mismatch, discovered 22 Dec 2026** (lotuspetal-gtm-data PR #36 / `HANDOFF.md`). **Open.** Migration 058 drops three columns from recent Grok Bot lists with a warning because the values do not match: `icp_size_band` arrives as `unknown` (058 allows `Unknown`); `icp_contact_role` arrives as `exec` / `other` / `unknown` / `proposal_owner` (058 allows `Proposal owner` / `Owner/exec` / `Executive` / `Other` / `Unknown`); `icp_scoring_method` arrives as `icp-v2-script` (058 allows `research` / `script`). `icp_tier` and `lead_cohort` match. Dave to decide whether to align Bot outputs or 058's allowed values.

---

## 14. Glossary

| Term | Meaning |
| --- | --- |
| SDR | Sales development rep: makes the cold calls and books demos |
| Lead | One person at one company on one list, identified by `lead_id` |
| List | One delivered file, owned by one SDR |
| Master files | Every company and contact ever processed or delivered, used for the repeat check |
| Way 1 / Way 2 | USAspending source / government portal source |
| UEI, CAGE | Federal identifiers for a company; UEI is the main key |
| NAICS | Industry code; the first digits decide the industry tier |
| GovCon | Government contracting status (Confirmed, Possible, Not Confirmed) |
| Proposal owner | A contact whose title shows they own proposals, contracts, bids, capture, RFPs or grants |
| Tier A/B/C | icp-v2 score bands that set dial order |
| Data confidence | 0–4: how many of the four checks rest on real data |
| Cohort | core, unknown, fill or experiment: why a lead is on the list |
| Backlog | Qualified leads held for later lists, not yet delivered |
| MSA | Master services agreement; MSA Sent is the strongest deal signal |
