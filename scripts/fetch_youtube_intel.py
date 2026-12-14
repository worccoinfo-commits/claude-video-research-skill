#!/usr/bin/env python3
"""Fetch YouTube channel RSS feeds or video metadata and compute outlier ratios.

Zero required external packages (uses public YouTube RSS & oEmbed endpoints).
Automatically uses `yt-dlp` if installed on PATH for richer metrics (views,
duration, upload date, tags).
"""

from __future__ import annotations

import argparse
import json
import shutil
import statistics
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ATOM_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}


def compute_outlier_scores(videos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Annotate each video with views / median_views outlier multiplier."""
    view_counts = [
        v["views"] for v in videos if isinstance(v.get("views"), (int, float)) and v["views"] > 0
    ]
    if not view_counts:
        return videos

    median_views = statistics.median(view_counts)
    for v in videos:
        views = v.get("views")
        if isinstance(views, (int, float)) and median_views > 0:
            ratio = round(views / median_views, 2)
            v["channel_median_views"] = int(median_views)
            v["outlier_ratio"] = ratio
            v["is_outlier"] = ratio >= 2.0
    videos.sort(key=lambda item: item.get("outlier_ratio", 0), reverse=True)
    return videos


def parse_channel_rss(xml_text: str) -> list[dict[str, Any]]:
    """Parse YouTube channel Atom RSS XML into structured video dicts."""
    root = ET.fromstring(xml_text)
    channel_title = root.findtext("atom:title", default="", namespaces=ATOM_NS)
    videos: list[dict[str, Any]] = []

    for entry in root.findall("atom:entry", ATOM_NS):
        video_id = entry.findtext("yt:videoId", default="", namespaces=ATOM_NS)
        title = entry.findtext("atom:title", default="", namespaces=ATOM_NS)
        published = entry.findtext("atom:published", default="", namespaces=ATOM_NS)
        url = f"https://www.youtube.com/watch?v={video_id}" if video_id else ""

        views: int | None = None
        likes: int | None = None
        group = entry.find("media:group", ATOM_NS)
        if group is not None:
            community = group.find("media:community", ATOM_NS)
            if community is not None:
                stats_el = community.find("media:statistics", ATOM_NS)
                if stats_el is not None and stats_el.attrib.get("views"):
                    views = int(stats_el.attrib["views"])
                rating_el = community.find("media:starRating", ATOM_NS)
                if rating_el is not None and rating_el.attrib.get("count"):
                    likes = int(rating_el.attrib["count"])

        videos.append(
            {
                "video_id": video_id,
                "title": title,
                "channel": channel_title,
                "published": published,
                "url": url,
                "views": views,
                "likes": likes,
            }
        )
    return compute_outlier_scores(videos)


def fetch_channel_rss(channel_id: str, timeout: int = 15) -> list[dict[str, Any]]:
    """Download and parse a YouTube channel's public RSS feed."""
    rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={urllib.parse.quote(channel_id)}"
    req = urllib.request.Request(rss_url, headers={"User-Agent": "ClaudeVideoResearchSkill/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        xml_text = resp.read().decode("utf-8", errors="replace")
    return parse_channel_rss(xml_text)


def fetch_video_metadata(url: str, timeout: int = 20) -> dict[str, Any]:
    """Fetch metadata for a single YouTube video using yt-dlp if available, else oEmbed."""
    if shutil.which("yt-dlp"):
        try:
            proc = subprocess.run(
                ["yt-dlp", "--dump-single-json", "--no-warnings", "--skip-download", url],
                capture_output=True,
                text=True,
                timeout=timeout,
                check=True,
            )
            data = json.loads(proc.stdout)
            return {
                "video_id": data.get("id"),
                "title": data.get("title"),
                "channel": data.get("channel") or data.get("uploader"),
                "published": data.get("upload_date"),
                "url": data.get("webpage_url") or url,
                "duration_seconds": data.get("duration"),
                "views": data.get("view_count"),
                "likes": data.get("like_count"),
                "tags": (data.get("tags") or [])[:15],
                "source_method": "yt-dlp",
            }
        except (subprocess.SubprocessError, json.JSONDecodeError):
            pass

    oembed_url = (
        "https://www.youtube.com/oembed?"
        + urllib.parse.urlencode({"url": url, "format": "json"})
    )
    req = urllib.request.Request(oembed_url, headers={"User-Agent": "ClaudeVideoResearchSkill/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        return {
            "title": data.get("title"),
            "channel": data.get("author_name"),
            "channel_url": data.get("author_url"),
            "url": url,
            "thumbnail_url": data.get("thumbnail_url"),
            "source_method": "oembed",
        }
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return {"url": url, "error": str(exc), "source_method": "failed"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch YouTube channel RSS feeds or video metadata and calculate outlier scores."
    )
    parser.add_argument("--channel-id", help="YouTube channel ID (starts with UC...).")
    parser.add_argument("--urls", nargs="+", help="One or more YouTube video URLs.")
    parser.add_argument("--out", type=Path, help="Optional output JSON file path.")
    args = parser.parse_args(argv)

    if not args.channel_id and not args.urls:
        parser.error("Provide at least one of --channel-id or --urls.")

    videos: list[dict[str, Any]] = []
    if args.channel_id:
        videos.extend(fetch_channel_rss(args.channel_id))
    if args.urls:
        fetched = [fetch_video_metadata(u) for u in args.urls]
        videos.extend(compute_outlier_scores(fetched))

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "video_count": len(videos),
        "outliers_found": sum(1 for v in videos if v.get("is_outlier")),
        "videos": videos,
    }

    output_str = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output_str, encoding="utf-8")
        print(f"Saved {len(videos)} video record(s) to {args.out}")
    else:
        print(output_str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
