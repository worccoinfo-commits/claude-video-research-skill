#!/usr/bin/env python3
"""Analyze a local CSV or JSON dataset and emit chart-data.json for video visuals.

Zero external dependencies (Python 3 stdlib only). Computes summary statistics,
detects top/bottom outliers, and generates Remotion/Manim-ready chart series.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _to_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).strip().replace(",", "").replace("$", "").replace("%", "")
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def load_rows(path: Path) -> list[dict[str, Any]]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    if suffix == ".json":
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return [r for r in raw if isinstance(r, dict)]
        if isinstance(raw, dict):
            for val in raw.values():
                if isinstance(val, list) and val and isinstance(val[0], dict):
                    return val
        raise ValueError("JSON input must be a list of objects (or contain one).")
    raise ValueError(f"Unsupported file format: {suffix}. Use .csv or .json.")


def analyze_rows(
    rows: list[dict[str, Any]],
    source_name: str,
    label_col: str | None = None,
    max_series_points: int = 12,
) -> dict[str, Any]:
    if not rows:
        raise ValueError("Dataset is empty.")

    columns = list(rows[0].keys())
    numeric_cols: list[str] = []
    text_cols: list[str] = []

    for col in columns:
        parsed = [_to_float(r.get(col)) for r in rows]
        non_null = [v for v in parsed if v is not None]
        if len(non_null) >= max(1, int(len(rows) * 0.6)):
            numeric_cols.append(col)
        else:
            text_cols.append(col)

    time_cols = [
        c for c in columns if c.strip().lower() in {"date", "year", "month", "quarter", "week", "day"}
    ]
    chosen_label = label_col or (time_cols[0] if time_cols else (text_cols[0] if text_cols else columns[0]))
    numeric_cols = [c for c in numeric_cols if c != chosen_label]
    charts: list[dict[str, Any]] = []
    summaries: dict[str, dict[str, Any]] = {}

    for idx, col in enumerate(numeric_cols, start=1):
        pairs: list[tuple[str, float, int]] = []
        for row_num, row in enumerate(rows, start=1):
            val = _to_float(row.get(col))
            if val is not None:
                lbl = str(row.get(chosen_label, f"Row {row_num}")).strip()
                pairs.append((lbl, val, row_num))
        if not pairs:
            continue

        values = [p[1] for p in pairs]
        max_pair = max(pairs, key=lambda p: p[1])
        min_pair = min(pairs, key=lambda p: p[1])
        mean_val = statistics.mean(values)
        median_val = statistics.median(values)

        growth_pct: float | None = None
        if len(values) >= 2 and values[0] != 0:
            growth_pct = round(((values[-1] - values[0]) / abs(values[0])) * 100, 2)

        summaries[col] = {
            "count": len(values),
            "min": {"label": min_pair[0], "value": min_pair[1], "dataset_ref": f"{source_name}#row-{min_pair[2]}"},
            "max": {"label": max_pair[0], "value": max_pair[1], "dataset_ref": f"{source_name}#row-{max_pair[2]}"},
            "mean": round(mean_val, 3),
            "median": round(median_val, 3),
            "first_to_last_change_pct": growth_pct,
        }

        trimmed = pairs[:max_series_points]
        highlight_idx = max(range(len(trimmed)), key=lambda i: trimmed[i][1])
        chart_type = "line" if chosen_label.lower() in {"date", "year", "month", "quarter", "week", "day"} else "bar"

        charts.append(
            {
                "chart_id": f"C{idx}",
                "title": f"{col} by {chosen_label}",
                "chart_type": chart_type,
                "x_label": chosen_label,
                "y_label": col,
                "series": [{"label": lbl, "value": val} for lbl, val, _ in trimmed],
                "highlight_index": highlight_idx,
                "caption": (
                    f"Peak {col}: {max_pair[1]:g} ({max_pair[0]}). "
                    f"Median: {median_val:g}."
                    + (f" Change first-to-last: {growth_pct:+}%." if growth_pct is not None else "")
                ),
            }
        )

    return {
        "dataset_name": Path(source_name).stem,
        "source_file": source_name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "row_count": len(rows),
        "label_column": chosen_label,
        "column_summaries": summaries,
        "charts": charts,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analyze a CSV/JSON dataset and generate chart-data.json for video graphics."
    )
    parser.add_argument("--input", type=Path, required=True, help="Path to local .csv or .json file.")
    parser.add_argument("--label-col", help="Optional column name to use as x-axis labels.")
    parser.add_argument("--max-points", type=int, default=12, help="Max data points per chart.")
    parser.add_argument("--out", type=Path, help="Optional output JSON file path.")
    args = parser.parse_args(argv)

    rows = load_rows(args.input)
    payload = analyze_rows(
        rows=rows,
        source_name=args.input.name,
        label_col=args.label_col,
        max_series_points=args.max_points,
    )

    output_str = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output_str, encoding="utf-8")
        print(f"Analyzed {len(rows)} rows -> {len(payload['charts'])} chart(s) saved to {args.out}")
    else:
        print(output_str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
