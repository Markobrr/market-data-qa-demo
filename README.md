# Python Market Data QA Demo

A small, reproducible example of checking timestamped feed samples and illustrating spread and fee friction in a paper-only replay.

## Scope and limits

- Every event, timestamp, price, and feed record in this demo is synthetic.
- There is no live market connection, customer data, credential handling, order submission, or trading activity.
- Results are sample outputs only. They are not client work, a strategy result, or a profitability claim.
- The replay fee rate is a user-provided scenario assumption, not an exchange-specific fee formula.
- Use only data that you are authorized to process.

## Requirements

Python 3.10 or later. The scripts use only the Python standard library.

## Run the feed audit

From this directory:

```bash
python audit.py sample_feed.jsonl --output audit-output
```

The audit parses source and receipt timestamps, calculates source-to-receipt delay for valid records, summarizes median and interpolated P95 delay, flags rows over the default 1,000 ms threshold, and reports incomplete or invalid quotes and crossed bid/ask values. Invalid timestamp rows are reported as parsing errors.

The command writes `report.json`, `latency.csv`, and a readable `report.html` into `audit-output/`. `--stale-ms` can set a different threshold.

## Run the paper replay

```bash
python paper_replay.py sample_replay.jsonl --output replay-output --stake-units 10 --fee-rate-per-side 0.01
```

For each signal, the script selects the first valid quote for the same synthetic event received at or after the signal. It buys at the ask, immediately marks the same quantity at the bid, and applies the supplied fee assumption on both sides. A signal without a later valid quote is recorded without a mark.

The command writes `paper_replay.csv` and `paper_replay_summary.json`. “Stake units” are scenario units, not dollars. This is a mechanical friction illustration, not strategy PnL or a forecast.

## Included sample files


- `sample_feed.jsonl` and `sample_replay.jsonl`: invented input records.
- `sample-report.json` and `sample-latency.csv`: example audit output.
- `sample-audit-report.md`: human-readable explanation of the sample findings and limitations.
- View the [rendered HTML readout](https://markobrr.github.io/market-data-qa-readout.html) for the sample findings, per-feed timing, and limitations; the source is [client-summary-en.html](client-summary-en.html).

The recorded sample audit reports six valid timestamped records, 225 ms median observed delay, 1,407.5 ms P95, one record above the 1,000 ms threshold, one incomplete quote, and one crossed quote. Those figures describe only the supplied synthetic rows.

## Related paid scope

This demo illustrates a bounded review of authorized feed samples. A client engagement would require a separately agreed scope, data the client may share, and explicit assumptions. This public sample was self-initiated and unpaid.

## Request a paid review

The current Fiverr Standard package is a fixed-scope paid pilot at USD 100, with delivery in three days and up to three hours of work.

It covers one signal feed and one authorized market-data feed across up to five agreed events. The work includes timestamp, gap, stale-record, schema, and event-mapping checks, plus a paper-only replay using agreed fee and spread assumptions. Standard includes a concise findings note. The reusable Python validation script and setup notes are included in Premium.

It does not place live orders or promise trading returns. Share only data you are authorized to provide. Do not send passwords, private API keys, or trading credentials.

[View the current package on Fiverr](https://www.fiverr.com/mateoberti248/build-a-python-data-pipeline-and-validate-your-api-data).
