"""Model of the topic: arrays (program array)."""
from __future__ import annotations

import re

from .base import (DATA, OK, OVERFLOW, OVERWRITTEN, UNTOUCHED, Cell, Field, Grid,
                   MapRow, ModelError, Result, Status, TopicModel)

MAX_COUNT = 10
MAX_BOXES = 30                            # elements drawn


def _bytes_of(number: int) -> bytes:
    return number.to_bytes(4, "little")


def _hex(data) -> str:
    return " ".join(f"{b:02X}" for b in data)


class ArrayModel(TopicModel):
    name = "array"
    title = "Arrays"
    program = "array"
    fields = [Field("count", "Number of elements to write in an array of 5", "integer", "8")]
    lesson = ("C does not check array indexes. Writing arr[5] in an array of 5 elements goes "
              "just after the array: here it changes the canary.")
    ok_text = "Every index stays inside the array. Try writing more than 5 elements."

    def validate(self, inputs):
        text = str(inputs["count"]).strip()
        if not re.fullmatch(r"\d+", text) or int(text) > MAX_COUNT:
            return [f"The number of elements must be a whole number from 0 to {MAX_COUNT}."]
        return []

    def args(self, inputs):
        return [str(int(inputs["count"]))]

    def build(self, events, inputs):
        info = self.find(events, "INFO", topic="array")
        canary_ev = self.find(events, "ADDR", name="canary")
        if info is None or canary_ev is None:
            raise ModelError("The array program printed an incomplete result.")
        cap = int(info.data["capacity"])
        count = int(info.data["count"])
        over = self.find(events, "OVERFLOW")
        canary0 = int(canary_ev.data["value"], 16)

        # real addresses from C: the elements follow each other in memory
        base = int(self.find(events, "ADDR", name="arr_first").data["addr"], 16)
        size = int(info.data["elem_size"])

        def short(address):
            return f"0x...{address & 0xFFFF:04x}"

        # one box per element; box number cap is the canary
        slots = min(max(cap + 1, count), MAX_BOXES)
        cells = []
        for i in range(slots):
            written = i < count
            if i == cap:
                kind = "canary"
                value = str(int(over.data["new"], 16)) if over else f"0x{canary0:08X}"
            else:
                kind = "element" if i < cap else "beyond"
                value = str(i + 1) if written else "0" if i < cap else "?"
            state = UNTOUCHED if not written else DATA if i < cap else OVERWRITTEN
            cells.append(Cell(row=i // cap, col=i % cap, value=value, state=state,
                              simulated=i > cap, tip=kind,
                              address=short(base + i * size)))
        rows_count = (slots + cap - 1) // cap
        grid = Grid(cols=cap, row_labels=[f"{r * cap}" for r in range(rows_count)], cells=cells)

        extra = count - cap
        if over is not None:
            status = Status(OVERFLOW,
                            f"Overflow detected: {count} elements written in an array of {cap}, "
                            f"{extra} too many.",
                            f"Canary changed at arr[{over.data['index']}] from {over.data['old']} "
                            f"to {over.data['new']}.")
        elif count > cap:
            status = Status(OVERFLOW, f"Overflow: {count} elements for an array of {cap}.",
                            "The program stopped before it could report the canary.")
        else:
            status = Status(OK, f"No overflow: {count} of {cap} elements written.",
                            "The canary is intact.")

        # memory map: one row per int, bytes in memory order (lowest first)
        rows = []
        for i in range(len(cells)):
            if i == cap:
                number = int(over.data["new"], 16) if over else canary0
            else:
                number = i + 1 if i < count else 0
            unknown = i > cap and i >= count          # never written, content not known
            damaged = i >= cap and i < count
            rows.append(MapRow(f"{i * size}\u2013{i * size + size - 1}",
                               "?? ?? ?? ??" if unknown else _hex(_bytes_of(number)),
                               "Canary" if i == cap else f"arr[{i}]",
                               "OVERWRITTEN" if damaged else "", damaged,
                               address=f"0x{base + i * size:x}"))

        notes = []
        if over is not None:
            notes.append("This program does not stop at the canary: it reports the change "
                         "and keeps writing.")
        if count > slots:
            notes.append(f"Only the first {slots} elements are drawn ({count - slots} more).")
        return Result(topic=self.name, inputs=inputs, status=status, grid=grid,
                      map_headers=["Offset", "Address", "Content", "Region"], map_rows=rows,
                      explanation=self.lesson if status.level != OK else self.ok_text,
                      notes=notes,
                      caption=f"int arr[{cap}] · 4-byte canary · one box = one int (4 bytes)",
                      source_note=("The first address and the canary come from the real C program. "
                                   "Other addresses are first + 4 x index; element "
                                   "values are rebuilt by Python."),
                      tip="An array of 5 elements ends at index 4, not 5.")