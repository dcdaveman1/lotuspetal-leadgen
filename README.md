# lotuspetal-leadgen

Rules, scripts and run logs for LotusPetal's lead list build: the Grok Bots that turn USAspending and government
portal data into scored, verified lead lists for the SDRs.

**Start with [CONTEXT.md](CONTEXT.md).** It explains the company, the sales engine the lists feed, icp-v2, what goes
on a list and the guardrails. Bots read it, and the files in `rules/`, at the start of every run.

Onboarding guides for the lead developer: [docs/icp-v2.md](docs/icp-v2.md) (how icp-v2 scores a lead) and
[docs/delivery-v3.md](docs/delivery-v3.md) (the v3 delivery file, the working draft for `qa/spec.json`).

| Path | Holds | Changed by |
| --- | --- | --- |
| `CONTEXT.md` | Background and guardrails for the Bots and for people new to the project | Marlo keeps it current, by pull request; Dave approves |
| `docs/` | Onboarding guides: `icp-v2.md` (scoring) and `delivery-v3.md` (v3 file, working draft for `qa/spec.json`) | Mani |
| `rules/` | One `.md` per job: way1-usaspending, way2-portals, repeat-check, scoring-icp-v2, contacts-apollo, delivery-v3, credits | Mani proposes on a branch and holds the pull request until he says to raise it; Dave approves |
| `config/` | `run.yaml`: lead target, about 400 rows per file (a convention, not a hard limit), Apollo credit caps per run and per month, run time | Dave |
| `scripts/` | Repeat check, v2 scorer, build and master-file scripts, Apollo scripts | Mani, by pull request |
| `qa/` | `check_delivery.py`, `spec.json`, tests | Mani builds and maintains them, by pull request; Dave approves |
| `portals/` | `registry.csv`: every portal tested and its result | Portal Scout Bot |
| `runs/YYYY-MM-DD/` | `summary.md`, `run.json`, `actions.jsonl` for each run | The Bots |
| `CHANGELOG.md` | Every rule change, its date and the first list it applies to | Whoever merges |

## Never in this repo

Lead CSVs, master files, any personal data, API keys or webhook addresses. Run files carry counts and `lead_id`s
only. Keys live in the Bots' vault. `.gitignore` blocks the usual file types, but it is not a substitute for care.

## Changing a rule

Put the change on a branch. Do not open a pull request until Mani says to raise one. Dave approves every change to `rules/`, `config/` and `CONTEXT.md`. Add a line to
`CHANGELOG.md` with the date and the first list the change applies to. Do not push to `main`.
