"""The CANARRY window. It only talks to engine.api and draws Result objects.

Everything is drawn on one Canvas: rounded cards are easy and the page can scroll.
"""
import tkinter as tk
from tkinter import ttk

from engine.api import list_topics, prepare, run

from . import array_view, list_view, matrix_view, memory_view, stack_view
from . import theme as t

WIDTH = 1160
LEFT, RIGHT = 32, 1128                 # page margins
SPLIT_L, SPLIT_R = 560, 580            # right edge of card 02, left edge of card 03
TOPIC_NAMES = {"string": "String", "integer": "Integer", "float": "Float", "array": "Array", "matrix": "Matrix", "list": "Linked list", "stack": "Stack", "memory": "Memory"}


class ZoomCanvas(tk.Canvas):
    """The page is drawn in fixed units; this canvas multiplies them by self.zoom."""
    zoom = 1.0

    def _create(self, kind, args, kw):
        if len(args) == 1 and isinstance(args[0], (list, tuple)):
            args = args[0]
        if kind in ("text", "window") and kw.get("width"):
            kw["width"] = int(kw["width"] * self.zoom)
        return super()._create(kind, [a * self.zoom for a in args], kw)

    def coords(self, item, *args):
        return super().coords(item, *[a * self.zoom for a in args])

    def bbox(self, item):
        return [v / self.zoom for v in super().bbox(item)]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CANARRY - Buffer Overflow Simulator")
        self.configure(bg=t.PAGE)
        height = min(960, self.winfo_screenheight() - 80)
        self.geometry(f"{min(WIDTH + 16, self.winfo_screenwidth())}x{height}")
        self.maximize()
        text, mono = t.load_fonts()
        self.text = lambda size, bold=False: text(round(size * self.canvas.zoom), bold)
        self.mono = lambda size: mono(round(size * self.canvas.zoom))
        self.manual_zoom = False
        self.result = None

        self.canvas = ZoomCanvas(self, bg=t.PAGE, highlightthickness=0)
        bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        across = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=bar.set, xscrollcommand=across.set)
        bar.pack(side="right", fill="y")
        across.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)
        self._bind_scroll()

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=t.PAGE, background=t.PAGE,
                        bordercolor=t.PAGE, lightcolor=t.PAGE, darkcolor=t.PAGE,
                        arrowcolor=t.INK, padding=4)
        style.map("TCombobox", fieldbackground=[("readonly", t.PAGE)],
                  selectbackground=[("readonly", t.PAGE)],
                  selectforeground=[("readonly", t.INK)])

        self.topics = {topic["name"]: topic for topic in list_topics()}
        self.values = {name: {f["name"]: tk.StringVar(value=f["default"]) for f in topic["fields"]}
                       for name, topic in self.topics.items()}
        self.topic_label = tk.StringVar(value=TOPIC_NAMES["string"])
        self.topic = "string"
        self.widgets = []
        self.bind("<Return>", lambda e: self.run_simulation())

        prepare()                      # compile once; run() reports any error
        for key in ("<Control-plus>", "<Control-equal>", "<Control-KP_Add>"):
            self.bind(key, lambda e: self.set_zoom(self.canvas.zoom + 0.1, manual=True))
        for key in ("<Control-minus>", "<Control-KP_Subtract>"):
            self.bind(key, lambda e: self.set_zoom(self.canvas.zoom - 0.1, manual=True))
        self.bind("<Control-0>", lambda e: self.fit())
        self.canvas.bind("<Configure>", lambda e: None if self.manual_zoom else self.fit())
        self.run_simulation()

    # ---------------------------------------------------------------- size
    def maximize(self):
        try:
            self.attributes("-zoomed", True)        # Linux
        except tk.TclError:
            try:
                self.state("zoomed")                # Windows
            except tk.TclError:
                pass

    def fit(self):
        """Make the page as wide as the window (Ctrl+0)."""
        self.manual_zoom = False
        width = self.canvas.winfo_width()
        if width > 1:
            self.set_zoom(width / WIDTH)

    def set_zoom(self, zoom, manual=False):
        self.manual_zoom = self.manual_zoom or manual
        zoom = round(min(max(zoom, 0.7), 2.5), 2)
        if zoom == self.canvas.zoom:
            return
        self.canvas.zoom = zoom
        self.option_add("*TCombobox*Listbox.font", self.text(15))
        if self.result:
            self.draw(self.result)

    # ---------------------------------------------------------------- helpers
    def _bind_scroll(self):
        def scroll(units):
            if self.canvas.yview() != (0.0, 1.0):
                self.canvas.yview_scroll(units, "units")
        self.bind_all("<MouseWheel>", lambda e: scroll(-3 if e.delta > 0 else 3))
        self.bind_all("<Button-4>", lambda e: scroll(-3))
        self.bind_all("<Button-5>", lambda e: scroll(3))
        self.canvas.configure(yscrollincrement=15)

    def box(self, x1, y1, x2, y2, r=16, fill=t.CARD, outline="", width=1, dash=None, **kw):
        """Rounded rectangle."""
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
               x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.canvas.create_polygon(pts, smooth=True, fill=fill, outline=outline,
                                          width=width, dash=dash, **kw)

    def write(self, x, y, value, size=13, color=t.INK, bold=False, mono=False,
              anchor="nw", width=0):
        """Draw text, return the y of its bottom."""
        item = self.canvas.create_text(
            x, y, text=value, fill=color, anchor=anchor, width=width,
            font=self.mono(size) if mono else self.text(size, bold))
        return self.canvas.bbox(item)[3]

    def badge(self, x, y, number, fill=t.LAVENDER, color=t.PURPLE):
        self.box(x, y, x + 36, y + 30, r=14, fill=fill)
        self.write(x + 18, y + 15, number, 12, color, True, anchor="center")

    # ---------------------------------------------------------------- actions
    def change_topic(self, _event=None):
        label = self.topic_label.get()
        self.topic = next(k for k, v in TOPIC_NAMES.items() if v == label)
        self.run_simulation()

    def run_simulation(self):
        inputs = {name: var.get() for name, var in self.values[self.topic].items()}
        self.result = run(self.topic, inputs)
        self.draw(self.result)

    # ---------------------------------------------------------------- drawing
    def draw(self, result):
        self.canvas.delete("all")
        for widget in self.widgets:
            widget.destroy()
        self.widgets = []

        self.draw_header()
        self.draw_inputs()
        top = 290
        if result.status.level == "error":
            bottom = self.draw_error(result, top)
        else:
            bottom = self.draw_results(result, top)
        z = self.canvas.zoom
        self.canvas.configure(scrollregion=(0, 0, WIDTH * z, (bottom + 24) * z))

    def draw_header(self):
        c = self.canvas
        self.box(32, 30, 80, 78, r=14, fill=t.PURPLE)
        c.create_oval(40, 48, 68, 72, fill="#FFE45C", outline="")     # body
        c.create_oval(52, 38, 72, 58, fill="#FFE45C", outline="")     # head
        c.create_oval(63, 43, 67, 47, fill=t.INK, outline="")         # eye
        c.create_polygon(71, 47, 78, 51, 71, 54, fill="#F5A623")      # beak
        self.write(90, 36, "CANARRY", 22, t.PURPLE, True)
        self.write(90, 62, "A little chirp before things go wrong.", 15, t.MUTED)
        self.write(RIGHT - 28, 54, "Buffer Overflow Simulator", 29, t.INK, True, anchor="e")

    def draw_inputs(self):
        self.box(LEFT, 140, RIGHT, 268, r=20, outline=t.LINE)
        self.badge(52, 158, "01")

        fields = self.topics[self.topic]["fields"]
        # (x, width) of each input box
        if self.topic == "integer":
            places = [(104, 130), (246, 180), (438, 80), (530, 180)]
            type_x, button_x = 722, 910
        elif self.topic == "float":
            places = [(104, 230), (346, 90), (448, 230)]
            type_x, button_x = 700, 890
        elif self.topic == "list":
            places = [(104, 120), (236, 380)]
            type_x, button_x = 632, 820
        elif self.topic == "memory":
            places = [(104, 150), (266, 350)]
            type_x, button_x = 632, 820
        elif self.topic in ("matrix", "stack"):
            places = [(104, 247), (363, 247)]
            type_x, button_x = 632, 820
        else:
            places = [(104, 506)]
            type_x, button_x = 632, 820

        for field, (x, w) in zip(fields, places):
            label = "Enter your data" if self.topic == "string" else field["label"]
            self.write(x, 160, label, 13, t.INK, True)
            self.input_box(x, w, self.values[self.topic][field["name"]], field["choices"])

        self.write(type_x, 160, "Data type", 13, t.INK, True)
        names = [TOPIC_NAMES[k] for k in self.topics]
        self.input_box(type_x, 164, self.topic_label, names, self.change_topic)

        self.box(button_x, 186, RIGHT - 24, 240, r=14, fill=t.PURPLE, tags="run")
        self.canvas.create_text((button_x + RIGHT - 24) / 2, 213, text="Run simulation  →",
                                fill="white", font=self.text(15, True), tags="run")
        self.canvas.tag_bind("run", "<Button-1>", lambda e: self.run_simulation())
        self.canvas.tag_bind("run", "<Enter>", lambda e: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind("run", "<Leave>", lambda e: self.canvas.configure(cursor=""))

    def input_box(self, x, w, variable, choices, on_select=None):
        self.box(x, 186, x + w, 240, r=12, fill=t.PAGE, outline=t.INK)
        if choices:
            widget = ttk.Combobox(self.canvas, textvariable=variable, values=choices,
                                  state="readonly", font=self.text(15))
            if on_select:
                widget.bind("<<ComboboxSelected>>", on_select)
        else:
            widget = tk.Entry(self.canvas, textvariable=variable, bg=t.PAGE, fg=t.INK,
                              relief="flat", highlightthickness=0, insertbackground=t.INK,
                              font=self.text(15))
        self.canvas.create_window(x + 12, 213, window=widget, anchor="w", width=w - 22)
        self.widgets.append(widget)

    def draw_error(self, result, top):
        card = self.box(LEFT, top, RIGHT, top + 10, outline=t.LINE)
        y = self.write(56, top + 24, result.status.title, 17, t.RED_TEXT, True, width=1040)
        for note in result.notes:
            y = self.write(56, y + 10, note, 13, t.INK, width=1040)
        self.resize(card, LEFT, top, RIGHT, y + 24)
        return y + 24

    def resize(self, item, x1, y1, x2, y2, r=20):
        """Change the height of a rounded card once its content is known."""
        self.canvas.coords(item, x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1)

    def draw_results(self, result, top):
        left_card = self.box(LEFT, top, SPLIT_L, top + 10, r=20, outline=t.LINE)
        right_card = self.box(SPLIT_R, top, RIGHT, top + 10, r=20, fill=t.DARK)
        bottom = max(self.draw_behaviour(result, top), self.draw_map(result, top))
        self.resize(left_card, LEFT, top, SPLIT_L, bottom)
        self.resize(right_card, SPLIT_R, top, RIGHT, bottom)

        # explanation, notes, crash
        y = bottom + 20
        if result.crash:
            y = self.banner(y, "CRASH", f"{result.crash.signal}: {result.crash.text} "
                                        f"{result.crash.note}", t.PINK, t.RED_TEXT)
        if result.notes:
            y = self.banner(y, "NOTE", "\n".join(result.notes), t.CARD, t.INK)
        y = self.banner(y, "WHY", result.explanation, t.CARD, t.INK)
        return self.banner(y, "TIP", result.tip, t.LAVENDER, t.INK) - 12

    def banner(self, y, tag, message, fill, color):
        card = self.box(LEFT, y, RIGHT, y + 10, r=12, fill=fill)
        self.write(50, y + 13, tag, 11, t.PURPLE, True)
        end = self.write(112, y + 11, message, 13, color, width=990) + 12
        self.resize(card, LEFT, y, RIGHT, end, r=12)
        return end + 12

    def draw_behaviour(self, result, top):
        if result.topic == "array":
            return array_view.draw(self, result, top)
        if result.topic == "matrix":
            return matrix_view.draw(self, result, top)
        if result.topic == "list":
            return list_view.draw(self, result, top)
        if result.topic == "stack":
            return stack_view.draw(self, result, top)
        if result.topic == "memory":
            return memory_view.draw(self, result, top)
        grid = result.grid
        x1, x2 = 52, SPLIT_L - 20
        self.badge(x1, top + 20, "02")
        self.write(104, top + 35, "Code behaviour", 18, t.INK, True, anchor="w")
        self.box(x2 - 68, top + 22, x2, top + 52, r=14, fill=t.PAGE)
        self.write(x2 - 34, top + 37, f"{len(grid.row_labels)} × {grid.cols}", 12, t.INK, True,
                   anchor="center")

        ok = result.status.level == "ok"
        fill, color = (t.GREEN_FILL, t.GREEN_TEXT) if ok else (t.PINK, t.RED_TEXT)
        y = top + 66
        status_card = self.box(x1, y, x2, y + 10, r=12, fill=fill)
        end = self.write(x1 + 14, y + 12, result.status.title, 14, color, True, width=x2 - x1 - 28)
        end = self.write(x1 + 14, end + 6, result.status.detail, 13, color, width=x2 - x1 - 28)
        self.resize(status_card, x1, y, x2, end + 12, r=12)

        # grid
        y = end + 40
        start = 140
        gap = 8
        w = (x2 - start - gap * (grid.cols - 1)) / grid.cols
        h = 44
        previous = None
        for row, label in enumerate(grid.row_labels):
            if label != previous:
                shown = label
                self.write(x1, y + row * (h + gap) + h / 2, shown, 12, t.MUTED, anchor="w")
            previous = label
        for cell in grid.cells:
            cx = start + cell.col * (w + gap)
            cy = y + cell.row * (h + gap)
            fill, line, ink = self.cell_colors(cell, "beyond" if cell.tip == "beyond" else grid.row_labels[cell.row])
            self.box(cx, cy, cx + w, cy + h, r=9, fill=fill, outline=line,
                     width=3 if cell.emphasis else
                     2 if cell.state == "overwritten" and result.topic != "integer" else 1,
                     dash=(4, 3) if cell.simulated else None)
            self.write(cx + w / 2, cy + h / 2, cell.value, 14, ink, mono=True, anchor="center")
        y += len(grid.row_labels) * (h + gap) + 12

        # legend
        if result.topic == "string":
            legend = [(t.LAVENDER, "Buffer"), (t.CANARY_FILL, "Canary"),
                      (t.RETURN_FILL, "Return address")]
            if "beyond" in grid.row_labels:
                legend.append((t.BEYOND_FILL, "Beyond"))
        elif result.topic == "array":
            legend = [(t.LAVENDER, "Array"), (t.CANARY_FILL, "Canary")]
            if len(grid.row_labels) > grid.row_labels.index("canary") + 1:
                legend.append((t.BEYOND_FILL, "Beyond"))
        elif result.topic == "float":
            legend = [(t.SIGN_FILL, "Sign"), (t.EXPONENT_FILL, "Exponent"),
                      (t.MANTISSA_FILL, "Mantissa")]
        else:
            legend = [(t.LAVENDER, "Your data"), (t.RED_FILL, "Overwritten")]
        lx = x1
        for color, name in legend:
            self.box(lx, y + 2, lx + 11, y + 13, r=3, fill=color, outline=t.MUTED)
            self.write(lx + 17, y, name, 11, t.MUTED)
            lx += 120
        if result.topic == "integer":
            y = self.write(x1, y + 20, "Thick border = sign bit" if result.inputs["type"] == "signed"
                           else "Unsigned: no sign bit", 11, t.MUTED)
        elif result.topic == "float":
            y = self.write(x1, y + 20, "Dark border = overflow", 11, t.MUTED)
        else:
            y = self.write(x1, y + 20, "Dark border = overwritten · dashed = simulated position",
                           11, t.MUTED)
        return self.write(x1, y + 12, result.caption, 11, t.MUTED) + 18

    @staticmethod
    def cell_colors(cell, region):
        """fill, outline, text color of one box."""
        part = cell.tip.split(" ")[0]
        floats = {"sign": t.SIGN_FILL, "exponent": t.EXPONENT_FILL, "mantissa": t.MANTISSA_FILL}
        if part in floats and cell.tip != "sign bit":       # "sign bit" is the integer view
            fill = floats[part]
            return fill, t.INK if cell.state == "overwritten" else fill, t.INK
        regions = {"canary": t.CANARY_FILL, "return addr": t.RETURN_FILL, "beyond": t.BEYOND_FILL}
        if region in regions:                  # the color says where, a dark border says "changed"
            changed = cell.state == "overwritten"
            return regions[region], t.INK if changed else regions[region], t.INK
        if cell.state == "overwritten":        # integers: a wrapped result
            return t.RED_FILL, t.RED_LINE, t.INK
        if cell.state == "data":
            return t.LAVENDER, t.LAVENDER_LINE, t.PURPLE
        return t.PAGE, t.MUTED, t.MUTED

    def draw_map(self, result, top):
        if result.topic == "memory":
            return memory_view.draw_map(self, result, top)
        if result.topic == "list":
            return list_view.draw_map(self, result, top)
        if result.topic in ("array", "matrix", "stack"):
            return array_view.draw_map(self, result, top)
        x1, x2 = SPLIT_R + 24, RIGHT - 24
        self.badge(SPLIT_R + 20, top + 20, "03", fill=t.DARK_LINE, color=t.ON_DARK)
        self.write(SPLIT_R + 72, top + 35, "Memory map", 18, t.ON_DARK, True, anchor="w")
        for i, color in enumerate((t.BAD_ON_DARK, t.GOOD_ON_DARK, t.LAVENDER)):
            self.canvas.create_oval(x2 - 40 + i * 17, top + 32, x2 - 33 + i * 17, top + 39,
                                    fill=color, outline="")

        columns = [x1, x1 + 76, x1 + 290]
        y = top + 78
        for x, header in zip(columns, result.map_headers):
            self.write(x, y, header, 12, t.ON_DARK_MUTED)
        y += 26

        for row in result.map_rows:
            self.canvas.create_line(x1, y, x2, y, fill=t.DARK_LINE)
            y += 18
            value = row.value
            parts = value.split(" ")
            if result.topic == "string":                       # 6 bytes per line
                value = "\n".join(" ".join(parts[i:i + 6]) for i in range(0, len(parts), 6))
            a = self.write(columns[0], y, row.offset, 12, t.ON_DARK, mono=True)
            b = self.write(columns[1], y, value, 12, t.ON_DARK, mono=True, width=200)
            c = self.write(columns[2], y, row.region, 12, t.ON_DARK, width=x2 - columns[2])
            if row.status:
                if row.damaged:
                    color = t.BAD_ON_DARK
                else:
                    color = t.GOOD_ON_DARK if row.status in ("intact", "fits") else t.ON_DARK_MUTED
                c = self.write(columns[2], c + 8, row.status, 11, color, True,
                               width=x2 - columns[2])
            y = max(a, b, c) + 18
        self.canvas.create_line(x1, y, x2, y, fill=t.DARK_LINE)

        y += 28
        heading = "REAL + SIMULATED MEMORY" if result.topic in ("string", "array") else "REAL RESULT"
        y = self.write(x1, y, heading, 10, t.ON_DARK_MUTED, True)
        return self.write(x1, y + 12, result.source_note, 13, t.ON_DARK_MUTED, width=x2 - x1) + 24