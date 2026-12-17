# Delivery — file v3

For the Packager Bot. Dave approves this file. Items marked **OPEN (Dave)** are not decided. `docs/delivery-v3.md` is the column-by-column working draft for `qa/spec.json`. Where that guide and this file disagree, this file wins.

The checker is the gate. `qa/check_delivery.py` against `qa/spec.json` runs on every file before delivery. A failed check stops delivery. Nothing is handed over for upload. The loader is not the check. Mani reviews failures. Dave oversees.

## OPEN (Dave)

Do not guess these. Where a run needs a working value before you decide, the bullet names it. That value is still open.

- **Nightly volume.** The old run target is 1,500 leads. The file convention is about 400 rows. The SDR backlog cap (`assignment_backlog_cap`) is 300. Which of these the night runs to — one file of about 400, a size set to the SDRs' open capacity, or something else — is not decided. Do not run the old 1,500 target.
- **Final v3 column order.** The loader matches columns by header name and ignores order. Do not declare an order in this file. The grouping in `docs/delivery-v3.md` is a reading order, not the file order. The checker enforces order only after Dave sets it.
- **The `schema_version` value.** v2 files used `2026-11-v2`. The v3 string is not set. The loader only checks that the cell is non-empty. Do not reuse `2026-11-v2` as the v3 value, and do not coin a placeholder (`v3`, `2026-12-v3`, or anything else) and treat it as the decision. Report the gap in the run summary and wait for Dave's string before handover.
- **`seniority` and `department`.** They may be dropped. Keep filling them until Dave says otherwise (`rules/contacts-apollo.md` has the allowed values). Final column count depends on this. v2 has 44 columns. v3 drops `operational_complexity` and adds `icp_tier`, `icp_industry_tier`, `icp_size_band`, `icp_contact_role`, `icp_rfp_exposure`, `icp_data_confidence`, `lead_cohort`, `icp_scoring_method`, and `revenue_figure_usd`. If seniority and department stay, that is 52 columns. If both are dropped, it is 50.
- **The `fill` tag name.** Rows used to fill a short core are not tagged `core`. Until Dave renames it, write `fill`. Do not invent a different tag. Migration 058 accepts the letters `fill`. The database accepting the word does not decide the name.
- **The first experiment.** No experiment is running. Candidates named in `CONTEXT.md` (facilities, janitorial and environmental; 51–200-employee IT firms) are candidates only. A 51–200-employee company is still size band `51-1000`. There is no 51–200 band. Do not write an `exp-` tag until Dave names the experiment and its hypothesis.
- **Teams summary channel.** Write the run summary to `runs/YYYY-MM-DD/summary.md` by 08:00 Eastern. Microsoft Teams is not connected. Which channel receives the summary is not decided. Do not guess a channel, and do not post until Dave names the channel and Teams is connected. The contents are decided: leads delivered against target, cohort mix, credits spent, checker result, and any step that fell short, with a plain reason.

**Proposed (Dave has not decided):** re-verify a held lead's email and phone when it has waited more than about 30 days. Until Dave decides, do not treat the 30-day refresh as a rule.

## Overrides that apply on every v3 row

These override Prompt 2 V9 and the 24 Nov delivery mapping where they disagree.

- Up to 3 contacts per company, found with Apollo. Each is its own lead (`rules/contacts-apollo.md`). V9's cap of 2 does not apply. A slot Apollo does not fill stays empty.
- Waterfall is off on every Apollo call (`rules/credits.md`).
- `data_source` is required on every row. Write `apollo`, `portal`, `research`, or `other`. The older Way 1 "always `apollo`" and Way 2 "`apollo` or `other`" mapping does not apply. Do not write `clay`.
- `contact_state` comes from Apollo's person state. Never copy the company state into it. `time_zone` derives from `contact_state`. Both stay empty when Apollo did not return a person state (`rules/contacts-apollo.md`).
- `enriched_at` is the true run date (`YYYY-MM-DD`), the date this run pulled or verified the contact. On a corrected file, keep that date.

## File rules

- CSV, UTF-8, comma-delimited, one header row. A value that contains a comma is wrapped in double quotes.
- About 400 rows per file, by convention. The loader accepts a larger file. Keep to about 400 unless Dave asks for a different size. Say so in the run summary whenever a file goes over. Nightly volume is **OPEN (Dave)**. Do not pad a list, and do not lower a check, to reach 400. Deliver the true count with a note.
- File name `YYYY-MM-DD_<source>_<list-name>.csv`. `<source>` is `usaspending` or `portal`. `<list-name>` is lowercase letters, numbers, and hyphens only. One list per file. `lead_source_list` equals the file name without `.csv` on every row.
- `lead_id` is the list name, a dash, and a 4-digit row number. Unique for all time. It never changes once delivered, and it is never reused. Format shape: `2026-11-20_usaspending_list12-0001`.
- A corrected file adds `_v2` or `_v3` to the file name only. The same filename cannot be sent twice. `lead_source_list` and every `lead_id` stay the original. A re-export keeps the delivered list's own name and date. `lead_id` is built from that name.
- Dates are `YYYY-MM-DD`. Phones are `+1` and ten digits, no spaces or punctuation. States are two letters. Numbers are plain digits, no `$` and no commas. `revenue_range` is the exception: it is a label, and its labels include `$`.
- An unknown value is an empty cell. Filler words are emptied and flagged: `Unknown`, `unknown`, `Not found`, `N/A`, `TBD`, `none`, and a dash. Five columns are the exception, and the words must be spelled exactly: `icp_industry_tier` `Unknown`, `icp_size_band` `Unknown`, `icp_contact_role` `Unknown`, `icp_rfp_exposure` `Not found`, `lead_cohort` `unknown`.
- Required columns are never empty. `source_name` is on every row. The loader rejects a file without it.
- Every delivered lead has a phone (`phone_direct`). The loader accepts a row with an email or a phone. The checker requires the phone. A sequence lead also has a `verified` email, or a `catch_all` email since 30 Nov, per `rules/contacts-apollo.md`. A phone-only row ships with the email blank and `email_status` kept. An email-only row does not ship.
- `company_id` is the UEI for a USAspending lead, and the name in capitals, a pipe, and the state for a portal lead.
- `contract_awards_12mo`, `award_value_12mo`, and `primary_agency` are true trailing-12-month figures or blank (`rules/way1-usaspending.md`). Do not write multi-year pool totals into them.
- `operational_complexity` is dropped. Leave it off the file. If it is present, the checker rejects the file.
- `contact_search`, `contact_rank`, and `revenue_figure_source` are not columns. Do not add them.
- `icp_model_version` is `icp-v2` on a scored row and empty when the row was not scored. `icp_result` is empty. Revenue is stored and not scored.

Column names, allowed values, and the accounts and signals companion files are specified in `docs/delivery-v3.md`, subject to the overrides and the **OPEN (Dave)** items in this file. Accounts rows use the same list id with `A` before the row number. Person fields and reaching-them fields on an accounts row are empty.

## Cohort mix

Every lead has a `lead_cohort`. A file of about 400 leads is filled in this order. 400 is a convention.

| Bucket | Share of a 400-row file | Who goes in | `lead_cohort` |
| --- | --- | --- | --- |
| core | About 70% (280) | Tier A and B with confidence 2–4. Highest score first. All A before any B | `core` |
| unknown | About 20% (80) | Confidence 0–1, any tier. Highest score first | `unknown` |
| experiment | About 10% (40) | One named test with a written hypothesis | `exp-<name>` |

No experiment is running. The experiment slots go to core. The first experiment is **OPEN (Dave)**. Do not write an `exp-` tag.

Rules:

- Short on A and B, fill in this order: A and B from tonight's run, then A and B from the backlog, then lower-tier leads, highest score first. Tag those leads `fill`, not `core`, so they do not distort core's results. The tag name is **OPEN (Dave)**. `fill` is the working value until Dave renames it.
- Spare unknown or experiment slots may be filled with core leads. A core slot stays a core lead.
- Confidence 0–1 is the unknown cohort even when the tier is A or B.
- The backlog is qualified leads that do not fit in this file. Hold them in the master files. They are not delivered, and they must not count as delivered in the repeat check (`rules/repeat-check.md`). The 30-day re-verify is **Proposed**, above.

## Gate and handover

Pre-delivery self-check: the no-email, changed-job, domain-mismatch, and person-mismatch buckets are zero on sequence rows. Otherwise hold the file and fix it.

Each file ships with `<file>.manifest.json` beside the CSV: row count, checksum, checker result, `run_id`, and the rules version (the commit of `rules/` the run used). The loader does not read the manifest yet. Write it anyway.

The Bots hand over the checked CSV and the manifest. They do not upload. Dave or Mani uploads on the list-drop page.

Run summary in `runs/YYYY-MM-DD/summary.md` by 08:00 Eastern: leads delivered against target, cohort mix, credits by tool, checker result, and any step that fell short. Post that same summary to Teams only after Dave names the channel (**OPEN (Dave)** above).
