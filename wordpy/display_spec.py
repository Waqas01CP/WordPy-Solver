"""
wordpy.display_spec
===================
DisplaySpecification: data class controlling all visual rendering parameters
for the PIL game board, plus a FontLoader that finds and loads available fonts.

The FontLoader resolves fonts in this priority order:
  1. The exact path in display_spec.font_path (if set explicitly)
  2. The font name matched inside assets/fonts/ (project-local fonts)
  3. System font fallback paths
  4. PIL's built-in default font (always works, small/bitmap)

Available bundled fonts (in assets/fonts/):
  - Poppins-Bold          : modern geometric sans-serif
  - Poppins-Regular       : lighter weight
  - DejaVuSans-Bold       : clean sans-serif (similar to Open Sans)
  - DejaVuSerif-Bold      : traditional serif (similar to Times New Roman)
  - Caladea-Bold          : Calibri-compatible serif
  - Carlito-Bold          : Calibri-compatible sans
  - LiberationSans-Bold   : Arial-compatible
  - Lora-Bold             : elegant display serif

Usage
-----
    spec = DisplaySpecification()                    # defaults (Michigan blue/maize)
    spec = DisplaySpecification.dark_mode()          # dark theme preset
    spec = DisplaySpecification(font_name="Lora-Bold", font_size=44)  # custom font
    spec = DisplaySpecification(font_path="/path/to/MyFont.ttf")      # explicit path
"""

import os
from dataclasses import dataclass, field
from typing import Optional

from PIL import ImageFont

# ── Font resolution ─────────────────────────────────────────────────────────

# Directory of this file → project root → assets/fonts
_HERE = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_HERE)
_FONTS_DIR = os.path.join(_PROJECT_ROOT, "assets", "fonts")

# All fonts shipped in assets/fonts/ — add new ones here to make them auto-discoverable
BUNDLED_FONTS: dict[str, str] = {
    "Poppins-Bold":        os.path.join(_FONTS_DIR, "Poppins-Bold.ttf"),
    "Poppins-Regular":     os.path.join(_FONTS_DIR, "Poppins-Regular.ttf"),
    "DejaVuSans-Bold":     os.path.join(_FONTS_DIR, "DejaVuSans-Bold.ttf"),
    "DejaVuSerif-Bold":    os.path.join(_FONTS_DIR, "DejaVuSerif-Bold.ttf"),
    "Caladea-Bold":        os.path.join(_FONTS_DIR, "Caladea-Bold.ttf"),    # Calibri-compatible
    "Carlito-Bold":        os.path.join(_FONTS_DIR, "Carlito-Bold.ttf"),    # Calibri-compatible
    "LiberationSans-Bold": os.path.join(_FONTS_DIR, "LiberationSans-Bold.ttf"),  # Arial-compatible
    "Lora-Bold":           os.path.join(_FONTS_DIR, "Lora-Bold.ttf"),       # elegant serif
}

# Fallback system paths tried in order if bundled fonts are not found
_SYSTEM_FALLBACKS: list[str] = [
    "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf",
    "/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf",
    "/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    # Windows
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
]


def load_font(font_path: Optional[str], font_name: Optional[str], font_size: int) -> ImageFont.FreeTypeFont:
    """
    Resolve and load the best available PIL font.

    Resolution order:
      1. explicit font_path  (overrides everything)
      2. font_name matched in BUNDLED_FONTS dict
      3. any .ttf file found in assets/fonts/ directory
      4. system fallback paths
      5. PIL built-in bitmap default (always succeeds)

    Parameters
    ----------
    font_path : str or None
        Explicit absolute or relative path to a .ttf file.
    font_name : str or None
        Name key from BUNDLED_FONTS, e.g. 'Poppins-Bold'.
    font_size : int
        Point size for the font.

    Returns
    -------
    ImageFont.FreeTypeFont or ImageFont.ImageFont
        A loaded PIL font ready for ImageDraw.Draw.text().
    """
    candidates: list[str] = []

    # 1. Explicit path
    if font_path:
        candidates.append(font_path)

    # 2. Named bundled font
    if font_name and font_name in BUNDLED_FONTS:
        candidates.append(BUNDLED_FONTS[font_name])

    # 3. All bundled fonts (in dict order, so Poppins-Bold is tried first)
    candidates.extend(BUNDLED_FONTS.values())

    # 4. Any .ttf discovered in assets/fonts/ (picks up user-added fonts automatically)
    if os.path.isdir(_FONTS_DIR):
        for fname in sorted(os.listdir(_FONTS_DIR)):
            if fname.lower().endswith(".ttf"):
                candidates.append(os.path.join(_FONTS_DIR, fname))

    # 5. System fallbacks
    candidates.extend(_SYSTEM_FALLBACKS)

    for path in candidates:
        if path and os.path.isfile(path):
            try:
                font = ImageFont.truetype(path, font_size)
                return font
            except Exception:
                continue

    # Final fallback — PIL built-in bitmap font (no size parameter)
    print("[WordPy] Warning: no TrueType font found, falling back to PIL default.")
    return ImageFont.load_default()


def list_available_fonts() -> list[str]:
    """
    Return names of all fonts available in assets/fonts/.

    Useful for choosing a font_name when constructing DisplaySpecification.
    """
    available = []
    if os.path.isdir(_FONTS_DIR):
        for fname in sorted(os.listdir(_FONTS_DIR)):
            if fname.lower().endswith(".ttf"):
                name = os.path.splitext(fname)[0]
                available.append(name)
    return available


# ── DisplaySpecification ────────────────────────────────────────────────────

@dataclass
class DisplaySpecification:
    """
    Controls all visual parameters for the WordPy PIL board renderer.

    This is a dataclass, so all parameters have defaults and can be
    overridden at construction time. The GameEngine and Bot both receive
    a DisplaySpecification so they share the same pixel geometry.

    Parameters
    ----------
    block_width : int
        Width of each letter block in pixels. Default 80.
    block_height : int
        Height of each letter block in pixels. Default 80.
    correct_location_color : str
        Hex color code for a letter in the correct position. Default #00274C.
    incorrect_location_color : str
        Hex color code for a letter in the word but wrong position. Default #FFCB05.
    incorrect_color : str
        Hex color code for a letter not in the word at all. Default #D3D3D3.
    space_between_letters : int
        Pixel gap between letter blocks. Default 5.
    word_color : str
        Background color of the row strip image. Default #FFFFFF.
    font_size : int
        Point size for letters drawn on blocks. Default 48.
    font_name : str or None
        Key from BUNDLED_FONTS, e.g. 'Poppins-Bold'. If None, best available is used.
    font_path : str or None
        Explicit path to any .ttf file. Overrides font_name if both are set.
    text_color : str
        Color of the letter characters drawn on blocks. Default #FFFFFF.

    Theme Presets
    -------------
    DisplaySpecification.michigan()      Classic Michigan blue and maize (default)
    DisplaySpecification.dark_mode()     Dark background with muted colors
    DisplaySpecification.high_contrast() Accessible black background
    DisplaySpecification.neon()          Neon on black for fun
    DisplaySpecification.custom(...)     Build any custom theme

    Examples
    --------
    # Default Michigan colors, auto font
    spec = DisplaySpecification()

    # Dark theme with Lora serif font
    spec = DisplaySpecification.dark_mode()
    spec.font_name = "Lora-Bold"

    # Custom: different colors, specific font
    spec = DisplaySpecification(
        correct_location_color="#1A6B3C",
        incorrect_location_color="#F5A623",
        incorrect_color="#555555",
        word_color="#121212",
        font_name="DejaVuSerif-Bold",
        font_size=44,
    )
    """

    block_width: int = 80
    block_height: int = 80
    correct_location_color: str = "#00274C"      # Michigan blue
    incorrect_location_color: str = "#FFCB05"    # Michigan maize
    incorrect_color: str = "#D3D3D3"             # Light grey
    space_between_letters: int = 5
    word_color: str = "#FFFFFF"                  # White background
    font_size: int = 48
    font_name: Optional[str] = None              # e.g. "Poppins-Bold", "Caladea-Bold"
    font_path: Optional[str] = None              # explicit override path
    text_color: str = "#FFFFFF"                  # White letter text

    def get_font(self) -> ImageFont.FreeTypeFont:
        """Load and return the PIL font configured by this specification."""
        return load_font(self.font_path, self.font_name, self.font_size)

    # ── Theme presets ────────────────────────────────────────────────────

    @classmethod
    def michigan(cls) -> "DisplaySpecification":
        """Classic Michigan blue/maize theme — the original assignment defaults."""
        return cls()

    @classmethod
    def dark_mode(cls) -> "DisplaySpecification":
        """Dark theme: deep grey background, green/gold colors."""
        return cls(
            correct_location_color="#1A6B3C",    # Forest green
            incorrect_location_color="#C9A84C",  # Muted gold
            incorrect_color="#3A3A3A",           # Dark grey
            word_color="#1E1E1E",
            text_color="#FFFFFF",
        )

    @classmethod
    def high_contrast(cls) -> "DisplaySpecification":
        """Accessible high-contrast theme on black background."""
        return cls(
            correct_location_color="#00AA44",
            incorrect_location_color="#DDAA00",
            incorrect_color="#666666",
            word_color="#000000",
            text_color="#FFFFFF",
        )

    @classmethod
    def neon(cls) -> "DisplaySpecification":
        """Neon theme: Matrix-green correct, hot-pink in-word, on black."""
        return cls(
            correct_location_color="#00FF41",
            incorrect_location_color="#FF1493",
            incorrect_color="#222222",
            word_color="#0D0D0D",
            text_color="#FFFFFF",
        )

    def describe(self) -> str:
        """Print a summary of this DisplaySpecification."""
        font_desc = self.font_name or (self.font_path and os.path.basename(self.font_path)) or "auto"
        return (
            f"DisplaySpecification:\n"
            f"  Block size        : {self.block_width} x {self.block_height} px\n"
            f"  Letter spacing    : {self.space_between_letters} px\n"
            f"  Font              : {font_desc} @ {self.font_size}pt\n"
            f"  Correct color     : {self.correct_location_color}\n"
            f"  In-word color     : {self.incorrect_location_color}\n"
            f"  Absent color      : {self.incorrect_color}\n"
            f"  Background        : {self.word_color}\n"
            f"  Text color        : {self.text_color}\n"
        )
