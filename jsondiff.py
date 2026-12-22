#!/usr/bin/env python3
"""Compare two JSON documents and report structural differences by path."""

import argparse
import json
import sys

MISSING = object()


def _fmt_path(parts):
    if not parts:
        return "$"
    out = "$"
    for p in parts:
        if isinstance(p, int):
            out += f"[{p}]"
        elif p.isidentifier():
            out += f".{p}"
        else:
            out += "[" + json.dumps(p) + "]"
    return out


def diff(a, b, path=None, ignore_order=False):
    """Return a list of (kind, path, old, new) tuples.

    kind is one of "added", "removed", "changed".
    """
    path = path or []
    changes = []
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(set(a) | set(b)):
            if key not in b:
                changes.append(("removed", _fmt_path(path + [key]), a[key], MISSING))
            elif key not in a:
                changes.append(("added", _fmt_path(path + [key]), MISSING, b[key]))
            else:
                changes.extend(diff(a[key], b[key], path + [key], ignore_order))
    elif isinstance(a, list) and isinstance(b, list):
        if ignore_order:
            changes.extend(_diff_unordered(a, b, path))
        else:
            for i in range(max(len(a), len(b))):
                if i >= len(b):
                    changes.append(("removed", _fmt_path(path + [i]), a[i], MISSING))
                elif i >= len(a):
                    changes.append(("added", _fmt_path(path + [i]), MISSING, b[i]))
                else:
                    changes.extend(diff(a[i], b[i], path + [i], ignore_order))
    elif type(a) is not type(b) or a != b:
        changes.append(("changed", _fmt_path(path), a, b))
    return changes


def _diff_unordered(a, b, path):
    key = lambda v: json.dumps(v, sort_keys=True)
    pool_b = [key(v) for v in b]
    pool_a = [key(v) for v in a]
    changes = []
    for i, v in enumerate(a):
        k = key(v)
        if k in pool_b:
            pool_b.remove(k)
        else:
            changes.append(("removed", _fmt_path(path + [i]), v, MISSING))
    for j, v in enumerate(b):
        k = key(v)
        if k in pool_a:
            pool_a.remove(k)
        else:
            changes.append(("added", _fmt_path(path + [j]), MISSING, v))
    return changes


def _short(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=False)


def render(changes, color=False):
    marks = {"added": ("+", "\033[32m"), "removed": ("-", "\033[31m"), "changed": ("~", "\033[33m")}
    lines = []
    for kind, path, old, new in changes:
        sign, col = marks[kind]
        if kind == "added":
            body = f"{path}: {_short(new)}"
        elif kind == "removed":
            body = f"{path}: {_short(old)}"
        else:
            body = f"{path}: {_short(old)} -> {_short(new)}"
        line = f"{sign} {body}"
        lines.append(f"{col}{line}\033[0m" if color else line)
    return "\n".join(lines)


def summary(changes):
    counts = {"added": 0, "removed": 0, "changed": 0}
    for c in changes:
        counts[c[0]] += 1
    return "{added} added, {removed} removed, {changed} changed".format(**counts)


def _load(path):
    try:
        if path == "-":
            return json.load(sys.stdin)
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        sys.exit(f"jsondiff: file not found: {path}")
    except json.JSONDecodeError as e:
        sys.exit(f"jsondiff: invalid JSON in {path}: {e}")


def main(argv=None):
    p = argparse.ArgumentParser(description="Show structural differences between two JSON files.")
    p.add_argument("old", help="original JSON file ('-' for stdin)")
    p.add_argument("new", help="changed JSON file")
    p.add_argument("--ignore-order", action="store_true", help="treat arrays as unordered")
    p.add_argument("--json", action="store_true", help="print changes as JSON")
    p.add_argument("--color", action="store_true", help="colorize output")
    p.add_argument("-q", "--quiet", action="store_true", help="print nothing, only set the exit code")
    args = p.parse_args(argv)

    changes = diff(_load(args.old), _load(args.new), ignore_order=args.ignore_order)
    if not args.quiet:
        if args.json:
            out = [{"op": k, "path": pa, **({} if o is MISSING else {"old": o}),
                    **({} if n is MISSING else {"new": n})} for k, pa, o, n in changes]
            print(json.dumps(out, indent=2, ensure_ascii=False))
        elif changes:
            print(render(changes, color=args.color))
            print(summary(changes))
        else:
            print("No differences.")
    return 1 if changes else 0


if __name__ == "__main__":
    sys.exit(main())
