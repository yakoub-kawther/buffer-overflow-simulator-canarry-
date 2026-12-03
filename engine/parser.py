"""Turn the text printed by a C program into Event objects (see FORMAT.md)."""
import re
from typing import Optional

from models.base import Event

LINE = re.compile(
    r"^\[(INFO|ADDR|OK|OVERFLOW|UNDERFLOW|WARNING|LOST|RETURN)\]"
    r"((?: [a-z_]+=\S+)*)"
    r"(?: \| (.*))?$")


def parse_line(line: str) -> Optional[Event]:
    """One line -> Event, or None when the line does not follow the format."""
    match = LINE.match(line.rstrip("\r\n"))
    if match is None:
        return None
    data = dict(pair.split("=", 1) for pair in match.group(2).split())
    return Event(tag=match.group(1), data=data, message=match.group(3) or "")


def parse_output(text: str) -> list:
    """All lines -> list of Event. A line outside the format becomes Event('TEXT')
    so nothing is lost; the models ignore TEXT events."""
    events = []
    for line in text.splitlines():
        if not line.strip():
            continue
        event = parse_line(line)
        events.append(event if event else Event(tag="TEXT", data={}, message=line))
    return events