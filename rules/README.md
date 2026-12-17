# Rules

One `.md` file per job. Ported from Prompts 0 V2, 1 V13 and 2 V9, rewritten for icp-v2. Mani's decisions of 17 Dec 2026 are included. David Choi confirmed the same day that enrichment is Apollo only. Mani holds pull requests until he says to raise one. Dave approves every change. Nothing in this folder is a rule until the pull request that adds it is merged.

At the start of every run, read these files and record the commit you used. Where a rule and `CONTEXT.md` or a file in `docs/` disagree, the rule wins.

| File | Bot | Job |
| --- | --- | --- |
| [`way1-usaspending.md`](way1-usaspending.md) | Sourcer | Next USAspending batch, resume point, US filter, 12-month awards |
| [`way2-portals.md`](way2-portals.md) | Portal Scout | Qualify portals, re-test the 82 seeds, scrape the ones that pass |
| [`repeat-check.md`](repeat-check.md) | Sourcer, and every path before spend | Drop companies and people already delivered |
| [`scoring-icp-v2.md`](scoring-icp-v2.md) | Scorer | Research checks, then the icp-v2 score |
| [`contacts-apollo.md`](contacts-apollo.md) | Contact | Up to 3 people per company, Apollo only |
| [`delivery-v3.md`](delivery-v3.md) | Packager | The v3 file, the manifest, handover |
| [`credits.md`](credits.md) | Every paid Apollo step | Caps, unattended spend inside a cap, stop at the cap |

Items marked **OPEN (Dave)** are not decided. Do not guess them. Paid Apollo runs stay blocked until the caps are set.

| OPEN (Dave) | File |
| --- | --- |
| Apollo credit caps in `config/run.yaml` (per run and per month). Spend stays zero until Dave sets them | `credits.md` |
| Which Teams channel gets the 08:00 Eastern run summary. Teams is not connected | `delivery-v3.md` |
| Final v3 column order and the `schema_version` value | `delivery-v3.md` |
| Keep or drop `seniority` and `department` | `delivery-v3.md` |
| Nightly volume (about 400 rows per file stays the convention) | `delivery-v3.md` |
| How to score an executive when headcount is unknown: 20, 18, or 10 | `scoring-icp-v2.md` |
| The `fill` tag name, and the first experiment (`exp-<name>`) | `delivery-v3.md` |
| What to do with the 49 pool rows dated 2027 or later, and whether existing-deal companies are excluded | `way1-usaspending.md`, `repeat-check.md` |
| Master-file hosting and backup (Bots' computer, or the database) | `repeat-check.md` |

**Proposed**, not a rule until Dave decides: re-verify a held lead's email and phone after about 30 days (`delivery-v3.md`).
