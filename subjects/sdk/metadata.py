# SPDX-License-Identifier: GPL-3.0-only
"""Data-only submission checks. No imports, paths or commands from metadata."""
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
import zlib

from PIL import Image

from . import zsp
from .zsp import require

ROOT = Path(__file__).resolve().parents[1]
CAPS = {"bh02d", "min_eye_px_2", "rank_sidecar", "coproc_top32", "dynamic_roi", "hud_icon"}
NATIVE = {
    "menu_72x36.png": ("MENU.PNG", (72, 36)),
    "imenu_64x32.png": ("IMENU.PNG", (64, 32)),
    "hud_fill_24x32.png": ("HUDFILL.PNG", (24, 32)),
    "hud_outline_28x36.png": ("HUDLINE.PNG", (28, 36)),
}
REQUIRED = {"SUBJECT.JSON", "FOCUS.JSON", "SOURCE.JSON", "WEIGHTS.F16", "ICON.PNG"}
OPTIONAL = {"LICENSE", "EXCEPTIONS.md", "README.md", "RANK.JSON", "icons"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def plain(path, limit=65536):
    require(
        not path.is_symlink() and path.is_file() and 0 < path.stat().st_size <= limit,
        f"invalid file: {path.name}",
    )
    return path.read_bytes()


def directory(path):
    require(not path.is_symlink() and path.is_dir(), f"invalid directory: {path.name}")
    return {p.name for p in path.iterdir()}


def read(path, limit=65536):
    def invalid(value):
        raise ValueError(f"invalid number {value}")

    obj = json.loads(
        plain(path, limit).decode("utf8"),
        object_pairs_hook=zsp.unique_fields,
        parse_constant=invalid,
    )
    require(isinstance(obj, dict), f"expected object in {path.name}")
    return obj


def text(value):
    return isinstance(value, str) and value.strip().upper() not in {
        "",
        "TBD",
        "UNKNOWN",
        "NOASSERTION",
    }


def https(value):
    require(
        text(value)
        and value.isascii()
        and re.fullmatch(r"https://[A-Za-z0-9./_~%?=&+#:@-]+", value)
        and urlsplit(value).hostname
        and urlsplit(value).username is None,
        "public HTTPS URL required",
    )


def check_id(name):
    require(
        isinstance(name, str)
        and len(name) <= 64
        and re.fullmatch(r"[a-z0-9][a-z0-9_-]*(?:[.][a-z0-9][a-z0-9_-]*)+", name),
        "use a stable namespaced ID such as author.subject",
    )


def capabilities(items):
    require(
        isinstance(items, list) and set(items) <= CAPS and len(items) == len(set(items)),
        "unknown or duplicate capability",
    )
    return set(items)


def attribution(item):
    require(
        isinstance(item, dict) and text(item["author"]) and text(item["license"]),
        "missing author or license",
    )
    https(item["source"])
    if "additional_permission" in item:
        https(item["additional_permission"])


def digests(folder, data, icons, rank):
    fields = {
        "weights": {
            "weights_sha256": sha(data[256:]),
            "weights_crc32": f"{zlib.crc32(data[256:]):08x}",
        },
        "config": {
            stem + "_json_sha256": sha(plain(folder / (stem.upper() + ".JSON")))
            for stem in ("subject", "focus")
        },
        "icon": {"icon_png_sha256": sha(plain(folder / "ICON.PNG", 1048576))},
    }
    if icons:
        fields["icon"]["native_png_sha256"] = {k: sha(v) for k, v in icons.items()}
    if rank:
        fields["rank_curves"] = {"sha256": sha(rank)}
    return fields


def verify_source(folder, data, icons, rank):
    src = read(folder / "SOURCE.JSON")
    digest = sha(data[256:])
    if "schema" not in src:
        require(
            set(src) == {"author", "source", "license", "changes", "weights_sha256"}
            and not icons
            and not rank,
            "legacy provenance only supports basic packs",
        )
        attribution(src)
        require(
            text(src["changes"]) and src["weights_sha256"] == digest, "legacy provenance mismatch"
        )
        return "legacy"
    required = {"schema", "revision", "weights", "config", "icon"}
    if rank:
        required.add("rank_curves")
    require(
        type(src["schema"]) is int
        and src["schema"] == 2
        and required <= set(src) <= required | {"runtime_code"}
        and text(src["revision"]),
        "invalid SOURCE.JSON v2",
    )
    for k in required - {"schema", "revision"}:
        attribution(src[k])
    if not icons:
        require(not src["icon"].get("native_png_sha256"), "native icons missing")
    require(isinstance(src.get("runtime_code", []), list), "expected runtime references")
    for item in src.get("runtime_code", []):
        attribution(item)
    for section, values in digests(folder, data, icons, rank).items():
        for field, value in values.items():
            require(src[section][field] == value, f"{field} mismatch")
    if "zsp2_mono_32x32_bitmap_sha256" in src["icon"]:
        require(
            src["icon"]["zsp2_mono_32x32_bitmap_sha256"] == sha(data[124:252]), "bitmap mismatch"
        )
    return src["revision"]


def native_icons(folder):
    require(directory(folder / "icons") == {"native"}, "only native icons allowed")
    base = folder / "icons/native"
    names = directory(base)
    require(names and names <= NATIVE.keys(), "unknown icon role")
    icons = {}
    for name in sorted(names):
        icons[name] = plain(base / name, 1048576)
        with Image.open(base / name) as im:
            require(
                im.format == "PNG"
                and not im.is_animated
                and im.mode in ("L", "RGBA")
                and im.size == NATIVE[name][1],
                f"invalid native icon: {name}",
            )
            im.load()
    return icons


def check_pair(meta, data, rank, rules):
    # Only reviewed declarative files can pass. Never import a compiled .RNK.
    pair = {"parameter_crc": f"{zlib.crc32(data[256:]):08x}", "sha256": sha(data[256:])}
    require(
        any(
            r["id"] == meta["id"]
            and r["template"] == meta["template"]
            and r["rank_sha256"] == sha(rank)
            and pair in r["weights"]
            for r in rules
        ),
        "unregistered RANK / WEIGHTS.F16 pairing",
    )


def rules():
    doc = read(ROOT / "templates/rank-pairs.json")
    require(set(doc) == {"pairings"} and isinstance(doc["pairings"], list), "invalid RANK registry")
    seen = set()
    for item in doc["pairings"]:
        check_id(item["id"])
        require(
            item["template"] in zsp.MODELS
            and re.fullmatch("[a-f0-9]{64}", item["rank_sha256"])
            and item["weights"],
            "invalid RANK registration",
        )
        https(item["evidence"])
        for w in item["weights"]:
            key = item["id"], item["template"], item["rank_sha256"], w["parameter_crc"]
            require(
                key not in seen
                and re.fullmatch("[a-f0-9]{8}", w["parameter_crc"])
                and re.fullmatch("[a-f0-9]{64}", w["sha256"]),
                "bad or duplicate pairing",
            )
            seen.add(key)
    return doc["pairings"]


def validate(folder, external=False, hashes_only=False):
    files = directory(folder)
    allowed = REQUIRED | OPTIONAL | ({"S01.ZSP"} if external else set())
    required = REQUIRED - {"SOURCE.JSON"} if hashes_only else REQUIRED
    require(
        required <= files <= allowed,
        f"{folder.name}: missing {sorted(required - files)}, unexpected {sorted(files - allowed)}",
    )
    for name in files - {"icons"}:
        limit = {
            "WEIGHTS.F16": 2000000,
            "S01.ZSP": 2000256,
            "ICON.PNG": 1048576,
            "RANK.JSON": 524288,
        }
        plain(folder / name, limit.get(name, 65536))
    meta = read(folder / "SUBJECT.JSON")
    read(folder / "FOCUS.JSON")
    check_id(meta["id"])
    minimum = capabilities(meta.get("minimum_capabilities", []))
    enhanced = capabilities(meta.get("enhanced_capabilities", []))
    require(not minimum & enhanced, "capabilities overlap")
    if (meta["id"], meta["template"]) == ("ye602a.furrykon", "pcnnp754-v1"):
        require(
            minimum == {"bh02d", "min_eye_px_2", "rank_sidecar"}
            and enhanced == CAPS - minimum
            and meta.get("parts") == {"body": "body_alt", "head": "head", "eye_left": "eye_left"},
            "FurryKON 754 capability or part mismatch",
        )
    data = zsp.compile_pack(folder)
    if "S01.ZSP" in files:
        require(plain(folder / "S01.ZSP", 2000256) == data, "export differs from supplied S01.ZSP")
    icons = native_icons(folder) if "icons" in files else {}
    rank = None
    require(
        ("rank_sidecar" in (minimum | enhanced)) == ("RANK.JSON" in files),
        "RANK declaration mismatch",
    )
    if "RANK.JSON" in files:
        desc = read(folder / "RANK.JSON", 524288)
        require(
            desc["format"] == "furrykon_cleanroom_rank_curves_v1" and desc["profiles"],
            "unsupported calibration format",
        )
        rank = plain(folder / "RANK.JSON", 524288)
        if not hashes_only:
            check_pair(meta, data, rank, rules())
    if hashes_only:
        return digests(folder, data, icons, rank)
    revision = verify_source(folder, data, icons, rank)
    return dict(
        id=meta["id"],
        template=meta["template"],
        revision=revision,
        data=data,
        minimum=minimum,
        enhanced=enhanced,
        icons=icons,
        rank=rank,
    )
