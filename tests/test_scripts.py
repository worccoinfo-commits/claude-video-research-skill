"""Unit tests for claude-video-research-skill scripts."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import analyze_dataset  # noqa: E402
import extract_web_facts  # noqa: E402
import fetch_youtube_intel  # noqa: E402
import validate_dossier  # noqa: E402


class TestExtractWebFacts(unittest.TestCase):
    def test_parse_html_extracts_stats(self) -> None:
        sample_html = """
        <html>
          <head><title>2026 Video AI Report</title></head>
          <body>
            <nav>Skip menu 99%</nav>
            <p>Short-form AI video adoption grew 145% year over year across creator teams.</p>
            <p>Studios spent $4.2 billion on automated post-production tools in 2026.</p>
            <p>No numbers in this sentence at all.</p>
          </body>
        </html>
        """
        result = extract_web_facts.parse_html_content(sample_html, "https://example.com/report")
        self.assertEqual(result["source_title"], "2026 Video AI Report")
        self.assertEqual(len(result["candidate_facts"]), 2)
        self.assertIn("145%", result["candidate_facts"][0]["metrics_detected"])


class TestFetchYouTubeIntel(unittest.TestCase):
    def test_parse_rss_and_outlier_ratio(self) -> None:
        sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns:yt="http://www.youtube.com/xml/schemas/2015"
              xmlns:media="http://search.yahoo.com/mrss/"
              xmlns="http://www.w3.org/2005/Atom">
          <title>Creator Lab</title>
          <entry>
            <yt:videoId>vid1</yt:videoId>
            <title>Normal Video</title>
            <published>2026-01-01T00:00:00Z</published>
            <media:group>
              <media:community>
                <media:statistics views="10000"/>
                <media:starRating count="400"/>
              </media:community>
            </media:group>
          </entry>
          <entry>
            <yt:videoId>vid2</yt:videoId>
            <title>Viral Outlier Video</title>
            <published>2026-01-05T00:00:00Z</published>
            <media:group>
              <media:community>
                <media:statistics views="50000"/>
                <media:starRating count="2500"/>
              </media:community>
            </media:group>
          </entry>
          <entry>
            <yt:videoId>vid3</yt:videoId>
            <title>Another Normal Video</title>
            <published>2026-01-10T00:00:00Z</published>
            <media:group>
              <media:community>
                <media:statistics views="12000"/>
                <media:starRating count="500"/>
              </media:community>
            </media:group>
          </entry>
        </feed>
        """
        videos = fetch_youtube_intel.parse_channel_rss(sample_xml)
        self.assertEqual(len(videos), 3)
        self.assertEqual(videos[0]["video_id"], "vid2")
        self.assertTrue(videos[0]["is_outlier"])
        self.assertGreater(videos[0]["outlier_ratio"], 4.0)


class TestAnalyzeDataset(unittest.TestCase):
    def test_csv_to_chart_data(self) -> None:
        csv_text = "Year,AdoptionPct,RevenueM\n2023,18%,120\n2024,34%,290\n2025,61%,680\n"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "growth.csv"
            p.write_text(csv_text, encoding="utf-8")
            rows = analyze_dataset.load_rows(p)
            result = analyze_dataset.analyze_rows(rows, source_name=p.name)
            self.assertEqual(result["row_count"], 3)
            self.assertEqual(len(result["charts"]), 2)
            self.assertEqual(result["charts"][0]["chart_type"], "line")
            self.assertEqual(result["column_summaries"]["RevenueM"]["max"]["value"], 680.0)


class TestValidateDossier(unittest.TestCase):
    def test_passes_valid_dossier_and_storyboard(self) -> None:
        dossier = {
            "topic": "AI Video",
            "verified_facts": [
                {
                    "id": "F1",
                    "claim": "Adoption rose 61%",
                    "source_url": "https://example.com/study",
                    "confidence": "high",
                }
            ],
        }
        storyboard = {
            "wpm_assumed": 150,
            "scenes": [
                {
                    "scene_id": "S01",
                    "start_sec": 0,
                    "end_sec": 10,
                    "narration": " ".join(["word"] * 25),
                    "fact_ids": ["F1"],
                }
            ],
        }
        self.assertEqual(validate_dossier.validate_dossier(dossier), [])
        sb_errors, metrics = validate_dossier.validate_storyboard(
            storyboard, dossier, target_seconds=10
        )
        self.assertEqual(sb_errors, [])
        self.assertEqual(metrics["verified_facts_cited"], ["F1"])

    def test_catches_missing_source_and_unknown_fact(self) -> None:
        bad_dossier = {
            "verified_facts": [
                {"id": "F1", "claim": "Unsourced claim", "confidence": "unverified"}
            ]
        }
        errors = validate_dossier.validate_dossier(bad_dossier)
        self.assertEqual(len(errors), 2)

        bad_storyboard = {
            "scenes": [
                {
                    "scene_id": "S01",
                    "start_sec": 0,
                    "end_sec": 5,
                    "narration": "Hello world",
                    "fact_ids": ["F99"],
                }
            ]
        }
        sb_errors, _ = validate_dossier.validate_storyboard(bad_storyboard, bad_dossier)
        self.assertTrue(any("F99" in e for e in sb_errors))


if __name__ == "__main__":
    unittest.main()
