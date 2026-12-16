# work-visual — Interactive Multi-Cam Video + Synced Curve Review Panel

A lightweight, **zero-backend, CORS-free** static HTML visualization and human-review template designed for autonomous driving safety / risk / time-to-event (TTS / TTB / TTC) evaluation.

## Key Features

- **100% Static & CORS-Free**: Loads catalogs via `<script src="...js">` (works on local `file://`, GitHub Pages, S3/Ceph redirect URLs, or any static file server without CORS issues).
- **Strict Top-Bar Control Flow**: `Primary Model` → `GT Selector` → `Overlay Models` → `Threshold` → `Outcome / Bucket Filters`.
- **Clean Curve Semantics**:
  - Each model keeps a **fixed distinct color** across canvas, legend dots, and frame readout;
  - The **primary model** is rendered as a **thick solid line** (and locked in the overlay bar);
  - **Overlay models** are rendered as **thin dashed lines**;
  - Only the **currently selected GT** is drawn (green solid line) and used for the 3-frame window `[anchor-1, anchor+1]` classification.
- **Linked Fullscreen / Zoom**: Clicking `⛶ 放大全屏（视频+曲线联动）` or double-clicking the video scales **both the multi-camera video and the entire curve canvas + frame readout + step controls together** in fullscreen, with live click-to-seek and HiDPI redraw.
- **Built-in Human Review & Export**: Per-clip decision (`keep / exclude / uncertain / reset`), customizable reason buckets, notes, `localStorage` persistence, and one-click JSON / UTF-8 BOM CSV export.

## Directory Layout

```
work-visual/
├── README.md
├── template/
│   ├── build_panel.py          # Parameterized HTML generator
│   ├── index.html              # Ready-to-open demo (1 synthetic case)
│   ├── demo_catalog.js         # Example catalog schema (1 clip, 40 frames, 2 models, 2 GTs)
│   ├── demo_ready_videos.js    # Ready video list
│   └── videos/
│       └── demo_case_01.mp4    # Synthetic 1600x618 5fps demo clip
└── skill/
    └── SKILL.md                # Reusable agent skill definition
```

## Quick Start

1. Open `template/index.html` directly in any modern browser (or run `python3 -m http.server 8000` in `template/`).
2. To generate a custom panel for your own dataset, edit or pass a JSON config to `template/build_panel.py`:
   ```bash
   python3 template/build_panel.py --config my_panel_config.json --output out/index.html
   ```

## Catalog Schema (`demo_catalog.js`)

```js
window.POS_CATALOG = [
  {
    "number": 1,
    "clip_id": "demo_case_01",
    "split": "accident",           // "accident" or "safe"
    "video_name": "demo_case_01.mp4",
    "n_frames": 40,
    "frame_indices": [5, 6, ..., 44],
    "gt": {
      "gt_a": [2.0, ..., 0.0],     // per-frame GT curve (null if invalid)
      "gt_b": [2.0, ..., 0.0]
    },
    "models": {
      "Model-A": {
        "pred_tts": [2.0, ..., 0.1],
        "decision": [0.02, ..., 0.98]
      },
      "Model-B": {
        "pred_tts": [2.0, ..., 0.2],
        "decision": [0.01, ..., 0.95]
      }
    }
  }
];
```
