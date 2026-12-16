# Changelog

| Date | Change | First list it applies to |
| --- | --- | --- |
| 2026-12-16 | Repo created with CONTEXT.md and the folder layout | n/a |
| 2026-12-16 | CONTEXT.md: no Muse side-by-side test (the Bots deliver from the first runs); 400 rows per file is a convention, not a hard limit | n/a |
| 2026-12-16 | Docs: Dave is project manager (daily and weekly oversight; approves every rule change). Mani (maniraj.patha@sakeshllc.com) is lead developer and owns the checker and spec.json. Shambhavi is no longer on the project: a checker Bot runs qa/check_delivery.py against qa/spec.json, Mani reviews failures and the weekly 20-lead sample, Dave oversees. Marlo maintains this repo and CONTEXT.md by pull request. Humans (Dave and Mani, ops.list_uploaders) upload to the list drop for now; Bots hand over a checked file and manifest and do not upload. Migration 058 (lotuspetal-gtm-data PR #31) is applied: the loader accepts the v3 columns and data_source values; the fill tag stays Proposed. Loader checks and gaps are documented (the checker is the real gate). SDR backlog setting assignment_backlog_cap is 300. The nightly-volume Open note points at section 13. config/README and README: about 400 rows per file is a convention, not a cap | n/a |
| 2026-12-16 | Onboarding guides: `docs/icp-v2.md` (icp-v2 scoring) and `docs/delivery-v3.md` (v3 delivery file, working draft for `qa/spec.json`). Open items left open | n/a |
| 2026-12-16 | CONTEXT.md: corrected repo visibility to public (section 10) and noted that lead CSVs, master files, personal data, run files beyond counts and lead_ids, and API keys or secrets must never be committed. Doc-only; no rule changes | n/a |
