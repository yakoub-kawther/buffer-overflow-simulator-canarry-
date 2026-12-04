"""Run a compiled program and report how it ended."""
import os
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


# Windows has no signals: a crash is a big exit code (NTSTATUS).
# Windows has no signals: a crash is a big exit code (NTSTATUS).
WINDOWS_CRASHES = {
    0xC0000005: "SIGSEGV",    # access violation
    0xC000001D: "SIGILL",     # illegal instruction
    0xC0000094: "SIGFPE",     # integer divide by zero
    0xC00000FD: "SIGSEGV",    # stack overflow
    0xC0000409: "SIGABRT",    # stack buffer overrun detected
    0xC0000374: "SIGABRT",    # heap corruption
}
WINDOWS_ABORT_CODE = 3        # what abort() returns on Windows


def signal_name(return_code: Optional[int]) -> Optional[str]:
    """The crash signal behind a return code, or None when it is not a crash.

    Linux and macOS: a negative code means 'killed by that signal'.
    Windows: known crash codes (and abort()'s code 3) are mapped to the same names.
    """
    if return_code is None or return_code == 0:
        return None
    if return_code < 0:
        try:
            return signal.Signals(-return_code).name
        except ValueError:
            return f"SIGNAL_{-return_code}"
    if os.name == "nt":
        if return_code == WINDOWS_ABORT_CODE:
            return "SIGABRT"
        return WINDOWS_CRASHES.get(return_code & 0xFFFFFFFF)
    return None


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