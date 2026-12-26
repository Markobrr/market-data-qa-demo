# Market-data feed QA: synthetic sample report

**Type:** synthetic demonstration only  
**Generated:** 2026-12-26  
**Customer data or live feed:** none  
**Orders or trading result:** none

## Scope

This example checks six invented feed records. It parses timestamps, measures source-to-receipt delay, identifies missing or invalid quotes, flags crossed quotes, and marks records over a 1,000 ms staleness threshold. The separate replay example matches a signal to the first later valid quote and illustrates immediate spread and assumed fee friction.

## Feed audit findings

| Measure | Result |
| --- | ---: |
| Records read | 6 |
| Valid timestamps | 6 |
| Market quote records | 5 |
| Missing or invalid quotes | 1 |
| Crossed quotes | 1 |
| Records over 1,000 ms | 1 |
| Median measured latency | 225 ms |
| 95th-percentile measured latency | 1,407.5 ms |

| Synthetic event | Feed | Latency | Check result |
| --- | --- | ---: | --- |
| SYN-101 | Signal feed | 140 ms | Signal record |
| SYN-101 | Public market feed | 250 ms | Quote present |
| SYN-102 | Public market feed | 980 ms | Quote present; below the stale threshold |
| SYN-103 | Public market feed | 1,550 ms | Crossed quote; above the stale threshold |
| SYN-104 | Public market feed | 40 ms | Quote present |
| SYN-105 | Public market feed | 200 ms | Incomplete quote |

The audit catches the deliberately planted crossed, stale, and incomplete records. The percentile is calculated over the latency rows emitted by the script, including the signal-feed row. These values describe only this six-record synthetic sample.

## Paper replay illustration

The separate replay uses four invented signals, four invented quotes, a stake input of 10 scenario units per signal, and a user-supplied fee assumption of 1% on each side. Three signals matched a valid quote received after the signal; one had no later quote.

| Synthetic event | Signal-to-quote delay | Spread cost | Assumed fees | Immediate mark change |
| --- | ---: | ---: | ---: | ---: |
| SIM-201 | 30 ms | 0.476190 units | 0.195238 units | -0.671429 units |
| SIM-202 | 80 ms | 0.377358 units | 0.196226 units | -0.573585 units |
| SIM-203 | no later quote | n/a | n/a | not marked |
| SIM-204 | 50 ms | 0.833333 units | 0.191667 units | -1.025000 units |

The combined immediate mark change for the three matched examples is -2.270014 scenario units, using the rounded rows in the generated CSV. This is a mechanical spread-and-assumed-fee illustration. It is not strategy PnL, an outcome forecast, or evidence of an exploitable edge. The fee rate is not an exchange-specific fee formula, and the script sends no orders.

## Reproduce the sample

From this directory:

```powershell
python audit.py sample_feed.jsonl --output sample-output-2026-12-26
python paper_replay.py sample_replay.jsonl --output replay-output-2026-12-26 --stake-units 10 --fee-rate-per-side 0.01
```

Generated files:

- [Feed audit JSON](sample-output-2026-12-26/report.json)
- [Feed audit CSV](sample-output-2026-12-26/latency.csv)
- [Readable feed audit HTML](sample-output-2026-12-26/report.html)
- [Paper replay CSV](replay-output-2026-12-26/paper_replay.csv)
- [Paper replay assumptions and limits](replay-output-2026-12-26/paper_replay_summary.json)

## Service relevance

This sample supports a bounded QA review of authorized signal and market-data inputs: timestamp and mapping checks, stale or missing records, latency summaries, and a paper replay with explicit assumptions. It does not show client work, live integration, production reliability, or trading profitability. The client must provide data they are authorized to share.
