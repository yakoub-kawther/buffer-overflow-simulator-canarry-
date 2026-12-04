"""Model of the topic: matrices (program matrix)."""
from __future__ import annotations

import re

from .base import (DATA, OK, OVERFLOW, OVERWRITTEN, UNTOUCHED, WARNING, Cell, Field, Grid,
                   MapRow, ModelError, Result, Status, TopicModel)

MAX_SIDE = 4                              # one row and one column too many at most


def _hex(number: int) -> str:
    return " ".join(f"{b:02X}" for b in number.to_bytes(4, "little"))


class MatrixModel(TopicModel):
    name = "matrix"
    title = "Matrices"
    program = "matrix"
    fields = [Field("rows", "Rows to fill (matrix has 3)", "integer", "4"),
              Field("cols", "Columns to fill (matrix has 3)", "integer", "3")]
    lesson = ("A matrix is one block of memory: m[r][c] is at position r*3+c. C does not check r "
              "or c, so a wrong column lands in the next row, and a position after the last cell "
              "goes outside the matrix.")
    ok_text = "Every index stays inside the 3 x 3 matrix. Try 4 rows or 4 columns."

    def validate(self, inputs):
        errors = []
        for key, label in (("rows", "Rows"), ("cols", "Columns")):
            text = str(inputs[key]).strip()
            if not re.fullmatch(r"\d+", text) or int(text) > MAX_SIDE:
                errors.append(f"{label} must be a whole number from 0 to {MAX_SIDE}.")
        return errors

    def args(self, inputs):
        return [str(int(inputs["rows"])), str(int(inputs["cols"]))]

    def build(self, events, inputs):
        info = self.find(events, "INFO", topic="matrix")
        first = self.find(events, "ADDR", name="m_first")
        canary_ev = self.find(events, "ADDR", name="canary")
        if info is None or first is None or canary_ev is None:
            raise ModelError("The matrix program printed an incomplete result.")
        rows, cols = int(info.data["rows"]), int(info.data["cols"])
        fill_rows, fill_cols = int(info.data["fill_rows"]), int(info.data["fill_cols"])
        size = int(info.data["elem_size"])
        base = int(first.data["addr"], 16)
        end = rows * cols                                  # position of the canary
        over = self.find(events, "OVERFLOW")
        warn = self.find(events, "WARNING")

        # replay the two loops of the C program: position -> list of (r, c, value)
        writes, k = {}, 1
        for r in range(fill_rows):
            for c in range(fill_cols):
                writes.setdefault(r * cols + c, []).append((r, c, k))
                k += 1

        slots = max([end + 1] + [position + 1 for position in writes])
        canary0 = int(canary_ev.data["value"], 16)
        cells, map_rows = [], []
        for i in range(slots):
            history = writes.get(i, [])
            wrong = [f"m[{r}][{c}]" for r, c, _ in history if c >= cols]   # column out of range
            if i == end:
                kind, name = "canary", "Canary"
                number = history[-1][2] if history else canary0   # the last write stays
                value = str(number) if history else f"0x{canary0:08X}"
            else:
                kind = "element" if i < end else "beyond"
                name = f"m[{i // cols}][{i % cols}]" if i < end else f"after +{i - end}"
                number = history[-1][2] if history else 0 if i < end else None
                value = "?" if number is None else str(number)
            if i < end and wrong:
                kind = "warning"
            damaged = i >= end and bool(history)
            state = UNTOUCHED if not history else OVERWRITTEN if damaged or wrong else DATA
            note = ""
            if damaged:
                r, c, _ = history[-1]
                note = f"OVERWRITTEN by m[{r}][{c}]"
            elif wrong:
                replaced = history[-1][1] < cols
                note = f"hit by {wrong[0]}" + (", then replaced" if replaced else "")
            address = base + i * size
            cells.append(Cell(row=i // cols, col=i % cols, value=value, state=state, tip=kind,
                              simulated=i > end, address=f"0x...{address & 0xFFFF:04x}"))
            map_rows.append(MapRow(f"{i * size}–{i * size + size - 1}",
                                   "?? ?? ?? ??" if number is None else _hex(number),
                                   name, note, damaged, address=f"0x{address:x}"))

        rows_drawn = (slots + cols - 1) // cols
        grid = Grid(cols=cols, row_labels=[str(r) for r in range(rows_drawn)], cells=cells)

        asked = f"{fill_rows} x {fill_cols} cells written in a {rows} x {cols} matrix."
        if over is not None:
            status = Status(OVERFLOW, f"Overflow detected: {asked}",
                            f"m[{over.data['row']}][{over.data['col']}] changed the canary from "
                            f"{over.data['old']} to {over.data['new']}.")
        elif warn is not None:
            d = warn.data
            status = Status(WARNING, f"Warning: m[{d['row']}][{d['col']}] does not exist.",
                            f"It wrote in m[{d['lands_row']}][{d['lands_col']}] instead. "
                            "The canary is intact.")
        else:
            status = Status(OK, f"No overflow: {asked}", "The canary is intact.")

        return Result(topic=self.name, inputs=inputs, status=status, grid=grid,
                      map_headers=["Offset", "Address", "Content", "Region"], map_rows=map_rows,
                      explanation=self.lesson if status.level != OK else self.ok_text,
                      caption=f"int m[{rows}][{cols}] · 4-byte canary · one box = one int",
                      source_note=("The first address and the canary come from the real C program. "
                                   "Other addresses are first + 4 x position; cell values are "
                                   "rebuilt by Python."),
                      tip="In C, m[0][3] is the same memory as m[1][0].")