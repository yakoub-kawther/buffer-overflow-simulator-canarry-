"""Model of the topic: doubly linked list (program list)."""
from __future__ import annotations

from .base import (DATA, OK, OVERFLOW, OVERWRITTEN, UNTOUCHED, Cell, Field, Grid,
                   MapRow, ModelError, Result, Status, TopicModel)

MAX_TEXT = 55                             # reaches the pointers of the following node


class ListModel(TopicModel):
    name = "list"
    title = "Doubly linked list"
    program = "list"
    fields = [Field("node", "Write in node", "choice", "1", ["1", "2", "3"]),
              Field("text", "Text for data (8 bytes)", "text", "AAAAAAAAAAAA")]
    lesson = ("In each node, the pointers next and prev sit right after data. strcpy() does not "
              "check the size, so a long text overwrites the pointers themselves and the links of "
              "the list are broken.")
    ok_text = "The text fits in data, so the pointers are safe. Try 8 characters or more."

    def validate(self, inputs):
        errors = []
        if str(inputs["node"]) not in ("1", "2", "3"):
            errors.append("The node must be 1, 2 or 3.")
        if "\0" in inputs["text"]:
            errors.append("The text cannot contain a null character.")
        elif len(inputs["text"].encode("utf-8")) > MAX_TEXT:
            errors.append(f"The text is too long (maximum {MAX_TEXT} bytes).")
        return errors

    def build(self, events, inputs):
        info = self.find(events, "INFO", topic="list")
        write = next((e for e in events if e.tag == "INFO" and "written" in e.data), None)
        nodes = [e for e in events if e.tag == "ADDR" and "bytes" in e.data]
        if info is None or write is None or len(nodes) != int(info.data["nodes"]):
            raise ModelError("The list program printed an incomplete result.")

        size = int(info.data["data_size"])
        next_at, prev_at = int(info.data["next_at"]), int(info.data["prev_at"])
        node_size = int(info.data["node_size"])
        target, written = int(write.data["target"]), int(write.data["written"])
        damaged = {(int(e.data["node"]), e.data["field"]): e.data for e in events
                   if e.tag == "OVERFLOW"}
        names = {int(n.data["addr"], 16): n.data["name"] for n in nodes}

        def points_to(address):
            return "NULL" if address == 0 else names.get(address, "invalid")

        def short(address):
            return "0x0" if address == 0 else f"0x...{address & 0xFFFF:04x}"

        cells, rows = [], []
        for index, node in enumerate(nodes):
            number = index + 1
            address = int(node.data["addr"], 16)
            raw = bytes.fromhex(node.data["bytes"])
            parts = [("data", 0, size), ("next", next_at, next_at + 8),
                     ("prev", prev_at, prev_at + 8)]
            for col, (field, start, end) in enumerate(parts):
                bad = (number, field) in damaged
                was = ""
                if field == "data":
                    text = raw[start:end].split(b"\0")[0].decode("utf-8", errors="replace")
                    value = f'"{text}"'
                    if number == target:
                        state = DATA
                    else:                       # another node: did the copy reach its data?
                        hit = text != f"node{number}"
                        state = OVERWRITTEN if hit else UNTOUCHED
                        bad = hit
                else:
                    pointer = int(node.data[field], 16)
                    value = f"{short(pointer)}\n→ {points_to(pointer)}"
                    state = OVERWRITTEN if bad else UNTOUCHED
                    if bad:
                        old = int(damaged[(number, field)]["expected"], 16)
                        was = f"was → {points_to(old)}"
                cells.append(Cell(row=index, col=col, value=value, state=state, tip=was,
                                  address=short(address + start)))
                rows.append(MapRow(f"{start}–{end - 1}",
                                   " ".join(f"{b:02X}" for b in raw[start:end]),
                                   f"node{number}.{field}", "CORRUPTED" if bad else "", bad,
                                   address=f"0x{address + start:x}"))
        grid = Grid(cols=3, row_labels=[f"node{i + 1} @ {short(int(n.data['addr'], 16))}"
                                        for i, n in enumerate(nodes)], cells=cells)

        broken = ", ".join(f"node{n}.{f}" for n, f in damaged)
        lost = []
        for e in events:
            if e.tag != "LOST":
                continue
            if e.data["way"] == "end":
                lost.append("The end of the list is broken: a walk would never stop.")
            else:
                lost.append(f"Going {e.data['way']}, only {e.data['reach']} of "
                            f"{e.data['total']} nodes can be reached.")

        sentence = f"{written} {'byte' if written == 1 else 'bytes'} written in data[{size}] of node{target}."
        if damaged:
            status = Status(OVERFLOW, f"Overflow detected: pointer corrupted ({broken}).",
                            sentence)
        elif written > size:
            status = Status(OVERFLOW, f"Overflow: {sentence}",
                            "The extra bytes did not change any pointer value this time.")
        else:
            status = Status(OK, f"No overflow: {sentence}", "All pointers are intact.")

        # what the C program reported, one line each
        notes = [f"node{n}.{f} pointer corrupted: expected {d['expected']}, found {d['found']}"
                 for (n, f), d in damaged.items()]
        notes += lost
        if written > node_size:
            notes.append(f"{written - node_size} {'byte' if written - node_size == 1 else 'bytes'} went past node{target}, into the memory "
                         "that follows it on the heap.")
        return Result(topic=self.name, inputs=inputs, status=status, grid=grid,
                      map_headers=["Offset", "Address", "Content", "Region"], map_rows=rows,
                      explanation=self.lesson if status.level != OK else self.ok_text,
                      notes=notes,
                      caption=f"{node_size}-byte node · data[{size}], next, prev",
                      source_note=("Addresses, pointers and bytes all come from the real C "
                                   "program, read after strcpy."),
                      tip="A broken pointer may crash the program much later, when it is followed.")