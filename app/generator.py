import os
import math
import threading
from collections import OrderedDict
from PIL import Image, ImageDraw, ImageOps

from app.config import (
    DEFAULT_CANVAS_WIDTH,
    DEFAULT_COLUMNS,
    DEFAULT_ROWS_PER_SHEET,
    DEFAULT_FRAME_ASPECT,
    DEFAULT_ROTATE_PORTRAIT,
    DEFAULT_REBATE_TINT,
    THEMES
)
from app.utils import get_system_font, load_preview_thumbnail, resolve_rebate_color


class ThumbnailCache:
    """Thread-safe bounded LRU cache keyed by path with mtime_ns validation."""

    def __init__(self, max_items: int = 256):
        self._max_items = max(1, max_items)
        self._lock = threading.Lock()
        self._items = OrderedDict()

    @staticmethod
    def _mtime_ns(path: str):
        try:
            return os.stat(path).st_mtime_ns
        except OSError:
            return None

    def get(self, path: str):
        mtime = self._mtime_ns(path)
        with self._lock:
            entry = self._items.get(path)
            if entry is not None and entry[0] == mtime:
                self._items.move_to_end(path)
                return entry[1].copy()
        return None

    def put(self, path: str, img: Image.Image):
        mtime = self._mtime_ns(path)
        with self._lock:
            self._items[path] = (mtime, img)
            self._items.move_to_end(path)
            while len(self._items) > self._max_items:
                self._items.popitem(last=False)


def paginate_photos(photos: list, cols: int, rows_per_sheet: int, page_index: int = 0) -> dict:
    """Compute sheet pagination slice and clamped page index."""
    safe_cols = max(1, int(cols))
    safe_rows = max(1, int(rows_per_sheet))
    per_sheet = safe_cols * safe_rows
    total_pages = max(1, (len(photos) + per_sheet - 1) // per_sheet) if photos else 1
    clamped = max(0, min(int(page_index), total_pages - 1))
    start = clamped * per_sheet
    return {
        "per_sheet": per_sheet,
        "total_pages": total_pages,
        "page_index": clamped,
        "page_photos": photos[start:start + per_sheet]
    }


class ContactSheetGenerator:
    """
    Assembles authentic 35mm film-strip contact sheets:
    - Tight horizontal strips with 8-per-frame sprocket perforations
    - Subtle DX barcode ticks, repeated film stock labels, and frame numbers
    - Compact two-column archival masthead anchored right above Strip 1
    - Auto-fit canvas height so extra rows (37, 38...) keep full frame resolution
      with zero dead vertical voids
    """

    def __init__(self, config: dict = None):
        self.config = config or {}

    def _draw_dx_ticks(self, draw: ImageDraw.ImageDraw, x_start: int, x_end: int,
                       y_top: int, tick_h: int, color: str, seed_offset: int, scale: float):
        """Draw subtle authentic Kodak/Ilford-style DX barcode ticks along a rebate span."""
        if x_end - x_start < 12 or tick_h < 2:
            return
        # Deterministic rhythmic narrow/wide bar pattern
        pattern = (1, 0, 1, 1, 0, 2, 0, 1, 0, 0, 1, 2, 1, 0, 1, 0, 2, 1, 0, 1, 1, 0)
        unit = max(1, int(round(5 * scale)))
        gap = max(1, int(round(4 * scale)))
        x = x_start
        idx = seed_offset % len(pattern)
        while x + unit < x_end:
            bar_kind = pattern[idx % len(pattern)]
            if bar_kind == 1:
                w = unit
                draw.rectangle([x, y_top, min(x + w, x_end), y_top + tick_h], fill=color)
                x += w + gap
            elif bar_kind == 2:
                w = unit * 2
                draw.rectangle([x, y_top, min(x + w, x_end), y_top + tick_h], fill=color)
                x += w + gap
            else:
                x += unit + gap
            idx += 1

    @staticmethod
    def _fit_frame(img: Image.Image, frame_w: int, frame_h: int,
                   rotate_portrait: bool, resample) -> Image.Image:
        """Rotate portrait scans (optional) and resize to fit inside frame box."""
        if rotate_portrait and img.height > img.width:
            img = img.rotate(90, expand=True)

        img_w, img_h = img.size
        img_aspect = img_w / img_h
        target_aspect = frame_w / frame_h
        if img_aspect > target_aspect:
            fit_w = frame_w
            fit_h = int(frame_w / img_aspect)
        else:
            fit_h = frame_h
            fit_w = int(frame_h * img_aspect)

        thumb = img.resize((max(1, fit_w), max(1, fit_h)), resample=resample)
        if thumb.mode != "RGB":
            thumb = thumb.convert("RGB")
        return thumb

    def save_sheets(self, photos: list, output_dir: str, out_format: str = "JPEG",
                    quality: int = 90, progress_callback=None) -> list:
        """Render and write all contact sheet pages for photos into output_dir."""
        cols = max(1, int(self.config.get("columns", DEFAULT_COLUMNS)))
        rows = max(1, int(self.config.get("rows_per_sheet", DEFAULT_ROWS_PER_SHEET)))
        initial = paginate_photos(photos, cols, rows, 0)
        total_pages = initial["total_pages"]
        per_sheet = initial["per_sheet"]
        total_photos = len(photos)
        ext = "jpg" if out_format == "JPEG" else "png"
        saved_files = []

        for page_idx in range(total_pages):
            page = paginate_photos(photos, cols, rows, page_idx)

            def on_progress(cur, total, filename, _page_idx=page_idx):
                if progress_callback:
                    overall_idx = _page_idx * per_sheet + cur
                    progress_callback(overall_idx, total_photos, filename, _page_idx + 1, total_pages, False)

            sheet_img = self.render_sheet(
                image_paths=page["page_photos"],
                page_index=page_idx,
                is_preview=False,
                progress_callback=on_progress
            )

            filename = f"0contact_sheet.{ext}" if total_pages == 1 else f"0contact_sheet_p{page_idx + 1}.{ext}"
            if progress_callback:
                progress_callback(
                    min(total_photos, (page_idx + 1) * per_sheet),
                    total_photos, filename, page_idx + 1, total_pages, True
                )

            dest_path = os.path.join(output_dir, filename)
            if out_format == "JPEG":
                # subsampling=0 keeps colored rebate text sharp at quality 90
                sheet_img.save(dest_path, format="JPEG", quality=quality, subsampling=0)
            else:
                sheet_img.save(dest_path, format="PNG", optimize=True)
            saved_files.append(dest_path)

        return saved_files

    def render_sheet(self, image_paths: list, page_index: int = 0,
                     progress_callback=None, is_preview: bool = False, preview_scale: float = 0.12,
                     thumbnail_cache: ThumbnailCache = None) -> Image.Image:
        canvas_w = max(800, int(self.config.get("canvas_width", DEFAULT_CANVAS_WIDTH)))
        cols = max(1, int(self.config.get("columns", DEFAULT_COLUMNS)))
        rows_per_sheet = max(1, int(self.config.get("rows_per_sheet", DEFAULT_ROWS_PER_SHEET)))
        theme_key = self.config.get("theme", "dark")
        theme = THEMES.get(theme_key, THEMES["dark"])

        show_header = self.config.get("show_header", True)
        show_captions = self.config.get("show_captions", True)
        show_border = self.config.get("show_frame_border", True)
        rotate_portrait = self.config.get("rotate_portrait", DEFAULT_ROTATE_PORTRAIT)
        numbering_style = self.config.get("numbering_style", "rebate")
        rebate_tint = self.config.get("rebate_tint", DEFAULT_REBATE_TINT)

        roll_title = self.config.get("roll_title", "ANALOG ROLL").strip()
        date_str = self.config.get("date_str", "").strip()
        film_stock = self.config.get("film_stock", "").strip()
        camera_info = self.config.get("camera_info", "").strip()
        notes = self.config.get("notes", "").strip()

        rebate_color = resolve_rebate_color(rebate_tint, film_stock, roll_title, theme)
        stock_label = (film_stock or roll_title or "35MM FILM").upper()

        # Render dimensions scaled cleanly from canvas width
        r_scale = preview_scale if is_preview else 1.0
        render_w = max(400, int(round(canvas_w * r_scale)))
        s = render_w / 11500.0  # normalized master scale

        # Exact row count needed for images on this page (tight: zero blank rows)
        total_images = len(image_paths)
        actual_rows = max(1, math.ceil(total_images / cols)) if total_images > 0 else 1

        # Tight 35mm strip geometry
        margin_x = max(8, int(round(190 * s)))
        margin_top = max(8, int(round(180 * s)))
        margin_bottom = max(8, int(round(180 * s)))
        header_h = max(28, int(round(295 * s))) if show_header else 0
        header_gap = max(8, int(round(120 * s))) if show_header else 0

        frame_gap_x = max(2, int(round(56 * s)))
        strip_pad_x = max(3, int(round(frame_gap_x * 0.85)))

        avail_grid_w = render_w - 2 * margin_x - 2 * strip_pad_x
        total_gap_x = max(0, (cols - 1) * frame_gap_x)
        frame_w = max(24, int((avail_grid_w - total_gap_x) / cols))
        frame_h = max(16, int(round(frame_w / DEFAULT_FRAME_ASPECT)))

        # Authentic 35mm top/bottom film rebate bands (sprockets + text + DX ticks)
        sprocket_band_h = max(5, int(round(frame_h * 0.088)))
        rebate_text_h = max(7, int(round(frame_h * 0.078)))
        edge_pad = max(2, int(round(frame_h * 0.032)))
        inner_pad = max(2, int(round(frame_h * 0.022)))

        top_band_h = edge_pad + sprocket_band_h + inner_pad + (rebate_text_h if show_captions else 0) + inner_pad
        bot_band_h = inner_pad + (rebate_text_h if show_captions else 0) + inner_pad + sprocket_band_h + edge_pad
        strip_h = top_band_h + frame_h + bot_band_h
        strip_gap = max(3, int(round(frame_h * 0.055)))

        # Full row width for centering & header alignment
        full_strip_w = (cols * frame_w) + total_gap_x + (2 * strip_pad_x)
        grid_start_x = (render_w - full_strip_w) // 2
        strips_start_y = margin_top + header_h + header_gap
        render_h = strips_start_y + (actual_rows * strip_h) + max(0, (actual_rows - 1) * strip_gap) + margin_bottom

        canvas = Image.new("RGB", (render_w, render_h), theme["canvas_bg"])
        draw = ImageDraw.Draw(canvas)

        # Fonts scaled proportionally to actual frame/strip size
        title_font_size = max(12, int(round(138 * s)))
        sub_font_size = max(9, int(round(56 * s)))
        meta_font_size = max(8, int(round(52 * s)))
        rebate_font_size = max(6, int(round(rebate_text_h * 0.64)))
        rebate_small_size = max(5, int(round(rebate_text_h * 0.56)))

        font_title = get_system_font("bold", title_font_size)
        font_sub = get_system_font("regular", sub_font_size)
        font_meta = get_system_font("mono", meta_font_size)
        font_rebate = get_system_font("mono_bold", rebate_font_size)
        font_rebate_small = get_system_font("mono_bold", rebate_small_size)

        # 1. Compact Archival Masthead (all roll info on left, lab notes only on right)
        if show_header:
            hx_left = grid_start_x
            hx_right = grid_start_x + full_strip_w
            hy = margin_top

            title_text = roll_title.upper() if roll_title else "CONTACT SHEET"
            draw.text((hx_left, hy), title_text, fill=theme["header_title_color"], font=font_title)

            # Left metadata line: Film stock (accent) + Date + Camera / Lens
            title_bbox = draw.textbbox((hx_left, hy), title_text, font=font_title)
            sub_y = title_bbox[3] + max(3, int(round(18 * s)))
            cursor_x = hx_left
            has_left_meta = False

            if film_stock and film_stock.upper() != title_text:
                stock_upper = film_stock.upper()
                header_stock_color = "#9e6814" if theme_key == "light" and rebate_color == theme["rebate_amber"] else (
                    theme["header_sub_color"] if theme_key == "light" else rebate_color
                )
                draw.text((cursor_x, sub_y), stock_upper, fill=header_stock_color, font=font_sub)
                cursor_x = draw.textbbox((cursor_x, sub_y), stock_upper, font=font_sub)[2]
                has_left_meta = True

            tail_parts = [p for p in (date_str, camera_info) if p]
            if tail_parts:
                tail_text = ("   ·   " if has_left_meta else "") + "   ·   ".join(tail_parts)
                draw.text((cursor_x, sub_y), tail_text, fill=theme["header_sub_color"], font=font_sub)

            # Right side: Lab / Notes only (right-aligned to match title baseline/block)
            if notes:
                nb = draw.textbbox((0, 0), notes, font=font_meta)
                nw = nb[2] - nb[0]
                nh = nb[3] - nb[1]
                note_y = hy + max(2, (title_bbox[3] - hy - nh) // 2)
                draw.text((hx_right - nw, note_y), notes, fill=theme["header_sub_color"], font=font_meta)

            # Hairline rule tightly separating masthead from Strip 1
            line_y = strips_start_y - max(5, int(round(header_gap * 0.45)))
            line_w = max(1, int(round(2 * s)))
            draw.line([(hx_left, line_y), (hx_right, line_y)], fill=theme["header_line_color"], width=line_w)

        # 2. Render Horizontal 35mm Film Strips
        items_per_sheet = cols * rows_per_sheet
        sprocket_radius = max(1, int(round(sprocket_band_h * 0.22)))
        border_w = max(1, int(round(2 * s)))
        dx_tick_h = max(2, int(round(rebate_text_h * 0.36)))

        for r in range(actual_rows):
            row_start_idx = r * cols
            row_images = image_paths[row_start_idx:row_start_idx + cols]
            if not row_images:
                continue

            frames_in_row = len(row_images)
            strip_y1 = strips_start_y + r * (strip_h + strip_gap)
            strip_y2 = strip_y1 + strip_h
            strip_x1 = grid_start_x
            # Cut incomplete trailing strip right after its last frame (like real 35mm film!)
            strip_x2 = strip_x1 + (2 * strip_pad_x) + (frames_in_row * frame_w) + max(0, (frames_in_row - 1) * frame_gap_x)

            # Film strip base
            draw.rectangle([strip_x1, strip_y1, strip_x2, strip_y2], fill=theme["strip_bg"])
            if theme_key == "dark":
                draw.rectangle([strip_x1, strip_y1, strip_x2, strip_y2], outline=theme["strip_border_color"], width=1)

            # Top & Bottom Sprocket Rows (authentic 8 perforations per 35mm frame pitch)
            top_sp_y1 = strip_y1 + edge_pad
            top_sp_y2 = top_sp_y1 + sprocket_band_h
            bot_sp_y2 = strip_y2 - edge_pad
            bot_sp_y1 = bot_sp_y2 - sprocket_band_h

            total_slot_span = frame_w + frame_gap_x
            pitch = total_slot_span / 8.0
            sp_w = max(2, int(round(pitch * 0.48)))
            sp_x_offset = (pitch - sp_w) / 2.0

            total_holes = frames_in_row * 8
            for h_idx in range(total_holes):
                hx1 = int(round(strip_x1 + strip_pad_x - (frame_gap_x / 2.0) + h_idx * pitch + sp_x_offset))
                hx2 = hx1 + sp_w
                if hx1 < strip_x1 + max(1, int(round(8 * s))) or hx2 > strip_x2 - max(1, int(round(8 * s))):
                    continue
                draw.rounded_rectangle([hx1, top_sp_y1, hx2, top_sp_y2], radius=sprocket_radius, fill=theme["sprocket_color"])
                draw.rounded_rectangle([hx1, bot_sp_y1, hx2, bot_sp_y2], radius=sprocket_radius, fill=theme["sprocket_color"])

            # Frame imagery + rebate markings along top & bottom edges
            frame_y1 = strip_y1 + top_band_h
            frame_y2 = frame_y1 + frame_h
            top_text_y = top_sp_y2 + inner_pad
            bot_text_y = frame_y2 + inner_pad

            for c, img_path in enumerate(row_images):
                i = row_start_idx + c
                fx1 = strip_x1 + strip_pad_x + c * (frame_w + frame_gap_x)
                fx2 = fx1 + frame_w

                if progress_callback:
                    progress_callback(i + 1, total_images, os.path.basename(img_path))

                draw.rectangle([fx1, frame_y1, fx2, frame_y2], fill=theme["frame_bg"])

                try:
                    if is_preview:
                        img = thumbnail_cache.get(img_path) if thumbnail_cache is not None else None
                        if img is None:
                            loaded = load_preview_thumbnail(img_path, max_dim=600)
                            if not loaded:
                                raise RuntimeError(f"Could not decode thumbnail for {img_path}")
                            if thumbnail_cache is not None:
                                thumbnail_cache.put(img_path, loaded)
                            img = loaded.copy()
                        thumb = self._fit_frame(img, frame_w, frame_h, rotate_portrait, Image.Resampling.BILINEAR)
                    else:
                        with Image.open(img_path) as orig_img:
                            img = ImageOps.exif_transpose(orig_img)
                            thumb = self._fit_frame(img, frame_w, frame_h, rotate_portrait, Image.Resampling.LANCZOS)

                    px = fx1 + (frame_w - thumb.width) // 2
                    py = frame_y1 + (frame_h - thumb.height) // 2
                    canvas.paste(thumb, (px, py))

                except Exception:
                    err_text = f"Error\n{os.path.basename(img_path)}"
                    draw.rectangle([fx1, frame_y1, fx2, frame_y2], fill="#2a1111" if theme_key == "dark" else "#ffdddd")
                    draw.text((fx1 + 6, frame_y1 + 6), err_text, fill="#ff6666", font=font_rebate_small)

                if show_border:
                    draw.rectangle([fx1, frame_y1, fx2, frame_y2], outline=theme["frame_border_color"], width=border_w)

                # Rebate Edge Markings (Top: frame index + DX ticks | Bottom: arrow + frame + film stock)
                if show_captions and numbering_style != "none":
                    global_num = (page_index * items_per_sheet) + i + 1
                    pad_l = max(2, int(round(frame_w * 0.015)))

                    if numbering_style == "rebate":
                        # Top rebate: frame number aligned left + DX tick bar vertically centered alongside
                        top_num_str = f"{global_num}"
                        tb_top = draw.textbbox((0, 0), top_num_str, font=font_rebate_small)
                        top_th = max(5, tb_top[3] - tb_top[1])
                        top_num_y = top_text_y + max(0, (rebate_text_h - top_th) // 2 - int(round(2 * s)))
                        draw.text((fx1 + pad_l, top_num_y), top_num_str, fill=rebate_color, font=font_rebate_small)

                        dx_x1 = fx1 + pad_l + (tb_top[2] - tb_top[0]) + max(6, int(round(frame_w * 0.05)))
                        dx_x2 = fx2 - max(6, int(round(frame_w * 0.05)))
                        dx_y = top_text_y + max(1, (rebate_text_h - dx_tick_h) // 2)
                        self._draw_dx_ticks(draw, dx_x1, dx_x2, dx_y, dx_tick_h, rebate_color, global_num * 3, s)

                        # Bottom rebate: crisp ▶ 01A left + repeated film stock label right
                        frame_tag = f"{global_num:02d}A"
                        tb_bot = draw.textbbox((0, 0), frame_tag, font=font_rebate)
                        th = max(6, tb_bot[3] - tb_bot[1])
                        arrow_w = max(3, int(round(th * 0.72)))
                        arrow_h = max(4, int(round(th * 0.85)))
                        ax = fx1 + pad_l
                        ay = bot_text_y + max(0, (rebate_text_h - arrow_h) // 2)
                        draw.polygon([
                            (ax, ay),
                            (ax + arrow_w, ay + arrow_h // 2),
                            (ax, ay + arrow_h)
                        ], fill=rebate_color)

                        num_x = ax + arrow_w + max(2, int(round(arrow_w * 0.45)))
                        num_y = bot_text_y + max(0, (rebate_text_h - th) // 2 - int(round(2 * s)))
                        draw.text((num_x, num_y), frame_tag, fill=rebate_color, font=font_rebate)

                        # Film stock label centered/right-aligned on bottom rebate (trimmed if too wide)
                        label_left_limit = num_x + (tb_bot[2] - tb_bot[0]) + max(8, int(round(frame_w * 0.05)))
                        stock_display = stock_label
                        sb = draw.textbbox((0, 0), stock_display, font=font_rebate_small)
                        sw = sb[2] - sb[0]
                        sh = sb[3] - sb[1]
                        if fx2 - pad_l - sw > label_left_limit:
                            sx = fx2 - pad_l - sw
                            sy = bot_text_y + max(0, (rebate_text_h - sh) // 2 - int(round(1 * s)))
                            draw.text((sx, sy), stock_display, fill=rebate_color, font=font_rebate_small)

                    elif numbering_style == "simple":
                        text_str = f"#{global_num:02d}"
                        draw.text((fx1 + pad_l, bot_text_y), text_str, fill=rebate_color, font=font_rebate)

        return canvas
