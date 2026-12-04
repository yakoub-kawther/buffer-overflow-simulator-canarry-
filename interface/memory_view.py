"""Cards 02 and 03 for memories: rows of 8 bytes, with the limits between areas."""
from . import theme as t

X1, X2 = 52, 540
FILLS = {"block A": t.LAVENDER, "file A": t.LAVENDER, "new file": t.LAVENDER,
         "heap info": t.SIGN_FILL, "block B": t.CANARY_FILL, "file B": t.CANARY_FILL,
         "old photos": t.CANARY_FILL, "free": t.PAGE}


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

    left, gap = 190, 4
    width = (X2 - left - gap * 7) / 8
    previous, areas = None, []
    for row, label in enumerate(result.grid.row_labels):
        cells = result.grid.cells[row * 8:row * 8 + 8]
        area = cells[0].tip
        if area not in areas:
            areas.append(area)
        if previous is not None and area != previous:       # limit between two areas
            app.canvas.create_line(X1, y + 1, X2, y + 1, fill=t.RED_TEXT, width=3)
            y += 8
        previous = area
        app.write(X1, y + 18, label, 12, t.MUTED, anchor="w")
        for cell in cells:
            x = left + cell.col * (width + gap)
            changed = cell.state == "overwritten"
            fill = t.RED_FILL if changed else FILLS[area]
            app.box(x, y, x + width, y + 36, r=7, fill=fill,
                    outline=t.INK if changed else t.LINE, width=2 if changed else 1)
            app.write(x + width / 2, y + 18, cell.value, 12, t.INK, changed, mono=True,
                      anchor="center")
        y += 42

    x = X1
    legend = [(FILLS[a], a) for a in areas] + [(t.RED_FILL, "Corrupted")]
    for color, name in legend:
        app.box(x, y + 8, x + 11, y + 19, r=3, fill=color, outline=t.MUTED)
        app.write(x + 17, y + 6, name, 11, t.MUTED)
        x += 115
    return app.write(X1, y + 30, result.caption, 11, t.MUTED) + 18


def draw_map(app, result, top):
    x1, x2 = 600, 1108
    app.badge(x1, top + 20, "03", fill=t.DARK_LINE, color=t.ON_DARK)
    app.write(x1 + 52, top + 35, "Memory map", 18, t.ON_DARK, True, anchor="w")

    columns = [x1, x1 + 50, x1 + 170, x1 + 356]
    y = top + 78
    for x, header in zip(columns, result.map_headers):
        app.write(x, y, header, 12, t.ON_DARK_MUTED)
    y += 24
    for row in result.map_rows:
        app.canvas.create_line(x1, y, x2, y, fill=t.DARK_LINE)
        y += 10
        color = t.BAD_ON_DARK if row.damaged else t.ON_DARK
        app.write(columns[0], y, row.offset, 11, color, mono=True)
        app.write(columns[1], y, row.address, 11, t.ON_DARK_MUTED, mono=True)
        app.write(columns[2], y, row.value, 11, color, mono=True)
        bottom = app.write(columns[3], y, row.region, 12, color, row.damaged)
        if row.status:
            bottom = app.write(columns[3], bottom + 2, row.status, 10,
                               t.BAD_ON_DARK if row.damaged else t.ON_DARK_MUTED, True)
        y = bottom + 10
    app.canvas.create_line(x1, y, x2, y, fill=t.DARK_LINE)
    y = app.write(x1, y + 22, "SOURCE", 10, t.ON_DARK_MUTED, True)
    return app.write(x1, y + 12, result.source_note, 13, t.ON_DARK_MUTED, width=x2 - x1) + 24
