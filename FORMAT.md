# Output format v1 (C programs)

Every program prints one line per event on **stdout**. Usage errors go to **stderr** and the program exits with code 2.

## Line shape

```
[TAG] key=value key=value | human message
```

- `[TAG]` is one of the tags below.
- `key=value` pairs are separated by single spaces. Keys are lowercase letters and underscores. Values never contain spaces.
- `|` (space, bar, space) separates the data from the message. Both parts are optional. The message never contains ` | `.
- Hex numbers are lowercase `0x...` for addresses and uppercase `0x%08X` for canary values. A NULL pointer is `0x0`.

Regular expression for one line:

```
^\[(INFO|ADDR|OK|OVERFLOW|UNDERFLOW|WARNING|LOST|RETURN)\]((?: [a-z_]+=\S+)*)(?: \| (.+))?$
```

## Tags

| Tag | Meaning |
|---|---|
| `INFO` | Facts about the run (sizes, limits, the inputs) |
| `ADDR` | A real memory address |
| `OK` | The run found no problem (printed only when nothing was detected) |
| `OVERFLOW` | An overflow was detected |
| `UNDERFLOW` | An underflow was detected (stack) |
| `WARNING` | A quiet bug that does not touch other memory (matrix) |
| `LOST` | Consequence for a list: nodes unreachable or the end is broken |
| `RETURN` | The program reached its end. **If it is missing, the program crashed.** |

Severity, from highest to lowest: `OVERFLOW` and `UNDERFLOW`, then `LOST`, then `WARNING`, then `OK`.

## Lines per topic

Every program starts with an `INFO` line that has `topic=<name>`.

### string (`string_canary <text>`)
```
INFO topic=string capacity needed
ADDR name=c addr size
ADDR name=canary addr value
ADDR name=ret value size
OVERFLOW old new written capacity excess      (then the program aborts)
OK written
RETURN status
```

### integer (`integer <signed|unsigned> <a> <+|-|x> <b>`)
```
INFO topic=integer type bits min max
INFO a op b stored_a stored_b real            (real = expected value)
OVERFLOW stored        (or)   OK result
RETURN status
```

### float (`float_overflow <a> <+|-|x> <b>`)
```
INFO topic=float float_bits float_max double_bits double_max
INFO a op b result_double
OVERFLOW kind=double value max                 (the double itself overflowed)
OVERFLOW kind=float value max stored           (does not fit in a float)
OK stored
RETURN status
```

### array (`array <count>`)
```
INFO topic=array capacity elem_size bytes count
ADDR name=arr_first addr
ADDR name=arr_last addr
ADDR name=canary addr value
OVERFLOW index addr old new      (or)   OK written
RETURN status
```

### matrix (`matrix <rows> <cols>`)
```
INFO topic=matrix rows cols elem_size bytes fill_rows fill_cols
ADDR name=m_first addr
ADDR name=canary addr value
WARNING row col lands_row lands_col       (a cell that does not exist wrote in another cell)
OVERFLOW row col offset addr old new
OK rows cols
RETURN status
```
`WARNING` and `OVERFLOW` can both appear. Each is printed at most once.

### list (`list <node 1..3> <text>`)
```
INFO topic=list nodes node_size data_size next_at prev_at
INFO target written capacity
ADDR name=node1 addr next prev bytes           (also node2, node3; read after the copy)
OVERFLOW node field=next|prev expected found   (one line per damaged pointer)
LOST way=end node                              (the last node's next is not NULL)
LOST way=forward reach total
LOST way=backward reach total
OK nodes
RETURN status
```

### stack (`stack <pushes> <pops>`)
```
INFO topic=stack capacity pushes pops
ADDR name=top addr
ADDR name=data addr
ADDR name=canary addr value
OVERFLOW push index old new                    (first push that hit the canary)
INFO after_push_top values
INFO pop index value empty                     (one line per pop)
UNDERFLOW pop index value                      (first pop on an empty stack)
INFO final_top
OK top
RETURN status
```

### memory (`memory <ram|disk|flash> <bytes>`)
RAM:
```
INFO topic=memory device block size second_at written
ADDR name=a addr
ADDR name=b addr
INFO before
INFO after
OVERFLOW excess        (or)   OK written
RETURN status
```
Disk and flash:
```
INFO topic=memory device block real claimed start written
INFO before
INFO after
WARNING refused                                (device full)
OVERFLOW excess        (or)   OK written
RETURN status
```

## Rules for the Python side

1. Read `stdout` only for events. Show `stderr` as a system message (for example "stack smashing detected").
2. The exit code tells how the program ended: `0` normal, `2` usage error, negative = killed by a signal on Linux (`-11` SIGSEGV, `-6` SIGABRT, `-7` SIGBUS, `-5` SIGTRAP). On Windows, known crash codes are mapped to the same names (see `engine/runner.py`).
3. After an overflow the behavior is undefined. Trust only the lines printed before the damage. A crash or a different exit code between runs is normal.
4. Addresses change on every run (ASLR). Never compare them between runs.
5. Compile with: `gcc -O0 -fno-stack-protector -D_FORTIFY_SOURCE=0 -Wall -o <name> <name>.c`