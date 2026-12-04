"""Model of the topic: memories - RAM, hard disk, flash drive (program memory)."""
from __future__ import annotations

import re

from .base import (DATA, OK, OVERFLOW, OVERWRITTEN, UNTOUCHED, Cell, Field, Grid, MapRow,
                   ModelError, Result, Status, TopicModel)

MAX_BYTES = {"ram": 48, "disk": 80, "flash": 112}

LESSONS = {
    "ram": "malloc() gives blocks that sit next to each other, with bookkeeping between them. "
           "Writing too much in one block damages the bookkeeping and then the next block.",
    "disk": "File A owns 2 blocks and file B starts right after. A program that writes the disk "
            "directly, without checking the size of A, destroys B.",
    "flash": "A fake flash drive announces more space than it has. Data written past the real "
             "size comes back to the beginning and destroys old files, with no error.",
}
TIPS = {"ram": "A damaged heap often crashes later, at free(), far from the bug.",
        "disk": "Always check the size of the destination before writing.",
        "flash": "A 'successful' copy proves nothing: read the files back."}


def _count(n) -> str:
    return "1 byte" if int(n) == 1 else f"{n} bytes"


class MemoryModel(TopicModel):
    name = "memory"
    title = "Memories (RAM, disk, flash)"
    program = "memory"
    fields = [Field("device", "Device", "choice", "ram", ["ram", "disk", "flash"]),
              Field("bytes", "Bytes to write", "integer", "40")]

    def validate(self, inputs):
        device = inputs["device"]
        if device not in MAX_BYTES:
            return ["The device must be ram, disk or flash."]
        text = str(inputs["bytes"]).strip()
        if not re.fullmatch(r"\d+", text) or int(text) > MAX_BYTES[device]:
            return [f"For {device}, write from 0 to {MAX_BYTES[device]} bytes."]
        return []

    def args(self, inputs):
        return [inputs["device"], str(int(inputs["bytes"]))]

    def build(self, events, inputs):
        info = self.find(events, "INFO", topic="memory")
        before = next((e.data["before"] for e in events if "before" in e.data), None)
        after = next((e.data["after"] for e in events if "after" in e.data), None)
        over = self.find(events, "OVERFLOW")
        if info is None or before is None or after is None:
            raise ModelError("The memory program printed an incomplete result.")
        before, after = bytes.fromhex(before), bytes.fromhex(after)
        device, block = info.data["device"], int(info.data["block"])
        written = int(info.data["written"])

        # which byte offsets were written, and which area each offset belongs to
        if device == "ram":
            size, second = int(info.data["size"]), int(info.data["second_at"])
            base = int(self.find(events, "ADDR", name="a").data["addr"], 16)
            touched = set(range(written))
            own = set(range(size))

            def area(i):
                return "block A" if i < size else "heap info" if i < second else "block B"
        else:
            real, start = int(info.data["real"]), int(info.data["start"])
            limit = int(info.data["claimed"])
            end = min(start + written, limit)
            touched = {a % real for a in range(start, end)}
            if device == "disk":
                own = set(range(16))

                def area(i):
                    return "file A" if i < 16 else "file B" if i < 32 else "free"
            else:
                own = {a for a in range(start, min(start + written, real))}
                wrapped = {a % real for a in range(real, end)}
                own -= wrapped

                def area(i):
                    return "old photos" if i < 16 else "new file"

        cells, rows, labels = [], [], []
        for offset in range(0, len(after), block):
            row = offset // block
            name = area(offset)
            labels.append(name if device == "ram" else f"{name} · block {row}")
            hit = False
            for col in range(block):
                i = offset + col
                if i not in touched:
                    state = UNTOUCHED
                elif i in own:
                    state = DATA
                else:
                    state, hit = OVERWRITTEN, True
                cells.append(Cell(row=row, col=col, value=f"{after[i]:02X}", state=state, tip=name))
            chunk = after[offset:offset + block]
            changed = chunk != before[offset:offset + block]
            note = "CORRUPTED" if hit else "written" if changed else ""
            where = f"0x{base + offset:x}" if device == "ram" else f"block {row}"
            rows.append(MapRow(f"{offset}–{offset + block - 1}",
                               " ".join(f"{b:02X}" for b in chunk), name, note, hit,
                               address=where))
        grid = Grid(cols=block, row_labels=labels, cells=cells)

        # what was destroyed, area by area
        lost = []
        for name in dict.fromkeys(area(i) for i in range(len(after))):
            bad = [i for i in range(len(after))
                   if area(i) == name and i in touched and i not in own]
            if bad:
                old = bytes(before[i] for i in bad).split(b"\0")[0]
                new = bytes(after[i] for i in bad)
                if name in ("block B", "file B", "old photos"):
                    lost.append(f"{name}: {_count(len(bad))} destroyed. "
                                f"Was \"{old.decode(errors='replace')}\", now "
                                f"\"{new.decode(errors='replace')}\".")
                else:
                    lost.append(f"{name}: {_count(len(bad))} overwritten.")

        notes = list(lost)
        full = self.find(events, "WARNING")
        if full is not None:
            notes.append(f"Device full, refused: {_count(full.data['refused'])}.")
        if device != "ram":
            notes.append("This is a virtual device (a temporary file). Your real drives are "
                         "not touched.")

        what = {"ram": "a 16-byte RAM block", "disk": "file A (16 bytes)",
                "flash": "a flash drive with 64 real bytes (it claims 128)"}[device]
        if over is not None:
            status = Status(OVERFLOW, f"Overflow detected: {_count(over.data['excess'])} too many.",
                            f"{_count(written)} written in {what}.")
        else:
            status = Status(OK, "No overflow.", f"{_count(written)} written in {what}.")

        captions = {"ram": "Heap memory · one row = 8 bytes",
                    "disk": "Virtual disk · 8 blocks of 8 bytes",
                    "flash": "Fake flash · claims 16 blocks, has 8"}
        sources = {"ram": "Addresses and bytes are real heap memory, read by the C program.",
                   "disk": "Bytes are read back from a virtual disk made by the C program.",
                   "flash": "Bytes are read back from a simulated fake drive."}
        return Result(topic=self.name, inputs=inputs, status=status, grid=grid,
                      map_headers=["Offset", "Address" if device == "ram" else "Block",
                                   "Content", "Region"],
                      map_rows=rows,
                      explanation=(LESSONS[device] if over is not None else
                                   "Everything stayed in its own space. Write more bytes."),
                      notes=notes, caption=captions[device], source_note=sources[device],
                      tip=TIPS[device])
