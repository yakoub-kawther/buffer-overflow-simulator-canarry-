"""Model of the topic: integers, signed and unsigned (program integer)."""
from __future__ import annotations

import re

from .base import (DATA, OK, OVERFLOW, OVERWRITTEN, Cell, Field, Grid,
                   MapRow, ModelError, Result, Status, TopicModel)

COLS = 8                                  # one row = 8 bits
TYPES = ("signed", "unsigned")
MAX_TYPED = 2**63 - 1                    # biggest number the C program can read


class IntegerModel(TopicModel):
    name = "integer"
    title = "Integers (signed / unsigned)"
    program = "integer"
    fields = [
        Field("type", "Type", "choice", "signed", ["signed", "unsigned"]),
        Field("a", "First number", "integer", "2147483647"),
        Field("op", "Operator", "choice", "+", ["+", "-", "x"]),
        Field("b", "Second number", "integer", "1"),
    ]
    lesson = ("An integer has a fixed number of bits. When the result does not fit, it wraps "
              "around: above the maximum it comes back to the minimum (and the opposite). "
              "Nothing crashes, the program just continues with a wrong value.")
    ok_text = "The result fits in 32 bits, so it is stored correctly. Try a bigger number."

    def validate(self, inputs):
        errors = []
        kind = inputs["type"]
        if kind not in TYPES:
            errors.append("Type must be signed or unsigned.")
        if inputs["op"] not in ("+", "-", "x", "*"):
            errors.append("Operator must be +, - or x.")
        for key, label in (("a", "First number"), ("b", "Second number")):
            text = str(inputs[key]).strip()
            if not re.fullmatch(r"-?\d+", text):
                errors.append(f"{label} must be a whole number.")
            elif not -MAX_TYPED - 1 <= int(text) <= MAX_TYPED:
                errors.append(f"{label} is too big even for 64 bits.")
        return errors

    def args(self, inputs):
        return [inputs["type"], str(int(inputs["a"])), inputs["op"], str(int(inputs["b"]))]

    def build(self, events, inputs):
        info = self.find(events, "INFO", topic="integer")
        calc = next((e for e in events if e.tag == "INFO" and "real" in e.data), None)
        over = self.find(events, "OVERFLOW")
        ok = self.find(events, "OK")
        if info is None or calc is None or (over is None and ok is None):
            raise ModelError("The integer program printed an incomplete result.")

        kind = info.data["type"]
        bits = int(info.data["bits"])
        low, high = info.data["min"], info.data["max"]
        real = calc.data["real"]
        overflow = over is not None
        stored = over.data["stored"] if overflow else ok.data["result"]

        pattern = format(int(stored) & ((1 << bits) - 1), f"0{bits}b")
        cells = []
        for i, bit in enumerate(pattern):
            state = OVERWRITTEN if overflow else DATA
            sign = (i == 0 and kind == "signed")
            cells.append(Cell(row=i // COLS, col=i % COLS, value=bit, state=state, emphasis=sign,
                              tip="sign bit" if sign else f"bit {bits - 1 - i}"))
        rows_count = bits // COLS
        labels = [f"bits {bits - 1 - COLS * r}-{bits - COLS * (r + 1)}" for r in range(rows_count)]
        grid = Grid(cols=COLS, row_labels=labels, cells=cells)

        if overflow:
            status = Status(OVERFLOW, f"Overflow detected: expected {real}, returned {stored}.",
                            f"Range of {kind} int is {low} to {high}.")
        else:
            status = Status(OK, f"No overflow: {real} fits in {kind} int.",
                            f"Range is {low} to {high}.")

        notes = [f"{label} {calc.data[key]} does not fit in {kind} int: "
                 f"it was stored as {calc.data['stored_' + key]}."
                 for key, label in (("a", "First number"), ("b", "Second number"))
                 if calc.data[key] != calc.data["stored_" + key]]

        grouped = " ".join(pattern[i:i + COLS] for i in range(0, bits, COLS))
        rows = [
            MapRow("expected", real, "exact math result",
                   f"too big for {bits} bits" if overflow else "fits", overflow),
            MapRow("returned", stored, f"{kind} int, {bits} bits",
                   "WRAPPED AROUND" if overflow else "same as expected", overflow),
            MapRow("range", f"{low} .. {high}", "limits of this type"),
            MapRow("bits", grouped, "bit 31 is the sign bit" if kind == "signed"
                   else "bit 31 is the highest bit"),
        ]
        return Result(topic=self.name, inputs=inputs, status=status, grid=grid,
                      map_headers=["Item", "Value", "Note"], map_rows=rows,
                      explanation=self.lesson if overflow else self.ok_text,
                      notes=notes,
                      caption=f"{bits}-bit {kind} integer \u00b7 one row = 8 bits",
                      source_note="The result comes from the real C program.",
                      tip="An integer overflow does not crash: check the value, not just the program.")