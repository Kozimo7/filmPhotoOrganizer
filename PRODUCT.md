# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Analog film photographers organizing and proofing their own scanned film rolls locally on a desktop computer.

## Product Purpose

A single local web-based desktop utility combining batch archival roll renaming/cataloging with high-resolution contact sheet generation (up to 11500 px wide master sheets with auto-fitted strip height). Success means rapidly turning raw lab or flatbed scan folders into consistently named archival directories and print-ready contact sheets with zero cloud dependency.

## Positioning

Combines two-pass atomic film roll renaming (`isopatrusute_YYYY-MM-DD_Film Stock` folders and `YYYY-MM-DD_Film-Stock_01.ext` files) with automatic handoff into an archival vector-rebate contact sheet renderer in one offline Python + vanilla JS app.

## Operating Context

- Runs locally via `python main.py` (Python HTTP server + Pillow backend, opens in desktop browser).
- Used offline with local scan folders dragged from disk or picked via native folder dialogs.
- Keyboard-driven workflows (`Ctrl+1` / `Ctrl+2` tabs, `Ctrl+Enter` execute, `↑` / `↓` frame preview, `+` / `-` / `0` preview zoom, mouse-wheel zoom and drag-to-pan).

## Capabilities and Constraints

- Preserve all existing functionalities across both tabs:
  - **Organizer:** source/output folder picking and drag-and-drop auto-locate, smart folder-name date/film-stock parsing, live dual-column rename preview, reverse order (`N → 1`), target folder name preview, in-place rename vs. safe copy modes, frame thumbnail preview, async progress tracking, automatic handoff to Contact Sheet.
  - **Contact Sheet:** folder and individual file ingestion, queue reordering (`Up`/`Down`/`A-Z`/`Reverse`/`Remove`), metadata inputs (title, date, film stock, camera/lens, notes), canvas width presets and custom width (height auto-fits strip rows), dark/light output sheet themes, numbering styles (`rebate`, `simple`, `none`), rebate tint (`auto`, `amber`, `silver`), grid cols/rows, render options (rotate portraits off by default, header, numbers, frame borders), paginated live pan/zoom preview, full archival sheet generation (JPEG quality 90, `subsampling=0`).
- Keep global `Clear` button resetting both tabs.
- Offline-first: avoid external CDN dependencies (use system UI sans and monospace stacks).
- Darkroom desk aesthetic: flat matte charcoal panes, 1px hairline dividers, muted film-rebate amber single accent, crisp 2px–3px corner radii, zero decorative glows or emoji icons.

## Product Principles

1. **Images lead, chrome recedes:** give maximum screen area to the file table, selected frame preview, and live contact sheet canvas.
2. **Precision over decoration:** flat hairline panes, crisp tabular numerals, and zero drop-shadow card soup.
3. **Offline reliability:** instant local rendering with native fonts and lightweight vanilla JS.
4. **Concise pro-tool language:** short, direct labels without verbose descriptions or marketing filler.
