"""Model of the topic: characters and strings (program string_canary)."""
from __future__ import annotations

from .base import (DATA, OK, OVERFLOW, OVERWRITTEN, UNTOUCHED, Cell, Field,
                   Grid, MapRow, ModelError, Result, Status, TopicModel)

CANARY_DEFAULT = bytes([0xEF, 0xBE, 0xAD, 0xDE])      # 0xDEADBEEF, lowest byte first
MAX_DRAWN = 120                                       # bytes shown in the grid
COLS = 4                                              # one row = 4 bytes
MAX_INPUT = 1000                                      # bytes, keeps the command line safe


def _hex(data) -> str:
    return " ".join(f"{b:02X}" for b in data)


def _bytes(n: int) -> str:
    return "1 byte" if n == 1 else f"{n} bytes"


def _little_endian(data) -> str:
    """Bytes in memory order -> the number as written in code (0x...)."""
    return "0x" + "".join(f"{b:02X}" for b in reversed(data))


class StringModel(TopicModel):
    name = "string"
    title = "Characters and strings"
    program = "string_canary"
    fields = [Field("text", "Text to copy in a 12-byte buffer", "text", "AAAAAAAAAAAAAAAA")]
    lesson = ("strcpy() copies every character without checking the size. The extra bytes "
              "overwrite what sits after the buffer. Here a canary was placed right after it: "
              "if the canary changes, memory outside the buffer was overwritten.")
    ok_text = "The text fits in the buffer, so nothing outside it was touched. Try a longer text."

    def validate(self, inputs):
        if "\0" in inputs["text"]:
            return ["The text cannot contain a null character."]
        if len(inputs["text"].encode("utf-8")) > MAX_INPUT:
            return [f"The text is too long (maximum {MAX_INPUT} bytes)."]
        return []

    def build(self, events, inputs):
        info = self.find(events, "INFO", topic="string")
        if info is None:
            raise ModelError("The string program printed no INFO line.")
        cap = int(info.data["capacity"])
        if cap % COLS:
            raise ModelError(f"Buffer size {cap} is not a multiple of {COLS}.")

        canary_ev = self.find(events, "ADDR", name="canary")
        canary0 = (int(canary_ev.data["value"], 16).to_bytes(4, "little")
                   if canary_ev else CANARY_DEFAULT)
        over = self.find(events, "OVERFLOW")

        # names and values sent by the C program
        buf_ev = next((e for e in events if e.tag == "ADDR" and e.data.get("name")
                       not in ("canary", "ret")), None)
        ret_ev = self.find(events, "ADDR", name="ret")
        if buf_ev is None or ret_ev is None:
            raise ModelError("The string program sent no buffer or return address line.")
        buf_name = f"{buf_ev.data['name']}[{cap}]"
        ret_size = int(ret_ev.data["size"])
        ret0 = int(ret_ev.data["value"], 16).to_bytes(ret_size, "little")

        # low address first: buffer, canary, return address, then whatever comes after
        text_bytes = inputs["text"].encode("utf-8") + b"\0"
        n = len(text_bytes)
        frame = bytes(cap) + canary0 + ret0
        end = len(frame)
        total = max(end, min((n + COLS - 1) // COLS * COLS, MAX_DRAWN))
        cur = bytearray(frame + bytes(total - end))
        for i, b in enumerate(text_bytes[:total]):
            cur[i] = b
        if over is not None and "new" in over.data:       # the C program has the last word
            cur[cap:cap + 4] = int(over.data["new"], 16).to_bytes(4, "little")

        regions = [(buf_name, 0, cap), ("canary", cap, cap + 4),
                   ("return addr", cap + 4, end), ("beyond", end, total)]

        def region_of(i):
            return next(r for r in regions if r[1] <= i < r[2])[0]

        cells = []
        for i in range(total):
            if i >= n:
                state = UNTOUCHED
            elif i < cap:
                state = DATA
            else:
                state = OVERWRITTEN
            unknown = i >= end and i >= n                 # padding of the last row
            cells.append(Cell(row=i // COLS, col=i % COLS,
                              value="--" if unknown else f"{cur[i]:02X}", state=state,
                              simulated=i >= cap + 4, tip=f"offset {i}"))
        grid = Grid(cols=COLS, row_labels=[region_of(r * COLS) for r in range(total // COLS)],
                    cells=cells)

        # status ("code behaviour")
        detail = ""
        if over is not None:
            title = f"Overflow detected: {_bytes(n)} written, {n - cap} too many."
            detail = f"Canary changed from {over.data['old']} to {over.data['new']}."
            if n > cap + 4:
                detail += (f" The extra bytes also reach the return address: "
                           f"{_little_endian(cur[cap + 4:end])} (simulated position).")
            status = Status(OVERFLOW, title, detail)
        elif n > cap:
            status = Status(OVERFLOW, f"Overflow: {_bytes(n)} for a {cap}-byte buffer.",
                            "The program crashed before it could check the canary.")
        else:
            verb = "fits" if n == 1 else "fit"
            status = Status(OK, f"No overflow: {_bytes(n)} {verb} in a {cap}-byte buffer.",
                            "The canary is intact.")

        notes = []
        if over is not None:
            notes.append("The program stopped because the canary changed its value. "
                         "The function never returns, so the return address is not used.")
        if n > total:
            notes.append(f"Only the first {total} bytes are drawn ({n - total} more).")

        def hex_row(a, b):
            return _hex(cur[a:b])

        rows = [
            MapRow(f"0-{cap - 1}", hex_row(0, cap), f"char {buf_name}",
                   "full" if n > cap else "holds your data"),
            MapRow(f"{cap}-{cap + 3}", hex_row(cap, cap + 4), "canary (4 bytes)",
                   "OVERWRITTEN" if n > cap else "intact", n > cap),
            MapRow(f"{cap + 4}-{end - 1}", hex_row(cap + 4, end),
                   f"return address ({ret_size} bytes)",
                   "OVERWRITTEN" if n > cap + 4 else "intact", n > cap + 4),
        ]
        if n > end:
            shown = min(n, end + 12)
            rows.append(MapRow(f"{end}-{n - 1}", hex_row(end, shown) + (" ..." if n > shown else ""),
                               "beyond", f"{n - end} extra bytes", True))

        return Result(topic=self.name, inputs=inputs, status=status, grid=grid,
                      map_headers=["Offset", "Bytes", "Region"], map_rows=rows,
                      explanation=self.lesson if status.level != OK else self.ok_text,
                      notes=notes,
                      caption=f"{buf_name} \u00b7 4-byte canary \u00b7 {ret_size}-byte return address",
                      source_note=("Names, canary and return address value come from the real C program. "
                                   "Their position after the buffer is a simplified model of the stack."),
                      tip="The canary is your stack's little bodyguard. Keep an eye on it.")