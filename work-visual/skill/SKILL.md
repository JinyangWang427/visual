---
name: work-visual-panel
description: Build a zero-backend static multi-camera video + real-time synced time-series curve review & annotation panel (HTML5 Canvas + Video) for autonomous driving / robotics / temporal prediction tasks. Use when the user asks to visualize model predictions against ground truth alongside multi-cam videos, compare multiple checkpoints/models, filter by Early FP / In-Window TP / Late FN / Not Recall / SafeFP, or publish a shareable static review portal.
---

# Work-Visual Panel Skill

Build a self-contained, zero-backend static web review portal that pairs multi-camera / BEV `.mp4` videos with an interactive, frame-synced HTML5 Canvas curve panel.

## When to Use

- Reviewing autonomous driving / robotics / temporal event prediction clips (e.g., TTS / TTB / TTC / risk score / decision score).
- Comparing multiple models or checkpoints on the same clips with fixed per-model colors and a bold solid primary curve.
- Filtering clips dynamically by outcome (`Early FP@Total`, `In-Window TP@Total`, `Late FN@Total`, `Not Recall@Total`, `SafeFP`, `SafeTN`) across thresholds (`1.0s`, `0.8s`, `0.6s`, `0.4s`, `0.2s`).
- Doing team case review with local bucketing (`localStorage`) + JSON/CSV export, hosted on any static file server / object storage / GitHub Pages (zero CORS issues via `<script src="...">` catalogs).

## Template Source

The parameterized generator lives in `work-visual/template/build_panel.py` (in the user's `visual` repository, or copied into the target project):

```bash
python3 build_panel.py --config panel_config.json --output out/index.html
```

Running without `--config` generates the built-in 1-case synthetic demo (`index.html`).

## Step-by-Step Workflow

### 1. Prepare Videos (Browser-Compatible H.264)

- Recommended canvas layout: `1600×618` (e.g., 10-cam grid on left + BEV on right), 5 fps (or set `"fps"` and `"video_aspect"` in `panel_config.json`).
- **Always encode with H.264 `yuv420p` + `+faststart`** so every browser can stream and seek accurately:
  ```bash
  ffmpeg -y -i raw.mp4 -c:v libx264 -pix_fmt yuv420p -movflags +faststart -crf 24 -preset fast out.mp4
  ```
- Place videos in `<out_dir>/videos/<video_name>` (or set `"video_url_root"` to a relative/CDN path).

### 2. Export Catalog JS Files (CORS-Free Static Loading)

Never `fetch()` local JSON when the page may be opened from `file://` or object-storage redirects; instead emit `.js` files that assign `window.<GLOBAL_VAR>`:

```js
// catalog_pos.js
window.POS_CATALOG = [
  {
    "clip_id": "clip_001",
    "video_name": "clip_001.mp4",
    "split": "pos",                // "pos" (or "accident") vs "safe"
    "n_frames": 40,
    "frame_indices": [0, 1, 2, ...],
    "gt": {
      "gt_a": [2.0, 1.8, ...],     // selectable in GT dropdown
      "gt_b": [2.0, 1.6, ...]
    },
    "models": {
      "Model-Primary": {
        "pred_tts": [2.0, 1.85, ...],
        "decision": [0.05, 0.12, ...]
      },
      "Model-Compare": {
        "pred_tts": [2.0, 1.95, ...],
        "decision": [0.03, 0.08, ...]
      }
    }
  }
];
```

And emit a ready-videos manifest so partially rendered datasets can hide unfinished clips cleanly:

```js
// ready_videos.js
window.READY_VIDEOS = ["clip_001.mp4"];
```

### 3. Write `panel_config.json`

Key fields:
- `title`, `subtitle`, `metric_name` (e.g., `"TTS"`, `"TTB"`, `"TTC"`), `fps` (e.g., `5.0`), `video_aspect` (e.g., `"1600/618"`).
- `video_url_root`: `"./videos"` or an external base URL.
- `storage_key`, `export_prefix`: unique per portal so reviews don't collide in `localStorage`.
- `catalog_scripts`: list of `.js` files to load before rendering.
- `tabs`: array of `{ "id", "label", "global_var", "is_safe" }`.
- `models`: array of `{ "name", "color" }` — each model keeps its **permanent distinct color**; the selected primary model renders as a **thick solid line**, while overlaid models render as **dashed lines** (never force-recolor primary to red, which causes color collisions).
- `gt_options`: array of `{ "key", "label" }` — only the single selected GT curve is drawn on the canvas.
- `default_primary`, `default_gt`, `default_enabled`, `thresholds`, `reasons`.
- `charts`: optional array of `{ "title", "src" }` for a dedicated summary charts tab (keep each checkpoint step's table/chart cleanly separated).

### 4. Generate `index.html` & Verify

```bash
python3 build_panel.py --config panel_config.json --output out/index.html
```

Verify locally with a quick static server:

```bash
python3 -m http.server 8765 --directory out
```

Checklist before sharing:
1. **Control order**: `主模型 → GT 下拉框 → 叠加曲线` (only same-task models and same-task GTs in one portal; split different tasks into separate portals).
2. **Color consistency**: Primary model uses its own fixed color in bold solid line; switching primary never collides with another model's color.
3. **Single active GT**: Switching the GT dropdown updates both the curve and the outcome buckets (`Early FP / In-Window TP / Late FN / Not Recall`).
4. **Linked Fullscreen Zoom**: Clicking the zoom button enlarges both the video and the synced curve canvas together (`Esc` to exit), and clicking anywhere on the curve seeks the video to that exact frame.
5. **Static Upload Hygiene**: For object storage CLI uploads, upload individual updated files (`index.html`, `*.js`, `*.png`) directly to the target path and use directory sync for `videos/`. Never commit private datasets, internal URLs, or credentials to public/external Git repos.
