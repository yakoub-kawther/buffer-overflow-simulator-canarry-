# 🐤 CANARRY: Buffer Overflow Simulator

> *A little chirp before things go wrong.*

CANARRY is a desktop learning tool that shows what happens in memory when a C program goes past its limits. You type an input, a real C program runs with it, and the window shows which bytes changed, what was damaged and why.

![CANARRY showing a string overflow](docs/screenshot.png)

## Features

- **Eight topics:** strings, integers, floats, arrays, matrices, doubly linked lists, stacks and memory devices (RAM, disk, flash)
- **Real C programs**, compiled with `gcc` and run as separate processes
- **Visual memory grid and memory map** with offsets, bytes, regions and, for some topics, addresses
- **Plain-language explanations**, plus a tip for each topic
- **Crash reporting:** signals such as `SIGSEGV` and `SIGABRT` are caught and explained
- **No pip packages:** only the Python standard library

## Requirements

- Linux or Windows
- Python 3.8 or newer
- Tkinter
- GCC

### Linux

```bash
# Ubuntu / Debian
sudo apt install python3 python3-tk gcc

# Fedora
sudo dnf install python3 python3-tkinter gcc
```

### Windows

1. Install Python from [python.org](https://www.python.org/downloads/). Keep **tcl/tk** selected (this is Tkinter) and tick **Add Python to PATH**.
2. Install [MSYS2](https://www.msys2.org/), open its **UCRT64** terminal and run:
   ```bash
   pacman -S mingw-w64-ucrt-x86_64-gcc
   ```
3. Add `C:\msys64\ucrt64\bin` to your Windows `PATH`, then open a new terminal.
4. Check that both tools are found:
   ```powershell
   python --version
   gcc --version
   ```

## Getting started

```bash
git clone https://github.com/yakoub-kawther/buffer-overflow-simulator-canarry-.git
cd buffer-overflow-simulator-canarry-
```

Then start the simulator:

```bash
python3 main.py    # Linux
python main.py     # Windows
```

The C programs are compiled into `build/` automatically (as `.exe` files on Windows). There is no separate build step.

### Running from a Flatpak editor terminal

The built-in terminal of a Flatpak editor is sandboxed, so you may see `No module named 'tkinter'` even when Tkinter is installed. Run the program on your real system instead:

```bash
flatpak-spawn --host \
  --directory=/path/to/buffer-overflow-simulator-canarry- \
  python3 main.py
```

Replace `/path/to/...` with the full path of your project folder. If your editor does not allow this, use your system terminal.

### Differences on Windows

- **Crash messages:** Windows exit codes are translated to signal names where known; other non-zero codes are shown as numbers.
- **Addresses:** the C programs print them as `unsigned long`, which is 32 bits on Windows, so 64-bit addresses are cut short.
- **Memory layout:** the heap is arranged differently, so the RAM scenario may not behave as it does on Linux.

## Using the simulator

1. Choose a topic in the **Data type** list.
2. Enter your values.
3. Click **Run simulation** or press <kbd>Enter</kbd>.
4. Read the three areas: your input (01), the code behaviour (02) and the memory map (03). Explanations appear below them.

| Shortcut | Action |
|---|---|
| <kbd>Enter</kbd> | Run the simulation |
| <kbd>Ctrl</kbd> + <kbd>+</kbd> / <kbd>-</kbd> | Zoom in / out |
| <kbd>Ctrl</kbd> + <kbd>0</kbd> | Fit the page to the window width |

## Topics

| Topic | What you enter | Limits | Try this | What you see |
|---|---|---|---|---|
| **String** | Text copied with `strcpy` into `char[12]` | up to 1000 bytes | 16 × `A` | The canary changes and the program aborts |
| **Integer** | `signed`/`unsigned`, two numbers, `+ - x` | 64-bit input; larger than 32 bits is cut | `2147483647 + 1` | Wraps to `-2147483648` |
| **Float** | Two numbers, `+ - x` | finite numbers | `3e38 x 10` | The result is stored as `+inf` |
| **Array** | Elements written into `int[5]` | 0 to 10 | `8` | `arr[5]` overwrites the canary |
| **Matrix** | Rows and columns written into `int[3][3]` | 0 to 4 each | `2` rows, `4` cols | `m[0][3]` lands in `m[1][0]` |
| **Linked list** | Node (1 to 3) and text for `data[8]` | up to 55 bytes | 12 × `A` in node 1 | The `next` pointer is corrupted |
| **Stack** | Number of pushes and pops (capacity 5) | 0 to 10 each | `0` pushes, `2` pops | Stack underflow |
| **Memory** | Device and number of bytes | see below | `ram`, `40` | Heap damage and a crash |

### Memory devices

| Device | Scenario | Overflow starts above | Maximum |
|---|---|---|---|
| `ram` | Two 16-byte `malloc` blocks | 16 bytes | 48 |
| `disk` | File A (16 bytes) sits right before file B | 16 bytes | 80 |
| `flash` | A fake drive claims 128 bytes but has 64; the new file starts at byte 16 | 48 bytes | 112 |

The disk and flash drives are temporary files. **Your real drives are never touched.**

> **Note:** a string needs one extra byte for its final `\0`. Twelve characters already overflow a 12-byte buffer, and 8 characters overflow the list's `data[8]`.

## How it works

```
 interface/  (Tkinter window)
      │  run(topic, inputs)                 ▲  Result
      ▼                                     │
 engine/     validate → compile → run → parse
      │  command-line arguments             ▲  tagged text lines
      ▼                                     │
 c_programmes/  (the C programs)       models/  (events → Result)
```

1. The interface calls `run(topic, inputs)` from `engine/api.py`.
2. The topic's model validates the inputs.
3. The engine compiles the C program if needed. It recompiles when the source or compiler flags change.
4. The program runs without a shell, with a 5-second timeout.
5. Its output is parsed into events.
6. The model turns those events into a `Result`, which the interface draws.

### Output format of the C programs

```
[TAG] key=value key=value | optional message
```

Tags: `INFO`, `ADDR`, `OK`, `OVERFLOW`, `UNDERFLOW`, `WARNING`, `LOST`, `RETURN`.

For example:

```
[OK] written=6 | canary intact
```

Exit code `2` means the program refused its arguments.

## Project structure

```
.
├── main.py              # Entry point
├── c_programmes/        # One C program per topic
├── engine/
│   ├── api.py           # prepare(), list_topics(), run()
│   ├── compiler.py      # Compiles with gcc when needed
│   ├── runner.py        # Runs programs, detects timeouts and signals
│   ├── parser.py        # Output lines → events
│   ├── explain.py       # Error and crash messages
│   └── config.py        # Paths, compiler flags, timeouts
├── models/
│   ├── base.py          # Shared data classes and TopicModel
│   └── *_model.py       # One model per topic
├── interface/
│   ├── app.py           # Main window
│   ├── theme.py         # Colors and fonts
│   └── *_view.py        # Custom drawings for some topics
└── requirements.txt     # System requirements (not a pip file)
```

## Using the engine without the window

Run this from the project folder:

```python
from engine.api import run

result = run("array", {"count": "8"})
print(result.status.level)   # overflow
print(result.status.title)
```

Topic names: `string`, `integer`, `float`, `array`, `matrix`, `list`, `stack`, `memory`. Missing inputs take their default values. An unknown topic raises `ValueError`.

## Adding a topic

1. Write `c_programmes/<name>.c` using the output format above.
2. Create `models/<name>_model.py` with a subclass of `TopicModel` (`validate`, `build`, and `args` if needed).
3. Add it to `MODELS` in `models/__init__.py`.
4. In `interface/app.py`, add its label to `TOPIC_NAMES`.
5. If the default layout does not suit it, adjust `draw_inputs`, `draw_behaviour` and `draw_map`, or add a view file.

## What is real and what is modelled

The programs really execute, but not every box on screen is a direct memory reading:

- **String:** the canary and return address values come from the program. Their position right after the buffer is a simplified model of the stack.
- **Array and matrix:** the first address and the canary are real. Other addresses and cell values are rebuilt in Python.
- **Linked list:** addresses, pointers and bytes are read from the running program.
- **Flash drive:** the fake capacity is simulated with a temporary file.
- **Canaries** here are written by hand into the code for teaching. GCC's own stack protector is turned off.

Overflows are undefined behaviour in C, so addresses, pointer values and crashes can differ between systems and runs.

## Safety

> ⚠️ These C programs are **intentionally vulnerable**. They are for learning only. Do not reuse their code in real software, and do not expose them as a network service.

They are compiled with:

```
-O0 -fno-stack-protector -D_FORTIFY_SOURCE=0 -Wall
```

## Troubleshooting

| Problem | Solution |
|---|---|
| `No module named 'tkinter'` | Install `python3-tk` (Ubuntu/Debian) or `python3-tkinter` (Fedora) |
| `No module named 'tkinter'` although it is installed | See [Running from a Flatpak editor terminal](#running-from-a-flatpak-editor-terminal) |
| `The compiler 'gcc' was not found` | Install GCC and make sure its folder is in your `PATH` |
| Old compiled programs behave strangely | Delete the `build/` folder and start again |