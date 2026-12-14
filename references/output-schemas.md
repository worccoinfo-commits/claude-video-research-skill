# Output JSON Schemas

All artifacts produced by `claude-video-research-skill` follow deterministic JSON schemas so downstream tools (Remotion, Manim, ElevenLabs, Kling, Veo, or custom video agents) can consume them directly.

---

## 1. `research-dossier.json`

```json
{
  "topic": "string",
  "slug": "string",
  "generated_at": "ISO-8601 timestamp",
  "target_format": "short | explainer | long_form",
  "target_duration_seconds": 60,
  "verified_facts": [
    {
      "id": "F1",
      "claim": "Concise factual statement",
      "value": "Exact metric or figure (optional)",
      "source_url": "https://... (required unless dataset_ref is set)",
      "dataset_ref": "data.csv#row-12 (optional, for local datasets)",
      "source_title": "Article or report title",
      "published_date": "YYYY-MM-DD",
      "confidence": "high | medium"
    }
  ],
  "hooks": [
    {
      "style": "contrarian_stat | outlier_breakdown | compressed_stakes | visual_proof",
      "text": "Opening line (<= 25 words)",
      "fact_ids": ["F1"]
    }
  ],
  "gaps_or_warnings": [
    "Optional notes on missing data or caveats"
  ]
}
```

---

## 2. `storyboard.json`

```json
{
  "title": "Video title",
  "slug": "string",
  "format": "short | explainer | long_form",
  "aspect_ratio": "9:16 | 16:9",
  "fps": 30,
  "wpm_assumed": 160,
  "scenes": [
    {
      "scene_id": "S01",
      "start_sec": 0,
      "end_sec": 5,
      "beat": "hook | context | evidence | nuance | cta",
      "narration": "Exact voiceover script for this scene.",
      "visual_type": "chart | b_roll | screen_recording | ai_video_prompt | kinetic_text",
      "visual_prompt": "Detailed prompt for Kling/Veo/Runway or visual direction for editor",
      "chart_ref": "Optional chart ID from chart-data.json",
      "on_screen_text": "Short caption or stat callout",
      "fact_ids": ["F1"]
    }
  ]
}
```

---

## 3. `chart-data.json`

```json
{
  "dataset_name": "string",
  "source_file": "string",
  "row_count": 100,
  "charts": [
    {
      "chart_id": "C1",
      "title": "Human-readable chart title",
      "chart_type": "bar | line | area | ranking",
      "x_label": "string",
      "y_label": "string",
      "series": [
        { "label": "2024", "value": 42.5 }
      ],
      "highlight_index": 2,
      "caption": "Key insight shown by this chart"
    }
  ]
}
```
