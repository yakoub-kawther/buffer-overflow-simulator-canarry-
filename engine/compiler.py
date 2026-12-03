"""Compile the C programs with gcc, only when needed."""
import os
import shutil
import subprocess

from . import config


class CompileError(Exception):
    """gcc is missing, a source file is missing, or the compilation failed."""


def source_path(program: str, source_dir: str = None) -> str:
    return os.path.join(source_dir or config.C_DIR, program + ".c")


def executable_path(program: str, build_dir: str = None) -> str:
    return os.path.join(build_dir or config.BUILD_DIR, program + config.EXE_SUFFIX)


def compile_program(program: str, source_dir: str = None,
                    build_dir: str = None, force: bool = False) -> str:
    """Compile <program>.c and return the path of the executable.

    Nothing is compiled again when the executable is newer than the source
    and was built with the same flags. Raises CompileError on any problem.
    """
    source_dir = source_dir or config.C_DIR
    build_dir = build_dir or config.BUILD_DIR
    src = source_path(program, source_dir)
    exe = executable_path(program, build_dir)
    stamp = exe + ".flags"
    flags_text = " ".join(config.GCC_FLAGS)

    if not os.path.isfile(src):
        found = sorted(f for f in os.listdir(source_dir) if f.endswith(".c")) \
            if os.path.isdir(source_dir) else []
        raise CompileError(f"Source file not found: {src}\n"
                           f".c files in that folder: {', '.join(found) if found else 'none'}")

    if shutil.which(config.GCC) is None:
        raise CompileError(f"The compiler '{config.GCC}' was not found. "
                           "Install it (for example: sudo apt install gcc).")

    if not force and os.path.isfile(exe) and os.path.isfile(stamp):
        with open(stamp) as f:
            same_flags = f.read() == flags_text
        if same_flags and os.path.getmtime(exe) >= os.path.getmtime(src):
            return exe

    os.makedirs(build_dir, exist_ok=True)
    try:
        result = subprocess.run([config.GCC, *config.GCC_FLAGS, "-o", exe, src],
                                capture_output=True, text=True, errors="replace",
                                timeout=config.COMPILE_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise CompileError(f"The compilation of {program}.c took more than "
                           f"{config.COMPILE_TIMEOUT} seconds.")
    if result.returncode != 0:
        raise CompileError(f"Compilation of {program}.c failed:\n{result.stderr.strip()}")

    with open(stamp, "w") as f:
        f.write(flags_text)
    return exe


def compile_all(programs, **kwargs) -> dict:
    """Compile several programs. Returns {program: path}. Stops at the first error."""
    return {p: compile_program(p, **kwargs) for p in programs}