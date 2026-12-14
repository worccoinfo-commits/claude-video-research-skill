#!/usr/bin/env python3
"""Extract clean text and candidate quantitative facts from web URLs.

Zero external dependencies (Python 3 stdlib only). Designed to ground LLM video
research pipelines in verifiable source URLs before script generation.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


USER_AGENT = (
    "Mozilla/5.0 (compatible; ClaudeVideoResearchSkill/1.0; "
    "+https://github.com/worccoinfo-commits/claude-video-research-skill)"
)

STAT_PATTERN = re.compile(
    r"(?:"
    r"\$\s?\d[\d,.]*(?:\s?(?:billion|million|thousand|trillion|B|M|K|T))?"
    r"|\d[\d,.]*\s?%"
    r"|\d[\d,.]*\s?(?:billion|million|thousand|trillion|users|developers|videos|views|hours|days|years|x\b)"
    r")",
    re.IGNORECASE,
)


class ReadableHTMLParser(HTMLParser):
    """Strip scripts/styles and extract title + readable text blocks."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header"}

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l in self.SKIP_TAGS:
            self._skip_depth += 1
        elif tag_l == "title":
            self._in_title = True
        elif tag_l in {"p", "li", "h1", "h2", "h3", "h4", "br", "tr", "div"}:
            self.text_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag_l == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        cleaned = data.strip()
        if not cleaned:
            return
        if self._in_title:
            self.title_parts.append(cleaned)
        else:
            self.text_parts.append(cleaned + " ")


def extract_candidate_facts(text: str, max_facts: int = 25) -> list[dict[str, Any]]:
    """Split text into sentences and return those containing quantitative stats."""
    normalized = re.sub(r"\s+", " ", text).strip()
    sentences = re.split(r"(?<=[.!?])\s+", normalized)
    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()

    for sent in sentences:
        sent = sent.strip()
        if len(sent) < 25 or len(sent) > 350:
            continue
        matches = STAT_PATTERN.findall(sent)
        if not matches:
            continue
        key = sent.lower()
        if key in seen:
            continue
        seen.add(key)
        candidates.append(
            {
                "sentence": sent,
                "metrics_detected": list(dict.fromkeys(m.strip() for m in matches)),
            }
        )
        if len(candidates) >= max_facts:
            break
    return candidates


def parse_html_content(raw_html: str, url: str, max_facts: int = 25) -> dict[str, Any]:
    """Parse HTML string into title, clean excerpt, and candidate facts."""
    parser = ReadableHTMLParser()
    parser.feed(raw_html)
    title = html.unescape(" ".join(parser.title_parts)).strip() or url
    full_text = html.unescape("".join(parser.text_parts))
    full_text = re.sub(r"\n{2,}", "\n", full_text).strip()
    facts = extract_candidate_facts(full_text, max_facts=max_facts)
    return {
        "source_url": url,
        "source_title": title,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "word_count": len(full_text.split()),
        "candidate_facts": facts,
        "text_excerpt": full_text[:3000],
    }


def fetch_url(url: str, timeout: int = 15, max_facts: int = 25) -> dict[str, Any]:
    """Download a web page and extract candidate facts."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            charset = resp.headers.get_content_charset() or "utf-8"
            raw = resp.read().decode(charset, errors="replace")
        return parse_html_content(raw, url=url, max_facts=max_facts)
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return {
            "source_url": url,
            "error": str(exc),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "candidate_facts": [],
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract verifiable statistics and facts from web URLs for video research."
    )
    parser.add_argument("--urls", nargs="+", required=True, help="One or more HTTP(S) URLs to fetch.")
    parser.add_argument("--max-facts", type=int, default=25, help="Max candidate facts per URL.")
    parser.add_argument("--timeout", type=int, default=15, help="HTTP timeout in seconds.")
    parser.add_argument("--out", type=Path, help="Optional output JSON file path.")
    args = parser.parse_args(argv)

    results = [fetch_url(u, timeout=args.timeout, max_facts=args.max_facts) for u in args.urls]
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_count": len(results),
        "sources": results,
    }

    output_str = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output_str, encoding="utf-8")
        print(f"Saved {len(results)} source(s) to {args.out}")
    else:
        print(output_str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
