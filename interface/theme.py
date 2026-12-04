"""Colors and fonts of the interface. Change the look here."""
from tkinter import font

PAGE, CARD, DARK = "#FAF7EF", "#FFFFFF", "#2A2238"
INK, MUTED, LINE = "#2A2238", "#7A7488", "#DCD8E4"
PURPLE, LAVENDER, LAVENDER_LINE = "#6F45E8", "#E8DEFF", "#BBA9EE"
YELLOW, YELLOW_LINE = "#FFF1A8", "#F2D94E"
RED_FILL, RED_LINE, RED_TEXT, PINK = "#FFB09C", "#D9795F", "#A33A2A", "#FFE7DF"
# one color per memory region (string view)
CANARY_FILL, RETURN_FILL, BEYOND_FILL = "#E0F58A", "#FFB09C", "#D9D4E0"
# the three parts of a float
SIGN_FILL, EXPONENT_FILL, MANTISSA_FILL = "#FFF1A8", "#E0F58A", "#E8DEFF"
GREEN_FILL, GREEN_TEXT = "#E6F6DC", "#35682D"
ON_DARK, ON_DARK_MUTED, DARK_LINE = "#FFFFFF", "#BDB5CC", "#4A4159"
BAD_ON_DARK, GOOD_ON_DARK = "#FFB09C", "#DDF58A"


def _family(wanted):
    installed = set(font.families())
    return next((f for f in wanted if f in installed), wanted[-1])


def load_fonts():
    """Call after the window exists. Returns text(size, bold) and mono(size)."""
    sans = _family(["Inter", "Segoe UI", "Helvetica Neue", "DejaVu Sans", "Helvetica"])
    code = _family(["Roboto Mono", "Consolas", "Menlo", "DejaVu Sans Mono", "Courier"])
    # negative size = pixels, so the layout is the same on every screen
    return (lambda size, bold=False: (sans, -size, "bold" if bold else "normal"),
            lambda size: (code, -size))