"""Card 02 for the stack: drawn as a pile, the highest address on top."""
from . import theme as t

X1, X2 = 52, 540
UNDER, UNDER_FILL = "#B26A00", "#FFE2B0"        # underflow colors
STYLE = {"ok": (t.GREEN_FILL, t.GREEN_TEXT), "underflow": ("#FFF1C2", "#7A5200"),
         "overflow": (t.PINK, t.RED_TEXT)}


def draw(app, result, top):
    app.badge(X1, top + 20, "02")
    app.write(104, top + 35, "Code behaviour", 18, t.INK, True, anchor="w")

    fill, color = STYLE[result.status.level]
    y = top + 66
    card = app.box(X1, y, X2, y + 10, r=12, fill=fill)
    bottom = app.write(X1 + 14, y + 12, result.status.title, 14, color, True, width=X2 - X1 - 28)
    bottom = app.write(X1 + 14, bottom + 6, result.status.detail, 13, color, width=X2 - X1 - 28)
    app.resize(card, X1, y, X2, bottom + 12, r=12)
    y = bottom + 22

    cells = result.grid.cells
    final_top = int(cells[0].value)
    left, right = 150, 420
    under = [i for i, c in enumerate(cells) if c.tip == "under"]
    data_end = under[0] if under else len(cells)
    for row in range(data_end - 1, 0, -1):              # data, highest index first
        cell, index = cells[row], row - 1
        changed = cell.state == "overwritten"
        if cell.tip == "canary":
            fill = t.CANARY_FILL
        elif cell.tip == "beyond":
            fill = t.BEYOND_FILL
        else:
            fill = t.LAVENDER if cell.state == "data" and index <= final_top else t.PAGE
        app.write(X1, y + 20, result.grid.row_labels[row], 12, t.MUTED, anchor="w")
        app.box(left, y, right, y + 40, r=9, fill=fill, outline=t.INK if changed else t.LINE,
                width=2 if changed else 1)
        app.write(left + 100, y + 20, cell.value, 14, t.INK, True, mono=True, anchor="center")
        app.write(right - 12, y + 20, cell.address, 10, t.MUTED, mono=True, anchor="e")
        if index == final_top:
            app.write(right + 12, y + 20, "◀ top", 13, t.PURPLE, True, anchor="w")
        y += 46
        if row == 6:                                    # between the canary and data[4]
            app.canvas.create_line(X1, y + 1, X2, y + 1, fill=t.RED_TEXT, width=3)
            app.write(X2, y - 8, "full", 11, t.RED_TEXT, True, anchor="e")
            y += 8

    # the variable top itself sits just below data[0]
    app.canvas.create_line(X1, y + 1, X2, y + 1, fill=t.RED_TEXT, width=3)
    app.write(X2, y + 11, "empty", 11, t.RED_TEXT, True, anchor="e")
    y += 22
    variable = cells[0]
    app.write(X1, y + 20, "top (data[-1])", 12, t.MUTED, anchor="w")
    read = variable.tip == "top-read"
    app.box(left, y, right, y + 40, r=9, fill=t.SIGN_FILL, outline=UNDER if read else t.LINE,
            width=3 if read else 1)
    app.write(left + 100, y + 20, variable.value, 14, t.INK, True, mono=True, anchor="center")
    app.write(right - 12, y + 20, variable.address, 10, t.MUTED, mono=True, anchor="e")
    if final_top == -1:
        app.write(right + 12, y + 20, "◀ top = -1", 12, t.PURPLE, True, anchor="w")
    elif read:
        app.write(right + 12, y + 20, "underflow read", 11, UNDER, True, anchor="w")
    y += 46

    # underflow: the places below the stack that were read
    for row in under:
        cell = cells[row]
        app.write(X1, y + 20, result.grid.row_labels[row], 12, UNDER, True, anchor="w")
        app.box(left, y, right, y + 40, r=9, fill=UNDER_FILL, outline=UNDER, width=2,
                dash=(4, 3))
        app.write(left + 100, y + 20, cell.value, 13, t.INK, True, mono=True, anchor="center")
        app.write(right - 12, y + 20, cell.address, 10, t.MUTED, mono=True, anchor="e")
        app.write(right + 12, y + 20, "underflow read", 11, UNDER, True, anchor="w")
        y += 46
    if final_top < -1:
        y = app.write(X1, y + 2, f"▼ top is now {final_top}: below the stack", 12,
                      t.PURPLE, True) + 4
    y += 10
    return app.write(X1, y, result.caption, 11, t.MUTED) + 18