#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Validate, list and stage data-only submissions. Run from any working directory."""
import argparse
import json
from pathlib import Path
import sys
import zlib

from PIL.Image import DecompressionBombError

from sdk import matrix, targets, zsp
from sdk.metadata import ROOT, check_id, directory, plain, read, rules, sha, validate
from sdk.zsp import require

PACKS = ROOT / "packs"


def catalog(root=PACKS):
    found, ids = {}, {}
    for name in sorted(directory(root) - {"README.md"}):
        check_id(name)
        key = zlib.crc32(name.encode())
        require(key and key not in ids, f"ID collision: {name} and {ids.get(key)}")
        ids[key] = name
        folder = root / name
        paths = [folder]
        if "variants" in directory(folder):
            require(directory(folder) == {"variants"}, "use one pack or the variants form")
            layouts = sorted(directory(folder / "variants"))
            require(layouts and set(layouts) <= zsp.MODELS.keys(), "invalid variant layouts")
            paths = [folder / "variants" / layout for layout in layouts]
        for path in paths:
            pack = validate(path)
            require(pack["id"] == name, "ID must match directory")
            require(path == folder or path.name == pack["template"], "variant layout mismatch")
            found[name, pack["template"]] = pack
    return found


def resolve(entries, selector):
    name, _, layout = selector.partition("@")
    matches = [p for (n, t), p in entries.items() if name == n and (not layout or layout == t)]
    require(len(matches) == 1, f"unknown or ambiguous subject {selector}: specify id@layout")
    return matches[0]


def init(folder, name, layout, model):
    check_id(name)
    spec = zsp.MODELS[layout]
    params = None
    if model:
        (stock,) = (ROOT.parent / "e7_weights/ipu").glob(f"pcnnp_{spec.model}_*.bin")
        params = zsp.weights(plain(model, spec.size + 64), stock.read_bytes(), spec)
    src = read(ROOT / "templates/SOURCE.JSON")
    zsp.init_folder(folder, layout, name)
    if params:
        (folder / "WEIGHTS.F16").write_bytes(params)
        src["weights"]["weights_sha256"] = sha(params)
        src["weights"]["weights_crc32"] = f"{zlib.crc32(params):08x}"
    (folder / "SOURCE.JSON").write_text(json.dumps(src, indent=2) + "\n", encoding="utf8")
    print(f"Created {folder}. Complete ICON.PNG, weights, metadata and provenance before checking.")


def emit(value):
    print(json.dumps(value, indent=2, ensure_ascii=False))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest="action", required=True)
    new = cmd.add_parser("init", help="create an incomplete pack for editing")
    new.add_argument("id")
    new.add_argument("--template", required=True, choices=sorted(zsp.MODELS))
    new.add_argument("--model", type=Path, help="optional local Z8M1 file")
    new.add_argument("--out", type=Path, help="new directory (default packs/<id>)")
    digests = cmd.add_parser(
        "hashes", help="print asset digests for SOURCE.JSON without changing files"
    )
    digests.add_argument("folder", type=Path)
    cmd.add_parser("list", help="list local subject variants and targets")
    check = cmd.add_parser("check", help="check catalog, profiles, evidence and generated matrix")
    check.add_argument("--pack", type=Path, help="also check an external export directory")
    table = cmd.add_parser("matrix", help="render evidence from reviewed JSON")
    table.add_argument("--write", action="store_true")
    table.add_argument("--zh", action="store_true")
    for action in ("build", "export"):
        build = cmd.add_parser(
            action, help="host-only packages" if action == "build" else "stage a lab card tree"
        )
        build.add_argument("subjects", nargs="*", metavar="ID[@layout]")
        build.add_argument("--pack", type=Path, help="one external export instead of catalog IDs")
        build.add_argument("--out", type=Path, required=True)
        if action == "export":
            build.add_argument("--target", required=True)
            build.add_argument(
                "--allow-degraded", action="store_true", help="explicit lab load test"
            )
    args = cli.parse_args()
    try:
        if args.action == "init":
            init(args.out or PACKS / args.id, args.id, args.template, args.model)
            return
        if args.action == "hashes":
            emit(validate(args.folder, external=True, hashes_only=True))
            return
        rules()
        ts = targets.profiles()
        rows = matrix.records(ts)
        if args.action == "matrix" and not args.write:
            sys.stdout.write(matrix.render(ts, rows, args.zh))
            return
        if args.action in ("matrix", "check"):
            for zh, filename in enumerate(("MATRIX.md", "MATRIX.zh-CN.md")):
                expected = matrix.render(ts, rows, bool(zh))
                path = ROOT / filename
                if args.action == "matrix":
                    path.write_text(expected, encoding="utf8")
                else:
                    require(
                        path.read_text(encoding="utf8") == expected,
                        "stale matrix: run matrix --write",
                    )
            if args.action == "matrix":
                return
        entries = catalog()
        if args.action == "list":
            emit(
                {
                    "targets": {k: v["status"] for k, v in ts.items()},
                    "subjects": [f"{name}@{layout}" for name, layout in entries],
                }
            )
        elif args.action == "check":
            print(
                f"PASS {len(entries)} published variants, {len(ts)} targets, {len(rows)} records, two matrices"
            )
            if args.pack:
                emit(targets.report(validate(args.pack, external=True)))
        else:
            require(bool(args.pack) != bool(args.subjects), "supply catalog IDs or one --pack")
            selected = (
                [validate(args.pack, external=True)]
                if args.pack
                else [resolve(entries, s) for s in args.subjects]
            )
            if args.action == "build":
                emit(targets.stage(selected, args.out))
            else:
                require(args.target in ts, "unknown target")
                receipt = targets.stage(
                    selected, args.out, args.target, ts[args.target], args.allow_degraded
                )
                if any(row["missing_minimum"] for row in receipt["subjects"]):
                    print(
                        "DEGRADED: load test only. Eye switching and missed small eyes possible.",
                        file=sys.stderr,
                    )
                emit(receipt)
    except (ValueError, TypeError, KeyError, OSError, DecompressionBombError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
