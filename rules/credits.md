# Credits

For every paid Apollo step (people match, phone reveal, and org enrich). Decided 17 Dec 2026. David Choi confirmed the same day that spend is Apollo only. Dave approves this file.

The Apollo caps in `config/run.yaml` are the pre-approval. This replaces Prompt 2 V9's one-time approval question and its per-batch approval question. Do not ask again inside a cap Dave has set.

A credit balance on the connected Apollo account is not a cap. Spend stays at zero until Dave sets the caps, including when the account still has credits left.

## OPEN (Dave)

- **Apollo credit caps in `config/run.yaml`.** The per-run cap and the per-month cap are not set. Dave owns the numbers. This blocks paid runs. Do not invent a cap, and do not copy a cap from an old run or from the live balance.

## Spend until the caps are set

Spend no Apollo credits until Dave has set both the per-run cap and the per-month cap in `config/run.yaml`. A missing file, a missing cap, or a cap of zero means zero paid credits.

Free work may still run: USAspending (including the 12-month award pull in `rules/way1-usaspending.md`), the repeat check, portal reading, Apollo search, and Apollo fuzzy lookup. Search and fuzzy lookup are free. Waterfall is off on those calls too.

Do not ask for a one-off approval to spend before the caps exist. Report that the caps are unset, and deliver only what free work produced.

## Within a cap Dave has set

Run unattended. Do not ask per batch, per person, or mid-run.

Before the run starts, plan the spend: queue size times the unit costs below, including domain-based org enrich. When the plan would pass a cap, shrink the queue until the plan fits. Do not start a queue that overshoots and report it afterwards.

Read the live Apollo credit balance before the run, and before and after each paid batch. Log the difference in `runs/YYYY-MM-DD/run.json`: credits spent, and credits per delivered lead.

People match runs as a single match or a bulk batch of 10. Persist each batch's outcome before the next batch starts.

Waterfall is off on every call (`rules/contacts-apollo.md`).

## At the cap

When the per-run cap or the per-month cap is reached, stop spending. Deliver what is already ready. The checker in `rules/delivery-v3.md` still gates that file. Report the shortfall in the run summary: what was delivered, what was left unprocessed, and which cap stopped the run.

Do not pad the file. Do not lower a check. Do not ask for more credits in the same run.

## Failed batches

Do not retry a failed or unknown-outcome paid batch until you have checked the live balance and whether that batch already spent credits. A retry that ignores a spent batch spends those credits twice.

Phone reveal is polled by request ID. A retry polls the same request ID when the first request already spent credits. It does not submit a second reveal for that person.

## Unit costs (Apollo, measured)

| Call | Cost |
| --- | --- |
| People match (single or bulk) | 1 credit per matched person |
| Phone reveal | 1 credit per submitted person, plus 8 credits per phone delivered |
| Org enrich (by domain) | 1 credit per matched organization, charged even when a later check fails |
| Search | Free |
| Fuzzy lookup | Free |

Org enrich fills domain, headcount, and company phone. Count it in the plan. A parent-org record blanks `employee_count` and `company_phone`. The domain stays. See `rules/way1-usaspending.md`.

## What to record

`data_source` on every contact is `apollo`, `portal`, `research`, or `other` (`rules/delivery-v3.md`).

Apollo is the connected OAuth integration. Do not write an API key into scripts, this repo, a chat, or Teams.
