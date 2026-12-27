import os

# Contact Sheet Dimensions & Layout Defaults
DEFAULT_CANVAS_WIDTH = 11500
DEFAULT_CANVAS_HEIGHT = 9200
DEFAULT_COLUMNS = 6
DEFAULT_ROWS_PER_SHEET = 6
DEFAULT_FRAME_ASPECT = 1.5  # Standard 3:2 35mm film frame
DEFAULT_ROTATE_PORTRAIT = True
DEFAULT_REBATE_TINT = "auto"  # "auto" | "amber" | "silver"

IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp', '.gif', '.webp', '.dng')

CANVAS_PRESETS = {
    "11500 x 9200 (Archival Master - Default)": (11500, 9200),
    "8000 x 6400 (Standard Large Print)": (8000, 6400),
    "5750 x 4600 (Medium Print)": (5750, 4600),
    "4000 x 3200 (Screen / Web Preview)": (4000, 3200),
    "Custom Dimensions": (11500, 9200)
}

THEMES = {
    "dark": {
        "name": "Classic Darkroom Black",
        "canvas_bg": "#050505",
        "header_title_color": "#ecece8",
        "header_sub_color": "#a8a8a2",
        "header_line_color": "#2b2b28",
        "strip_bg": "#0d0d0c",
        "strip_border_color": "#1e1e1b",
        "sprocket_color": "#d4d1c9",
        "frame_bg": "#040404",
        "frame_border_color": "#1b1b19",
        "caption_color": "#d4d4ce",
        "caption_sub_color": "#8e8e88",
        "rebate_amber": "#d89b42",
        "rebate_silver": "#dcdcd6",
        "footer_color": "#555555"
    },
    "light": {
        "name": "Clean Modern White",
        "canvas_bg": "#f4f3ef",
        "header_title_color": "#141413",
        "header_sub_color": "#4f4e4a",
        "header_line_color": "#d4d2cb",
        "strip_bg": "#111110",
        "strip_border_color": "#242422",
        "sprocket_color": "#f4f3ef",
        "frame_bg": "#060606",
        "frame_border_color": "#242422",
        "caption_color": "#e2e2dc",
        "caption_sub_color": "#9a9a94",
        "rebate_amber": "#dea046",
        "rebate_silver": "#e4e4de",
        "footer_color": "#888888"
    }
}

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080
