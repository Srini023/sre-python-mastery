# Week 0 · Day 1: Variables, Types, Strings & f-strings

> **Goal:** Rebuild a solid base on Python's core types and string handling, the things every SRE script touches: parsing log lines, config values, CLI output and metrics.
> **Time budget:** 30 minutes (5 concept, 20 hands-on, 5 interview)

---

## Table of contents
1. [Variables: names, not boxes](#1-variables-names-not-boxes)
2. [Core types](#2-core-types)
3. [type(), isinstance() and conversions](#3-type-isinstance-and-conversions)
4. [Strings: immutability and methods](#4-strings-immutability-and-methods)
5. [f-strings and format specs](#5-f-strings-and-format-specs)
6. [Common pitfalls cheat sheet](#6-common-pitfalls-cheat-sheet)
7. [SRE angle](#7-sre-angle)
8. [Day 1 task: worked solution](#8-day-1-task-worked-solution)
9. [Code review lessons](#9-code-review-lessons)
10. [Interview Q&A](#10-interview-qa)
11. [Quick revision card](#11-quick-revision-card)

---

## 1. Variables: names, not boxes

In Python a variable is a **name bound to an object**. The object has the type; the name does not.

```python
port = 8080          # name 'port' -> int object 8080
port = "8080"        # same name now points to a str object (dynamic typing)
```

- **Dynamically typed:** a name can point to any type over its life.
- **Strongly typed:** Python will not silently mix types. `"80" + 1` raises `TypeError` (unlike JavaScript).
- **Assignment never copies.** `b = a` makes two names for the same object.

```python
a = [1, 2]
b = a
b.append(3)
print(a)             # [1, 2, 3]  -> same list, two names
```

### Naming conventions (PEP 8)
| Kind | Style | Example |
|---|---|---|
| Variable / function | `snake_case` | `cpu_usage`, `parse_line()` |
| Constant (by convention only) | `UPPER_SNAKE` | `CPU_CRIT_THRESHOLD = 85.0` |
| Class | `PascalCase` | `HostMetric` |
| "Internal" | leading underscore | `_cache` |

Python has no real constants. `UPPER_SNAKE` is a promise to readers. Use `typing.Final` if you want a type checker to enforce it:

```python
from typing import Final
CPU_CRIT_THRESHOLD: Final = 85.0
```

### Multiple assignment and unpacking
```python
host, ip, port = "web-01", "10.0.4.17", 8080
a, b = b, a                       # swap, no temp variable
first, *rest = [1, 2, 3, 4]       # first=1, rest=[2, 3, 4]
```
Unpacking raises `ValueError` if the counts don't match. That's why you **validate field counts before unpacking** parsed input.

---

## 2. Core types

| Type | Example | Mutable? | Notes |
|---|---|---|---|
| `int` | `8080`, `-1`, `10**100` | No | Arbitrary precision, never overflows |
| `float` | `87.456`, `1e-3` | No | IEEE-754 double, ~15–17 significant digits |
| `str` | `"web-01"` | No | Unicode text |
| `bool` | `True`, `False` | No | Subclass of `int` (`True == 1`) |
| `NoneType` | `None` | No | The single "no value" object |

### int
```python
10 / 3      # 3.3333333333333335  (true division -> always float)
10 // 3     # 3                   (floor division)
-7 // 2     # -4                  (floors toward -inf, not toward zero!)
10 % 3      # 1
2 ** 10     # 1024
1_000_000   # underscores for readability -> 1000000
```

### float
```python
0.1 + 0.2 == 0.3          # False  -> 0.30000000000000004
import math
math.isclose(0.1 + 0.2, 0.3)   # True
round(2.5), round(3.5)    # (2, 4)  -> banker's rounding (round half to even)
float("nan") == float("nan")   # False
float("inf") > 10**100    # True
```
For money or exact decimals use `decimal.Decimal("0.10")`. For metrics, floats are fine; just never compare them with `==`.

### bool
```python
True + True        # 2  (bool is an int subclass)
isinstance(True, int)   # True
```
**Truthiness:** falsy values are `False`, `None`, `0`, `0.0`, `""`, `[]`, `{}`, `set()`, `()`. Everything else is truthy.

```python
bool("false")   # True  <- non-empty string! (Day 1 trap)
bool("0")       # True
bool("")        # False
```

### None
- A singleton: there is exactly one `None` object.
- Default return value of every function without `return`.
- Always compare with `is None` / `is not None`.

```python
def get_port(cfg):
    return cfg.get("port")   # returns None if missing

port = get_port({})
if port is None:
    port = 8080
```
Watch out for `port = cfg.get("port") or 8080`: if the port is legitimately `0`, `or` replaces it. Use `is None` when 0, `""` or `False` are valid values.

---

## 3. type(), isinstance() and conversions

```python
type(8080)            # <class 'int'>
type(8080) is int     # True
isinstance(8080, int) # True  <- preferred, respects subclasses
isinstance(True, int) # True  <- careful: bool passes an int check
isinstance(x, (int, float))   # tuple of types allowed
```
Use `isinstance()` in real code. Use `type(x) is T` only when you must exclude subclasses (for example, rejecting `bool` where you want a real `int`).

### Conversions
| Call | Result | Notes |
|---|---|---|
| `int("80")` | `80` | |
| `int("  80\n")` | `80` | Surrounding whitespace is allowed |
| `int("80.5")` | **ValueError** | `int()` on a str needs an integer literal |
| `int(float("80.5"))` | `80` | Truncates toward zero |
| `int(-2.7)` | `-2` | Truncates, does not floor |
| `int("ff", 16)` | `255` | Base conversion |
| `int("1_000")` | `1000` | Underscores are accepted |
| `float("87.456")` | `87.456` | |
| `float("nan")`, `float("inf")` | nan, inf | Valid! Can sneak into metrics |
| `str(8080)` | `"8080"` | |
| `bool("false")` | `True` | Non-empty string is truthy |

### Guarded conversion (production pattern)
```python
def to_int(raw: str, field: str) -> int:
    try:
        return int(raw)
    except ValueError:
        raise ValueError(f"invalid {field}: {raw!r}") from None
```
- Catch the **specific** exception (`ValueError`), never a bare `except:`.
- Put the bad value in the message with `!r` so whitespace and quotes are visible.

### Parsing booleans correctly
```python
TRUE_VALUES = {"true", "yes", "1", "on"}
FALSE_VALUES = {"false", "no", "0", "off"}

def to_bool(raw: str) -> bool:
    v = raw.strip().lower()
    if v in TRUE_VALUES:
        return True
    if v in FALSE_VALUES:
        return False
    raise ValueError(f"not a boolean: {raw!r}")
```
A `set` gives O(1) average membership checks and documents the allowed values. Rejecting unknown values beats silently treating them as `False`.

---

## 4. Strings: immutability and methods

### Immutability
A `str` can never change. Every "modifying" method returns a **new** string.

```python
name = "web-01"
name.upper()        # returns "WEB-01", but...
print(name)         # web-01  (unchanged!)
name = name.upper() # rebind the name to keep the result
name[0] = "W"       # TypeError: 'str' object does not support item assignment
```

Why it matters:
- Strings are hashable, so they can be dict keys and set members.
- Building a string with `+=` in a loop copies it every time (see Q1 below).

### Indexing and slicing
```python
s = "10.0.4.17:8080"
s[0]       # '1'
s[-1]      # '0'
s[:8]      # '10.0.4.1'
s[-4:]     # '8080'
s[::-1]    # reversed
```
Slicing never raises IndexError: `"abc"[0:100]` is `"abc"`.

### Methods you'll use daily
| Method | Example | Result |
|---|---|---|
| `strip()` / `lstrip()` / `rstrip()` | `"  WEB-01 \n".strip()` | `"WEB-01"` |
| `strip(chars)` | `"--x--".strip("-")` | `"x"` (a set of chars, not a substring!) |
| `lower()` / `upper()` | `"WEB-01".lower()` | `"web-01"` |
| `casefold()` | `"Straße".casefold()` | `"strasse"` (aggressive, for Unicode comparisons) |
| `split()` | `"a  b\tc".split()` | `['a', 'b', 'c']` (any whitespace, drops empties) |
| `split(",")` | `"a,,b".split(",")` | `['a', '', 'b']` (keeps empties!) |
| `split(",", 1)` | `"k=v=x".split("=", 1)` | `['k', 'v=x']` (maxsplit) |
| `rsplit(":", 1)` | `"[::1]:443".rsplit(":", 1)` | `['[::1]', '443']` |
| `partition("=")` | `"key=val".partition("=")` | `('key', '=', 'val')` (always 3 parts) |
| `startswith()` / `endswith()` | `line.startswith(("ERROR", "CRIT"))` | accepts a tuple |
| `replace(old, new)` | `"a-b-c".replace("-", "_")` | `"a_b_c"` |
| `removeprefix()` / `removesuffix()` (3.9+) | `"web-01.prod".removesuffix(".prod")` | `"web-01"` |
| `join()` | `",".join(["a", "b"])` | `"a,b"` (method is on the separator) |
| `find()` / `index()` | `"abc".find("z")` | `-1` (`index()` raises ValueError) |
| `in` | `"ERROR" in line` | `True` / `False` |
| `isdigit()` | `"8080".isdigit()` | `True` (`"-1".isdigit()` is `False`) |
| `zfill()` | `"7".zfill(3)` | `"007"` |
| `splitlines()` | `"a\nb\r\nc".splitlines()` | `['a', 'b', 'c']` |

**Trap:** `strip("abc")` removes any of those characters from the ends, not the substring `"abc"`. Use `removeprefix()` / `removesuffix()` for substrings.

### Chaining
```python
raw = "  WEB-01 , 10.0.4.17 , 8080 , 87.456 , true  "
fields = [f.strip() for f in raw.strip().split(",")]
# ['WEB-01', '10.0.4.17', '8080', '87.456', 'true']
```

### Raw strings and escapes
```python
path = r"C:\new\temp"     # raw: backslashes are literal
pattern = r"\d+\.\d+"     # always use raw strings for regex
```

---

## 5. f-strings and format specs

```python
host, cpu = "web-01", 87.456
print(f"{host} cpu={cpu}")             # web-01 cpu=87.456
print(f"{host=}")                      # host='web-01'   (3.8+, great for debug)
print(f"{cpu * 100:.0f}%")             # expressions allowed
print(f"{host!r}")                     # 'web-01'  (repr, shows quotes/whitespace)
```

### Format spec mini-language: `{value:[fill][align][width][,][.precision][type]}`

| Spec | Example | Output | Meaning |
|---|---|---|---|
| `<12` | `f"[{'web':<12}]"` | `[web         ]` | left-align, width 12 |
| `>12` | `f"[{'web':>12}]"` | `[         web]` | right-align |
| `^12` | `f"[{'web':^12}]"` | `[    web     ]` | center |
| `*^12` | `f"[{'web':*^12}]"` | `[****web*****]` | custom fill char |
| `.1f` | `f"{87.456:.1f}"` | `87.5` | 1 decimal place |
| `5.1f` | `f"[{87.456:5.1f}]"` | `[ 87.5]` | width 5 (incl. the dot), 1 decimal |
| `>8.2f` | `f"[{3.14159:>8.2f}]"` | `[    3.14]` | right, width 8, 2 decimals |
| `,` | `f"{1234567:,}"` | `1,234,567` | thousands separator |
| `_` | `f"{1234567:_}"` | `1_234_567` | |
| `.1%` | `f"{0.8745:.1%}"` | `87.5%` | percentage (multiplies by 100) |
| `05d` | `f"{7:05d}"` | `00007` | zero pad |
| `x` / `b` | `f"{255:x}"`, `f"{5:b}"` | `ff`, `101` | hex / binary |
| `.2e` | `f"{12345.678:.2e}"` | `1.23e+04` | scientific |

**Width is a minimum, not a maximum.** A value longer than the width is never truncated, it just breaks your alignment. Size columns for the worst case: `255.255.255.255:65535` is **21** characters, so the endpoint column is `:<21`.

### Nested (dynamic) widths
```python
W = 21
print(f"{endpoint:<{W}}")
```

### Building aligned tables
```python
rows = [("web-01", "10.0.4.17:8080", 87.456), ("db-primary", "10.0.9.200:5432", 12.3)]
print(f"{'HOST':<12} {'ENDPOINT':<21} {'CPU%':>6}")
for host, ep, cpu in rows:
    print(f"{host:<12} {ep:<21} {cpu:>6.1f}")
```
```
HOST         ENDPOINT                CPU%
web-01       10.0.4.17:8080          87.5
db-primary   10.0.9.200:5432         12.3
```
Right-align numbers, left-align text: decimal points line up and it reads like `top` / `kubectl get`.

### f-strings vs `%` vs `.format()`
- **f-strings:** default for everything you print or build.
- **`%`-style in logging:** `logger.info("host %s cpu %.1f", host, cpu)`. The logging module formats lazily, only if the record is actually emitted, and log aggregators can group by the unformatted template. Prefer this over `logger.info(f"...")` in hot paths.

---

## 6. Common pitfalls cheat sheet

| Pitfall | Wrong | Right |
|---|---|---|
| Parsing a bool | `bool("false")` → `True` | Set membership on `.strip().lower()` |
| Float string to int | `int("80.5")` → ValueError | `int(float("80.5"))` or keep as float |
| Comparing floats | `a == 0.3` | `math.isclose(a, 0.3)` |
| None checks | `if x == None` | `if x is None` |
| Value checks with `is` | `if count is 1000` | `if count == 1000` |
| Falsy defaults | `port = p or 8080` (kills 0) | `port = 8080 if p is None else p` |
| Ignoring immutability | `s.strip()` (result discarded) | `s = s.strip()` |
| String building in loop | `out += line` | `parts.append(line)` then `"".join(parts)` |
| `split(",")` on blanks | `"a,,b"` → `['a','','b']` | Filter empties or validate |
| `strip("abc")` as substring | Removes chars a/b/c | `removeprefix()` / `removesuffix()` |
| Unchecked unpacking | `a, b, c = line.split(",")` | Check `len(parts)` first, clear error |
| Magic numbers | `if cpu > 85:` | `CPU_CRIT_THRESHOLD = 85.0` |
| `nan` slips through | `float("nan")` is valid | `math.isfinite(x)` check |
| Mutable default arg | `def f(x=[])` | `def f(x=None)` (covered on Day 3) |

---

## 7. SRE angle

Where Day 1 shows up in real work:

- **Parsing tool output.** `df -h`, `ss -tlnp`, `kubectl get pods`, `/proc/loadavg`: all text that needs `strip()`, `split()` and typed conversion.
  ```python
  with open("/proc/loadavg") as f:
      load1, load5, load15, *_ = f.read().split()
  load1 = float(load1)
  ```
- **Environment variables are always strings.** `os.environ.get("DRY_RUN", "false")` returns `"false"`, which is truthy. Parse it with a set, exactly like the Day 1 task. This exact bug has deleted production resources in "dry run" mode.
- **Config values.** `int(os.environ["MAX_RETRIES"])` can raise `KeyError` or `ValueError`; fail fast at startup with a clear message, not deep inside a loop at 3 AM.
- **Thresholds as named constants.** `CPU_CRIT_THRESHOLD`, `DISK_WARN_PCT`: grep-able, reviewable, and easy to lift into config later.
- **Readable on-call output.** Aligned columns let you scan 200 hosts in seconds. Misaligned output costs time during an incident.
- **Log lines.** Use `logging` with `%s` placeholders, and `!r` when echoing untrusted input so hidden whitespace and control characters are visible.
- **Bad data is normal.** Monitoring agents send truncated lines, `N/A`, empty fields, `nan`. Guard every conversion and decide explicitly: skip with a warning, or fail.

---

## 8. Day 1 task: worked solution

**Scenario:** A monitoring agent emits lines like:
```
  WEB-01 , 10.0.4.17 , 8080 , 87.456 , true  
```
Fields: `hostname, ip, port, cpu_percent, healthy`. Parse into typed fields, flag critical CPU, print aligned output.

```python
#!/usr/bin/env python3
"""Week 0 Day 1: parse a monitoring line into typed fields."""

CPU_CRIT_THRESHOLD = 85.0
EXPECTED_FIELDS = 5
TRUE_VALUES = {"true", "yes", "1", "on"}
FALSE_VALUES = {"false", "no", "0", "off"}

HOST_W = 12
ENDPOINT_W = 21   # len("255.255.255.255:65535")
CPU_W = 6


def parse_bool(raw: str) -> bool:
    value = raw.strip().lower()
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    raise ValueError(f"invalid boolean: {raw!r}")


def parse_line(line: str) -> tuple[str, str, int, float, bool]:
    parts = [p.strip() for p in line.strip().split(",")]
    if len(parts) != EXPECTED_FIELDS:
        raise ValueError(
            f"expected {EXPECTED_FIELDS} fields, got {len(parts)}: {line!r}"
        )

    host_raw, ip, port_raw, cpu_raw, healthy_raw = parts

    try:
        port = int(port_raw)
        cpu = float(cpu_raw)
    except ValueError as exc:
        raise ValueError(f"bad numeric field in {line!r}: {exc}") from None

    if not 0 < port <= 65535:
        raise ValueError(f"port out of range: {port}")

    return host_raw.lower(), ip, port, cpu, parse_bool(healthy_raw)


def format_row(host: str, ip: str, port: int, cpu: float, healthy: bool) -> str:
    endpoint = f"{ip}:{port}"
    status = "CRIT" if cpu >= CPU_CRIT_THRESHOLD else "OK"
    health = "healthy" if healthy else "DOWN"
    return f"{host:<{HOST_W}} {endpoint:<{ENDPOINT_W}} {cpu:>{CPU_W}.1f} {status:<4} {health}"


if __name__ == "__main__":
    sample = "  WEB-01 , 10.0.4.17 , 8080 , 87.456 , true  "
    print(f"{'HOST':<{HOST_W}} {'ENDPOINT':<{ENDPOINT_W}} {'CPU%':>{CPU_W}} {'STAT':<4} HEALTH")
    print(format_row(*parse_line(sample)))
```

**Output:**
```
HOST         ENDPOINT                CPU% STAT HEALTH
web-01       10.0.4.17:8080          87.5 CRIT healthy
```

**Try these inputs to test your edge cases:**
```python
"WEB-01,10.0.4.17,8080,87.4"            # 4 fields   -> ValueError (count)
"WEB-01,10.0.4.17,80.5,87.4,true"       # float port -> ValueError
"WEB-01,10.0.4.17,8080,N/A,true"        # bad cpu    -> ValueError
"WEB-01,10.0.4.17,8080,87.4,maybe"      # bad bool   -> ValueError
"WEB-01,10.0.4.17,99999,87.4,true"      # bad port   -> ValueError
```

Stretch ideas (not needed today): validate the IP with `ipaddress.ip_address(ip)`, reject `nan`/`inf` CPU with `math.isfinite()`, return a `dataclass` instead of a tuple (Day 5).

---

## 9. Code review lessons

From your Day 1 review (final score **10/10**):

1. **Validate the field count before unpacking.** An unchecked `a, b, c, d, e = parts` gives `ValueError: not enough values to unpack`, which tells the on-call engineer nothing about which line was bad.
2. **Guard every conversion.** `int()`, `float()` and bool parsing all fail on real data. Catch `ValueError` specifically and include the raw value in the message.
3. **No magic numbers.** `CPU_CRIT_THRESHOLD`, column widths, and the expected field count are all named.
4. **Pad columns for the worst case.** Width is a minimum; size the endpoint column for `255.255.255.255:65535` (21 chars).
5. **Never trust `bool(str)`.** Explicit allow-lists in sets, and reject anything unknown.

---

## 10. Interview Q&A

### From today's session

**Q1. What's wrong with building a string with `s += line` in a loop?**
Strings are immutable, so every `+=` creates a new string and copies everything built so far. For *n* lines that's 1 + 2 + … + *n* character copies, so **O(n²)** time, plus lots of short-lived garbage. The fix is to collect pieces in a list and join once, which is **O(n)**:
```python
parts = []
for line in lines:
    parts.append(line)
result = "".join(parts)
# or, simplest: result = "".join(lines)
```
`io.StringIO` is the alternative when you're writing incrementally like a file. CPython sometimes optimises `+=` in place when the string has only one reference, but that is an implementation detail; don't rely on it (PyPy and other runtimes don't do it).
> **Your habit to build:** in an interview, always state the *cost* (O(n²), copies) **and** the *fix* (`"".join()` / `StringIO`). Half an answer reads as a junior answer.

**Q2. What's the difference between `==` and `is`?**
- `==` compares **values** by calling `__eq__`.
- `is` compares **identity**: are both names the same object in memory (`id(a) == id(b)`)?

Use `is` only for singletons: `None`, `True`, `False`, sentinel objects. `x is None` is correct because `None` is a singleton, and it's faster and safe because `__eq__` can be overridden (a class could make `obj == None` return `True`).

**Small-int caching trap:** CPython pre-creates ints from -5 to 256.
```python
a = 256; b = 256; a is b    # True  (cached object)
a = 257; b = 257; a is b    # may be False in the REPL
```
Inside one script or function, the compiler may reuse the same constant so `257 is 257` can be `True`. The result depends on implementation details, which is exactly why you never use `is` for value comparison. Python 3.8+ even warns: `SyntaxWarning: "is" with a literal`.

### More practice questions

**Q3. Is Python statically or dynamically typed? Strongly or weakly?**
Dynamically typed (types belong to objects, checked at runtime) and strongly typed (no implicit coercion between unrelated types: `"1" + 1` raises `TypeError`). Type hints don't change runtime behaviour; they're checked by tools like `mypy`.

**Q4. Mutable vs immutable: name examples and why it matters.**
Immutable: `int`, `float`, `str`, `bool`, `tuple`, `frozenset`, `bytes`, `None`. Mutable: `list`, `dict`, `set`, `bytearray`, most user classes. It matters for: hashability (only immutables can be dict keys / set members), shared references (`b = a` then mutate), default arguments, and thread safety.

**Q5. Why does `0.1 + 0.2 != 0.3`, and how do you compare floats?**
Floats are binary IEEE-754 doubles; 0.1 has no exact binary representation, so tiny rounding errors appear. Compare with `math.isclose(a, b, rel_tol=1e-9)` or an explicit tolerance. Use `decimal.Decimal` for money / exact decimal arithmetic.

**Q6. What does `int("80.5")` do, and how do you get 80?**
Raises `ValueError`, because `int()` on a string only accepts integer literals. Use `int(float("80.5"))` (truncates toward zero) or `round(float(...))`, after deciding which behaviour you want. In real parsers wrap it in `try/except ValueError`.

**Q7. An env var `DRY_RUN=false` is set. Why does `if os.environ.get("DRY_RUN"):` enter the block?**
All env vars are strings, and any non-empty string is truthy, so `"false"` is `True`. Parse explicitly: `os.environ.get("DRY_RUN", "true").strip().lower() in {"1", "true", "yes", "on"}`. Default to the *safe* value (dry-run on) when it's missing.

**Q8. What is truthiness? List the falsy values.**
Every object has a boolean value used by `if`/`while`/`and`/`or`. Falsy: `None`, `False`, `0`, `0.0`, `0j`, `""`, `b""`, empty containers (`[]`, `()`, `{}`, `set()`, `range(0)`), and objects whose `__bool__` returns `False` or `__len__` returns 0. Everything else is truthy.

**Q9. What do `and` / `or` actually return?**
Not necessarily a bool: they return one of the operands. `a or b` returns `a` if `a` is truthy, else `b`. `a and b` returns `a` if `a` is falsy, else `b`. That's why `port = cfg_port or 8080` works, and also why it silently replaces a valid `0`.

**Q10. `split()` vs `split(" ")`?**
`split()` with no argument splits on any run of whitespace (spaces, tabs, newlines) and drops empty strings, which is what you want for `ps`/`df` output. `split(" ")` splits on every single space and keeps empty strings: `"a  b".split(" ")` gives `['a', '', 'b']`.

**Q11. f-strings vs `%`-formatting in logging calls: which and why?**
Use `logger.info("host=%s cpu=%.1f", host, cpu)`. Logging defers formatting until the record is actually emitted (no cost if the level is disabled), and aggregators like Sentry can group events by the constant template. `logger.info(f"...")` formats every time and makes each message unique. f-strings are fine everywhere else.

**Q12. How would you safely convert untrusted input to a number in a monitoring pipeline?**
Strip it, try the conversion catching only `ValueError` (and `TypeError` if `None` is possible), reject `nan`/`inf` with `math.isfinite()`, range-check (port 1–65535, percent 0–100), and on failure either skip and log the raw value with `!r` plus a counter metric, or fail fast if it's config. Never let one bad line crash a long-running collector.

**Q13. Why are strings immutable in Python? Give two benefits.**
(1) Hashability: they can be dict keys and set members, and the hash can be cached. (2) Safety: you can pass strings around and share them between threads without defensive copies. (3) It enables interning and memory sharing of identical strings. The cost is that "modification" creates new objects, hence `"".join()`.

**Q14. What does `sys.intern()` do and when could an SRE care?**
It stores one canonical copy of a string so equal strings share one object. Useful when parsing millions of log lines with a small set of repeated values (hostnames, log levels, status codes): it cuts memory and makes dict lookups faster. Python auto-interns many identifier-like literals, but not strings read from files.

**Q15. How big is an int in Python? Can it overflow?**
Python `int` is arbitrary precision, so it never overflows; it just grows (a small int is about 28 bytes on 64-bit CPython, check with `sys.getsizeof(1)`). Floats can overflow to `inf`. This matters when values cross into C-backed libraries (`numpy`, `struct`, databases) that use fixed-width ints.

**Q16. How do you print a table where one column must fit `255.255.255.255:65535`?**
Use a fixed-width f-string spec sized for the worst case: `f"{endpoint:<21}"`. Width is a minimum, so anything longer isn't truncated and will push columns out of line; put widths in constants and use nested specs like `f"{x:<{W}}"`. Right-align numbers (`:>6.1f`) so decimal points line up.

---

## 11. Quick revision card

```text
Names point to objects. Assignment never copies.
int never overflows | float: never ==, use math.isclose | bool is an int
None: one object -> "is None"
is = identity | == = value
bool("false") is True -> parse with a set on .strip().lower()
int("80.5") -> ValueError -> int(float(x)) or keep float
str is immutable -> methods return NEW strings -> rebind
Build strings: list + "".join()  (never += in a loop, O(n^2))
split() = any whitespace, drops empties | split(",") keeps empties
strip("abc") strips characters, not a substring -> removeprefix/removesuffix
f"{x:<12}" left | {x:>6.1f} right, 1 dp | {x:,} | {x:.1%} | {x=}
Width is a MINIMUM -> size for worst case (21 for ip:port)
Validate count -> guard conversions -> named constants -> aligned output
```

---

## Commit this file

```bash
cd ~/sre-python-mastery
mkdir -p week0
# copy day1_notes.md into week0/ (e.g. from your Downloads folder)
cp ~/Downloads/day1_notes.md week0/day1_notes.md
git add week0/day1_notes.md
git commit -m "Week 0 Day 1: notes on variables, types, strings and f-strings"
git push origin main
```
