# Delivery file v3

For Maniraj Patha (Mani). The file the list-drop loader accepts, column by column.

This is the working draft. `qa/check_delivery.py` and `qa/spec.json` are not in the repo yet. Mani turns this guide into `qa/spec.json`, and builds and maintains the checker. A checker Bot runs `qa/check_delivery.py` against `qa/spec.json` on every file before delivery. Dave approves spec changes and rule changes.

If this guide and `CONTEXT.md` or a file in `rules/` disagree, `CONTEXT.md` and `rules/` win. Do not treat a **Proposed** or **OPEN** item as decided. Ask Dave.

The file starts from the 44-column spec (`schema_version` example `2026-11-v2`, rev 36, 25 Nov 2026) plus the v3 changes in `CONTEXT.md`. Migration 058 (merged 16 Dec 2026, applied) is what the loader accepts for the new columns, for `data_source`, for `job_title_source`, for `revenue_figure_usd`, and for `core.lead_scores`. Allowed values below match 058.

No real leads belong in this repo. The names in the format examples are formats, not people.

## OPEN — ask Dave before you treat these as decided

| Item | Status |
| --- | --- |
| Final column order | **OPEN.** The tables below are grouped so you can read them. They are not the file order. The checker will enforce the order once Dave sets it. The loader matches columns by name and ignores order. |
| `schema_version` value | **OPEN.** The v2 files used `2026-11-v2`. The v3 string is not set. The loader only checks that the cell is non-empty. |
| `seniority` and `department` | **OPEN.** They may be dropped. Keep filling them until Dave says otherwise. |
| The `fill` tag | **OPEN.** `CONTEXT.md` marks the name **Proposed**. 058 accepts the letters `fill`. The database accepting the word does not decide the name. |
| Final column count | **OPEN**, because it depends on `seniority` and `department`. v2 has 44 columns. v3 drops `operational_complexity` and adds the nine columns in the new-column table. If seniority and department stay, that is 52 columns. If both are dropped, it is 50. |
| Nightly volume | **OPEN.** The old run target is 1,500 leads. The file convention is about 400. The SDR backlog cap is `assignment_backlog_cap`, currently 300. |
| First experiment | **OPEN.** No experiment is running. The candidates in `CONTEXT.md` are facilities, janitorial and environmental, and 51–200-employee IT firms. A 51–200-employee company is still size band `51-1000`. There is no 51–200 band. |
| Re-verify a held lead after about 30 days | **Proposed.** Ask Dave. |

## What changed from the 44-column file

| Column | v3 |
| --- | --- |
| `schema_version` | New value. The exact string is **OPEN**. |
| `data_source` | Required on every row. Write `apollo`, `portal`, `research`, `other`. Migration 058 also accepts `clay`. This build does not write `clay`. |
| `job_title_source` | Write `portal`, `apollo`, `research`, or `both`. Migration 058 also accepts `clay`. This build does not write `clay`. |
| `icp_model_version` | `icp-v2` |
| `icp_score` | The icp-v2 total, 0–100 |
| `icp_result` | Leave empty |
| `icp_tier` | New. `A`, `B`, `C` |
| `icp_industry_tier` | New. `Tier 1`, `Tier 2`, `Tier 3`, `Unknown` |
| `icp_size_band` | New. `1-10`, `11-50`, `51-1000`, `1000+`, `Unknown` |
| `icp_contact_role` | New. `Proposal owner`, `Owner/exec`, `Executive`, `Other`, `Unknown` |
| `icp_rfp_exposure` | New. `Found`, `Not found` |
| `icp_data_confidence` | New. `0` through `4` |
| `lead_cohort` | New. `core`, `unknown`, `fill`, or `exp-<name>`. The `fill` name is **OPEN**. |
| `icp_scoring_method` | New. `research` or `script` |
| `revenue_range` | Kept. Filled when known. Not scored. |
| `revenue_figure_usd` | New. A plain dollar amount. Filled when known. Not scored. |
| `proposal_intensity`, `govcon_status` | Kept. They feed RFP exposure. |
| `operational_complexity` | **Dropped.** |
| `seniority`, `department` | **OPEN.** Keep filling them. |
| `contact_search`, `contact_rank`, `revenue_figure_source` | **Not added.** |

How the points become these columns is in [icp-v2.md](icp-v2.md).

## File rules

| Item | Rule |
| --- | --- |
| Format | CSV, UTF-8, comma-delimited, one header row. A value that contains a comma is wrapped in double quotes. |
| Header names | The column names below, exact spelling. Order is **OPEN**. |
| File name | One list per file: `YYYY-MM-DD_<source>_<list-name>.csv`. The date is the delivery day. `<source>` is `usaspending` or `portal`. `<list-name>` is lowercase letters, numbers, and hyphens only. Format example: `2026-11-20_usaspending_list12.csv`. |
| `lead_source_list` | On a normal file, the file name without `.csv`, identical on every row. |
| `lead_id` | `<list id>-` plus a 4-digit row number. Format example: `2026-11-20_usaspending_list12-0001`. Unique for all time. Never changes once delivered. Never reused. |
| Accounts rows | Same list id, with `A` before the row number. Format example: `2026-11-20_usaspending_list12-A0001`. |
| Corrections | The same filename cannot be sent twice. A corrected file adds `_v2` or `_v3` to the file name only (`2026-11-20_usaspending_list12_v2.csv`). `lead_source_list` and every `lead_id` stay the original, so the corrected rows replace the earlier ones. A list id is never reused for a different list. |
| Where it goes | The Bots hand over the CSV and the manifest. They do not upload. Dave or Mani uploads on the list-drop page. |
| Phones | `+1` and ten digits, no spaces or punctuation. Format example: `+19195550100`. |
| Emails | Lower case. |
| Dates | `YYYY-MM-DD` |
| States | Two letters. |
| Numbers | Plain digits. No `$`, commas, or units. `revenue_range` is the exception: it is a label, and its labels include `$`. |
| Labels | The values listed for that column, same spelling and case. |
| Unknowns | An empty cell. Filler words are emptied and flagged: `Unknown`, `unknown`, `Not found`, `N/A`, `TBD`, `none`, and a dash. Five columns are the exception, below. |
| Excel | Export UTF-8 CSV straight from the source. Opening the file in Excel turns long phone numbers into scientific notation and rewrites dates. |
| Size | About 400 rows at most, by convention. The loader accepts a larger file. Keep to 400 unless Dave asks for a different size. Say so in the run summary whenever a file goes over. Nightly volume is **OPEN**. |
| Manifest | `<file>.manifest.json` beside the CSV: row count, checksum, checker result, `run_id`, and the rules version (the commit of `rules/` the run used). The loader does not read it yet. Write it anyway. |

### Where the word "unknown" is a real value

Everywhere else, an unknown is an empty cell. In these five columns the loader keeps the words, and they must be spelled exactly:

| Column | Real value | Case |
| --- | --- | --- |
| `icp_industry_tier` | `Unknown` | Capital U |
| `icp_size_band` | `Unknown` | Capital U |
| `icp_contact_role` | `Unknown` | Capital U |
| `icp_rfp_exposure` | `Not found` | Capital N, space, lowercase f |
| `lead_cohort` | `unknown` | All lowercase |

`lead_cohort` `unknown` means the low-confidence cohort. `icp_industry_tier` `Unknown` means no NAICS. They are different cells.

## How to read the column tables

| Mark | Meaning |
| --- | --- |
| R | Required on every row. |
| R* | The loader accepts an email or a phone. The checker requires `phone_direct` on every lead. |
| Score | Fill on every scored row. A bad value is dropped by the loader with a warning, and the row still loads. The checker rejects it. |
| Fill | Fill when you know it. Empty when you do not. |
| Optional | Empty when unknown. |
| Empty | Leave blank on an icp-v2 row. |
| OPEN | Not decided. Keep filling `seniority` and `department` until Dave says otherwise. |

## Columns carried from the 44-column file

### Delivery

| Column | Required | Allowed values / format | Meaning |
| --- | --- | --- | --- |
| `schema_version` | R | Non-empty. The v3 string is **OPEN**. | Which spec this file follows. |
| `lead_id` | R | `<list id>-` and four digits, or `<list id>-A` and four digits | This person on this list. Never changes. |
| `lead_source_list` | R | The base list id, same on every row | Which list delivered the row. |
| `source_type` | R | `usaspending`, `portal`. Later: `inbound_form`, `event`, `referral`, `partner` | Kind of place the company came from. |
| `source_name` | R | USAspending list number, such as `List 12`, or the portal's name | Which source, by name. |
| `data_source` | R | `apollo`, `portal`, `research`, `other` | Which path found the contact. Do not write `clay`. |

### Company

| Column | Required | Allowed values / format | Meaning |
| --- | --- | --- | --- |
| `company_id` | R | USAspending: the UEI. Portal: name in capitals, a pipe, the state (`EXAMPLE PAVING&#124;NC`) | One id per legal company, the same in every list. |
| `uei` | Optional | 12 characters. Empty for a portal lead | The UEI on its own. |
| `company_name` | R | The name the source gives | Legal company name. |
| `company_domain` | Optional | `example.com`. A free-mail domain does not go here | Company website. |
| `company_phone` | Optional | `+1` and ten digits | Switchboard, when it differs from `phone_direct`. |
| `company_state` | Optional | Two letters | The company's state. |
| `industry` | Optional | NAICS wording, such as `Engineering Services` | Kind of business, in words. The tier uses `naics_code`, not this text. |
| `naics_code` | Optional | 2 to 6 digits, as delivered. Do not pad with zeros | Primary NAICS. USAspending is 6 digits. A portal code may be shorter. |
| `employee_count` | Optional | Integer | Headcount. The band is `icp_size_band`. |
| `contract_awards_12mo` | Optional | Integer | Federal awards in the last 12 months. |
| `award_value_12mo` | Optional | Number, no `$` or commas | Award dollars in the last 12 months. Not company revenue. |
| `primary_agency` | Optional | The agency name USAspending gives | Agency with the most awards. |

### Person

| Column | Required | Allowed values / format | Meaning |
| --- | --- | --- | --- |
| `first_name` | R | Normal case | First name. A row with no first name goes on the accounts file. |
| `last_name` | Optional | Normal case | Last name. Empty when unknown. The row stays on the main file. |
| `contact_state` | Optional | Two letters | The person's state. It can differ from `company_state`. |
| `time_zone` | Optional | IANA name from `contact_state`, such as `America/New_York` | The person's time zone. SDRs call by it. |
| `job_title` | Fill | The title as listed | Fill on every lead. |
| `job_title_source` | Optional | `portal`, `apollo`, `research`, `both` | Where the title came from. `both` means the portal title and the Apollo title agree. Do not write `clay`. |
| `seniority` | OPEN | `owner`, `c_suite`, `vp`, `director`, `manager`, `individual` | Worked out from the title. May be dropped. Keep filling it. |
| `department` | OPEN | `executive`, `operations`, `sales`, `business_development`, `proposals`, `other` | Worked out from the title. May be dropped. Keep filling it. |
| `linkedin_url` | Optional | Full URL | LinkedIn profile. |
| `apollo_person_id` | Optional | Apollo's id. Empty when Apollo did not find the person | Apollo's id for the person. |
| `owns_proposals` | Fill | `yes`, `no`, or empty | `yes` for proposal, capture, bid, and contracts roles. `no` for other roles. Empty when there is no title. |

### Reaching them

| Column | Required | Allowed values / format | Meaning |
| --- | --- | --- | --- |
| `email` | R* | Lower case | The one email for the person. |
| `email_type` | Optional | `business`, `generic`, `personal` | `generic` is a shared inbox such as info@. |
| `email_status` | Optional | `verified`, `catch_all`, `unverified`. Empty means not checked | Verification result. |
| `phone_direct` | R* | `+1` and ten digits | The number to call first. The checker requires it on every lead. |
| `phone_type` | Optional | `mobile`, `direct`, `company_main`, `shared_office`, `toll_free` | Kind of number in `phone_direct`. |
| `additional_phones` | Optional | Comma-separated, each `+1` and ten digits | The person's other numbers. There is no limit. |
| `additional_phone_types` | Optional | Comma-separated, same values as `phone_type`, same order | Type of each additional number. |
| `enriched_at` | Optional | `YYYY-MM-DD` | Date the contact details were last pulled or verified. |

A number that repeats `phone_direct` is ignored. A malformed extra number is dropped on its own. A missing type leaves that number untyped.

A sequence lead has a `verified` email, or a `catch_all` email since 30 Nov. A verified email is accepted on any domain. The domain check applies to catch-all emails only.

### Score columns that were already on the file

| Column | Required | Allowed values / format | Meaning |
| --- | --- | --- | --- |
| `icp_model_version` | Score | `icp-v2` | The model that produced the score. |
| `icp_score` | Score | Integer 0–100 | The icp-v2 total. |
| `icp_result` | Empty | Leave empty | The old result words are not used. The tier is `icp_tier`. |
| `revenue_range` | Fill | `Below $2M`, `$2M-$5M`, `$5M-$10M`, `$10M-$25M`, `$25M-$50M`, `$50M-$100M`, `Above $100M` | Revenue band. Stored, not scored. |
| `proposal_intensity` | Fill | `High`, `Medium`, `Low` | Feeds RFP exposure. Medium or High is one way to get `Found`. |
| `govcon_status` | Fill | `Confirmed`, `Possible`, `Not Confirmed` | Feeds RFP exposure. Confirmed or Possible is one way to get `Found`. |

## New v3 columns

Position in the file is **OPEN**. Names and values are decided. 058 validates these. A bad value is dropped with a warning, and the row still loads.

| Column | Required | Allowed values / format | Meaning |
| --- | --- | --- | --- |
| `icp_tier` | Score | `A`, `B`, `C` | Dial order. A is 75–100, B is 60–74, C is under 60. |
| `icp_industry_tier` | Score | `Tier 1`, `Tier 2`, `Tier 3`, `Unknown` | Industry check. Points are in [icp-v2.md](icp-v2.md). |
| `icp_size_band` | Score | `1-10`, `11-50`, `51-1000`, `1000+`, `Unknown` | Size check. |
| `icp_contact_role` | Score | `Proposal owner`, `Owner/exec`, `Executive`, `Other`, `Unknown` | Role check. |
| `icp_rfp_exposure` | Score | `Found`, `Not found` | RFP check. |
| `icp_data_confidence` | Score | `0`, `1`, `2`, `3`, or `4` | How many of the four checks used real data. |
| `lead_cohort` | Score | `core`, `unknown`, `fill`, or `exp-` plus lowercase letters, digits, and hyphens | Why this lead is on the list. `fill` is **OPEN**. |
| `icp_scoring_method` | Score | `research`, `script` | Whether this score was produced by research or by the scoring script. |
| `revenue_figure_usd` | Fill | Digits, optional decimal of 1 or 2 places. No `$` and no commas. `2500000` or `2500000.50` | Company revenue in dollars. Stored, not scored. |

`icp_data_confidence` is a single digit. `4.0` is not a value 058 accepts.

An experiment tag matches `exp-[a-z0-9-]+`. Format example from `CONTEXT.md`: `exp-facilities-2026-12`. No experiment is running, so do not write an `exp-` tag until Dave names one.

058 writes an `icp-v2` row to `core.lead_scores` (one row per lead and model version). Company-level v1 scores stay in `core.icp_scores`.

## Dropped

| Column | What to do |
| --- | --- |
| `operational_complexity` | Leave it off the file. It is not scored. If it is present, the loader keeps it raw and does not load it. The checker rejects the file. |

## Not added

`contact_search`, `contact_rank`, and `revenue_figure_source` are not columns. Do not add them.

## Cohort mix

Every lead has a `lead_cohort`. A file of about 400 leads is filled in this order. 400 is a convention. Deliver the true count, with a note, when the honest list is shorter. Do not pad, and do not lower a check, to reach 400.

| Bucket | Share of a 400-row file | Who goes in | `lead_cohort` |
| --- | --- | --- | --- |
| core | About 70% (280) | Tier A and B with confidence 2–4. Highest score first. All A before any B. | `core` |
| unknown | About 20% (80) | Confidence 0–1, any tier. Highest score first. These are leads to research further. | `unknown` |
| experiment | About 10% (40) | One named test with a written hypothesis. | `exp-<name>` |

No experiment is running. The experiment slots go to core. The first experiment is **OPEN**.

Rules:

- Short on A and B: fill in this order: A and B from tonight's run, then A and B from the backlog, then lower-tier leads, highest score first. Tag those leads with the fill name, not `core`, so they do not distort core's results. The tag name is **OPEN** (**Proposed** `fill`).
- Spare unknown or experiment slots may be filled with core leads. A core slot stays a core lead.
- The backlog is qualified leads that do not fit in this file. Hold them in the master files. They are not delivered, and they must not count as delivered in the repeat check. Re-verifying a held lead's email and phone after about 30 days is **Proposed**.
- Confidence 0–1 is the unknown cohort even when the tier is A or B. A score of 60 with confidence 1 is a lead to research, not a lead to rank.

## Companion files

The list drop accepts these beside the main CSV. v3 does not change their shape.

**Accounts** — `<list id>_accounts.csv`. The company is known and no person is named. Same columns as the main file. Person and reaching-them cells are empty. `company_id`, `company_name`, and the source columns are filled. `lead_source_list` is the main list id. `lead_id` uses the `A` row number.

**Signals** — `<list id>_signals.csv`. One company fact per row, for a fact that is not a main-file column. A useful signal can become a column later. That is a spec change, which Dave approves.

| Column | Meaning | Example |
| --- | --- | --- |
| `company_id` | Same id as the main file | `EXAMPLE PAVING&#124;NC` |
| `signal_name` | Snake-case name of the fact | `set_aside_types` |
| `value` | The value | `8a;sdvosb` |
| `as_of` | Date the fact was true | `2026-11-20` |
| `source` | Where it came from | `usaspending` |

## What the loader checks vs. what our checker must catch

The checker is the real gate. The loader is looser. A file that loads can still be a file we should not have delivered.

The loader runs right after upload, and every 5 minutes as a backstop. The checker Bot runs `qa/check_delivery.py` against `qa/spec.json` on every file before delivery. A failed check stops delivery: nothing is handed over for upload. Mani reviews failures. Dave oversees.

| The loader | The checker must catch |
| --- | --- |
| Matches columns by header name. Ignores order. | The column set. Once Dave sets the order, the checker enforces that order. Until then the order is **OPEN**. |
| Keeps an unknown column raw and does not load it. | A column that is not in the spec, including `operational_complexity`. |
| Requires `schema_version` to be non-empty. Does not check the version string. | A non-empty `schema_version` today. The exact v3 value once Dave sets it. |
| Drops a bad v3 value with a warning. The row still loads. A bad optional value is dropped the same way. | Every allowed value, exact spelling and case. A bad tier, cohort, source, or score fails the file. |
| Accepts a row with an email or a phone. | `phone_direct` on every lead. A sequence lead also needs a `verified` email, or a `catch_all` email since 30 Nov. |
| Does not reject a person who was on an earlier list. Suppresses them only if they were contacted in the last 90 days. | The same person delivered twice. The master-file repeat check is the guard. The checker fails the file if one got through. |
| Does not read the manifest. `run_id`, `rules_version`, and `checker_result` stay empty on the delivery record. | The manifest is still written. A missing manifest is our miss, and the loader will not notice it. |
| Accepts a file of any length. 400 is not a cap. | Nothing hard at 400. The run summary says when a file goes over. |
| Does not decide the `fill` name. It currently accepts the letters `fill`. | The tag Dave confirms. Until then the name is **OPEN**. |

`data_source` is required. Write `apollo`, `portal`, `research`, or `other`. Migration 058 also accepts `clay`. This build does not write `clay`.

The five columns that legitimately contain `Unknown`, `Not found`, or `unknown` are listed above. In every other column those words are filler. The checker rejects the filler. It does not rely on the loader to blank the cell.
