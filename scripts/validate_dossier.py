#!/usr/bin/env python3
"""Anti-Hallucination Fact-Check Gate & Storyboard Pacing Validator.

Verifies that:
1. Every fact in research-dossier.json has a valid source_url or dataset_ref.
2. No unverified facts slip into production scripts.
3. Every fact_id referenced in storyboard.json exists in research-dossier.json.
4. Estimated voiceover duration (based on WPM) aligns with target video duration.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


VALID_CONFIDENCE = {"high", "medium"}


def validate_dossier(dossier: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    facts = dossier.get("verified_facts")
    if not isinstance(facts, list) or not facts:
        errors.append("research-dossier.json must contain a non-empty 'verified_facts' list.")
        return errors

    seen_ids: set[str] = set()
    for idx, fact in enumerate(facts, start=1):
        fid = fact.get("id")
        if not fid or not isinstance(fid, str):
            errors.append(f"Fact #{idx} is missing a string 'id'.")
        elif fid in seen_ids:
            errors.append(f"Duplicate fact id '{fid}'.")
        else:
            seen_ids.add(fid)

        if not fact.get("claim"):
            errors.append(f"Fact '{fid or idx}' is missing 'claim'.")

        source_url = str(fact.get("source_url") or "").strip()
        dataset_ref = str(fact.get("dataset_ref") or "").strip()
        has_valid_url = source_url.startswith(("http://", "https://"))
        if not has_valid_url and not dataset_ref:
            errors.append(
                f"Fact '{fid or idx}' has no verifiable 'source_url' (http/https) or 'dataset_ref'."
            )

        confidence = str(fact.get("confidence") or "").lower()
        if confidence not in VALID_CONFIDENCE:
            errors.append(
                f"Fact '{fid or idx}' has invalid confidence '{confidence}' "
                f"(must be 'high' or 'medium'; remove 'unverified' claims before scripting)."
            )
    return errors


def validate_storyboard(
    storyboard: dict[str, Any],
    dossier: dict[str, Any],
    target_seconds: int | None = None,
) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    valid_fact_ids = {f.get("id") for f in dossier.get("verified_facts", []) if f.get("id")}
    scenes = storyboard.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return ["storyboard.json must contain a non-empty 'scenes' list."], {}

    wpm = float(storyboard.get("wpm_assumed") or 155)
    total_words = 0
    total_timeline_sec = 0.0
    referenced_facts: set[str] = set()

    for idx, scene in enumerate(scenes, start=1):
        sid = scene.get("scene_id") or f"scene-{idx}"
        narration = str(scene.get("narration") or "").strip()
        total_words += len(narration.split())

        start_s = scene.get("start_sec")
        end_s = scene.get("end_sec")
        if isinstance(start_s, (int, float)) and isinstance(end_s, (int, float)):
            if end_s <= start_s:
                errors.append(f"Scene '{sid}' has end_sec ({end_s}) <= start_sec ({start_s}).")
            total_timeline_sec = max(total_timeline_sec, float(end_s))

        for fid in scene.get("fact_ids") or []:
            referenced_facts.add(fid)
            if fid not in valid_fact_ids:
                errors.append(
                    f"Scene '{sid}' references unknown fact_id '{fid}' not found in research-dossier.json."
                )

    est_voice_sec = round((total_words / wpm) * 60, 1) if wpm > 0 else 0.0
    if target_seconds and target_seconds > 0:
        deviation = abs(est_voice_sec - target_seconds) / target_seconds
        if deviation > 0.20:
            errors.append(
                f"Estimated narration duration ({est_voice_sec}s for {total_words} words @ {int(wpm)} WPM) "
                f"deviates by {round(deviation * 100)}% from target {target_seconds}s (max allowed: 20%)."
            )

    metrics = {
        "scene_count": len(scenes),
        "total_words": total_words,
        "wpm_assumed": int(wpm),
        "estimated_voiceover_seconds": est_voice_sec,
        "timeline_seconds": total_timeline_sec,
        "verified_facts_cited": sorted(referenced_facts),
    }
    return errors, metrics


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate research-dossier.json and optional storyboard.json against anti-hallucination rules."
    )
    parser.add_argument("--dossier", type=Path, required=True, help="Path to research-dossier.json.")
    parser.add_argument("--storyboard", type=Path, help="Optional path to storyboard.json.")
    parser.add_argument("--target-seconds", type=int, help="Optional target video duration in seconds.")
    args = parser.parse_args(argv)

    dossier = json.loads(args.dossier.read_text(encoding="utf-8"))
    errors = validate_dossier(dossier)
    metrics: dict[str, Any] = {"verified_fact_count": len(dossier.get("verified_facts", []))}

    if args.storyboard:
        storyboard = json.loads(args.storyboard.read_text(encoding="utf-8"))
        sb_errors, sb_metrics = validate_storyboard(
            storyboard, dossier, target_seconds=args.target_seconds
        )
        errors.extend(sb_errors)
        metrics.update(sb_metrics)

    status = "PASS" if not errors else "FAIL"
    report = {"status": status, "metrics": metrics, "errors": errors}
    print(json.dumps(report, indent=2))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
