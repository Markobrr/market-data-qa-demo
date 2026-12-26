from __future__ import annotations

import argparse
import csv
import html
import json
import math
from datetime import datetime
from pathlib import Path
from statistics import median


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def audit(input_path: Path, output_dir: Path, stale_ms: float) -> dict:
    rows: list[dict] = []
    errors: list[str] = []
    with input_path.open("r", encoding="utf-8-sig") as handle:
        for line_number, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
                source_time = parse_time(str(row["source_time_utc"]))
                received_time = parse_time(str(row["received_time_utc"]))
                latency_ms = (received_time - source_time).total_seconds() * 1000
                if latency_ms < 0:
                    raise ValueError("received time is earlier than source time")
                rows.append({**row, "latency_ms": round(latency_ms, 1), "line": line_number})
            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                errors.append(f"Line {line_number}: {exc}")

    market_rows = [row for row in rows if row.get("feed") == "synthetic_public_market_feed"]
    missing_quotes = 0
    crossed_quotes = 0
    for row in market_rows:
        try:
            bid = float(row["bid"])
            ask = float(row["ask"])
        except (KeyError, TypeError, ValueError):
            missing_quotes += 1
            continue
        if bid > ask:
            crossed_quotes += 1

    latencies = [row["latency_ms"] for row in rows]
    stale = sum(1 for value in latencies if value > stale_ms)
    summary = {
        "label": "Synthetic demonstration only",
        "records_read": len(rows) + len(errors),
        "records_with_valid_timestamps": len(rows),
        "timestamp_errors": len(errors),
        "market_quote_records": len(market_rows),
        "missing_or_invalid_quotes": missing_quotes,
        "crossed_quotes": crossed_quotes,
        "stale_records": stale,
        "stale_threshold_ms": stale_ms,
        "median_latency_ms": round(median(latencies), 1) if latencies else None,
        "p95_latency_ms": round(percentile(latencies, 0.95), 1) if latencies else None,
        "timestamp_errors_detail": errors,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (output_dir / "latency.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["event_id", "feed", "latency_ms", "quote_status"])
        writer.writeheader()
        for row in rows:
            status = "signal record"
            if row.get("feed") == "synthetic_public_market_feed":
                if row.get("bid") is None or row.get("ask") is None:
                    status = "incomplete quote"
                elif float(row["bid"]) > float(row["ask"]):
                    status = "crossed quote"
                else:
                    status = "quote present"
            writer.writerow({
                "event_id": row.get("event_id", ""),
                "feed": row.get("feed", ""),
                "latency_ms": row["latency_ms"],
                "quote_status": status,
            })

    cards = [
        ("Timestamped rows", str(summary["records_with_valid_timestamps"])),
        ("Median observed delay", f'{summary["median_latency_ms"]} ms'),
        ("P95 observed delay", f'{summary["p95_latency_ms"]} ms'),
        ("Stale records", f'{summary["stale_records"]} above {stale_ms:g} ms'),
        ("Quote issues", f'{missing_quotes} incomplete, {crossed_quotes} crossed'),
    ]
    card_html = "".join(
        '<article class="card"><span>' + html.escape(label) + "</span><strong>" + html.escape(value) + "</strong></article>"
        for label, value in cards
    )
    table_rows = "".join(
        "<tr>" + "".join(
            "<td>" + html.escape(str(value)) + "</td>"
            for value in [row.get("event_id", ""), row.get("feed", ""), row["latency_ms"], row.get("bid") if row.get("bid") is not None else "N/A", row.get("ask") if row.get("ask") is not None else "N/A"]
        ) + "</tr>"
        for row in rows
    )
    report_html = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Synthetic feed quality review</title>
<style>
:root{color-scheme:light;--ink:#17243a;--muted:#60718a;--line:#dce4ee;--blue:#245ad6}
*{box-sizing:border-box}body{margin:0;background:#f6f8fc;color:var(--ink);font:16px/1.5 Inter,Segoe UI,Arial,sans-serif}
main{width:min(1120px,calc(100% - 48px));margin:42px auto}.top{display:flex;justify-content:space-between;align-items:flex-start;gap:24px}
h1{font-size:34px;line-height:1.15;margin:8px 0}.eyebrow{font-size:12px;letter-spacing:.13em;text-transform:uppercase;color:var(--blue);font-weight:750}
.sub{color:var(--muted);max-width:660px;margin:12px 0 26px}.badge{background:#e8f0ff;color:#1949ae;border:1px solid #c8d8ff;padding:9px 13px;border-radius:999px;font-weight:700;font-size:12px;white-space:nowrap}
.cards{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin:22px 0}.card{background:white;border:1px solid var(--line);border-radius:14px;padding:17px 16px;min-height:110px;box-shadow:0 6px 20px #273c5a0b}
.card span{display:block;color:var(--muted);font-size:12px;margin-bottom:12px}.card strong{font-size:20px;line-height:1.2;display:block}
.panel{background:white;border:1px solid var(--line);border-radius:16px;padding:20px 22px;margin-top:18px}h2{font-size:18px;margin:0 0 5px}.note{color:var(--muted);font-size:13px;margin:0 0 16px}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:10px 9px;border-bottom:1px solid var(--line)}th{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.07em}tr:last-child td{border-bottom:0}.footer{font-size:12px;color:var(--muted);margin:18px 2px 0}
@media(max-width:850px){.cards{grid-template-columns:repeat(2,1fr)}.top{display:block}.badge{display:inline-block;margin-top:4px}main{margin-top:24px}}
</style><main><div class="top"><div><div class="eyebrow">Python data quality sample</div><h1>Feed timing and quote review</h1><p class="sub">A compact audit of timestamp consistency, observed arrival delay, and quote completeness.</p></div><div class="badge">SYNTHETIC DATA ONLY</div></div>
<section class="cards">""" + card_html + """</section>
<section class="panel"><h2>Record level checks</h2><p class="note">All timestamps and prices below are invented for this demonstration.</p><table><thead><tr><th>Event</th><th>Feed</th><th>Observed delay</th><th>Bid</th><th>Ask</th></tr></thead><tbody>""" + table_rows + """</tbody></table></section>
<p class="footer">Paper review example. No live feed, customer information, trading activity, or performance claim.</p></main></html>"""
    (output_dir / "report.html").write_text(report_html, encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Review a synthetic or authorized feed sample.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--stale-ms", type=float, default=1000)
    args = parser.parse_args()
    summary = audit(args.input, args.output, args.stale_ms)
    print(json.dumps(summary, indent=2))
    print(f"\nWrote report files to {args.output.resolve()}")


if __name__ == "__main__":
    main()
