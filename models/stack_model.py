"""Model of the topic: stack of ints (program stack)."""
from __future__ import annotations

import re

from .base import (DATA, OK, OVERFLOW, OVERWRITTEN, UNDERFLOW, UNTOUCHED, Cell, Field, Grid,
                   MapRow, ModelError, Result, Status, TopicModel)

MAX_OPS = 10


def _hex(number: int) -> str:
    return " ".join(f"{b:02X}" for b in (number & 0xFFFFFFFF).to_bytes(4, "little"))


class StackModel(TopicModel):
    name = "stack"
    title = "Stack"
    program = "stack"
    fields = [Field("pushes", "Number of pushes (stack of 5)", "integer", "6"),
              Field("pops", "Number of pops", "integer", "0")]
    lesson = ("push() and pop() never check top. Pushing on a full stack writes past data "
              "(overflow). Popping an empty stack reads before data (underflow): data[-1] is top "
              "itself.")
    ok_text = ("The stack stays between empty and full. A popped value stays in memory, only top "
               "moves. Try 6 pushes, or more pops than pushes.")

    def validate(self, inputs):
        errors = []
        for key, label in (("pushes", "Pushes"), ("pops", "Pops")):
            text = str(inputs[key]).strip()
            if not re.fullmatch(r"\d+", text) or int(text) > MAX_OPS:
                errors.append(f"{label} must be a whole number from 0 to {MAX_OPS}.")
        return errors

    def args(self, inputs):
        return [str(int(inputs["pushes"])), str(int(inputs["pops"]))]

    def build(self, events, inputs):
        info = self.find(events, "INFO", topic="stack")
        where = {n: self.find(events, "ADDR", name=n) for n in ("top", "data", "canary")}
        after = next((e for e in events if "after_push_top" in e.data), None)
        final = next((e for e in events if "final_top" in e.data), None)
        if info is None or after is None or final is None or None in where.values():
            raise ModelError("The stack program printed an incomplete result.")

        cap = int(info.data["capacity"])
        pushes = int(info.data["pushes"])
        values = [int(v) for v in after.data["values"].split(",")]
        top = int(final.data["final_top"])
        top_at = int(where["top"].data["addr"], 16)
        data_at = int(where["data"].data["addr"], 16)
        over = self.find(events, "OVERFLOW")
        under = self.find(events, "UNDERFLOW")

        # low address first: the variable top, then data[0], data[1], ...
        slots = [("top", "top", top, top_at)]
        for i, value in enumerate(values):
            kind = "element" if i < cap else "canary" if i == cap else "beyond"
            name = f"data[{i}]" if i < cap else "canary" if i == cap else f"data[{i}]"
            slots.append((kind, name, value, data_at + 4 * i))

        cells, rows = [], []
        for row, (kind, name, value, address) in enumerate(slots):
            index = row - 1
            pushed = 0 <= index < pushes
            damaged = pushed and index >= cap
            text = str(value)
            if kind == "canary" and not damaged:
                text = f"0x{value & 0xFFFFFFFF:08X}"
            state = OVERWRITTEN if damaged else DATA if pushed else UNTOUCHED
            cells.append(Cell(row=row, col=0, value=text, state=state, tip=kind,
                              address=f"0x...{address & 0xFFFF:04x}"))
            note = ("OVERWRITTEN" if damaged else
                    "popped, still in memory" if pushed and index > top else "")
            start = address - top_at
            rows.append(MapRow(f"{start}–{start + 3}", _hex(value),
                               "Canary" if kind == "canary" else name, note, damaged,
                               address=f"0x{address:x}"))
        # underflow: what each pop on an empty stack read, below data[0]
        reads = {int(e.data["index"]): int(e.data["value"]) for e in events
                 if e.tag == "INFO" and "pop" in e.data and e.data["empty"] == "1"}
        labels = [s[1] for s in slots]
        if -1 in reads:                               # data[-1] is the variable top itself
            cells[0].tip = "top-read"
            rows[0].status = f"UNDERFLOW: read as data[-1] = {reads[-1]}"
        below = []
        for index in sorted((i for i in reads if i < -1), reverse=True):   # -2, -3, ...
            address = data_at + 4 * index
            cells.append(Cell(row=len(labels), col=0, value=str(reads[index]), state=OVERWRITTEN,
                              tip="under", address=f"0x...{address & 0xFFFF:04x}"))
            labels.append(f"data[{index}]")
            start = address - top_at
            below.insert(0, MapRow(f"{start}..{start + 3}", _hex(reads[index]), f"data[{index}]",
                                   "UNDERFLOW: read outside", address=f"0x{address:x}"))
        rows = below + rows                           # the map goes from low to high address
        grid = Grid(cols=1, row_labels=labels, cells=cells)

        notes = []
        if over is not None:
            d = over.data
            notes.append(f"Push #{d['push']} on a full stack wrote data[{d['index']}]: canary "
                         f"changed from {d['old']} to {d['new']}.")
        for e in events:
            if e.tag == "INFO" and "pop" in e.data:
                d = e.data
                outside = "  (empty stack: read outside data)" if d["empty"] == "1" else ""
                notes.append(f"pop #{d['pop']}: read data[{d['index']}] = {d['value']}{outside}")

        done = f"{pushes} pushes, {info.data['pops']} pops, final top = {top}."
        if over is not None:
            title = "Stack overflow" + (" and underflow" if under else "") + " detected."
            status = Status(OVERFLOW, title, done)
        elif under is not None:
            d = under.data
            status = Status(UNDERFLOW, "Stack underflow detected.",
                            f"Pop #{d['pop']} on an empty stack read data[{d['index']}] and got "
                            f"{d['value']}. {done}")
        else:
            status = Status(OK, "No overflow, no underflow.", done)

        return Result(topic=self.name, inputs=inputs, status=status, grid=grid,
                      map_headers=["Offset", "Address", "Content", "Region"], map_rows=rows,
                      explanation=self.lesson if status.level != OK else self.ok_text,
                      notes=notes,
                      caption=f"int top · int data[{cap}] · 4-byte canary",
                      source_note=("Addresses and values come from the real C program. The map "
                                   "shows memory after all the operations."),
                      tip="Always check: is the stack full before push, empty before pop?")