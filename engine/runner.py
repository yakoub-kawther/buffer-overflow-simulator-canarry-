"""Run a compiled program and report how it ended."""
import signal
import subprocess
from dataclasses import dataclass
from typing import Optional

from . import config


@dataclass
class RunOutput:
    stdout: str
    stderr: str
    return_code: Optional[int]        # None when the program was stopped by the timeout
    timed_out: bool = False
    signal_name: Optional[str] = None  # "SIGSEGV", ... when the system killed the program


def _text(data) -> str:
    if data is None:
        return ""
    return data.decode("utf-8", errors="replace") if isinstance(data, bytes) else data


def signal_name(return_code: Optional[int]) -> Optional[str]:
    """A negative return code means 'killed by that signal' (Linux and macOS)."""
    if return_code is None or return_code >= 0:
        return None
    try:
        return signal.Signals(-return_code).name
    except ValueError:
        return f"SIGNAL_{-return_code}"


def run_program(path: str, args: list, timeout: float = None) -> RunOutput:
    """Run the program with the given arguments (no shell: '*' and spaces are safe)."""
    timeout = timeout or config.RUN_TIMEOUT
    try:
        done = subprocess.run([path, *[str(a) for a in args]], capture_output=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired as e:
        return RunOutput(_text(e.stdout), _text(e.stderr), None, timed_out=True)
    return RunOutput(_text(done.stdout), _text(done.stderr), done.returncode,
                     signal_name=signal_name(done.returncode))