# Rules

One `.md` file per job. Ported from Prompts 0 V2, 1 V13 and 2 V9, rewritten for icp-v2, with Mani's decisions of 17 Dec 2026 included. Mani proposes by pull request. Dave approves every change. Nothing in this folder is a rule until the pull request that adds it is merged.

At the start of every run, read these files and record the commit you used. Where a rule and `CONTEXT.md` or a file in `docs/` disagree, the rule wins.

| File | Bot | Job |
| --- | --- | --- |
| [`way1-usaspending.md`](way1-usaspending.md) | Sourcer | Next USAspending batch, resume point, US filter, 12-month awards |
| [`way2-portals.md`](way2-portals.md) | Portal Scout | Qualify portals, re-test the 82 seeds, scrape the ones that pass |
| [`repeat-check.md`](repeat-check.md) | Sourcer, and every path before spend | Drop companies and people already delivered |
| [`scoring-icp-v2.md`](scoring-icp-v2.md) | Scorer | Research checks, then the icp-v2 score |
| [`contacts-apollo-clay.md`](contacts-apollo-clay.md) | Contact | Up to 3 people per company, Apollo then Clay |
| [`delivery-v3.md`](delivery-v3.md) | Packager | The v3 file, the manifest, handover |
| [`credits.md`](credits.md) | Every paid step | Caps, unattended spend inside a cap, stop at the cap |

Items marked **OPEN (Dave)** are not decided. Do not guess them.

| OPEN (Dave) | File |
| --- | --- |
| Credit caps in `config/run.yaml` (Apollo and Clay, per run and per month). Spend stays zero until Dave sets them | `credits.md` |
| Nightly volume | `delivery-v3.md` |
| Final v3 column order and the `schema_version` value | `delivery-v3.md` |
| Keep or drop `seniority` and `department` | `delivery-v3.md` |
| The `fill` tag name | `delivery-v3.md` |
| The first experiment and its hypothesis | `delivery-v3.md` |
| How to score an executive when headcount is unknown | `scoring-icp-v2.md` |
| Master-file hosting (Bots' computer with a backup, or the database) | `repeat-check.md` |
| Which Teams channel gets the 08:00 Eastern run summary | `delivery-v3.md` |
| What to do with the 49 pool rows dated 2027 or later (held out of batches until then) | `way1-usaspending.md` |
| Whether companies that already have a deal are excluded from new lists | `repeat-check.md` |

**Proposed**, not a rule until Dave decides: re-verify a held lead's email and phone after about 30 days (`delivery-v3.md`).
