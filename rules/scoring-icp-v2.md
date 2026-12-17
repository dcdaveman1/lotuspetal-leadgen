# Scoring — icp-v2

For the Scorer Bot. Prompt 1 V13 factor scoring is retired. It did not predict deals. Keep its research checks. They feed icp-v2's four inputs. Dave approves this file.

The arithmetic is the scorer script. The same inputs always give the same score. Judgment goes into the inputs: the legal company, its industry, its headcount, its proposal activity, and the person chosen.

`docs/icp-v2.md` walks the same arithmetic with made-up examples. Where that guide and this file disagree, this file wins.

## OPEN (Dave)

- **Executive with unknown headcount.** An executive title (CEO, president, owner, founder, COO, VP, or another C-suite title) whose title is not a proposal-owner title, at a company with no headcount, has no points row. The open choice is 20 (`Owner/exec`), 18 (`Executive`), or 10 (the other / no-title points). Do not assign any of the three. Hold the lead, flag it in the run log, and leave it unscored until Dave sets the rule.

A proposal-owner title does not hit this gap. Proposal owner is 25 points at any company size, including when headcount is unknown.

## Research checks (per company, before scoring)

- Confirm the exact legal company. Do not swap in a parent, a subsidiary, a DBA, or a look-alike. Note the trading name or DBA. Confirm the company is still active.
- Verify the website and domain. The dead-domain rule is in `rules/way2-portals.md`.
- Industry comes from the primary NAICS code, not from the NAICS on a single award, and not from the words in `industry`. Apollo org records carry `naics_codes`. Use them. A 5-digit code stays as delivered. Do not pad a code with zeros.
- Employee count comes from a real source (Apollo org enrich by domain, or research). A parent-org headcount is not this company's headcount. A parent-org record blanks `employee_count` (`rules/way1-usaspending.md`).
- Proposal activity and GovCon: a federal award in the last 12 months, GovCon `Confirmed` or `Possible`, or proposal intensity `Medium` or `High`. Competed wins are evidence of proposal capability. Sole-source awards are not.
- Record revenue in `revenue_range` and `revenue_figure_usd` when a real figure exists. Revenue is not scored. Award value is not revenue. A modeled estimate is labeled as a model. Do not ship it as `revenue_figure_usd`.

## The four checks

Score the lead: one person at one company. The same company can be tier A with its proposal manager and tier B with a sales rep. Each person is a row and a total. The total is 0–100.

| Check | Points |
| --- | --- |
| Industry (40) | Tier 1 = 40. Tier 2 = 25. Unknown = 20. Tier 3 = 10 |
| Size (25) | 11–50 = 25. 51–1,000 = 20. 1,000+ = 15. Unknown = 12. 1–10 = 8 |
| Contact role (25) | Proposal owner = 25. Owner or executive at 50 or fewer employees = 20. Executive at 51 or more = 18. Other or no title = 10 |
| RFP exposure (10) | Found = 10. Not found = 5 |

### Industry (40)

Use the primary NAICS in `naics_code`. "Starts with" means the digits you were given.

1. No code: `Unknown`, 20 points. This does not count toward confidence.
2. The code starts with 23, 31, 32, 33, 42, 44, or 45: `Tier 3`, 10 points. Construction, manufacturing, wholesale, retail.
3. The code starts with 5415, 518, 511, 513, 5411, 5412, 5414, 5416, 5418, 5419, or 5616: `Tier 1`, 40 points.
4. Any other known code: `Tier 2`, 25 points.

`541512` starts with `5415` (Tier 1). `541330` starts with `5413` (Tier 2). `5616` is Tier 1. `5617` is Tier 2. A short code such as `541` does not start with `5415` or `5416`, so it is Tier 2. Keep the code as delivered.

### Company size (25)

| Headcount | `icp_size_band` | Points |
| --- | --- | --- |
| 11 through 50 | `11-50` | 25 |
| 51 through 1,000 | `51-1000` | 20 |
| More than 1,000 | `1000+` | 15 |
| 1 through 10 | `1-10` | 8 |
| No headcount | `Unknown` | 12 |

Exactly 1,000 employees is `51-1000` (20 points). Above 1,000, write `1000+` (15 points).

`employee_count` holds the integer when you have one. A known range that sits inside one band is that band. No headcount is an empty `employee_count` and `icp_size_band` `Unknown`. Unknown size does not count toward confidence.

### Contact role (25)

Read the title in this order. One row, one role.

1. The title contains proposal, contract, contracts, bid, capture, RFP, or grants: `Proposal owner`, 25 points, at any company size. A VP or CEO whose title also contains one of those words is a proposal owner.
2. Otherwise an executive title (CEO, president, owner, founder, COO, VP, or another C-suite title) and 50 employees or fewer: `Owner/exec`, 20 points.
3. Otherwise the same executive titles at 51 or more employees: `Executive`, 18 points.
4. Otherwise there is a title: `Other`, 10 points. `Other` counts toward confidence.
5. Otherwise there is no title: `Unknown`, 10 points. `Unknown` does not count toward confidence.

An executive title with no headcount is **OPEN (Dave)** above. Do not use step 2 or step 3 for that lead.

### RFP exposure (10)

Write `Found` (10 points) when any one of these is true:

- `govcon_status` is `Confirmed` or `Possible`
- The company has a federal award in the last 12 months
- `proposal_intensity` is `Medium` or `High`

Otherwise write `Not found` (5 points). There is no `Unknown` for this check. `Found` and `Not found` both count toward confidence.

`proposal_intensity` and `govcon_status` stay on the file because they feed this check. They are not extra points on top of the 10. The 12-month award columns that support "award in the last 12 months" are computed in `rules/way1-usaspending.md`. A blank 12-month column is not an award.

## Tiers, confidence, columns

| Tier | Score | `icp_tier` |
| --- | --- | --- |
| A | 75–100 | `A` |
| B | 60–74 | `B` |
| C | Under 60 | `C` |

75 is A. 74 is B. 60 is B. 59 is C. The old v1 line of 65 is retired.

`icp_data_confidence` is how many of the four checks rest on real data. It is a whole number from 0 to 4.

- Industry counts when the tier is Tier 1, Tier 2, or Tier 3.
- Size counts when the band is `1-10`, `11-50`, `51-1000`, or `1000+`.
- Role counts when it is `Proposal owner`, `Owner/exec`, `Executive`, or `Other`.
- RFP counts for both `Found` and `Not found`.

An unknown input takes the middle points in the tables above. Do not invent a NAICS code or a headcount to raise the total. Read the tier together with confidence. A score of 60 with confidence 1 is a lead to research, not a lead to rank.

| Column | What you write |
| --- | --- |
| `icp_score` | The total, an integer 0–100 |
| `icp_tier` | `A`, `B`, or `C` |
| `icp_industry_tier` | `Tier 1`, `Tier 2`, `Tier 3`, or `Unknown` |
| `icp_size_band` | `1-10`, `11-50`, `51-1000`, `1000+`, or `Unknown` |
| `icp_contact_role` | `Proposal owner`, `Owner/exec`, `Executive`, `Other`, or `Unknown` |
| `icp_rfp_exposure` | `Found` or `Not found` |
| `icp_data_confidence` | `0`, `1`, `2`, `3`, or `4` |
| `icp_model_version` | `icp-v2` on a scored row. Empty when the row was not scored |
| `icp_result` | Empty |
| `icp_scoring_method` | `research` or `script` |

`icp_result` stays on the file and stays empty. Do not write the old words (`Qualified - Verified`, `Qualified - Likely`, `Potential ICP`). `operational_complexity` is not a v2 check. Leave it off the file.

`CONTEXT.md` names both `research` and `script` and does not say which rows take which label. Do not invent a split.

Who to search for, and how many contacts, is in `rules/contacts-apollo.md`. Fill `job_title` and `owns_proposals` on every lead. `owns_proposals` is `yes` for proposal, capture, bid, and contracts roles, `no` for other roles, and empty when there is no title. The score's keyword list also includes RFP and grants. Use each list for its own field.

When unsure, keep the row and flag it. An empty cell is the honest value on a raw column.
