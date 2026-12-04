"""Card 02 for matrices: the 3 x 3 table, then what comes after it in memory."""
from . import theme as t

X1, X2 = 52, 540
GAP, HEIGHT = 10, 64
STYLE = {"ok": (t.GREEN_FILL, t.GREEN_TEXT), "warning": ("#FFF1C2", "#7A5200"),
         "overflow": (t.PINK, t.RED_TEXT)}


def draw(app, result, top):
    cols = result.grid.cols
    end = cols * cols

    app.badge(X1, top + 20, "02")
    app.write(104, top + 35, "Code behaviour", 18, t.INK, True, anchor="w")

    fill, color = STYLE[result.status.level]
    y = top + 66
    card = app.box(X1, y, X2, y + 10, r=12, fill=fill)
    bottom = app.write(X1 + 14, y + 12, result.status.title, 14, color, True, width=X2 - X1 - 28)
    bottom = app.write(X1 + 14, bottom + 6, result.status.detail, 13, color, width=X2 - X1 - 28)
    app.resize(card, X1, y, X2, bottom + 12, r=12)
    y = bottom + 24

    width = (X2 - X1 - GAP * (cols - 1)) / cols
    table_end = y + cols * (HEIGHT + GAP)
    for i, cell in enumerate(result.grid.cells):
        x = X1 + cell.col * (width + GAP)
        cy = y + cell.row * (HEIGHT + GAP) + (32 if i >= end else 0)
        if i < end:
            name = f"m[{cell.row}][{cell.col}]"
        else:
            name = "canary" if i == end else f"after +{i - end}"
        if cell.tip == "canary":
            fill = t.CANARY_FILL
        elif cell.tip == "beyond":
            fill = t.BEYOND_FILL
        elif cell.tip == "warning":
            fill = t.SIGN_FILL
        else:
            fill = t.LAVENDER if cell.state != "untouched" else t.PAGE
        changed = cell.state == "overwritten"
        app.box(x, cy, x + width, cy + HEIGHT, r=9, fill=fill, outline=t.INK if changed else t.LINE,
                width=2 if changed else 1, dash=(4, 3) if cell.simulated else None)
        app.write(x + width / 2, cy + 12, name, 11, t.MUTED, anchor="center")
        app.write(x + width / 2, cy + 32, cell.value, 14, t.INK, True, mono=True, anchor="center")
        app.write(x + width / 2, cy + 52, cell.address, 10, t.MUTED, mono=True, anchor="center")

    # the limit of the matrix
    app.canvas.create_line(X1, table_end + 4, X2, table_end + 4, fill=t.RED_TEXT, width=3)
    app.write(X2, table_end + 17, f"end of int m[{cols}][{cols}]", 11, t.RED_TEXT, True, anchor="e")

    y += len(result.grid.row_labels) * (HEIGHT + GAP) + 36
    x = X1
    for color, name in ((t.LAVENDER, "Matrix"), (t.SIGN_FILL, "Wrong column"),
                        (t.CANARY_FILL, "Canary"), (t.BEYOND_FILL, "Beyond")):
        app.box(x, y + 2, x + 11, y + 13, r=3, fill=color, outline=t.MUTED)
        app.write(x + 17, y, name, 11, t.MUTED)
        x += 120
    return app.write(X1, y + 22, result.caption, 11, t.MUTED) + 18