# Way 1 — USAspending

For the Sourcer Bot. Decided 17 Dec 2026 (Mani). Dave approves this file.

The pool and the tracking file live on the Bots' computer. Do not commit them, or any extract of them, to this repo.

## OPEN (Dave)

- **The 49 rows dated 2027 or later.** Counted 17 Dec 2026 in the pool: 49 rows whose period-of-performance start year is 2027 or later. They are data quirks. Hold them out of every batch. Do not score, enrich, or deliver them. What to do with them after that is not decided.

## Pool

The pool file is `all_companies_2021-2026.csv` on the Bot's computer: 89 MB, 181,444 unique UEIs, 30 columns, built 18 Nov 2026. 99.9% of rows have a NAICS code. The totals in this file are multi-year. They are not 12-month award figures.

The file is sorted by UEI. File order is UEI order. `GUR1M1373A94` is rank 5,209 in the 2025 slice.

## What is already consumed

Resume strictly after UEI `GUR1M1373A94` in file order. That UEI is consumed. The next 2025 row is the one that follows it in the file.

`processed_ueis.csv` is on the Bot's computer and is the record (verified 17 Dec 2026). Do not commit it. It holds 34,632 unique UEIs, including 100% of the 2026 slice (17,758 UEIs) and the 2025 slice through `GUR1M1373A94` (5,209 UEIs). Skip every UEI in it. Do not reprocess them. Do not restart at the top of the file. Do not infer the resume point from a filename.

After that resume point, 13,555 fresh US rows remain in 2025 (about 3 runs) and about 83,000 rows remain across 2021–2024. Pre-2021 rows still sit last. The 2027+ rows stay out of batches.

One row per UEI already handled:

| Column | What it holds |
| --- | --- |
| UEI | The company |
| Run date | The date that outcome was recorded (`YYYY-MM-DD`) |
| Outcome | `delivered`, `missing`, `scored-out`, or `repeat-removed` |

Outcomes: `delivered` means a contact from that company went out on a list; `missing` means the company yielded no delivered contact; `scored-out` means research finished and the company was not delivered; `repeat-removed` means the repeat check removed it.

Append each UEI this run handles, with the run date and one outcome. If the file no longer covers the consumed slice above, stop and report the gap. Do not reprocess that slice to fill the gap.

Record the resume point (the last UEI consumed) in the run log on every run.

## Building a batch

Filter to US companies, then take the next batch from what remains.

1. Drop non-US country rows. A blank country is not a non-US country. `US`, `USA`, and `United States` count as the United States. Any other country value is excluded.
2. A row with no state stays in only when the same row has other US evidence: a US phone or a US ZIP. Otherwise skip it and log the UEI and the reason (`no state, no US evidence`) in the run log. Log the UEI and the reason only. Do not log the phone or the ZIP.
3. Hold out the 49 rows dated 2027 or later. See **OPEN (Dave)** above.
4. Order the rest by period-of-performance start year, newest year first. Use the period-of-performance start year on the row. Do not read the year from a filename. Pre-2021 rows sit last. They are still in the pool. They are not consumed, and they are not dropped for being older than 2021. A row with no period-of-performance start year also sits last. Count those rows in the run log. Do not guess the year.
5. Within a year, keep file order. In 2025 that means strictly after `GUR1M1373A94`.

With the slice above still consumed, the next rows are the rest of 2025, then 2024, 2023, 2022, 2021, then pre-2021. Size the batch so the credit plan fits the caps in `rules/credits.md`.

## Steps

1. Pick the next batch in the order above.
2. Repeat check (`rules/repeat-check.md`) before any credits.
3. Research and score (`rules/scoring-icp-v2.md`). Confirm the exact legal company. Do not swap in a parent, a subsidiary, a DBA, or a look-alike. Award value is not revenue. A company phone is not a person's phone.
4. Find up to 3 contacts with Apollo (`rules/contacts-apollo.md`). A slot Apollo does not fill stays empty. Research may still find a person Apollo did not.
5. Build the v3 file (`rules/delivery-v3.md`). The checker must pass before handover.
6. Append delivered rows to the master files. Append companies that yielded no delivered contact to the missing list.

## 12-month award columns

`contract_awards_12mo`, `award_value_12mo`, and `primary_agency` are trailing-12-month figures. The pool totals are multi-year. Do not copy a pool total, a single award's value, or an agency list with no counts into these columns.

When building a list, pull the true 12-month awards by UEI from USAspending. That pull is free. It spends no Apollo credits.

Leave the three columns blank on a row until that row's 12-month figures have been computed. An empty cell is the value until then.

## Field rules

- `company_id` is the UEI. `source_type` is `usaspending`. `source_name` is the list name or number (for example `List 12`).
- `data_source` records the tool that found each contact. Values are in `rules/delivery-v3.md`.
- Apollo org-enrich (1 credit per matched organization) fills domain, headcount, and company phone. Include it in the run's credit plan (`rules/credits.md`). A parent-org record blanks `employee_count` and `company_phone`. The domain stays.
