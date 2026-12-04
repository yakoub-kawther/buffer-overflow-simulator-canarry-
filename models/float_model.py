"""Model of the topic: floating point numbers (program float_overflow)."""
from __future__ import annotations

import math

from .base import (DATA, OK, OVERFLOW, OVERWRITTEN, Cell, Field, Grid, MapRow,
                   ModelError, Result, Status, TopicModel)

COLS = 8                                  # one row = 8 bits


class FloatModel(TopicModel):
    name = "float"
    title = "Floating point numbers"
    program = "float_overflow"
    fields = [
        Field("a", "First number", "text", "3e38"),
        Field("op", "Operator", "choice", "x", ["+", "-", "x"]),
        Field("b", "Second number", "text", "10"),
    ]
    lesson = ("A float has 32 bits: 1 sign bit, 8 exponent bits and 23 mantissa bits. When a value "
              "is bigger than the largest float, it becomes infinity. Nothing crashes, the program "
              "just continues with 'inf'.")
    ok_text = ("The value is inside the range of a float. A float keeps only about 7 digits, "
               "so the stored value can be rounded.")

    def validate(self, inputs):
        errors = []
        if inputs["op"] not in ("+", "-", "x", "*"):
            errors.append("Operator must be +, - or x.")
        for key, label in (("a", "First number"), ("b", "Second number")):
            try:
                ok = math.isfinite(float(str(inputs[key]).strip()))
            except ValueError:
                ok = False
            if not ok:
                errors.append(f"{label} must be a number, for example 12.5 or 3e38.")
        return errors

    def args(self, inputs):
        # repr() gives the C program a clean number without losing precision
        return [repr(float(inputs["a"])), inputs["op"], repr(float(inputs["b"]))]

    def build(self, events, inputs):
        info = self.find(events, "INFO", topic="float")
        calc = next((e for e in events if e.tag == "INFO" and "result_double" in e.data), None)
        over = self.find(events, "OVERFLOW")
        end = over or self.find(events, "OK")
        if info is None or calc is None or end is None or "bits" not in end.data:
            raise ModelError("The float program printed an incomplete result.")

        overflow = over is not None
        real = calc.data["result_double"]
        limit = info.data["float_max"]
        stored = end.data.get("stored") or end.data["value"]
        pattern = format(int(end.data["bits"], 16), "032b")

        cells = []
        for i, bit in enumerate(pattern):
            number = 31 - i
            part = "sign" if i == 0 else "exponent" if i <= 8 else "mantissa"
            cells.append(Cell(row=i // COLS, col=i % COLS, value=bit,
                              state=OVERWRITTEN if overflow else DATA, tip=f"{part} bit {number}"))
        labels = [f"bits {31 - COLS * r}-{32 - COLS * (r + 1)}" for r in range(4)]
        grid = Grid(cols=COLS, row_labels=labels, cells=cells)

        if not overflow:
            status = Status(OK, f"No overflow: {stored} is stored in the float.",
                            f"The largest float is {limit}.")
        elif over.data["kind"] == "double":
            status = Status(OVERFLOW, "Overflow detected: even the double overflowed.",
                            f"The result is {stored}.")
        else:
            status = Status(OVERFLOW, f"Overflow detected: {real} does not fit in a float.",
                            f"The largest float is {limit}. Stored {stored} instead.")

        rows = [
            MapRow("real", real, "computed in double (64 bits)",
                   "too big for a float" if overflow else "fits", overflow),
            MapRow("stored", stored, "float, 32 bits",
                   "BECAME INFINITY" if overflow else "rounded to float", overflow),
            MapRow("range", f"-{limit} .. {limit}", "limits of a float"),
            MapRow("sign", pattern[0], "bit 31"),
            MapRow("exponent", pattern[1:9], "bits 30-23", "all ones" if overflow else "", overflow),
            MapRow("mantissa", pattern[9:], "bits 22-0", "all zeros" if overflow else "", overflow),
        ]
        return Result(topic=self.name, inputs=inputs, status=status, grid=grid,
                      map_headers=["Item", "Value", "Note"], map_rows=rows,
                      explanation=self.lesson if overflow else self.ok_text,
                      caption="32-bit float · 1 sign, 8 exponent, 23 mantissa bits",
                      source_note="The result and the bits come from the real C program.",
                      tip="Infinity is not a crash: test the result with isinf().")