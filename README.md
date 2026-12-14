# claude-video-research-skill

**A zero-API-key Claude Code skill for researching, fact-checking, and structuring data for AI video generation, YouTube videos, Shorts/Reels, and programmatic data explainers.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757.svg)](SKILL.md)
[![Zero Paid APIs](https://img.shields.io/badge/Paid%20APIs-None%20Required-22C55E.svg)](#how-it-works)

---

## Why This Exists

Most AI video pipelines hallucinate statistics, invent sources, or lock you into paid third-party databases. **`claude-video-research-skill`** gives Claude Code (and any Agent Skills-compatible AI coding agent) a deterministic, **5-stage data research & anti-hallucination pipeline** before a single frame is rendered:

1. **Multi-Source Ingestion (Zero Paid APIs)** — Pulls YouTube channel RSS feeds & outlier scores (`views / channel_median`), extracts candidate stats from web articles/reports, and analyzes local `.csv` / `.json` datasets.
2. **Anti-Hallucination Fact-Check Gate** — Blocks script generation unless every factual claim is tied to a real `source_url` or `dataset_ref` and passes `scripts/validate_dossier.py`.
3. **Retention-Engineered Scripting** — Generates data-backed hook variants, WPM-timed scripts (`script.md`), and visual pattern interrupts.
4. **Renderer-Ready JSON Exports** — Outputs `research-dossier.json`, `storyboard.json`, and `chart-data.json` designed for **Remotion**, **Manim**, **Kling**, **Veo**, **Runway**, and **ElevenLabs**.

---

## Pipeline Architecture

```mermaid
flowchart LR
    A["Inputs: Topic / URLs / YouTube / CSV"] --> B["Stage 2: Python Ingestion Scripts"]
    B --> C["research-dossier.json + chart-data.json"]
    C --> D{"Stage 3: Anti-Hallucination Gate"}
    D -- "FAIL: Missing Source" --> B
    D -- "PASS" --> E["Stage 4: Hooks + Timed Script + Storyboard"]
    E --> F["Stage 5: Pacing & Citation QA"]
    F --> G["Remotion / Manim / Veo / Kling / NLE"]
```

---

## Quick Start (30 Seconds)

### Option 1: Install as a Claude Code Skill
Clone into your Claude Code skills directory:

```bash
git clone https://github.com/worccoinfo-commits/claude-video-research-skill.git ~/.claude/skills/video-data-research
```

Then prompt Claude Code directly:
> *"Use the video-data-research skill to research `https://example.com/report` and build a 60-second fact-checked script, storyboard, and chart-data.json for Remotion."*

### Option 2: Run the CLI Scripts Standalone (Python 3.10+, Zero Dependencies)

```bash
git clone https://github.com/worccoinfo-commits/claude-video-research-skill.git
cd claude-video-research-skill

# 1. Extract candidate statistics from web articles / reports
python scripts/extract_web_facts.py --urls "https://example.com/report" --out web-facts.json

# 2. Fetch YouTube channel RSS & calculate outlier ratios (auto-uses yt-dlp if installed)
python scripts/fetch_youtube_intel.py --channel-id "UC_x5XG1OV2P6uZZ5FSM9Ttw" --out yt-intel.json

# 3. Convert any CSV or JSON dataset into Remotion/Manim chart-data.json
python scripts/analyze_dataset.py --input examples/sample-data-video/sample-metrics.csv --out chart-data.json

# 4. Run the Anti-Hallucination Fact-Check & Pacing Gate
python scripts/validate_dossier.py \
  --dossier examples/sample-data-video/research-dossier.json \
  --storyboard examples/sample-data-video/storyboard.json \
  --target-seconds 35
```

---

## What's Included

| Path | Purpose |
| :--- | :--- |
| [SKILL.md](SKILL.md) | Main Claude Code skill definition & 5-stage agent instructions |
| [scripts/extract_web_facts.py](scripts/extract_web_facts.py) | Scrapes clean text & quantitative statistics (`%`, `$`, counts) with URL attribution |
| [scripts/fetch_youtube_intel.py](scripts/fetch_youtube_intel.py) | Fetches YouTube RSS / oEmbed / `yt-dlp` metadata & computes outlier multipliers |
| [scripts/analyze_dataset.py](scripts/analyze_dataset.py) | Turns `.csv` / `.json` datasets into summary stats + `chart-data.json` |
| [scripts/validate_dossier.py](scripts/validate_dossier.py) | Enforces source attribution, blocks unverified claims, checks WPM pacing |
| [references/hook-formulas.md](references/hook-formulas.md) | Proven high-retention hook templates & pacing rules |
| [references/output-schemas.md](references/output-schemas.md) | Deterministic JSON schemas for downstream video tools |
| [references/remotion-manim-handoff.md](references/remotion-manim-handoff.md) | Integration guide for Remotion, Manim, Veo, Kling, and ElevenLabs |
| [examples/sample-data-video/](examples/sample-data-video/) | Complete end-to-end sample output (`dossier`, `storyboard`, `script`, `csv`) |

---

## Comparison with Other Claude Video Tools

| Capability | `claude-video-research-skill` | Paid Outlier Skills | Video-Only Wrappers |
| :--- | :---: | :---: | :---: |
| Works with **zero paid API keys** | Yes | No | Partial |
| **Anti-hallucination fact-check gate** (CLI-enforced) | Yes | No | No |
| **CSV / JSON dataset -> chart-data.json** | Yes | No | No |
| **YouTube RSS & outlier ratio analyzer** | Yes | Paid API | No |
| **Remotion / Manim / Veo / Kling** storyboard JSON | Yes | No | Partial |

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

---

## Frequently Asked Questions

**Does this work with Cursor, Codex, or Antigravity as well as Claude Code?**
Yes. `SKILL.md` follows the open Agent Skills specification and the scripts in `scripts/` are pure Python 3 standard library—no vendor lock-in.

**Do I need `yt-dlp` installed?**
No. `fetch_youtube_intel.py` works out of the box using YouTube's public RSS and oEmbed endpoints. If `yt-dlp` is on your `PATH`, it automatically enriches video metadata with duration, tags, and view/like counts.

**How does the Anti-Hallucination Gate prevent made-up stats?**
`validate_dossier.py` fails with a non-zero exit code if any claim lacks an HTTP(S) `source_url` or local `dataset_ref`, if any claim is marked `unverified`, or if `storyboard.json` cites a `fact_id` that does not exist in `research-dossier.json`.

---

## Companion MCP Server

Pair this skill with [**`youtube-outlier-research-mcp`**](https://github.com/worccoinfo-commits/youtube-outlier-research-mcp) (zero-dependency MCP server for Claude Code, Claude Desktop, and Cursor) to discover breakout YouTube outlier videos across niches and hand them directly into this skill's fact-check & storyboard pipeline.

---

## License

MIT — see [LICENSE](LICENSE). Contributions and PRs are welcome!
