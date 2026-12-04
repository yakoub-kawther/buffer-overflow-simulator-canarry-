"""Shared shapes used by every model, and the base class of a topic model.

A topic model knows three things about one topic (string, integer, ...):
  1. which program to run and which input fields to ask for,
  2. how to check the inputs before running,
  3. how to turn the events printed by the C program into a Result
     (the data the interface draws).

The interface only reads Result objects. It never reads C output.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional

# ---- cell states (the interface decides the colors) ----
UNTOUCHED = "untouched"      # not written by this run
DATA = "data"                # holds your data, inside its limits
OVERWRITTEN = "overwritten"  # outside its limits (for integers: bits of a wrapped result)

# ---- status levels ----
OK = "ok"
OVERFLOW = "overflow"
UNDERFLOW = "underflow"
WARNING = "warning"
ERROR = "error"


class ModelError(Exception):
    """The output of the C program could not be understood."""


@dataclass
class Field:
    """One input of the form."""
    name: str                     # key in the inputs dictionary
    label: str                    # text shown next to the input
    kind: str = "text"            # "text", "integer" or "choice"
    default: str = ""
    choices: list = field(default_factory=list)   # only for kind="choice"


@dataclass
class Event:
    """One parsed line of C output: [TAG] key=value ... | message"""
    tag: str
    data: dict
    message: str = ""


@dataclass
class Cell:
    """One box of the grid."""
    row: int
    col: int
    value: str                    # what is written in the box ("41", "1", ...)
    state: str = UNTOUCHED
    simulated: bool = False       # True = drawn by Python, not measured by the C program
    emphasis: bool = False        # True = special box (the sign bit)
    tip: str = ""                 # tooltip text
    address: str = ""             # memory address of the box, if known


@dataclass
class Grid:
    cols: int
    row_labels: list              # one label per row, same region name repeated if needed
    cells: list                   # list of Cell, row by row


@dataclass
class MapRow:
    """One line of the memory map table."""
    offset: str
    value: str
    region: str
    status: str = ""
    damaged: bool = False
    address: str = ""             # filled by topics that show addresses


@dataclass
class Status:
    level: str                    # ok, overflow, underflow, warning, error
    title: str                    # bold headline of "code behaviour"
    detail: str = ""              # smaller line under it


@dataclass
class Crash:
    """Filled by the engine when the program was killed by a signal."""
    signal: str
    text: str                      # what the signal means
    note: str = ""                 # what it tells about the overflow


@dataclass
class Result:
    topic: str
    inputs: dict
    status: Status
    grid: Grid
    map_headers: list             # three column titles of the memory map
    map_rows: list                # list of MapRow
    explanation: str
    notes: list = field(default_factory=list)
    caption: str = ""             # line under the grid
    source_note: str = ""         # what is real / simulated (under the memory map)
    tip: str = ""                 # tip bar at the bottom
    # the fields below are filled by the engine, not by the model
    return_code: Optional[int] = None
    crash: Optional[Crash] = None
    stderr: str = ""
    raw_lines: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class TopicModel:
    """Base class: one subclass per topic."""
    name = ""          # short id, also used as key
    title = ""         # name shown in the topic list
    program = ""       # C program name (file name without .c)
    lesson = ""        # explanation shown when something was detected
    ok_text = ""       # explanation shown when nothing was detected
    fields: list = []

    def complete(self, inputs: dict) -> dict:
        """Inputs with the default value for every missing field."""
        full = {f.name: f.default for f in self.fields}
        full.update({k: v for k, v in (inputs or {}).items() if k in full})
        return full

    def validate(self, inputs: dict) -> list:
        """List of error messages (empty list = inputs are fine)."""
        return []

    def args(self, inputs: dict) -> list:
        """Command line arguments of the C program."""
        return [str(inputs[f.name]) for f in self.fields]

    def build(self, events: list, inputs: dict) -> Result:
        raise NotImplementedError

    def describe(self) -> dict:
        """What the interface needs to build the form."""
        return {"name": self.name, "title": self.title,
                "fields": [asdict(f) for f in self.fields]}

    @staticmethod
    def find(events: list, tag: str, **where) -> Optional[Event]:
        """First event with this tag whose data matches the given key=value pairs."""
        for e in events:
            if e.tag == tag and all(e.data.get(k) == v for k, v in where.items()):
                return e
        return None