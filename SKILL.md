---
name: video-data-research
description: >
  Research, fact-check, and structure data for AI video generation, YouTube videos,
  short-form reels, and data-driven explainers. Use when the user asks to research a
  video topic, analyze YouTube outliers, extract verified stats from URLs or CSV/JSON
  datasets, prevent script hallucinations, or generate video-ready research dossiers,
  timed scripts, storyboards, and chart data for Remotion, Manim, Kling, Veo, or ElevenLabs.
---

# Video Data Research Skill

Turn any **topic, article URL, YouTube niche, or CSV/JSON dataset** into a **verified, source-attributed research dossier, timed script, storyboard, and chart-data bundle** ready for video generation pipelines (Remotion, Manim, Kling, Veo, Runway, HeyGen, or human-edited YouTube videos).

No paid APIs required. Every factual claim passes an automated **Anti-Hallucination Fact-Check Gate** before a single line of script is written.

---

## When to Trigger This Skill

Activate this workflow whenever the user asks to:
- Research data, statistics, or trends for a YouTube video, Short, Reel, or explainer video
- Turn a blog post, report URL, or CSV/JSON dataset into a video script or storyboard
- Analyze YouTube competitor videos, hooks, titles, or outlier performance
- Fact-check a video script or verify statistics with source citations
- Prepare structured JSON (`storyboard.json`, `chart-data.json`) for programmatic video rendering (Remotion, Manim, Motion Canvas) or generative AI video tools (Veo, Kling, Sora, Runway)

---

## Workflow (5-Stage Pipeline)

### Stage 1 — Scope & Output Target
Confirm (or infer from the prompt):
1. **Format & Target Duration**: YouTube Long-Form (8–12 min), Short/Reel/TikTok (45–60 sec), or Product/Data Explainer (2–3 min).
2. **Input Sources**: Topic keywords, URLs, YouTube channel/video URLs, or local `.csv` / `.json` files.
3. **Target Renderer**: Human/NLE edit, Remotion/Manim data-viz, or AI video generators (Kling/Veo/Runway).

Create a working folder for the project: `./video-research/<slug>/`.

---

### Stage 2 — Multi-Source Data Ingestion
Use the bundled zero-dependency Python scripts in `scripts/` to gather real, grounded source material:

1. **Web Articles / Reports / Blogs**
   ```bash
   python scripts/extract_web_facts.py --urls "https://example.com/report" --out ./video-research/<slug>/web-facts.json
   ```
   Extracts clean text, candidate statistics (percentages, dollar figures, counts, years), and direct quotes with exact source URLs.

2. **YouTube Channel & Outlier Intelligence**
   ```bash
   python scripts/fetch_youtube_intel.py --channel-id "UC..." --out ./video-research/<slug>/youtube-intel.json
   # Or inspect specific video URLs:
   python scripts/fetch_youtube_intel.py --urls "https://www.youtube.com/watch?v=..." --out ./video-research/<slug>/youtube-intel.json
   ```
   Pulls channel RSS feeds or video metadata (auto-enhances with `yt-dlp` if installed) to compute views-vs-median outlier scores, title patterns, and topic angles.

3. **Local CSV / JSON Datasets (Data-Driven Videos)**
   ```bash
   python scripts/analyze_dataset.py --input data.csv --out ./video-research/<slug>/chart-data.json
   ```
   Computes summary statistics, growth rates, top/bottom outliers, and exports chart-ready series for Remotion/Manim/Chart.js.

---

### Stage 3 — Anti-Hallucination Fact-Check Gate (Mandatory)
Before writing any script:
1. Synthesize findings into `research-dossier.json` following the schema in [references/output-schemas.md](references/output-schemas.md).
2. **Hard Rule**: Every claim in `verified_facts` MUST include:
   - `claim`: concise factual statement
   - `value`: exact number/metric if quantitative
   - `source_url` or `dataset_ref`: verifiable origin from Stage 2
   - `confidence`: `"high"` (primary source/dataset), `"medium"` (secondary report), or `"unverified"` (must NOT be stated as fact in the script)
3. Run the automated validator:
   ```bash
   python scripts/validate_dossier.py --dossier ./video-research/<slug>/research-dossier.json
   ```
   Do **not** proceed to Stage 4 until the validator exits with `PASS` (0 unverified claims, 0 missing sources).

---

### Stage 4 — Hook, Retention & Visual Blueprint
Read [references/hook-formulas.md](references/hook-formulas.md) and generate:
1. **3–5 Data-Backed Hook Options** (Curiosity Gap, Contrarian Stat, Visual Proof, Stakes/Timeline).
2. **Timed Script (`script.md`)** paced at ~150 WPM (YouTube long-form) or ~170 WPM (Shorts/Reels), with inline `[FACT-ID]` citations and `[VISUAL: ...]` cues.
3. **Scene-by-Scene Storyboard (`storyboard.json`)** mapping every 5–15 second beat to:
   - `narration` (voiceover text)
   - `visual_type` (`"chart"`, `"b_roll"`, `"screen_recording"`, `"ai_video_prompt"`, `"kinetic_text"`)
   - `visual_prompt` or `chart_ref`
   - `fact_ids` used in that scene

---

### Stage 5 — Final QA & Renderer Handoff
Run the storyboard & pacing validator:
```bash
python scripts/validate_dossier.py \
  --dossier ./video-research/<slug>/research-dossier.json \
  --storyboard ./video-research/<slug>/storyboard.json \
  --target-seconds 60
```
Verify:
- All `fact_ids` referenced in `storyboard.json` exist in `research-dossier.json`.
- Estimated voiceover duration is within +/- 15% of target duration.
- Present a concise summary of deliverables and, if the user wants to render immediately, consult [references/remotion-manim-handoff.md](references/remotion-manim-handoff.md).

---

## Guardrails
- **Never fabricate statistics, quotes, or URLs.** If a number is missing from fetched sources, mark it as `[DATA NEEDED]` and ask the user or fetch an authoritative source.
- **Separate facts from commentary.** Clearly distinguish sourced metrics from editorial interpretation.
- **Keep scenes visually dynamic.** For Shorts/Reels, aim for a visual change every 2–4 seconds; for long-form explainers, every 6–12 seconds.
