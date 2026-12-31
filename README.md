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


## Compare two feed snapshots

```bash
python compare_feeds.py sample_feed_a.jsonl sample_feed_b.jsonl --output comparison-output --timestamp-tolerance-ms 100
```

The comparison matches records by `event_id` and reports missing events, event-time and arrival-latency differences, bid/ask differences, and crossed quotes. It does not determine which feed is correct. The buyer must define timestamp semantics, trusted sources, and tolerances.

The bundled synthetic result contains five records per feed and six unique event IDs. It shows one event present only in each feed, one event-time mismatch, one arrival-latency mismatch, two quote mismatches, and one crossed quote in Feed B. See [`comparison-summary.json`](comparison-summary.json) and [`event-differences.csv`](event-differences.csv). These are invented values, not live-feed results.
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


It covers one signal feed and one authorized market-data feed across up to five agreed events, a paper-only replay, and a concise findings note. Checks can include timestamps, gaps when you provide the expected update cadence, stale values, schema consistency, and observed latency. Event matching uses agreed IDs or a crosswalk you provide; I do not infer cross-provider mappings. Replay uses fee and spread assumptions agreed in advance. Premium also includes a reusable Python validation script and setup notes.

