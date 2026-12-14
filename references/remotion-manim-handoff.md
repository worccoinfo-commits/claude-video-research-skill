# Renderer Handoff Guide (Remotion, Manim, Veo, Kling, ElevenLabs)

Once `validate_dossier.py` passes, feed the generated files directly into your preferred video renderer:

---

## 1. Remotion (React Programmatic Video)
- Import `storyboard.json` and `chart-data.json` as input props (`defaultProps`).
- Map each scene's `start_sec * fps` and `(end_sec - start_sec) * fps` to `<Sequence from={...} durationInFrames={...}>`.
- Render `visual_type === "chart"` scenes with Recharts / D3 / SVG animations driven by `chart-data.json`.
- Render `on_screen_text` as animated kinetic captions.

## 2. Manim (Python Data & Explainer Animations)
- Load `chart-data.json` inside a `Scene.construct(self)` method using Python's `json` module.
- Use `BarChart` or `Axes` with `values = [pt["value"] for pt in chart["series"]]`.
- Sync animation `run_time` to `scene["end_sec"] - scene["start_sec"]` from `storyboard.json`.

## 3. Generative AI Video (Veo, Kling, Runway, Sora)
- Filter `storyboard.json` scenes where `visual_type === "ai_video_prompt"`.
- Send `scene["visual_prompt"]` with `aspect_ratio` (`16:9` or `9:16`) and target clip length (`end_sec - start_sec`).

## 4. Voiceover (ElevenLabs / OpenAI TTS / Kokoro)
- Concatenate `scene["narration"]` per scene (or export per-scene `.mp3` clips for frame-exact alignment).
- Re-sync `start_sec` and `end_sec` to actual TTS audio durations before final FFmpeg/Remotion assembly.
