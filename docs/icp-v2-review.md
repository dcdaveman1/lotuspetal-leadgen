# icp-v2 review: gaps and proposals

From Shambhavi Puttane, 16 Dec 2026. Reviewed against `CONTEXT.md`, `docs/icp-v2.md` and `docs/delivery-v3.md` at
commit `4ecb2d5`.

This is a review, not a rule. Nothing here changes `rules/`, `config/`, `qa/` or `CONTEXT.md`. Every proposal is
for Dave to accept, change or decline. How the prompts are rewritten stays with Mani; this review looks at the
order of the pipeline steps and at places where the scoring table has no answer.

## How the numbers were made

I applied the icp-v2 arithmetic, exactly as `docs/icp-v2.md` writes it, to two lists built under the current
process:

- **USAspending:** List 14, 406 leads, 282 companies.
- **Portal:** the portal list of 2 Dec, 536 leads, 536 companies.

Counts only: no lead data is in this file. Three things to keep in mind:

1. Both lists were built under icp-v1, so they show what our data looks like today, not what the Bots will
   produce.
2. Where the guide gives no points (gap 1), the script uses 18 so that a total exists.
3. "Executive" is read from the title words the guide lists (CEO, president, owner, founder, COO, VP, chief and
   the like).

The script is about 150 lines of Python and only reads a CSV. It can go in `scripts/` if that is useful.

| | USAspending, 406 leads | Portal, 536 leads |
| --- | --- | --- |
| Tier A | 70 (17%) | 2 (0%) |
| Tier B | 174 (43%) | 347 (65%) |
| Tier C | 162 (40%) | 187 (35%) |
| Industry Tier 1 / 2 / 3 / unknown | 30 / 156 / 220 / 0 | 4 / 17 / 22 / 493 |
| Headcount unknown | 46 | 536 |
| Proposal owner by title | 29 (7%) | 7 (1%) |
| Executive title, headcount unknown | 20 (5%) | 350 (65%) |
| RFP exposure `Found` | 406 (100%) | 536 (100%) |
| No phone | 0 | 0 |

## The pipeline, with the four proposed changes

```mermaid
flowchart TD
    A["1. Get companies<br/>PROPOSED: best industries first"] --> B["2. Remove repeats<br/>free, before any credits"]
    B --> C["3. Look up portal companies<br/>PROPOSED new step: industry and headcount"]
    C --> D["4. Score the company first<br/>PROPOSED new step: free, no person needed"]
    D --> E["5. Find people<br/>up to 3 per company, costs credits"]
    E --> F["6. Score each person<br/>tier A, B or C"]
    F --> G["7. Build the list<br/>PROPOSED: one company, one list"]
    G --> H["8. Check and hand over<br/>Bots never upload"]
```

## Pipeline gaps

### 1. No rule for which companies get paid contact lookups

- **What the docs say:** the score needs the contact's role, so the full score exists only after people are
  found. The repeat check comes before any paid lookup. Credit caps are still Open (`CONTEXT.md` sections 12, 13).
- **The gap:** the current process spends credits only on companies that passed the company score. icp-v2 has no
  such step.
- **Evidence:** three of the four checks are known before any contact is found (industry, size, RFP: up to 75
  points). On List 14, 58 of 282 companies (21%) cannot reach tier B even with a proposal owner.
- **Proposed:** compute that company pre-score, free, before the Contact Bot runs. Dave sets the cut-off. The Bot
  spends from the highest pre-score down, inside the credit cap.

### 2. Portal leads arrive without industry and headcount

- **What the docs say:** unknown industry is 20 of 40 and unknown size is 12 of 25. Clay fills company gaps where
  research left them empty (`CONTEXT.md` section 8).
- **The gap:** that fill is not a required step, and nothing says it runs before scoring.
- **Evidence:** industry unknown on 493 of 536 portal leads, headcount unknown on all 536. 532 of 536 portal
  companies cannot reach tier A whoever the contact is.
- **Proposed:** make the company lookup (industry code, headcount) a named step for portal companies, before the
  score, with its own credit line.

### 3. The USAspending pool is picked by award date, not by industry

- **What the docs say:** batches are taken in order, 2026 start dates first (`CONTEXT.md` section 7). Industry is
  the largest check, 40 points.
- **The gap:** the pool is not sorted by the thing icp-v2 values most.
- **Evidence:** on List 14, 220 of 406 leads (54%) are industry Tier 3 and 30 (7%) are Tier 1. List 14 was built
  under icp-v1, which rated construction well, so the pool itself may differ. That needs a count on the pool.
- **Proposed:** the pool already carries a NAICS code, so the Sourcer takes Tier 1 companies first, then Tier 2.
  It costs no credits.

### 4. One company can end up with two SDRs

- **What the docs say:** leads are ranked one by one, a file holds about 400, the rest wait in the backlog, and
  each list goes to one SDR.
- **The gap:** two contacts of one company can land on different lists, so with different SDRs.
- **Proposed:** cut a list at a company boundary: all of a company's contacts go on the same list.

### 5. The portal test still says "60% qualify"

- **What the docs say:** a portal passes when 60% qualify and 40% have a named person (`CONTEXT.md` section 7).
- **The gap:** icp-v2 has tiers, not "qualified", so the pass rule has no meaning.
- **Proposed:** 60% of the sampled companies can reach tier B (a company pre-score of 35 or more), and 40% have a
  named person. The two existing numbers stay.

### 6. People search for portal leads is not described

- **What the docs say:** search for a proposal owner and an executive at every company, up to 3 contacts.
- **The gap:** a portal lead already comes with its person. Nothing says whether the Bot also searches for more.
- **Evidence:** the portal list has exactly one contact per company on all 536.
- **Proposed:** keep the portal's person. Search for a proposal owner only when the portal lists none and the
  company clears the cut-off of gap 1. Never more than 3.

## Questions on the scoring table

### 7. An executive at a company with unknown headcount has no points

- **What the docs say:** owner or executive is 20 points at 50 employees or fewer and 18 at 51 or more. With no
  headcount: "Do not choose 20 or 18. Ask Dave before scoring that lead." (`docs/icp-v2.md`, Contact role)
- **The gap:** a Bot cannot ask about each lead every night, and this is the most common portal lead.
- **Evidence:** 350 of 536 portal leads (65%) and 20 of 406 USAspending leads.
- **Why it matters:** those portal leads total exactly 60 at 18 points, the bottom of tier B. Scored as `Other`
  (10) they are 52, tier C. One undefined row decides the tier of two thirds of a portal list.
- **Proposed:** add the row. Executive with headcount unknown = 18 points, the lower of the two. The role still
  counts toward confidence because the title is known.

### 8. RFP exposure gives the same 10 points to every lead

- **What the docs say:** `Found` when GovCon is Confirmed or Possible, or there is a federal award in the last 12
  months, or proposal intensity is Medium or High.
- **The gap:** both sources are government-contract sources, so every lead passes.
- **Evidence:** `Found` on 406 of 406 and 536 of 536.
- **Why it matters:** the check separates no two leads, so the working scale is 90 points. It also counts toward
  confidence either way, so confidence can never be 0, although the cohort rule speaks of "0 to 1".
- **Proposed:** either state that this check is a constant for today's sources, or tighten `Found` to a signal
  that varies (for example an award in the last 12 months, or proposal intensity High).

### 9. The role is read by keyword, and two keyword lists disagree

- **What the docs say:** a title that contains proposal, contract, contracts, bid, capture, RFP or grants is a
  proposal owner. `owns_proposals` uses a shorter list.
- **The gap:** "contains" also matches "contractor". And a lead can be `Proposal owner` with `owns_proposals` = no.
- **Evidence:** small today: 5 titles match only inside a longer word (1 is "contractor"), and 9 leads are
  proposal owner by title while `owns_proposals` says no. It will grow with construction companies.
- **Proposed:** whole-word matching, one keyword list for both fields, and test cases in `qa/`.

## Things to measure before they become targets

### 10. Proposal owners are rare in what we find today

- **What the docs say:** 25 points for a proposal owner; target a proposal owner on half of the companies with 51
  or more employees.
- **Evidence:** 29 of 406 USAspending leads (7%) and 7 of 536 portal leads (1%).
- **Why it matters:** tier A supply depends on how many proposal owners Clay can find, which is not known yet.
- **Proposed:** treat the target as a measure, not a gate, until the first lists show the find rate. Report it on
  every run.

### 11. The evidence behind the weights is not in the repo, and icp-v1 is not kept for comparison

- **What the docs say:** the weights come from 182 deals, 70 of them at MSA Sent; most deals had no contact-role
  data; there is no side-by-side test against the old process; `icp_result` is left empty.
- **The gap:** the counts behind each weight cannot be checked, and once icp-v1 scores stop, the two models cannot
  be compared on the same leads.
- **Evidence:** icp-v2 reorders icp-v1 heavily. Of the 272 List 14 leads icp-v1 scored 70, icp-v2 puts 55 in A,
  107 in B and 110 in C.
- **Proposed:** put the analysis counts (by industry, size and role; no names) in `docs/`. Keep the icp-v1 score
  for the first lists in the signals file, so results can be read against both models. Agree the minimum number
  of dials before a weight is changed.

## What icp-v2 gets right (no change proposed)

- Scoring the person, not only the company.
- A script does the arithmetic, so the same input gives the same score.
- `icp_data_confidence` shows how much of a score rests on real data.
- Every lead carries which tool found it (`data_source`), and every run is logged.
- The unknown and experiment cohorts are a built-in way to learn.
- Every lead has a phone: both lists already meet it (0 without a phone).
