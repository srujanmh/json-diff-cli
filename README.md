# json-diff-cli

A dependency-free Python CLI that shows the structural differences between two JSON files, path by path.

## Features

- Reports added, removed and changed values with JSONPath-style paths such as `$.users[1].name`
- Walks nested objects and arrays
- `--ignore-order` treats arrays as unordered collections
- `--json` prints machine-readable output for scripts
- `--color` for coloured terminal output, `-q` for exit-code-only checks
- Exit code `0` when the files match and `1` when they differ, which suits CI checks

## Usage

```bash
python3 jsondiff.py old.json new.json
```

Example output:

```
~ $.users[1].name: "Bo" -> "Bob"
+ $.users[2]: {"name": "Cy"}
- $.version: 1
1 added, 1 removed, 1 changed
```

Other options:

```bash
python3 jsondiff.py a.json b.json --ignore-order
python3 jsondiff.py a.json b.json --json
cat a.json | python3 jsondiff.py - b.json
```

## Tests

```bash
python3 -m unittest -v
```

## Tech

Python 3.8+ standard library only (`json`, `argparse`, `unittest`).
