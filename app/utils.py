import os
import re
import math
import platform
import subprocess
import datetime
from PIL import Image, ImageFont, ImageOps


def get_system_font(font_name: str = "bold", size: int = 40):
    """
    Load a true-type font with support for macOS, Windows, and Linux.
    Falls back gracefully if fonts are missing.
    """
    candidates = []
    current_os = platform.system()

    if current_os == "Darwin":  # macOS
        if font_name in ("bold", "title"):
            candidates = [
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/System/Library/Fonts/Supplemental/Helvetica Bold.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
                "/System/Library/Fonts/SFPro.ttf",
                "/Library/Fonts/Arial Bold.ttf",
                "/System/Library/Fonts/Supplemental/Futura.ttc"
            ]
        elif font_name in ("mono", "mono_bold"):
            candidates = [
                "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
                "/System/Library/Fonts/Supplemental/Courier New.ttf",
                "/System/Library/Fonts/Supplemental/SFMono-Regular.otf",
                "/System/Library/Fonts/Monaco.ttf",
                "/System/Library/Fonts/Supplemental/Andale Mono.ttf"
            ]
        else:  # regular
            candidates = [
                "/System/Library/Fonts/Supplemental/Arial.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
                "/System/Library/Fonts/SFPro.ttf",
                "/Library/Fonts/Arial.ttf"
            ]
    elif current_os == "Windows":  # Windows
        if font_name in ("bold", "title"):
            candidates = [
                "C:/Windows/Fonts/segoeuib.ttf",
                "C:/Windows/Fonts/arialbd.ttf",
                "C:/Windows/Fonts/calibrib.ttf",
                "C:/Windows/Fonts/tahomabd.ttf"
            ]
        elif font_name in ("mono", "mono_bold"):
            candidates = [
                "C:/Windows/Fonts/consolab.ttf",
                "C:/Windows/Fonts/consola.ttf",
                "C:/Windows/Fonts/courbd.ttf",
                "C:/Windows/Fonts/cour.ttf",
                "C:/Windows/Fonts/lucon.ttf"
            ]
        else:  # regular
            candidates = [
                "C:/Windows/Fonts/segoeui.ttf",
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/calibri.ttf",
                "C:/Windows/Fonts/tahoma.ttf"
            ]
    else:  # Linux & other
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
        ]

    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass

    try:
        return ImageFont.load_default()
    except Exception:
        return None


def parse_folder_metadata(folder_path: str):
    """
    Parse date, film stock, and roll info from folder name.
    Supports formats like:
      - isopatrusute_2026-08-20_Kodak-Portra-400
      - isopatrusute_order-50189_2026-08-20_Portra_400
      - 2026-08-20_Kodak_Gold_200
      - MyPhotos_2026-08-20
    """
    if not folder_path:
        return "", "", ""

    folder_name = os.path.basename(os.path.normpath(folder_path))
    date_str = ""
    film_stock = ""

    # Match photoOrganizer format: isopatrusute_(order-..._)?YYYY-MM-DD_Film-Stock
    match = re.match(r'^isopatrusute_(?:order-[^\_]+_)?(\d{4}-\d{2}-\d{2})_(.+)$', folder_name)
    if match:
        date_str = match.group(1)
        film_stock = match.group(2).replace('-', ' ').replace('_', ' ').strip()
    else:
        # Check if date exists anywhere in folder name
        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', folder_name)
        if date_match:
            date_str = date_match.group(1)
        else:
            date_str = datetime.date.today().strftime("%Y-%m-%d")

        # Try to infer film stock from remaining folder name
        clean_name = folder_name.replace(date_str, '').replace('isopatrusute', '').replace('_', ' ').replace('-', ' ').strip()
        if clean_name:
            film_stock = clean_name

    roll_title = f"{film_stock.upper()}" if film_stock else "ANALOG ROLL"
    return roll_title, date_str, film_stock


def load_preview_thumbnail(img_path: str, max_dim: int = 500) -> Image.Image:
    """
    Fast loader that creates a downscaled thumbnail in memory using PIL draft mode
    and EXIF orientation for rapid, lag-free live preview rendering.
    """
    try:
        with Image.open(img_path) as img:
            try:
                # Fast DCT downsampling for JPEGs
                img.draft('RGB', (max_dim, max_dim))
            except Exception:
                pass
            img = ImageOps.exif_transpose(img)
            img.thumbnail((max_dim, max_dim), Image.Resampling.BILINEAR)
            if img.mode != "RGB":
                img = img.convert("RGB")
            return img.copy()
    except Exception:
        return None


_BW_KEYWORDS = (
    "hp5", "fp4", "ilford", "delta", "pan f", "panf", "pan 400", "pan 100",
    "tri-x", "trix", "400tx", "t-max", "tmax", "tmy", "tmx", "p3200", "double-x",
    "doublex", "acros", "fomapan", "foma", "kentmere", "retro", "rollei",
    "apx", "bergger", "ortho", "scala", "streetpan", "washi", "monochrome",
    "black and white", "black & white", "b&w", "b/w", "bw"
)


def resolve_rebate_color(rebate_tint: str, film_stock: str, roll_title: str, theme: dict) -> str:
    """Resolve rebate ink color: warm amber for color rolls, crisp silver for B&W."""
    tint = (rebate_tint or "auto").lower()
    if tint == "silver":
        return theme.get("rebate_silver", "#dcdcd6")
    if tint == "amber":
        return theme.get("rebate_amber", "#d89b42")

    haystack = f" {film_stock} {roll_title} ".lower()
    # Match word-bounded 'bw' / 'b&w' / 'b/w' safely alongside film stock names
    for kw in _BW_KEYWORDS:
        if len(kw) <= 3:
            if re.search(rf'(?<![a-z]){re.escape(kw)}(?![a-z])', haystack):
                return theme.get("rebate_silver", "#dcdcd6")
        elif kw in haystack:
            return theme.get("rebate_silver", "#dcdcd6")
    return theme.get("rebate_amber", "#d89b42")


def determine_auto_grid(num_photos: int) -> tuple:
    """
    Classic 6-frame 35mm strip width:
    - <= 36 photos: 6 columns x 6 rows
    - 37+ photos: keep 6 columns and add exact rows needed on one sheet
    """
    cols = 6
    if num_photos <= 36:
        return cols, 6
    return cols, max(6, math.ceil(num_photos / cols))


def sanitize_filename(name: str) -> str:
    """Strip illegal filesystem characters."""
    return re.sub(r'[<>:"/\\|?*]', '', name).strip()


def reveal_in_file_manager(path: str):
    """Open folder in native OS file manager (Finder / Explorer / Nautilus)."""
    if not os.path.exists(path):
        return False
    
    target_dir = path if os.path.isdir(path) else os.path.dirname(path)
    system_name = platform.system()

    try:
        if system_name == "Darwin":
            subprocess.Popen(["open", target_dir])
        elif system_name == "Windows":
            subprocess.Popen(["explorer", os.path.normpath(target_dir)])
        else:
            subprocess.Popen(["xdg-open", target_dir])
        return True
    except Exception as e:
        print(f"Error revealing in file manager: {e}")
        return False
