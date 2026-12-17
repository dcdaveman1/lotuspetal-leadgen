# Credits

For every paid step (Contact Bot, and org-enrich during scoring). Decided 17 Dec 2026 (Mani). Dave approves this file.

The caps in `config/run.yaml` are the pre-approval. This replaces Prompt 2 V9's one-time approval question and its per-batch approval question. Do not ask again inside a cap Dave has set.

## OPEN (Dave)

- **Credit caps in `config/run.yaml`.** The Apollo cap and the Clay cap, per run and per month, are not set. Dave owns the numbers. Do not invent a cap, and do not copy a cap from an old run.

## Spend until the caps are set

Spend no Apollo credits and no Clay credits until Dave has set both caps in `config/run.yaml`. A missing file, a missing cap, or a cap of zero means zero paid credits.

Free work may still run: USAspending (including the 12-month award pull in `rules/way1-usaspending.md`), the repeat check, portal reading, and Apollo search. Search is free.

Do not ask for a one-off approval to spend before the caps exist. Report that the caps are unset, and deliver only what free work produced.

## Within a cap Dave has set

Run unattended. Do not ask per batch, per person, or mid-run.

Before the run starts, plan the spend: queue size times the unit costs below, including org-enrich. When the plan would pass a cap, shrink the queue until the plan fits. Do not start a queue that overshoots and report it afterwards.

Check the Apollo balance and the Clay balance before and after each batch. Log the difference per tool in `runs/YYYY-MM-DD/run.json`: credits by tool, and credits per delivered lead.

People match runs in batches of 10. Persist each batch's outcome before the next batch starts.

Apollo waterfall is off. Clay still verifies any email or phone that Clay itself found (`rules/contacts-apollo-clay.md`).

## At the cap

When a run cap or a month cap is reached, stop spending. Deliver what is already ready. The checker in `rules/delivery-v3.md` still gates that file. Report the shortfall in the run summary: what was delivered, what was left unprocessed, and which cap stopped the run.

Do not pad the file. Do not lower a check. Do not ask for more credits in the same run.

## Failed batches

Do not retry a failed or unknown-outcome paid batch until you have checked whether it already spent credits. A retry that ignores a spent batch spends those credits twice.

## Unit costs (Apollo, measured)

| Call | Cost |
| --- | --- |
| People bulk match | 1 credit per matched person |
| Phone reveal | 1 credit per submitted person, plus 8 credits per phone delivered |
| Org-enrich | 1 credit per matched organization, charged even when a later check fails |
| Search | Free |

Org-enrich fills domain, headcount, and company phone. Count it in the plan. A parent-org record blanks `employee_count` and `company_phone`. The domain stays. See `rules/way1-usaspending.md`.

## What to record

`data_source` on every contact is what makes Apollo cost and Clay cost comparable. Allowed values are in `rules/delivery-v3.md`.

Keys live in the Bots' vault. Send them as request headers. Do not write them into scripts, this repo, a chat, or Teams.

Phone-reveal webhooks use a private endpoint. Mint a fresh token per batch, verify it live before submitting, then delete it and verify the deletion. A dead token spends credits and returns nothing. Do not use a public relay.
