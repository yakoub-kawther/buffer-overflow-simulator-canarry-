"""Card 02 for arrays: boxes and memory map for arrays."""
from . import theme as t

X1, X2 = 52, 540                       # inside edges of the card
GAP, HEIGHT = 8, 64


def draw(app, result, top):
    cells = result.grid.cells
    cap = result.grid.cols
    count = int(result.inputs["count"])

    app.badge(X1, top + 20, "02")
    app.write(104, top + 35, "Code behaviour", 18, t.INK, True, anchor="w")

    title, detail = result.status.title, result.status.detail
    fill, color = (t.PINK, t.RED_TEXT) if result.status.level != "ok" else (t.GREEN_FILL, t.GREEN_TEXT)
    y = top + 66
    card = app.box(X1, y, X2, y + 10, r=12, fill=fill)
    end = app.write(X1 + 14, y + 12, title, 14, color, True, width=X2 - X1 - 28)
    end = app.write(X1 + 14, end + 6, detail, 13, color, width=X2 - X1 - 28)
    app.resize(card, X1, y, X2, end + 12, r=12)

    y = end + 24

    # boxes, cap per row: the first row is exactly the array
    width = (X2 - X1 - GAP * (cap - 1)) / cap
    for i, cell in enumerate(cells):
        x = X1 + cell.col * (width + GAP)
        top_of_row = y + cell.row * (HEIGHT + 30) + (22 if cell.row else 0)
        written = i < count
        value = cell.value
        if cell.tip == "canary":
            fill = t.CANARY_FILL
        elif cell.tip == "beyond":
            fill = t.BEYOND_FILL
        else:
            fill = t.LAVENDER if written else t.PAGE
        changed = written and i >= cap
        outline = t.INK if changed else t.LINE
        app.write(x + width / 2, top_of_row + 7,
                  "canary [%d]" % i if cell.tip == "canary" else f"[{i}]",
                  11, t.MUTED, anchor="center")
        app.box(x, top_of_row + 18, x + width, top_of_row + 18 + HEIGHT, r=9, fill=fill,
                outline=outline, width=2 if changed else 1,
                dash=(4, 3) if cell.simulated else None)
        app.write(x + width / 2, top_of_row + 18 + 24, value, 13, t.INK,
                  mono=True, anchor="center")
        app.write(x + width / 2, top_of_row + 18 + 49, cell.address, 10, t.MUTED,
                  mono=True, anchor="center")

    # the limit of the array, between the first and the second row
    line = y + HEIGHT + 30
    app.canvas.create_line(X1, line, X2, line, fill=t.RED_TEXT, width=3)
    app.write(X2, line + 11, f"end of int arr[{cap}]", 11, t.RED_TEXT, True, anchor="e")

    rows = len(result.grid.row_labels)
    y += rows * (HEIGHT + 30) + (22 if rows > 1 else 0) + 6
    x = X1
    for color, name in ((t.LAVENDER, "Array"), (t.CANARY_FILL, "Canary"), (t.BEYOND_FILL, "Beyond")):
        app.box(x, y + 2, x + 11, y + 13, r=3, fill=color, outline=t.MUTED)
        app.write(x + 17, y, name, 11, t.MUTED)
        x += 120
    y = app.write(X1, y + 22, result.caption, 11, t.MUTED)
    return y + 18


def draw_map(app, result, top):
    """Card 03: offset, full address, bytes and region."""
    x1, x2 = 604, 1104

    app.badge(x1 - 4, top + 20, "03", fill=t.DARK_LINE, color=t.ON_DARK)
    app.write(x1 + 48, top + 35, "Memory map", 18, t.ON_DARK, True, anchor="w")
    for i, color in enumerate((t.BAD_ON_DARK, t.GOOD_ON_DARK, t.LAVENDER)):
        app.canvas.create_oval(x2 - 40 + i * 17, top + 32, x2 - 33 + i * 17, top + 39,
                               fill=color, outline="")

    columns = [x1, x1 + 62, x1 + 215, x1 + 330]
    y = top + 78
    for x, header in zip(columns, result.map_headers):
        app.write(x, y, header, 12, t.ON_DARK_MUTED)
    y += 26

    for row in result.map_rows:
        app.canvas.create_line(x1, y, x2, y, fill=t.DARK_LINE)
        y += 12
        app.write(columns[0], y, row.offset, 12, t.ON_DARK, mono=True)
        app.write(columns[1], y, row.address, 12, t.ON_DARK_MUTED, mono=True)
        app.write(columns[2], y, row.value, 12, t.ON_DARK, mono=True)
        color = t.GOOD_ON_DARK if row.region == "Canary" else t.ON_DARK
        bottom = app.write(columns[3], y, row.region, 12, color, row.region == "Canary")
        if row.status:
            bottom = app.write(columns[3], bottom + 4, row.status, 10,
                               t.BAD_ON_DARK if row.damaged else "#FFE08A", True,
                               width=x2 - columns[3])
        y = bottom + 12
    app.canvas.create_line(x1, y, x2, y, fill=t.DARK_LINE)

    y = app.write(x1, y + 24, "REAL + SIMULATED MEMORY", 10, t.ON_DARK_MUTED, True)
    return app.write(x1, y + 12, result.source_note, 13, t.ON_DARK_MUTED, width=x2 - x1) + 24