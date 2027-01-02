# SPDX-License-Identifier: GPL-3.0-only
"""Check target declarations, independently of a contributor's requested features."""
import io
import json
from pathlib import Path
import re
import struct
import tempfile
import zlib

from PIL import Image

from .metadata import ROOT, NATIVE, capabilities, directory, https, read, sha, text
from .zsp import MODELS, require

TARGETS = ROOT / "targets"


def positive(v):
    return type(v) is int and 0 < v <= 0xFFFFFFFF


def profile(t):
    keys = {
        "camera",
        "firmware",
        "runtime",
        "status",
        "directory",
        "slots",
        "layouts",
        "storage",
        "loading",
        "recovery",
        "icon_encoding",
        "dsp_slots",
        "arena_bytes",
        "io_buffer_bytes",
        "evidence",
    }
    require(
        set(t) == keys and all(text(t[k]) for k in ("camera", "firmware", "runtime")),
        "invalid camera profile fields",
    )
    require(
        t["status"] in ("report", "lab") and t["icon_encoding"] in ("gray8", "rgba", "source"),
        "invalid profile status or icon encoding",
    )
    require(
        t["storage"] in ("card", "card+optional-internal", "unknown")
        and t["loading"] in ("staged", "two-pass-in-place", "unknown")
        and t["recovery"] in ("cold-boot", "runtime", "unknown"),
        "invalid storage policy",
    )
    require(
        t["dsp_slots"] is None
        or (
            isinstance(t["dsp_slots"], list)
            and all(type(s) is int and 0 <= s < 256 for s in t["dsp_slots"])
            and len(set(t["dsp_slots"])) == len(t["dsp_slots"])
        ),
        "invalid DSP slots",
    )
    for field in ("arena_bytes", "io_buffer_bytes"):
        require(t[field] is None or positive(t[field]), "invalid memory limit")
    require(isinstance(t["layouts"], dict), "missing layouts")
    for name, spec in t["layouts"].items():
        require(
            name in MODELS and set(spec) == {"max_body_bytes", "capabilities"}, "invalid layout"
        )
        capabilities(spec["capabilities"])
        require(
            positive(spec["max_body_bytes"])
            or (t["status"] == "report" and spec["max_body_bytes"] is None),
            "missing body budget",
        )
    https(t["evidence"])
    if t["status"] == "report":
        require(
            t["directory"] is None and t["slots"] is None, "reports cannot define staging paths"
        )
    else:
        require(
            t["loading"] == "staged"
            and t["layouts"]
            and positive(t["slots"])
            and t["slots"] <= 8
            and t["storage"] != "unknown"
            and re.fullmatch("[A-Z0-9_]{1,8}/SUBJECT", t["directory"]),
            "invalid lab target",
        )
        require(
            t["directory"].split("/")[0] not in {"CON", "NUL", "PRN", "AUX"}
            and not re.fullmatch("(COM|LPT)[1-9]", t["directory"].split("/")[0]),
            "reserved root",
        )
    return t


def profiles(root=TARGETS):
    result = {}
    for name in sorted(directory(root)):
        require(re.fullmatch("[a-z0-9-]+[.]json", name), "invalid target filename")
        result[name[:-5]] = profile(read(root / name))
    require(result, "empty target registry")
    return result


def coverage(minimum, enhanced, available):
    if not minimum:
        return "Basic"
    if not minimum <= available:
        return "Load-only / Degraded"
    if enhanced and enhanced <= available:
        return "Full Parity"
    return "Usable"


def native_png(raw, encoding):
    if encoding == "source":
        return raw
    mode = {"gray8": "L", "rgba": "RGBA"}[encoding]
    with Image.open(io.BytesIO(raw)) as im:
        if im.mode == mode:
            return raw
        if mode == "L":
            # Composite transparency over black before computing luminance.
            canvas = Image.new("RGBA", im.size, (0, 0, 0, 255))
            canvas.alpha_composite(im.convert("RGBA"))
            im = canvas
        buf = io.BytesIO()
        im.convert(mode).save(buf, format="PNG")
        return buf.getvalue()


def report(pack, target=None):
    data = pack["data"]
    spec = MODELS[pack["template"]]
    row = {k: pack[k] for k in ("id", "template", "revision")}
    row.update(
        file_bytes=len(data),
        body_bytes=spec.size,
        parameter_bytes=spec.packed,
        sha256=sha(data),
        file_crc32=f"{zlib.crc32(data):08x}",
        parameter_crc=f"{struct.unpack_from('<I', data, 12)[0]:08x}",
        header_crc=f"{struct.unpack_from('<I', data, 252)[0]:08x}",
        id_key=f"{struct.unpack_from('<I', data, 16)[0]:08x}",
        rank_sha256=sha(pack["rank"]) if pack["rank"] else None,
        minimum=sorted(pack["minimum"]),
        enhanced=sorted(pack["enhanced"]),
    )
    if target:
        spec_decl = target["layouts"].get(pack["template"])
        require(spec_decl is not None, "layout unavailable for target")
        require(
            positive(spec_decl["max_body_bytes"]) and spec.size <= spec_decl["max_body_bytes"],
            "body budget exceeded or unknown",
        )
        available = set(spec_decl["capabilities"])
        # This exporter stages single-model ZSP2 only. Review files cannot supply RANK.
        available.discard("rank_sidecar")
        row.update(
            coverage=coverage(pack["minimum"], pack["enhanced"], available),
            missing_minimum=sorted(pack["minimum"] - available),
            missing_enhancements=sorted(pack["enhanced"] - available),
        )
    return row


def stage(packs, out, target_id=None, target=None, allow_degraded=False):
    require(
        (target_id is None) == (target is None), "target ID and profile must be supplied together"
    )
    if target is not None:
        profile(target)
        require(target["status"] == "lab", "report-only target: no verified ZSP2 staging path")
    require(1 <= len(packs) <= (target["slots"] if target else 8), "slot limit exceeded")
    rows = [report(p, target) for p in packs]
    require(len({r["id_key"] for r in rows}) == len(rows), "select one layout per stable ID")
    require(
        allow_degraded or not any(r.get("missing_minimum") for r in rows),
        "missing minimum AF features: use --allow-degraded only for load tests",
    )
    require(not out.exists() and not out.is_symlink(), "output must be a new directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp) / "export"
        dest = root / "card" / target["directory"] if target else root / "packages"
        dest.mkdir(parents=True)
        for i, (p, row) in enumerate(zip(packs, rows), 1):
            slot = f"S{i:02}"
            row["fat83_name"] = slot + ".ZSP"
            (dest / row["fat83_name"]).write_bytes(p["data"])
            assets = root / "review" / slot
            assets.mkdir(parents=True)
            if p["rank"]:
                (assets / "RANK.JSON").write_bytes(p["rank"])
            for name, raw in p["icons"].items():
                enc = target["icon_encoding"] if target else "source"
                (assets / NATIVE[name][0]).write_bytes(native_png(raw, enc))
        receipt = {
            "target": target_id,
            "scope": "lab only" if target else "offline only",
            "rank_installed": False,
            "subjects": rows,
        }
        (root / "manifest.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf8")
        require(not out.exists() and not out.is_symlink(), "output already exists")
        root.rename(out)
    return receipt
