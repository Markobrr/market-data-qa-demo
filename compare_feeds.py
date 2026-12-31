from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


def parse_time(value: object) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("timestamp must include a UTC offset")
    return parsed


def parse_feed(path: Path) -> tuple[dict[str, dict], list[str]]:
    records: dict[str, dict] = {}
    errors: list[str] = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line_number, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
                if not isinstance(row, dict):
                    raise ValueError("record must be a JSON object")
                event_id = str(row["event_id"]).strip()
                if not event_id:
                    raise ValueError("event_id must not be empty")
                event_time = parse_time(row["event_time_utc"])
                received_time = parse_time(row["received_time_utc"])
                bid = Decimal(str(row["bid"]))
                ask = Decimal(str(row["ask"]))
                if not bid.is_finite() or not ask.is_finite():
                    raise ValueError("bid and ask must be finite numbers")
                if event_id in records:
                    raise ValueError(f"duplicate event_id {event_id}")
                records[event_id] = {
                    "event_time": event_time,
                    "received_time": received_time,
                    "bid": bid,
                    "ask": ask,
                }
            except (KeyError, TypeError, ValueError, InvalidOperation, json.JSONDecodeError) as exc:
                errors.append(f"Line {line_number}: {exc}")
    return records, errors


def compare(path_a: Path, path_b: Path, output_dir: Path, tolerance_ms: float) -> dict:
    feed_a, errors_a = parse_feed(path_a)
    feed_b, errors_b = parse_feed(path_b)
    details: list[dict] = []
    only_a = only_b = timestamp_mismatches = latency_mismatches = quote_mismatches = crossed_a = crossed_b = 0

    for event_id in sorted(set(feed_a) | set(feed_b)):
        a = feed_a.get(event_id)
        b = feed_b.get(event_id)
        if a is None:
            only_b += 1
            status = "only_in_feed_b"
            event_delta_ms = None
            latency_a_ms = latency_b_ms = latency_delta_ms = None
            bid_delta = ask_delta = None
        elif b is None:
            only_a += 1
            status = "only_in_feed_a"
            event_delta_ms = None
            latency_a_ms = latency_b_ms = latency_delta_ms = None
            bid_delta = ask_delta = None
        else:
            event_delta_ms = round((b["event_time"] - a["event_time"]).total_seconds() * 1000, 1)
            latency_a_ms = round((a["received_time"] - a["event_time"]).total_seconds() * 1000, 1)
            latency_b_ms = round((b["received_time"] - b["event_time"]).total_seconds() * 1000, 1)
            latency_delta_ms = round(latency_b_ms - latency_a_ms, 1)
            bid_delta = b["bid"] - a["bid"]
            ask_delta = b["ask"] - a["ask"]
            flags = []
            if abs(event_delta_ms) > tolerance_ms:
                timestamp_mismatches += 1
                flags.append("event_time_mismatch")
            if abs(latency_delta_ms) > tolerance_ms:
                latency_mismatches += 1
                flags.append("arrival_latency_mismatch")
            if bid_delta != 0 or ask_delta != 0:
                quote_mismatches += 1
                flags.append("quote_mismatch")
            if a["bid"] > a["ask"]:
                crossed_a += 1
                flags.append("feed_a_crossed")
            if b["bid"] > b["ask"]:
                crossed_b += 1
                flags.append("feed_b_crossed")
            status = ";".join(flags) if flags else "match_within_tolerance"

        details.append({
            "event_id": event_id,
            "status": status,
            "event_time_delta_ms_b_minus_a": event_delta_ms,
            "feed_a_latency_ms": latency_a_ms,
            "feed_b_latency_ms": latency_b_ms,
            "latency_delta_ms_b_minus_a": latency_delta_ms,
            "feed_a_bid": str(a["bid"]) if a else "",
            "feed_b_bid": str(b["bid"]) if b else "",
            "bid_delta_b_minus_a": str(bid_delta) if bid_delta is not None else "",
            "feed_a_ask": str(a["ask"]) if a else "",
            "feed_b_ask": str(b["ask"]) if b else "",
            "ask_delta_b_minus_a": str(ask_delta) if ask_delta is not None else "",
        })

    summary = {
        "label": "Synthetic two-feed comparison only",
        "feed_a": path_a.name,
        "feed_b": path_b.name,
        "records_in_feed_a": len(feed_a),
        "records_in_feed_b": len(feed_b),
        "unique_event_ids_compared": len(details),
        "only_in_feed_a": only_a,
        "only_in_feed_b": only_b,
        "event_time_mismatches": timestamp_mismatches,
        "arrival_latency_mismatches": latency_mismatches,
        "quote_mismatches": quote_mismatches,
        "crossed_quotes_in_feed_a": crossed_a,
        "crossed_quotes_in_feed_b": crossed_b,
        "timestamp_tolerance_ms": tolerance_ms,
        "feed_a_errors": errors_a,
        "feed_b_errors": errors_b,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "comparison-summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (output_dir / "event-differences.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = list(details[0].keys()) if details else ["event_id", "status"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(details)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare two authorized or synthetic JSONL feed samples by event_id.")
    parser.add_argument("feed_a", type=Path)
    parser.add_argument("feed_b", type=Path)
    parser.add_argument("--output", type=Path, default=Path("comparison-output"))
    parser.add_argument("--timestamp-tolerance-ms", type=float, default=100.0)
    args = parser.parse_args()
    summary = compare(args.feed_a, args.feed_b, args.output, args.timestamp_tolerance_ms)
    print(json.dumps(summary, indent=2))
    print(f"\nWrote comparison files to {args.output.resolve()}")


if __name__ == "__main__":
    main()
