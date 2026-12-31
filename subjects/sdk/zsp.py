#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""ZSP2 metadata encoder and optional Z8M1 importer. Adapted from z8-extended."""
import hashlib
import json
from pathlib import Path
import re
import struct
from typing import NamedTuple
import zlib

from PIL import Image

LAYOUT = Path(__file__).with_name("subject_layout.inc")
LANGS = ("en", "zh-CN", "zh-TW", "ja")
SCENES = ("wildlife", "portrait", "sports", "vehicle")
STYLES = ("standard", "panasonic", "sony", "fusion")
OPTIONS = ("sticky", "coast", "stabilize", "depth")
PARTS = ("face", "head", "eye_left", "eye_right", "body_alt", "body")


class Layout(NamedTuple):
    model: int
    slot: int
    mode: int
    header: int
    size: int
    packed: int
    end: int
    first: int
    count: int
    stock: str


SOURCE = LAYOUT.read_text(encoding="utf8")
MODELS = {}
for row in re.findall(r"SP_LAYOUT\(([^)]+)\)", SOURCE):
    values = row.split(", ")
    item = Layout(*map(int, values[:-1]), values[-1].strip('"'))
    MODELS[f"pcnnp{item.model}-v1"] = item


def require(ok, message):
    if not ok:
        raise ValueError(message)


def spans(spec):
    def table(name):
        source = SOURCE.split("sp_" + name + "[] SP_DATA = {")[1].split("}")[0]
        return list(map(int, re.findall(r"\d+", source)))

    gaps, offsets, groups = map(table, ("gaps", "offsets", "groups"))
    offset = 0
    for i in groups[spec.first : spec.first + spec.count]:
        for gap in gaps[offsets[i] : offsets[i + 1]]:
            offset += gap
            length = 512 if gap else 32
            yield offset, length
            offset += length
    require(offset == spec.end, "bad template layout")


def weights(model, stock, spec):
    require(hashlib.sha256(stock).hexdigest() == spec.stock, f"need C3.11 stock {spec.model}")
    require(len(model) == spec.size + 64, "wrong Z8M1 size")
    h = struct.unpack_from("<16I", model)
    # The bird detector uses a revision number in the model_version field.
    require(
        model[:4] == b"Z8M1"
        and h[1:5] == (1, spec.slot, 0, spec.size)
        and h[6:8] == (0, spec.header)
        and (spec.model == 744 or h[8] == spec.model)
        and not any(h[9:15])
        and zlib.crc32(model[:60]) == h[15],
        "bad Z8M1 manifest",
    )
    payload = model[64:]
    require(zlib.crc32(payload) == h[5], "bad model CRC")
    rebuilt = bytearray(stock[spec.header : spec.header + spec.size])
    values = bytearray()
    for start, length in spans(spec):
        data = payload[start : start + length]
        rebuilt[start : start + length] = data
        values.extend(data)
    require(rebuilt == payload, "model changed immutable graph bytes")
    require(len(values) == spec.packed, "coefficient size")
    validate_values(values, spec)
    return values


def part_map(parts):
    """Three bits per AF destination, 0 = unused and 1..6 = source slot."""
    require(isinstance(parts, dict) and 1 <= len(parts) <= 6, "empty or invalid parts")
    word, used = 0, set()
    for dest, source in parts.items():
        require(
            dest in PARTS and source in PARTS and source not in used, "invalid or repeated part"
        )
        used.add(source)
        word |= (1 + PARTS.index(source)) << (3 * PARTS.index(dest))
    return word


def icon(path):
    with Image.open(path) as im:
        require(
            im.format == "PNG" and max(im.size) <= 1024 and not im.is_animated,
            "expected PNG <= 1024px",
        )
        rgba = im.convert("RGBA")
        mask = rgba.getchannel("A")
        if mask.getextrema()[0] == 255:
            mask = rgba.convert("L")
        mask.thumbnail((32, 32), Image.Resampling.LANCZOS)
        result = Image.new("L", (32, 32))
        result.paste(mask, ((32 - mask.width) // 2, (32 - mask.height) // 2))
        bits = result.point(lambda x: 255 if x >= 96 else 0, "1")
        require(bits.getextrema() == (0, 255), "empty or solid icon")
        mask = bits.tobytes()
        require(any(mask) and not all(b == 255 for b in mask), "empty mask")
        return mask


def init_folder(folder, template, subject_id):
    spec = MODELS[template]
    scene = {700: "portrait", 740: "wildlife", 744: "wildlife", 750: "vehicle", 754: "vehicle"}[
        spec.model
    ]
    config = {
        "schema": 2,
        "id": subject_id,
        "template": template,
        "name": {"en": f"Model {spec.model}"},
        "minimum_capabilities": [],
        "enhanced_capabilities": [],
    }
    policy = {"scene": scene, "style": "standard", **dict.fromkeys(OPTIONS, True)}
    folder.mkdir(parents=True)
    for name, obj in (("SUBJECT.JSON", config), ("FOCUS.JSON", policy)):
        (folder / name).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf8")


def unique_fields(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON field")
    return result


def padding_754():
    """Physical offsets in the packed stream, independent of any camera address."""
    # The first 40 groups alternate 3 and 16 input channels. Bias follows block 0.
    for group in range(0, 40, 2):
        for block in range(9):
            base = group * 4640 + block * 512 + (32 if block else 0)
            for row in range(16):
                yield base + row * 32 + 6, 26
    # Two groups with only ten output channels, including the bias vector.
    for start, blocks in ((978240, 6), (1502208, 8)):
        yield start + 512 + 20, 12
        for block in range(blocks):
            yield start + block * 512 + (32 if block else 0) + 320, 192


def validate_values(values, spec):
    require(len(values) == spec.packed, "wrong parameter length")
    strict = spec.model == 754
    if strict:
        require(
            all(not any(values[start : start + n]) for start, n in padding_754()),
            "nonzero pcnnp754-v1 padding",
        )
    for (bits,) in struct.iter_unpack("<H", values):
        if bits & 0x7C00 == 0x7C00:
            raise ValueError("non-finite FP16")
        if strict and 0 < bits & 0x7FFF < 0x400:
            raise ValueError("pcnnp754-v1 subnormal FP16")


def compile_pack(folder):
    config = json.loads(
        (folder / "SUBJECT.JSON").read_text(encoding="utf8"), object_pairs_hook=unique_fields
    )
    version = config["schema"]
    spec = MODELS.get(config["template"])
    keys = {"schema", "id", "template", "name"}
    optional = {"parts", "minimum_capabilities", "enhanced_capabilities"}
    require(
        type(version) is int and version == 2 and spec and keys <= set(config) <= keys | optional,
        "unsupported subject schema or template",
    )
    mapping = part_map(config["parts"]) if "parts" in config else 0
    require(re.fullmatch(r"[a-z0-9._-]{1,64}", config["id"]), "invalid id")
    policy = json.loads(
        (folder / "FOCUS.JSON").read_text(encoding="utf8"), object_pairs_hook=unique_fields
    )
    require(
        set(policy) == set(OPTIONS) | {"scene", "style"}
        and all(type(policy[k]) is bool for k in OPTIONS),
        "invalid policy",
    )
    values = (folder / "WEIGHTS.F16").read_bytes()
    validate_values(values, spec)
    require(zlib.crc32(values) and zlib.crc32(config["id"].encode()), "reserved CRC value")
    names = config["name"]
    require(
        isinstance(names, dict) and "en" in names and not names.keys() - set(LANGS),
        "name languages",
    )
    title = bytearray()
    for lang in LANGS:
        name = names.get(lang, names["en"])
        require(
            isinstance(name, str)
            and 1 <= len(name) <= 11
            and name.strip()
            and all(
                32 <= ord(c) <= 126 or 0x3041 <= ord(c) <= 0x30FF or 0x4E00 <= ord(c) <= 0x9FFF
                for c in name
            ),
            "name must fit 11 display characters",
        )
        title.extend(name.encode("utf-16le").ljust(24, b"\0"))
    flags = sum(int(policy[k]) << i for i, k in enumerate(OPTIONS))
    header = struct.pack(
        "<4sHHIII4BI",
        f"ZSP{version}".encode(),
        version,
        spec.model,
        len(values),
        zlib.crc32(values),
        zlib.crc32(config["id"].encode()),
        SCENES.index(policy["scene"]),
        STYLES.index(policy["style"]),
        flags,
        0,
        mapping,
    )
    header += title + icon(folder / "ICON.PNG")
    require(len(header) == 252, "metadata size")
    return header + struct.pack("<I", zlib.crc32(header)) + values
