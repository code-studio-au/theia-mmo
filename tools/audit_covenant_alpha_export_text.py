#!/usr/bin/env python3
"""Audit actual exported Covenant Alpha text, without launching a client.

Usage: python3 tools/audit_covenant_alpha_export_text.py BUILD_DIR
Expects BUILD_DIR/gameplay/dialogue.json and quest.json, and scans other
JSON under gameplay/ and map/. Does not inspect images, binary assets, or
external runtime strings. Exit nonzero for missing required exports or hits.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

SPOILERS = re.compile(r"\b(?:kel[’']?vari|nhal|oth[’']?varen|thes[’']?var|su[’']vareth|oma[’']vira|khor[’']vun|veilbreaker)\b", re.I)
COACH = re.compile(r"\bcoach(?:es)?\b|\bcoach[- ](?:service|route|station|travel)\b", re.I)


def walk(obj, location="$"):
    if isinstance(obj, str):
        yield location, obj
    elif isinstance(obj, list):
        for i, child in enumerate(obj):
            yield from walk(child, f"{location}[{i}]")
    elif isinstance(obj, dict):
        for key, child in obj.items():
            yield from walk(child, f"{location}.{key}")


def audit(root):
    gameplay = root / "gameplay"
    required = [gameplay / "dialogue.json", gameplay / "quest.json"]
    missing = [str(p) for p in required if not p.is_file()]
    if missing:
        raise ValueError("Missing generated gameplay exports: " + ", ".join(missing))
    paths = sorted(set(required) | set(gameplay.rglob("*.json")) |
                   set((root / "map").rglob("*.json")))
    result = {"root": str(root), "files": [], "hits": [], "limitations":
              ["No binary or image text", "No runtime-only UI strings",
               "No proof of in-game dialogue timing or branch execution"]}
    for path in paths:
        data = path.read_bytes()
        doc = json.loads(data)
        count = 0
        for pointer, line in walk(doc):
            count += 1
            for name, pattern in (("premature_revelation", SPOILERS),
                                  ("superseded_coach_service", COACH)):
                if pattern.search(line):
                    result["hits"].append({"file": str(path.relative_to(root)),
                                           "pointer": pointer, "rule": name,
                                           "excerpt": line[:200]})
        result["files"].append({"path": str(path.relative_to(root)),
                                "sha256": hashlib.sha256(data).hexdigest(),
                                "string_values": count})
    result["string_values"] = sum(f["string_values"] for f in result["files"])
    result["pass"] = not result["hits"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_dir", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = audit(args.build_dir)
    report = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    print(report)
    raise SystemExit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
