# Repeat check

Ported from Prompt 0 V2. For the Sourcer Bot, and for every path before a paid lookup. Decided 17 Dec 2026 (Mani), except the items under **OPEN (Dave)**. Dave approves this file.

Run this check before any paid lookup. Do not spend credits on a company or a person already delivered.

The loader does not reject a person who was on an earlier list. It only suppresses someone contacted in the last 90 days. This check against the master files is the only guard.

## OPEN (Dave)

- **Master-file hosting.** Not decided: keep the master files on the Bots' computer with a nightly backup, or check repeats against the database. Until Dave decides, use the master files on the Bots' computer. Do not commit them.
- **Companies that already have a deal.** Excluding those companies from new lists is a separate decision. It is not decided. Until Dave decides, do not drop a company only because it has a deal.

## Held is not delivered

A held lead is not a delivered lead. Backlog rows and held rows must not count as repeats.

Do not remove a new company or person because the same company is sitting in the backlog. Record backlog rows as held. Do not record them as delivered.

The same rule covers portal holds (`rules/way2-portals.md`).

## What counts as delivered

No lead lists were delivered after 2 Dec 2026. The delivered set in the master files stops at that date. Do not treat a file dated after 2 Dec 2026 as a delivered list.

The 10 Dec 2026 deal-pipeline file is analysis of existing deals. It is not a delivered list. Do not add those companies to the master files, and do not add them to this check. Whether existing-deal companies should be excluded at all is **OPEN (Dave)** above. This file does not decide it.

## Inputs

These files stay on the Bots' computer. They never go in this repo.

These counts are the Dec 1–2 master files, verified 17 Dec 2026. No lead list was delivered after 2 Dec 2026.

| File | What it holds |
| --- | --- |
| `master_leads.csv` | Every delivered lead. 81,126 rows |
| `master_contacts_index.csv` | Delivered email and phone keys. 176,246 keys: 90,961 phones and 85,285 emails |
| `master_missing_companies.csv` | Pool companies that yielded no delivered contact. 9,927 rows |
| `company_index_delivered.csv` | 79,068 unique delivered companies: 1,289 confirmed UEIs, 20,864 name-match candidates, 55,494 unmatched portal companies |
| `processed_ueis.csv` | Way 1 UEIs already handled. See `rules/way1-usaspending.md` |

The 1,289 confirmed UEIs are UEI matches. The 20,864 name-match candidates are not automatic matches: run the five checks below. The 55,494 unmatched portal companies are not confirmed repeats. A similar name alone is not a match.

## Company checks, in order

Stop at the first check that matches.

1. Same cleaned UEI.
2. UEI missing on either side, and the same cleaned CAGE code.
3. Same cleaned company name and the same state.
4. Same cleaned name and the same city, with nothing conflicting.
5. A similar name plus at least two strong facts agreeing. The strong facts are address, phone, domain, DBA, and ZIP.

A similar name alone is not a match. A domain alone is not a match. A parent company alone is not a match. An address alone is not a match.

Clean identifiers only for the comparison. The output keeps the original values.

When unsure, keep the company and flag it in the run log. A false repeat drops a lead with no trace.

## Person check

Do not deliver the same person twice across lists. Match on the contact index (email and phone keys) before enrichment, and again before delivery.

## After delivery

- Append every delivered lead to `master_leads.csv` with a dated origin tag, and append its email and phone keys to `master_contacts_index.csv`, immediately on delivery, verified or not, before reporting done.
- Append every pool company that yielded no delivered contact to `master_missing_companies.csv`. Dedupe on the normalized name. A company leaves that list only when a later run delivers a contact for it.
- Record backlog and held rows as held. Do not record them as delivered.
- Way 1 appends a `processed_ueis.csv` outcome for each pool UEI the run handled (`rules/way1-usaspending.md`): `delivered`, `missing`, `scored-out`, or `repeat-removed`. The file is already on the Bot's computer.
