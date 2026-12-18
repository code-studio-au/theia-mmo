#!/usr/bin/env python3
"""Audit actual exported Covenant Alpha text, without launching a client.

Usage: python3 tools/audit_covenant_alpha_export_text.py BUILD_DIR
Reads gameplay.manifest.json when present; otherwise expects
BUILD_DIR/gameplay/dialogue.json and quest.json. For a Covenant editor draft
use --full-realm to scan the exported playtest/world profiles, zone markers,
and the separate map used by the client. Does not inspect images, binary assets, or
external runtime strings. Exit nonzero for missing required exports or hits.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

SPOILERS = re.compile(r"\b(?:kel[’']?vari|nhal|oth[’']?varen|thes[’']?var|su[’']vareth|oma[’']vira|khor[’']vun|veilbreaker)\b", re.I)
COACH = re.compile(r"\bcoach(?:es)?\b|\bcoach[- ](?:service|route|station|travel)\b", re.I)
OLD_BOUNTY_SCOPE = re.compile(
    r"\b(?:enemies of the Seven Roads|in the seven regions|twenty[- ]one camp leaders)\b", re.I)


def walk(obj, location="$"):
    if isinstance(obj, str):
        yield location, obj
    elif isinstance(obj, list):
        for i, child in enumerate(obj):
            yield from walk(child, f"{location}[{i}]")
    elif isinstance(obj, dict):
        for key, child in obj.items():
            yield from walk(child, f"{location}.{key}")


def manifest_profiles(root):
    candidates = [root / "gameplay.manifest.json",
                  root / "gameplay" / "gameplay.manifest.json"]
    manifests = [p for p in candidates if p.is_file()]
    if len(manifests) > 1:
        raise ValueError("Ambiguous gameplay manifests")
    if not manifests:
        return None
    manifest = manifests[0]
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(doc, dict):
        raise ValueError("Invalid gameplay manifest")
    paths = []
    for role in ("dialogue", "quest"):
        name = doc.get(role)
        if not isinstance(name, str) or not name:
            raise ValueError("Missing generated gameplay exports: " + role)
        paths.append(resolve_profile(manifest.parent, name))
    for role, name in doc.items():
        if role in ("schema", "id", "revision") or not isinstance(name, str):
            continue
        paths.append(resolve_profile(manifest.parent, name))
    return paths


def resolve_profile(base, name):
    path = Path(name)
    if path.is_absolute() or not path.parts or any(p in ("..", ".") for p in path.parts):
        raise ValueError("Unsafe gameplay profile path: " + name)
    resolved = (base / path).resolve()
    if not resolved.is_relative_to(base.resolve()):
        raise ValueError("Gameplay profile escapes export root")
    return resolved


def audit(root, *, full_realm=False, inventory=None):
    # Canonicalize Windows short/long temp paths before computing relative names.
    root = root.resolve()
    world = root / "playtest/world" if full_realm else root
    gameplay = world / "gameplay"
    required = manifest_profiles(world)
    if full_realm:
        # A draft also has a gameplay/ directory. Never silently substitute
        # its templates for the profiles the server and client actually load.
        if required is None:
            raise ValueError("Missing exported gameplay manifest")
        required.extend([gameplay / "gameplay.manifest.json", root / "playtest/zone.json",
                         root / "map/overview.json"])
    if required is None:
        required = [gameplay / "dialogue.json", gameplay / "quest.json"]
    missing = [str(p) for p in required if not p.is_file()]
    if missing:
        raise ValueError("Missing generated gameplay exports: " + ", ".join(missing))
    paths = sorted(set(required) | set(gameplay.rglob("*.json")) |
                   set((root / "map").rglob("*.json")))
    result = {"root": str(root), "files": [], "hits": [], "limitations":
              ["No binary or image text", "No runtime-only UI strings",
               "No proof of in-game dialogue timing or branch execution"]}
    rules = [("premature_revelation", SPOILERS), ("superseded_coach_service", COACH)]
    if full_realm:
        rules.append(("superseded_bounty_scope", OLD_BOUNTY_SCOPE))
    for path in paths:
        data = path.read_bytes()
        doc = json.loads(data)
        count = 0
        for pointer, line in walk(doc):
            count += 1
            if inventory is not None:
                record = dict(file=path.relative_to(root).as_posix(), pointer=pointer, value=line)
                inventory.write(json.dumps(record, ensure_ascii=False) + "\n")
            for name, pattern in rules:
                if pattern.search(line):
                    result["hits"].append({"file": path.relative_to(root).as_posix(),
                                           "pointer": pointer, "rule": name,
                                           "excerpt": line[:200]})
        result["files"].append({"path": path.relative_to(root).as_posix(),
                                "sha256": hashlib.sha256(data).hexdigest(),
                                "string_values": count})
    result["string_values"] = sum(f["string_values"] for f in result["files"])
    result["pass"] = not result["hits"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_dir", type=Path)
    parser.add_argument("--full-realm", action="store_true",
                        help="Require the final Covenant playtest export and its map")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--inventory", type=Path,
                        help="Optional local JSONL of every string and source path for editorial review")
    args = parser.parse_args()
    if args.inventory:
        args.inventory.parent.mkdir(parents=True, exist_ok=True)
        with args.inventory.open("x", encoding="utf-8") as stream:
            result = audit(args.build_dir, full_realm=args.full_realm, inventory=stream)
    else:
        result = audit(args.build_dir, full_realm=args.full_realm)
    report = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    print(report)
    raise SystemExit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
