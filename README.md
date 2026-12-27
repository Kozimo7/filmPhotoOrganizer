# Film Organizer & Archival Contact Sheet Generator

An offline local desktop web utility for analog film photographers and digital archivists. It combines **standardized batch roll organizing & renaming** with **35mm film-strip archival contact sheet generation** using a lightweight Python standard-library server, Pillow, and vanilla HTML/CSS/JavaScript.

---

## Quick Start

Install **Python 3** (on Windows, check **Add Python to PATH**), clone the repository, and double-click the launcher for your OS — it handles everything else in one click (installs Pillow if missing, enables login auto-start, starts the server, and opens `http://127.0.0.1:8080/` in your browser):

- **Windows:** `launchers\windows\Film Photo Organizer.bat`
  - Starts minimized and opens the browser (or just opens the browser if already running). You can also drag a film roll folder onto it.
  - Auto-start is enabled by default via `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Film Photo Organizer.lnk`. To disable it, delete that shortcut (`Win+R` → `shell:startup`).
- **macOS:** `launchers/macos/Film Photo Organizer.command`
  - Runs in the background (logs to `/tmp/film_photo_organizer.log`) and opens the browser. If macOS asks for execute permission, run `chmod +x "launchers/macos/Film Photo Organizer.command"` once.
  - Auto-start is enabled by default via `~/Library/LaunchAgents/com.filmphotoorganizer.app.plist`. To disable it, delete that file.

*(If you move the repository folder, just double-click the launcher once from the new location to update the auto-start path.)*

### Terminal (All Platforms)

```bash
# Windows
pip install -r requirements.txt
python main.py

# macOS / Linux
pip3 install -r requirements.txt
python3 main.py
```

Pass an optional folder path to auto-load it on startup:

```bash
python main.py /path/to/film-roll
```

The server binds locally to `http://127.0.0.1:8080` (falling back to the next open port if busy) and opens your default browser. Press `Ctrl+C` in the terminal to stop.

### Running Tests

```bash
python -m unittest tests/test_app.py -v
python tests/test_server.py
```

---

## Features Overview

### 1. Organizer (Tab 1)
- **Standardized Archival Naming**:
  - Renames photo scans into structured archival filenames: `YYYY-MM-DD_Film-Stock_01.ext` (zero-padded 2-digit index).
  - Standardizes the parent directory name to `isopatrusute_YYYY-MM-DD_Film Stock` (or `isopatrusute_YYYY-MM-DD` when film stock is blank), stripping invalid filesystem characters.
- **Smart Folder Parsing & Auto-Detection**:
  - Extracts roll date (`YYYY-MM-DD`) and film stock from folder names (supports `isopatrusute_YYYY-MM-DD_Film-Stock`, `order-XXXXX_YYYY-MM-DD_Film-Stock`, and `YYYY-MM-DD_Film-Stock`).
- **Instant Local Preview Table**:
  - Side-by-side comparison: **Original** -> **New Name**, computed instantly in the browser (`formatRollPlan`) with zero network round-trips as Date, Film Stock, or Reverse Order change.
- **Reverse Order Toggle (`N → 1`)**:
  - Reverses frame numbering for rolls scanned backwards.
- **Selected Frame Thumbnail Preview**:
  - Click any row (or use `↑` / `↓`) to inspect the frame thumbnail and target filename.
- **Dual Operation Modes**:
  - **In-Place**: Two-pass atomic rename preventing collisions, updating both filenames and the parent folder. Reports partial staging/rename warnings clearly if any file fails.
  - **Safe Copy**: Duplicates and standardizes scans into a target directory while leaving originals untouched.
- **Automatic Workflow Handoff**:
  - Once organized, the roll loads automatically into the **Contact Sheet** tab.

---

### 2. Contact Sheet (Tab 2)
- **Master Canvas Width**:
  - Default **11,500 px** archival master width. Height auto-fits the exact number of 35mm strip rows with zero dead vertical voids.
  - Built-in presets loaded from `/api/config`: `11500 px`, `8000 px`, `5750 px`, `4000 px`, and `Custom` width.
  - Exports master JPEGs at quality **90** with `subsampling=0` (4:4:4) to keep colored rebate text sharp at compact file sizes.
- **35mm Film Strip Rendering**:
  - Tight horizontal strips with 8-per-frame sprocket perforations, subtle DX barcode ticks, repeated film stock labels, and trimmed trailing strips.
  - **Rebate Tint**: `Auto` (warm amber for color stocks, crisp silver for detected B&W stocks), `Amber (Color)`, or `Silver (B&W)`.
  - **Numbering Styles**: `Rebate (▶ 01A)`, `Simple (#01)`, and `None`.
  - **Visual Themes**: **Classic Darkroom Black** and **Clean Modern White**.
  - Optional 90° rotation for portrait frames (off by default), header masthead, frame numbers, and frame borders.
- **Smart Auto-Grid Engine**:
  - `<= 36` photos: Classic 6 columns × 6 rows.
  - `>= 37` photos: Keeps 6 columns and adds the exact number of strip rows needed below on one sheet.
- **Interactive Live Preview Viewport**:
  - Cursor-centered mouse-wheel zoom, click-and-drag panning, double-click zoom-to-fit reset, and multi-sheet pagination (`Prev` / `Next`).
  - Stale out-of-order preview responses are ignored automatically.
- **Queue Management**:
  - EXIF-accurate orientation badges (`Port` / `Land`), reorder (`Move Up` / `Move Down`), sort (`A–Z`), reverse (`Rev`), and remove individual or multi-selected rows.

---

## Core Architecture & Keyboard Shortcuts

- **Single Config Contract (`app/config.py` -> `/api/config`)**: Presets, themes, defaults, and supported image extensions are defined once in `app/config.py`, powering both the Tkinter file picker and the frontend dropdowns/dropzone.
- **Local-Only HTTP Security**: Runs strictly on `127.0.0.1` with no wildcard CORS headers, sanitized folder auto-location, escaped macOS dialog titles, and URL-encoded CLI `?path=` startup queries.
- **Native Folder Auto-Locate Engine**: Drag-and-drop attempts to locate the original local folder (`Downloads`, `Pictures`, `Desktop`, `Documents`, home, working directory, temp, and Windows drives) to work directly in place. Only when auto-locate cannot match the folder does it fall back to staging dropped files in `<OS temp>/fpo_staging`.
- **Global Clear Button**: Resets queues, tables, metadata fields, and preview canvases across both tabs.
- **Progress Tracking & Caching**: Threaded HTTP handler tracks batch progress via `/api/jobs/<id>` (with automatic pruning of finished jobs) and caches preview thumbnails in a thread-safe bounded LRU `ThumbnailCache` keyed by `path` with `mtime_ns` validation.
- **Offline-First Darkroom UI**: Flat matte charcoal panes with system UI sans and monospace stacks — zero external CDN dependencies.

| Shortcut | Action |
| :--- | :--- |
| `Ctrl+1` / `Cmd+1` | Switch to **Organizer** tab |
| `Ctrl+2` / `Cmd+2` | Switch to **Contact Sheet** tab |
| `Ctrl+Enter` / `Cmd+Enter` | Run primary action (Rename/Copy or Generate Sheet) |
| `↑` / `↓` | Step through rows in **Organizer** preview |
| `+` / `-` / `0` | Zoom in, zoom out, or fit **Contact Sheet** preview |
| `Esc` | Close confirmation modal |

---

## Project Structure

```
filmPhotoOrganizer/
├── main.py              # Entry point: port selection, server startup & browser launcher
├── requirements.txt     # Python dependency (Pillow>=10.0.0)
├── PRODUCT.md           # Product context and darkroom UI principles
├── README.md            # Project documentation
├── launchers/
│   ├── macos/
│   │   └── Film Photo Organizer.command  # 1-click launcher + auto-start (macOS)
│   └── windows/
│       └── Film Photo Organizer.bat      # 1-click launcher + auto-start (Windows)
├── app/
│   ├── __init__.py
│   ├── config.py        # Single source for presets, themes, extensions & defaults
│   ├── server.py        # Thin HTTP router, OS dialogs, auto-locate & job tracker
│   ├── utils.py         # Metadata parsing, font loading, thumbnails, rebate color & OS reveal
│   ├── organizer.py     # Folder scanning (EXIF-aware), archival naming, rename & safe copy
│   └── generator.py     # 35mm film-strip renderer, pagination, sheet writer & ThumbnailCache
├── tests/
│   ├── test_app.py      # Unit tests (organizer, EXIF, cache, pagination, generator)
│   └── test_server.py   # Integration tests for all HTTP endpoints
└── static/
    ├── index.html       # Single-page interface (Organizer & Contact Sheet tabs)
    ├── css/
    │   └── style.css    # Darkroom desk styling and responsive layout
    └── js/
        ├── app.js       # Shared UI/API helpers, config hydration, roll planner & drag-drop
        ├── organizer.js # Organizer rename table and frame preview
        └── contact.js   # Contact sheet queue, pan/zoom viewport & sheet generation
```