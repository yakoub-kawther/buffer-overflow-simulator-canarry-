"""Settings of the engine. Change a path or a flag here, nowhere else."""
import os

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C_DIR = os.path.join(PROJECT_DIR, "c_programmes")     # the .c files
BUILD_DIR = os.path.join(PROJECT_DIR, "build")        # compiled programs go here

GCC = "gcc"
# no compiler protections, so the overflow behaves as the lesson describes
GCC_FLAGS = ["-O0", "-fno-stack-protector", "-D_FORTIFY_SOURCE=0", "-Wall"]

COMPILE_TIMEOUT = 30      # seconds
RUN_TIMEOUT = 5           # seconds, a program that runs longer is stopped

EXE_SUFFIX = ".exe" if os.name == "nt" else ""