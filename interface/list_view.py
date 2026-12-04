"""Cards 02 and 03 for the linked list: the nodes with their pointers, and their bytes."""
from . import theme as t

X1, X2 = 52, 540


def draw(app, result, top):
    app.badge(X1, top + 20, "02")
    app.write(104, top + 35, "Code behaviour", 18, t.INK, True, anchor="w")

    fill, color = ((t.PINK, t.RED_TEXT) if result.status.level != "ok"
                   else (t.GREEN_FILL, t.GREEN_TEXT))
    y = top + 66
    card = app.box(X1, y, X2, y + 10, r=12, fill=fill)
    bottom = app.write(X1 + 14, y + 12, result.status.title, 14, color, True, width=X2 - X1 - 28)
    bottom = app.write(X1 + 14, bottom + 6, result.status.detail, 13, color, width=X2 - X1 - 28)
    app.resize(card, X1, y, X2, bottom + 12, r=12)
    y = bottom + 22

    columns = [(X1, 156, "data[8]"), (X1 + 166, 156, "next"), (X1 + 332, 156, "prev")]
    for row, label in enumerate(result.grid.row_labels):
        app.write(X1, y, label, 12, t.INK, True)
        y += 22
        for cell, (x, width, field) in zip(result.grid.cells[row * 3:row * 3 + 3], columns):
            changed = cell.state == "overwritten"
            fill = t.RED_FILL if changed else t.LAVENDER if cell.state == "data" else t.PAGE
            app.box(x, y, x + width, y + 100, r=10, fill=fill,
                    outline=t.INK if changed else t.LINE, width=2 if changed else 1)
            middle = x + width / 2
            app.write(middle, y + 13, field, 11, t.MUTED, anchor="center")
            app.write(middle, y + 44, cell.value, 12, t.INK, mono=True, anchor="center")
            if cell.tip:
                app.write(middle, y + 70, cell.tip, 11, t.RED_TEXT, True, anchor="center")
            app.write(middle, y + 87, f"at {cell.address}", 10, t.MUTED, mono=True,
                      anchor="center")
        y += 116

    x = X1
    for color, name in ((t.LAVENDER, "Written data"), (t.RED_FILL, "Corrupted")):
        app.box(x, y + 2, x + 11, y + 13, r=3, fill=color, outline=t.MUTED)
        app.write(x + 17, y, name, 11, t.MUTED)
        x += 140
    return app.write(X1, y + 22, result.caption, 11, t.MUTED) + 18


def draw_map(app, result, top):
    x1, x2 = 600, 1108
    app.badge(x1, top + 20, "03", fill=t.DARK_LINE, color=t.ON_DARK)
    app.write(x1 + 52, top + 35, "Memory map", 18, t.ON_DARK, True, anchor="w")

    columns = [x1, x1 + 50, x1 + 170, x1 + 356]
    y = top + 78
    for x, header in zip(columns, result.map_headers):
        app.write(x, y, header, 12, t.ON_DARK_MUTED)
    y += 24

    for index, row in enumerate(result.map_rows):
        if index % 3 == 0:                              # a line between two nodes
            app.canvas.create_line(x1, y, x2, y, fill=t.DARK_LINE)
            y += 10
        color = t.BAD_ON_DARK if row.damaged else t.ON_DARK
        app.write(columns[0], y, row.offset, 11, color, mono=True)
        app.write(columns[1], y, row.address, 11, t.ON_DARK_MUTED, mono=True)
        app.write(columns[2], y, row.value, 11, color, mono=True)
        bottom = app.write(columns[3], y, row.region, 12, color, row.damaged)
        if row.status:
            bottom = app.write(columns[3], bottom + 2, row.status, 10, t.BAD_ON_DARK, True)
        y = bottom + 10
    app.canvas.create_line(x1, y, x2, y, fill=t.DARK_LINE)

    y = app.write(x1, y + 22, "REAL MEMORY", 10, t.ON_DARK_MUTED, True)
    return app.write(x1, y + 12, result.source_note, 13, t.ON_DARK_MUTED, width=x2 - x1) + 24