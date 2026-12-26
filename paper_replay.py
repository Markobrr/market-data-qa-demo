from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("timestamps must include a UTC offset")
    return parsed


def read_records(path: Path) -> tuple[list[dict], list[dict]]:
    signals: list[dict] = []
    quotes: list[dict] = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line_number, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            record = json.loads(raw)
            record["_line"] = line_number
            parse_time(str(record["received_time_utc"]))
            if record.get("type") == "signal":
                signals.append(record)
            elif record.get("type") == "quote":
                quotes.append(record)
            else:
                raise ValueError(f"Line {line_number}: type must be signal or quote")
    return signals, quotes


def replay(path: Path, stake: float, fee_rate: float) -> tuple[list[dict], dict]:
    signals, quotes = read_records(path)
    rows: list[dict] = []

    for signal in signals:
        signal_time = parse_time(signal["received_time_utc"])
        candidates = [
            quote for quote in quotes
            if quote.get("event_id") == signal.get("event_id")
            and parse_time(quote["received_time_utc"]) >= signal_time
        ]
        candidates.sort(key=lambda quote: parse_time(quote["received_time_utc"]))
        base = {
            "event_id": signal.get("event_id", ""),
            "signal_received_time_utc": signal["received_time_utc"],
            "quote_received_time_utc": "",
            "signal_to_quote_ms": "",
            "stake_units": stake,
            "buy_at_ask": "",
            "mark_at_bid": "",
            "units_bought": "",
            "spread_cost_units": "",
            "assumed_fees_units": "",
            "paper_net_change_units": "",
            "status": "",
        }
        if not candidates:
            base["status"] = "no_quote_received_after_signal"
            rows.append(base)
            continue

        quote = None
        for candidate in candidates:
            try:
                bid = float(candidate["bid"])
                ask = float(candidate["ask"])
            except (KeyError, TypeError, ValueError):
                continue
            if 0 <= bid <= ask <= 1 and ask > 0:
                quote = candidate
                break
        if quote is None:
            base["status"] = "no_valid_quote_received_after_signal"
            rows.append(base)
            continue

        quote_time = parse_time(quote["received_time_utc"])
        units_bought = stake / ask
        marked_value = units_bought * bid
        spread_cost = stake - marked_value
        assumed_fees = (stake + marked_value) * fee_rate
        net_change = marked_value - stake - assumed_fees
        base.update({
            "quote_received_time_utc": quote["received_time_utc"],
            "signal_to_quote_ms": round((quote_time - signal_time).total_seconds() * 1000, 1),
            "buy_at_ask": round(ask, 6),
            "mark_at_bid": round(bid, 6),
            "units_bought": round(units_bought, 6),
            "spread_cost_units": round(spread_cost, 6),
            "assumed_fees_units": round(assumed_fees, 6),
            "paper_net_change_units": round(net_change, 6),
            "status": "marked_immediately_at_bid",
        })
        rows.append(base)

    summary = {
        "label": "Synthetic paper-only friction example",
        "signals": len(signals),
        "quotes": len(quotes),
        "matched_signals": sum(row["status"] == "marked_immediately_at_bid" for row in rows),
        "signals_without_later_quote": sum(row["status"] == "no_quote_received_after_signal" for row in rows),
        "signals_without_valid_later_quote": sum(row["status"] == "no_valid_quote_received_after_signal" for row in rows),
        "stake_units_per_signal": stake,
        "assumed_fee_rate_per_side": fee_rate,
        "marking_rule": "buy at the first valid ask received at or after the signal, then mark the same quantity immediately at bid",
        "limitations": [
            "All records are invented and no live feed or customer data is used.",
            "The fee rate is a user-supplied scenario assumption, not an exchange fee formula.",
            "Immediate bid marking measures spread and assumed fee friction; it is not strategy PnL or a profit forecast.",
            "No order is sent and no actual contract outcome is modeled.",
        ],
    }
    return rows, summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Illustrate paper-only spread and fee friction on synthetic records.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("replay-output"))
    parser.add_argument("--stake-units", type=float, required=True)
    parser.add_argument("--fee-rate-per-side", type=float, required=True)
    args = parser.parse_args()
    if args.stake_units <= 0:
        parser.error("--stake-units must be greater than zero")
    if not 0 <= args.fee_rate_per_side <= 1:
        parser.error("--fee-rate-per-side must be between zero and one")

    rows, summary = replay(args.input, args.stake_units, args.fee_rate_per_side)
    args.output.mkdir(parents=True, exist_ok=True)
    fields = [
        "event_id", "signal_received_time_utc", "quote_received_time_utc", "signal_to_quote_ms",
        "stake_units", "buy_at_ask", "mark_at_bid", "units_bought", "spread_cost_units",
        "assumed_fees_units", "paper_net_change_units", "status",
    ]
    with (args.output / "paper_replay.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    (args.output / "paper_replay_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
