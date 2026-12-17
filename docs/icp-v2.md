# icp-v2

For Maniraj Patha (Mani). How a lead is scored, and how that score is written on the v3 delivery file.

icp-v2 scores a **lead**: one person at one company. The same company can be tier A with its proposal manager and tier B with a sales rep. Each person is their own row and their own total.

The total is 0–100, the sum of four checks. A script does the arithmetic. The same inputs always give the same score. Your judgment goes into the inputs: the legal company, its industry, its headcount, its proposal activity, and the person you chose.

The columns are in [delivery-v3.md](delivery-v3.md). If this guide and `CONTEXT.md` or a file in `rules/` disagree, `CONTEXT.md` and `rules/` win.

The companies and people in the worked examples are made up. They are here to show the arithmetic. They are not leads, and they do not go on a list.

## Why it replaced icp-v1

In December 2026 Dave analysed 182 historical deals. 70 reached MSA Sent (a master services agreement sent). Those deals are why v1 was retired.

- icp-v1 did not predict deals. 54 of the 70 MSAs had scored under 65, v1's qualifying line. Its ranking was close to a coin flip.
- Industry mattered most. IT services, consulting, and software converted best. Construction tended to stop at the demo. Manufacturing tended to stall after the pilot.
- Size: 11–50 employees was the strongest band. 1–10 was the weakest.
- The person mattered as much as the company. Proposal owners (proposal, contracts, and bid managers) were 15 deals, and none of those deals stopped at the demo. Owners and executives at small companies turned pilots into MSAs.
- Revenue was a weak signal. The old $100M ceiling cut out good deals. Revenue is not scored.
- A lot of data was missing. Most deals had no contact-role data. v2 counts how many of the four checks rest on real data (`icp_data_confidence`).

v1 stored one score per company (`core.icp_scores`). v2 stores one score per lead (`core.lead_scores`, one row per lead and model version). The value in `icp_model_version` is `icp-v2`.

## The four checks

| Check | Max | Result | Points | Column value |
| --- | --- | --- | --- | --- |
| Industry | 40 | Tier 1 | 40 | `Tier 1` |
| | | Tier 2 | 25 | `Tier 2` |
| | | Unknown | 20 | `Unknown` |
| | | Tier 3 | 10 | `Tier 3` |
| Company size | 25 | 11–50 | 25 | `11-50` |
| | | 51–1,000 | 20 | `51-1000` |
| | | 1,000+ | 15 | `1000+` |
| | | Unknown | 12 | `Unknown` |
| | | 1–10 | 8 | `1-10` |
| Contact role | 25 | Proposal owner | 25 | `Proposal owner` |
| | | Owner or executive, 50 employees or fewer | 20 | `Owner/exec` |
| | | Executive, 51 or more employees | 18 | `Executive` |
| | | Other, or no title | 10 | `Other` or `Unknown` |
| RFP exposure | 10 | Found | 10 | `Found` |
| | | Not found | 5 | `Not found` |

The four maximums are 40, 25, 25, and 10.

### Industry (40)

Use the primary NAICS code, the one in `naics_code`. The prefix decides the tier. The words in `industry` do not.

1. No code: `Unknown`, 20 points.
2. The code starts with 23, 31, 32, 33, 42, 44, or 45: `Tier 3`, 10 points. That is construction (23), manufacturing (31–33), wholesale (42), and retail (44–45).
3. The code starts with 5415, 518, 511, 513, 5411, 5412, 5414, 5416, 5418, 5419, or 5616: `Tier 1`, 40 points. That is IT services, data and hosting, software, consulting and professional services, and security guards.
4. Any other known code: `Tier 2`, 25 points.

"Starts with" means the digits you were given. `541512` starts with `5415`, so it is Tier 1. `541330` starts with `5413`, which is not in the Tier 1 list, so it is Tier 2. `5616` is Tier 1. `5617` is Tier 2. A short code such as `541` does not start with `5415` or `5416`, so it is Tier 2. Keep the code as delivered. Do not pad it with zeros.

### Company size (25)

The band comes from employee count.

| Headcount | `icp_size_band` | Points |
| --- | --- | --- |
| 11 through 50 | `11-50` | 25 |
| 51 through 1,000 | `51-1000` | 20 |
| More than 1,000 | `1000+` | 15 |
| 1 through 10 | `1-10` | 8 |
| No headcount | `Unknown` | 12 |

A headcount of exactly 1,000 is in the 51–1,000 band (`51-1000`, 20 points). Above 1,000, write `1000+` (15 points).

`employee_count` holds the integer when you have one. A known range that sits inside one band is that band. No headcount at all is an empty `employee_count` and `icp_size_band` `Unknown`.

### Contact role (25)

Read the title in this order. One row, one role.

1. The title contains proposal, contract, contracts, bid, capture, RFP, or grants: `Proposal owner`, 25 points, at any company size. A VP or CEO whose title also contains one of those words is a proposal owner.
2. Otherwise, the title is CEO, president, owner, founder, COO, VP, or another C-suite title, and the company has 50 employees or fewer: `Owner/exec`, 20 points.
3. Otherwise, the same executive titles at 51 or more employees: `Executive`, 18 points.
4. Otherwise, there is a title: `Other`, 10 points.
5. Otherwise, there is no title: `Unknown`, 10 points. That is the "none" row in the points table. The points table does not give `Unknown` a separate score.

`Other` counts toward confidence, because the title is known. `Unknown` does not.

An executive title with `icp_size_band` `Unknown` has no row in the points table. The open choice is 20, 18, or 10. Do not choose one. Ask Dave before scoring that lead.

### RFP exposure (10)

Write `Found` (10 points) when any one of these is true:

- `govcon_status` is `Confirmed` or `Possible`
- The company has a federal award in the last 12 months
- `proposal_intensity` is `Medium` or `High`

Otherwise write `Not found` (5 points).

There is no `Unknown` for this check. `Found` and `Not found` are both real results, so this check counts toward confidence either way.

`proposal_intensity` and `govcon_status` stay on the file because they feed this check. They are not extra points on top of the 10.

## Tiers

Tiers set dial order: A, then B, then C.

| Tier | Score | `icp_tier` |
| --- | --- | --- |
| A | 75–100 | `A` |
| B | 60–74 | `B` |
| C | Under 60 | `C` |

75 is A. 74 is B. 60 is B. 59 is C. The old v1 line of 65 is retired.

## Confidence and middle points

An unknown input gets the middle points published above, so a gap does not lift the lead and does not sink it.

| Gap | What you write | Points | Counts toward confidence? |
| --- | --- | --- | --- |
| No NAICS | `Unknown` | 20 | No |
| No headcount | `Unknown` | 12 | No |
| No title | `Unknown` | 10 | No |
| RFP signals absent | `Not found` | 5 | Yes |

`icp_data_confidence` is how many of the four checks rest on real data. It is a whole number from 0 to 4.

- Industry counts when the tier is Tier 1, Tier 2, or Tier 3.
- Size counts when the band is `1-10`, `11-50`, `51-1000`, or `1000+`.
- Role counts when it is `Proposal owner`, `Owner/exec`, `Executive`, or `Other`.
- RFP counts for both `Found` and `Not found`.

A score of 60 with confidence 1 is a lead to research, not a lead to rank. Read the tier and the confidence together.

If industry, size, and role are all unknown, and RFP is not found, the total is 20 + 12 + 10 + 5 = 47, tier C, confidence 1.

## How the score maps to the v3 columns

| What you decided | Column | What you write |
| --- | --- | --- |
| The sum of the four checks | `icp_score` | Integer, 0–100 |
| The tier | `icp_tier` | `A`, `B`, or `C` |
| Industry result | `icp_industry_tier` | `Tier 1`, `Tier 2`, `Tier 3`, or `Unknown` |
| Size result | `icp_size_band` | `1-10`, `11-50`, `51-1000`, `1000+`, or `Unknown` |
| Role result | `icp_contact_role` | `Proposal owner`, `Owner/exec`, `Executive`, `Other`, or `Unknown` |
| RFP result | `icp_rfp_exposure` | `Found` or `Not found` |
| How many checks used real data | `icp_data_confidence` | `0`, `1`, `2`, `3`, or `4` |
| The model | `icp_model_version` | `icp-v2` |
| The old result words | `icp_result` | Leave empty |
| How this row was scored | `icp_scoring_method` | `research` or `script` |

`icp_result` stays on the file and stays empty. The tier lives in `icp_tier`. The old words (`Qualified - Verified`, `Qualified - Likely`, `Potential ICP`) are not used.

`icp_scoring_method` is `research` or `script`. The arithmetic is the script. `CONTEXT.md` names both values and does not say which rows take which label.

Revenue is stored and not scored. Fill `revenue_range` and `revenue_figure_usd` when you know them. They add no points. `operational_complexity` is dropped. It is not a v2 check.

Cohort (`core`, `unknown`, and the rest) is decided from the tier and the confidence. The mix and the tag names are in [delivery-v3.md](delivery-v3.md). The name `fill` is **OPEN**.

## Worked examples

Made-up companies. Each block is labeled. Do not copy them onto a list.

### 1. Proposal manager at an 11–50 IT firm

**Made-up example.** Jordan Hale, Proposal Manager at Northwind Systems. 32 employees. NAICS `541512`. GovCon Confirmed.

| Check | Input | Column | Points |
| --- | --- | --- | --- |
| Industry | `541512` starts with `5415` | `Tier 1` | 40 |
| Size | 32 employees | `11-50` | 25 |
| Role | Title contains "proposal" | `Proposal owner` | 25 |
| RFP | GovCon Confirmed | `Found` | 10 |
| **Total** | Confidence 4 | **`A`** | **100** |

`icp_score` 100. `icp_tier` `A`. `icp_data_confidence` `4`. `icp_model_version` `icp-v2`. `icp_result` empty. Tier A with confidence 4 is a core lead.

### 2. CEO at a 1–10 construction firm

**Made-up example.** Sam Okonkwo, CEO of Ridge Concrete. 6 employees. NAICS `237310`. Four federal awards in the last 12 months.

| Check | Input | Column | Points |
| --- | --- | --- | --- |
| Industry | `237310` starts with `23` | `Tier 3` | 10 |
| Size | 6 employees | `1-10` | 8 |
| Role | CEO, 50 or fewer employees | `Owner/exec` | 20 |
| RFP | Awards in the last 12 months | `Found` | 10 |
| **Total** | Confidence 4 | **`C`** | **48** |

Full data can still be tier C. Construction and a 1–10 headcount are the weak ends of those two checks. Tier C is not a core lead. It is dialed after A and B.

### 3. Unknown NAICS and unknown size

**Made-up example.** Alex Nguyen, Contracts Manager at Pinnacle Advisory. No NAICS. No headcount. GovCon Not Confirmed, proposal intensity Low, no federal award in the last 12 months.

| Check | Input | Column | Points |
| --- | --- | --- | --- |
| Industry | No code | `Unknown` | 20 |
| Size | No headcount | `Unknown` | 12 |
| Role | Title contains "contract" | `Proposal owner` | 25 |
| RFP | None of the Found signals | `Not found` | 5 |
| **Total** | Confidence 2 | **`B`** | **62** |

Confidence is 2: role and RFP are real, industry and size are not. The proposal-owner rule does not need a headcount. Tier B with confidence 2 meets the core rule (A or B, confidence 2–4). It is the bottom of that rule.

### 4. Executive at a 51+ company

**Made-up example.** Riley Chen, CEO of Harbor Digital. 220 employees. NAICS `541611`. Proposal intensity High.

| Check | Input | Column | Points |
| --- | --- | --- | --- |
| Industry | `541611` starts with `5416` | `Tier 1` | 40 |
| Size | 220 employees | `51-1000` | 20 |
| Role | CEO, 51 or more employees | `Executive` | 18 |
| RFP | Proposal intensity High | `Found` | 10 |
| **Total** | Confidence 4 | **`A`** | **88** |

The same made-up company with a proposal manager is a different lead: 40 + 20 + 25 + 10 = 95, still tier A, confidence 4, role `Proposal owner`. Two people, two scores.

At 51+ employees the column is `Executive`, not `Owner/exec`. `Owner/exec` is the 50-or-fewer row.

### 5. A 1,000+ company, other role, Tier 2

**Made-up example.** Morgan Ellis, Sales Manager at Lakeshore Engineering. 2,500 employees. NAICS `541330`. GovCon Not Confirmed, proposal intensity Low, no recent federal award.

| Check | Input | Column | Points |
| --- | --- | --- | --- |
| Industry | `541330` starts with `5413` | `Tier 2` | 25 |
| Size | 2,500 employees | `1000+` | 15 |
| Role | Sales Manager, no proposal keyword, not an exec title | `Other` | 10 |
| RFP | None of the Found signals | `Not found` | 5 |
| **Total** | Confidence 4 | **`C`** | **55** |

`5413` is a known code and it is not in the Tier 1 prefix list, so it is Tier 2 even when the industry name says engineering. The words in `industry` do not set the tier. Confidence is 4 because `Other` is a known title.

### 6. Known company, no title

**Made-up example.** Casey Brooks at Keystone Software. No job title. 20 employees. NAICS `511210`. GovCon Possible.

| Check | Input | Column | Points |
| --- | --- | --- | --- |
| Industry | `511210` starts with `511` | `Tier 1` | 40 |
| Size | 20 employees | `11-50` | 25 |
| Role | No title | `Unknown` | 10 |
| RFP | GovCon Possible | `Found` | 10 |
| **Total** | Confidence 3 | **`A`** | **85** |

The score is high because industry and size carry 65 points. Confidence is 3, not 4, because the role is `Unknown`. Tier A with confidence 3 is still a core lead (confidence 2–4). `owns_proposals` is empty when there is no title.

## Who to look for

Company size sets where to look first. It does not limit who you may deliver. Search for a proposal owner and an executive at every company.

Search these titles first, at every company, before accepting anyone else: Proposal Manager, Proposal Coordinator, RFP Manager, RFP Coordinator, Capture Manager, Bid Manager, Contracts Manager or Director, Grants Manager, government or public-sector business development.

| Size | Look here first | Then |
| --- | --- | --- |
| 51 or more | Proposal, contracts, bid, or capture owner | CEO, COO, or VP of growth |
| 11–50 | CEO, president, COO, or owner | Anyone with a proposal, RFP, or contracts title |
| 1–10 | Owner or founder | Anyone with a proposal, RFP, or contracts title |

Up to 3 contacts per company: the best proposal or contracts owner, the best executive, and one more relevant person if you find one. Each contact is scored alone and is its own lead.

Target for a list: a proposal owner on at least half of the companies with 51 or more employees.

Fill `job_title` and `owns_proposals` on every lead. `owns_proposals` is `yes` for proposal, capture, bid, and contracts roles, `no` for other roles, and empty when there is no title. The score's keyword list also includes RFP and grants. Use each list for its own field.

## Pitfalls

- Score the legal company on the award or the portal row. A parent, a subsidiary, a DBA, or a look-alike is a different company.
- `award_value_12mo` is federal award dollars. Company revenue goes in `revenue_range` and `revenue_figure_usd`. Revenue adds no points. Award dollars are not revenue.
- The company switchboard goes in `company_phone`. The person's number goes in `phone_direct`. A company phone is not a person's phone.
- One company is not one score. Each person is a lead.
- A missing NAICS or a missing headcount gets the middle points in the table above. Leave the raw cell empty. Write `Unknown` only in the score column that has that value. Do not invent a code or a headcount to raise the total.
- Read `icp_tier` next to `icp_data_confidence`.
- The tier bands are A 75–100, B 60–74, C under 60.
- Leave `icp_result` empty. Write the tier in `icp_tier`.
- `operational_complexity` is not a v2 check. Leave it off the file.
- An executive with an unknown headcount has no points row. The open choice is 20, 18, or 10. Ask Dave.
- A title that contains proposal, contract, contracts, bid, capture, RFP, or grants is `Proposal owner` (25), including a VP or a director of contracts.
- The industry tier follows the NAICS prefix. "Engineering Services" on a `5413` code is Tier 2.
- When you are unsure, keep the row and flag it. An empty cell is the honest value on a raw column. A wrong value is worse.
