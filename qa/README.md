# QA

`check_delivery.py` checks a delivery v3 CSV against `spec.json` before the file is handed over. A failed check stops delivery. Warnings do not. Mani maintains the checker and the spec. Dave approves changes.

The checker is the gate. The list-drop loader is looser: it matches columns by name, drops a bad v3 value with a warning, and accepts a row that has an email or a phone. This checker rejects those files.

No lead CSV, master file, or personal data belongs in this directory. Tests build synthetic rows in a temp folder.

## Run

```bash
python3 qa/check_delivery.py path/to/2026-12-17_usaspending_list01.csv
python3 qa/check_delivery.py path/to/file.csv --spec qa/spec.json
python3 qa/check_delivery.py path/to/file.csv --json
python3 qa/check_delivery.py path/to/file.csv --manifest path/to/file.csv.manifest.json
python3 qa/check_delivery.py path/to/file.csv --masters-dir /secure/masters
python3 qa/check_delivery.py path/to/file.csv --strict-order
```

`--spec` defaults to `qa/spec.json` next to the script. `--json` prints one report object and nothing else. `--strict-order` enforces the proposed column order for that run.

Exit `0` when there are no errors. Warnings are allowed. Exit `1` when any check fails, or when the spec or the CSV cannot be read. `--help` with missing arguments uses the normal Python usage exit.

Each issue names the severity, rule, CSV record, data-row index, `lead_id`, and column. Email addresses and phone numbers are not printed.

## What it checks

- UTF-8 CSV, one header, the v3 column set. `operational_complexity` is rejected. `contact_search`, `contact_rank`, and `revenue_figure_source` are rejected.
- Filename `YYYY-MM-DD_<usaspending|portal>_<list-name>(_vN)?.csv`. An `_accounts` companion file is accepted. `lead_source_list` is the list id without `.csv`, `_accounts`, or `_vN`, on every row. `lead_id` is `<list id>-NNNN` or `<list id>-ANNNN`, unique in the file.
- Enums and formats from `spec.json`: phones `+1` and 10 digits, lowercase email, `YYYY-MM-DD` dates, two-letter USPS codes, plain numbers, `revenue_figure_usd` with up to two decimals, `icp_data_confidence` as a single digit 0–4.
- `phone_direct` on every person row. An accounts row (`-ANNNN`) may omit the person and the phone.
- Sequence gate: a row with an email needs `email_status` `verified` or `catch_all`. Verified is accepted on any domain. Catch-all must match `company_domain` and is allowed when `enriched_at` is empty or on/after 2026-11-30. A phone-only row leaves `email` empty and may keep `email_status`.
- Filler words (`Unknown`, `unknown`, `Not found`, `N/A`, `TBD`, `none`, and a dash) except the five real values: `Unknown` in `icp_industry_tier`, `icp_size_band`, and `icp_contact_role`; `Not found` in `icp_rfp_exposure`; `unknown` in `lead_cohort`.
- icp-v2 arithmetic from the component columns: industry, size, contact, and RFP points, total 0–100, tier A ≥75 / B 60–74 / C <60, confidence 0–4. NAICS, headcount, title, and RFP signals are checked against those columns.
- An executive with `icp_size_band` `Unknown` is a warning. Contact points for that case are not approved (the published rows are 20 at 50 or fewer, and 18 at 51 or more). The score total is not failed on that row.
- No duplicate `lead_id`, email, or phone in the file. More than 400 data rows is a warning. More than 3 contacts on one `company_id` is a warning.
- Optional manifest: `row_count`, SHA-256 `checksum`, `run_id`, `rules_version`. `checker_result` may be `pass`, `fail`, `pending`, or empty.
- Optional repeat check when `--masters-dir` is set. It reads `master_contacts_index.csv` and `company_index_delivered.csv` from that directory. Held and backlog rows are not repeats. Those files stay off this repo. A UEI match, a cleaned name+state match, or a similar name plus two agreeing facts fails the file. One weak fact is a warning. Two different UEIs are not a match.

## Still open for Dave

`spec.json` records these as open. The checker does not invent a decision.

| Item | Current behavior |
| --- | --- |
| `schema_version` | Any non-empty value, identical on every row. `open_items.schema_version.expected` is null until Dave sets the v3 string. |
| Column order | Proposed order is the `columns` array (v2 order, `operational_complexity` removed, nine v3 columns appended). `enforce_column_order` is false. Pass `--strict-order`, or set the flag, once Dave locks the order. |
| `seniority` and `department` | Included, optional values. Set `included` to false on those columns to drop them. |
| `fill` | Accepted. The tag name is still Proposed. |
| Executive, unknown headcount | Warning only. No approved contact-point number. |
| 400 rows | Warning only. Not a hard cap. |

## Tests

```bash
python3 -m unittest discover -s qa/tests -v
```

The suite uses fake names, `example.com`, and `555` numbers. It does not read a master file from the repo.
