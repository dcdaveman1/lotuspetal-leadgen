# Way 2 — Government portals

For the Portal Scout Bot. Decided 17 Dec 2026 (Mani). Dave approves this file.

Held leads are not delivered. A company or person held from a portal run is not a repeat. The repeat check treats only delivered rows as already delivered (`rules/repeat-check.md`). Do not relabel a held or backlog row as a fresh portal row.

## Qualifying a portal

The pass bar is the same for a new portal and for a portal already on the seed list.

Test 20–25 companies. The portal passes only when both of these are true:

- At least 60% of the sample qualifies. Qualifies means the icp-v2 inputs look viable.
- At least 40% of the sample has a named person.

Record every test in `portals/registry.csv`: portal, URL, date tested, sample size, percent qualified, percent with a named person, and pass or fail. Write both percentages, including on a fail. The registry holds no company names and no person names.

A portal that fails is not scraped. Re-test it only when the portal itself has materially changed, and record the new test the same way.

### The 82 seed portals

The seed list is `portal_registry_seed.csv` on the Bot's computer: 82 portals, tested through 13 Nov 2026. Do not commit that file.

Re-test each of the 82 on 20–25 companies before any fresh scrape of that portal. An older pass does not carry forward.

Record the new sample size and both percentages in `portals/registry.csv` (percentages and pass or fail only; no company names and no person names). Scrape a seed portal only after that re-test passes. Do not start a fresh scrape of the 82 while the re-test is still open.

### Queue and reserve

These files are on the Bot's computer. Do not commit them. Do not scrape from them until a hygiene cleanup is done and the run log says so.

| File | What it holds |
| --- | --- |
| `way2_queue_2026-12-02.csv` | 920 rows: 861 from TX CMBL, 59 from VDOT |
| `way2_reserve_unattempted.csv` | 3,705 rows across 14 portals |

## Scraping a portal that passed

1. Read every company and person with the browser. Clean the rows.
2. Repeat check before any credits. Held rows are not matches (`rules/repeat-check.md`).
3. Score every scraped company (`rules/scoring-icp-v2.md`). Full research checks, free sources. Org-enrich only inside the run's credit cap (`rules/credits.md`).
4. Contacts (`rules/contacts-apollo.md`). Most Way 2 phones come from the portal. Apollo verifies email and reveals a phone only where the portal published none. A slot Apollo does not fill stays empty, unless research finds the person.
5. A portal file contains only rows from that portal scrape. Do not put banked or backlog rows into a portal file.

## Field rules

- `company_id` is the company name in capitals, a pipe, and the state (`EXAMPLE PAVING|NC`). Portal rows have no UEI. Leave `uei` empty.
- `source_type` is `portal`. `source_name` is the portal's name. A date inside a portal name is `YYYY-MM-DD`. `source_name` is required on every row.
- `data_source` is the tool that found the contact: `apollo`, `portal`, `research`, or `other` (`rules/delivery-v3.md`). A person the portal published, whom Apollo did not replace, is `portal`.
- `company_domain`, in this order: the domain captured on the scrape, then Apollo's website, then a non-free email domain, otherwise empty. A free-email domain is never a company domain. The free roots are: gmail, yahoo, ymail, outlook, hotmail, aol, icloud, att, sbcglobal, comcast, verizon, msn, protonmail, me. Match the domain root (`sbcglobal.net` is `sbcglobal`), not the full domain string against the bare name. When the captured domain is dead and research found a different working domain, use the working one.
- Job title: Apollo's title wins only when Apollo's record is for the same legal company. A different spelling of the same company is still the same company. When Apollo's organisation is different, or Apollo has no organisation, the portal title wins and `job_title_source` is `portal`. When the two titles agree, `job_title_source` is `both`. `job_title_source` is `research` when research found the title. Allowed values are `portal`, `apollo`, `research`, and `both`.
