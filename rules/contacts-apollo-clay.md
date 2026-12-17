# Contacts — Apollo first, then Clay

For the Contact Bot. Ported from Prompt 2 V9, then overridden where this file says so. Decided 17 Dec 2026 (Mani). Dave approves this file.

## Overrides over Prompt 2 V9

These win where V9 disagrees.

| V9 | This file |
| --- | --- |
| Up to 2 contacts per company | Up to 3 contacts per company |
| Apollo waterfall on | Apollo waterfall is off. Clay still verifies any value Clay found |
| Per-batch approval before paid calls | The caps in `config/run.yaml` are the pre-approval. Within a cap, run unattended. No per-batch asking (`rules/credits.md`) |
| `data_source` of `apollo` or `other` only | `apollo`, `clay`, `portal`, `research`, `other` |
| `contact_state` copied from the company | Apollo's person state. Never the company state |
| `enriched_at` from Prompt 2 verification dates | The true run date. Those verification-date fields were never saved |

Spend nothing until Dave sets the caps (`rules/credits.md`).

## OPEN (Dave)

Keep or drop `seniority` and `department` is not decided. The decision lives in `rules/delivery-v3.md`. Keep filling both from the title until Dave says otherwise.

Allowed `seniority`: `owner`, `c_suite`, `vp`, `director`, `manager`, `individual`.

Allowed `department`: `executive`, `operations`, `sales`, `business_development`, `proposals`, `other`.

Leave both empty when there is no title.

## Who to find

Search in this order at every company. Company size sets where to look first. It does not limit who may be delivered. Search for a proposal owner and an executive at every company.

1. Proposal owner: Proposal Manager, Proposal Coordinator, RFP Manager, RFP Coordinator, Capture Manager, Bid Manager, Contracts Manager or Director, Grants Manager, government or public-sector business development.
2. Executive: CEO, president, owner, founder, COO, VP of growth. At 11–50 employees the executive may rank first. Still search both.
3. One more relevant person, when one is found.

Up to 3 contacts per company: the best proposal or contracts owner, the best executive, and one more relevant person. Each contact is scored alone and is its own lead (`rules/scoring-icp-v2.md`).

Target: a proposal owner on at least half of the companies with 51 or more employees.

Search these titles first, at every company, before accepting anyone else: Proposal Manager, Proposal Coordinator, RFP Manager, RFP Coordinator, Capture Manager, Bid Manager, Contracts Manager or Director, Grants Manager, government or public-sector business development.

| Size | Look here first | Then |
| --- | --- | --- |
| 51 or more | Proposal, contracts, bid, or capture owner | CEO, COO, or VP of growth |
| 11–50 | CEO, president, COO, or owner | Anyone with a proposal, RFP, or contracts title |
| 1–10 | Owner or founder | Anyone with a proposal, RFP, or contracts title |

Fill `job_title` and `owns_proposals` on every lead. `owns_proposals` is `yes` for proposal, capture, bid, and contracts roles, `no` for other roles, and empty when there is no title.

An executive title with no headcount is not scored until Dave sets that rule (`rules/scoring-icp-v2.md`).

## Apollo

People match in batches of 10. Apollo waterfall is off. Gate on match confidence: drop none and low; flag medium.

Confirm the employer on Apollo's primary organisation. History-only employment fails. The Apollo person must be the person on the row.

Email:

- A native-verified email ships on any domain.
- A catch-all email ships as `catch_all` only when the domain is the company's, or a verified parent's. The domain check applies to catch-all emails only.
- An unverified email does not ship as a sequence email.
- `email_status` is `verified`, `catch_all`, or `unverified`, including on a phone-only row whose email cell is blank. Empty means the address was not checked.

Phone:

- A delivered lead has a phone. Mobile goes in `phone_direct` first. A second number belonging to that person goes in `additional_phones` with its type.
- The company main line goes in `company_phone`. It is never `phone_direct` and never an additional phone.
- An additional number with no type is dropped. Do not invent a type.
- Non-US numbers are emptied. Deliver US-based people only.
- Phone reveals use a private webhook. Mint a fresh token per batch, verify it live before submitting, then delete it and verify the deletion. Do not use a public relay. A dead token spends credits and returns nothing (`rules/credits.md`).

## Clay

Clay runs after Apollo, on scored companies only.

- Clay fills contact slots Apollo left empty, in the same title order.
- Clay verifies every email and phone it supplies (its own waterfall and validation). Apollo's waterfall stays off. Clay's verification of a value Clay found is required before that value ships.
- Clay fills company gaps research left empty: headcount, industry, website. A gap Clay fills can raise `icp_data_confidence`.
- Clay does not source companies. The top of the funnel stays USAspending and portals.

## Person fields

`data_source` is the tool that found the contact, on every row:

| Value | When |
| --- | --- |
| `apollo` | Apollo found the person |
| `clay` | Clay filled a slot Apollo left empty |
| `portal` | The portal published the person, and Apollo did not replace them |
| `research` | Research found the person |
| `other` | None of the above |

`contact_state` is Apollo's person state, two letters. Keep the person state from Apollo's match response at match time. It is the only source for this column. Never copy `company_state`, the portal's company state, or a state derived from the company into `contact_state`. When Apollo did not return a person state, leave `contact_state` empty. `time_zone` is the IANA name derived from `contact_state` (for example `America/New_York`). When `contact_state` is empty, `time_zone` is empty.

`enriched_at` is the true run date: the `YYYY-MM-DD` on which this run pulled or verified the contact details. Write it at match time. Prompt 2's `Email_Verification_Date` and `Phone_Verification_Date` were never saved. Do not reconstruct them. On a corrected file, keep the original `enriched_at`. Do not replace it with the correction date.

`email_type` is `personal` when the domain root is free mail, `generic` for a shared inbox (`info@`, `bids@`, `sales@`, and the like), and `business` otherwise. Match free mail on the domain root. Free roots: gmail, yahoo, ymail, outlook, hotmail, aol, icloud, att, sbcglobal, comcast, verizon, msn, protonmail, me.

Job title when a portal title and an Apollo title both exist: `rules/way2-portals.md`.
