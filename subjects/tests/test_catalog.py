# SPDX-License-Identifier: GPL-3.0-only
import io
import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib

from PIL import Image

import catalog
from demo import demo
from sdk import matrix, metadata, targets, zsp
from sdk.metadata import ROOT, read, sha, validate


def write(path, obj):
    path.write_text(json.dumps(obj) + "\n", encoding="utf8")


class Catalog(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.packs = self.root / "packs"
        self.name = "example.synthetic"
        self.p = self.packs / self.name
        self.out = self.root / "out"
        demo(self.p)
        self.ts = targets.profiles()
        self.z8 = self.ts["z8-c311"]

    def change(self, file, **fields):
        path = self.p / file
        write(path, {**read(path), **fields})

    def test_mono_and_header(self):
        data = validate(self.p)["data"]
        self.assertEqual(data[:4], b"ZSP2")
        self.assertEqual(struct.unpack_from("<HHI", data, 4), (2, 754, 1506336))
        self.assertEqual(
            struct.unpack_from("<II", data, 12),
            (zlib.crc32(data[256:]), zlib.crc32(self.name.encode())),
        )
        self.assertEqual(struct.unpack_from("<I", data, 252)[0], zlib.crc32(data[:252]))
        self.assertEqual(len(data), 1506592)
        self.assertEqual(data[256:], (self.p / "WEIGHTS.F16").read_bytes())
        self.assertEqual(data[124:252], bytes(40) + bytes.fromhex("003ffc00") * 12 + bytes(40))

    def test_all_five_existing_containers(self):
        for layout, spec in zsp.MODELS.items():
            with self.subTest(layout=layout):
                source = "PCNNP744_V4.BIN" if spec.model == 744 else f"PCNNP{spec.model}.BIN"
                folder = self.root / layout
                catalog.init(
                    folder, self.name, layout, ROOT.parent / "optimized_models/ipu" / source
                )
                shutil.copy(self.p / "ICON.PNG", folder)
                self.assertEqual(len(zsp.compile_pack(folder)), spec.packed + 256)

    def test_immutable_graph(self):
        spec = zsp.MODELS["pcnnp754-v1"]
        model = bytearray((ROOT.parent / "optimized_models/ipu/PCNNP754.BIN").read_bytes())
        model[64] ^= 1
        struct.pack_into("<I", model, 20, zlib.crc32(model[64:]))
        struct.pack_into("<I", model, 60, zlib.crc32(model[:60]))
        stock = (ROOT.parent / "e7_weights/ipu/pcnnp_754_airplane.bin").read_bytes()
        with self.assertRaisesRegex(ValueError, "immutable"):
            zsp.weights(model, stock, spec)

    def test_padding(self):
        self.assertEqual(sum(n for _, n in zsp.padding_754()), 77592)
        data = bytearray((self.p / "WEIGHTS.F16").read_bytes())
        for offset in (6, 978240 + 512 + 20, 1506335):
            data[offset] = 1
            with self.assertRaisesRegex(ValueError, "padding"):
                zsp.validate_values(data, zsp.MODELS["pcnnp754-v1"])
            data[offset] = 0

    def test_numbers(self):
        path = self.p / "WEIGHTS.F16"
        data = path.read_bytes()
        for head in (b"\x01\x00", b"\x00\x7c", b"\xff\xff"):
            path.write_bytes(head + data[2:])
            with self.assertRaisesRegex(ValueError, "FP16"):
                validate(self.p)

    def test_bad_metadata(self):
        for f, change in [
            ("SUBJECT.JSON", {"parts": {"eye_left": "head", "body": "head"}}),
            ("SUBJECT.JSON", {"name": {"en": "too-long-to-fit"}}),
            ("SUBJECT.JSON", {"id": "../unsafe"}),
            ("SUBJECT.JSON", {"minimum_capabilities": ["no_such_feature"]}),
            (
                "SUBJECT.JSON",
                {"minimum_capabilities": ["bh02d"], "enhanced_capabilities": ["bh02d"]},
            ),
            ("SUBJECT.JSON", {"schema": 2.0}),
            ("FOCUS.JSON", {"sticky": 1}),
            ("SOURCE.JSON", {"author": ""}),
            ("SOURCE.JSON", {"source": "file:///not-public"}),
            ("SOURCE.JSON", {"weights_sha256": "0" * 64}),
        ]:
            with self.subTest(change=change):
                original = (self.p / f).read_bytes()
                self.change(f, **change)
                with self.assertRaises(ValueError):
                    validate(self.p)
                (self.p / f).write_bytes(original)

    def test_no_code_or_links(self):
        path = self.p / "plugin.so"
        path.write_bytes(b"fixture")
        with self.assertRaises(ValueError):
            validate(self.p)
        path.unlink()
        icon = self.p / "ICON.PNG"
        icon.rename(self.root / "ICON.PNG")
        icon.symlink_to(self.root / "ICON.PNG")
        with self.assertRaises(ValueError):
            validate(self.p)

    def test_duplicate_keys(self):
        (self.p / "SOURCE.JSON").write_text('{"a":3,"a":4}')
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate(self.p)

    def test_collision(self):
        (self.packs / "another.example").mkdir()
        with patch.object(catalog.zlib, "crc32", return_value=11), patch.object(
            catalog,
            "validate",
            side_effect=lambda folder: dict(id=folder.name, template="pcnnp754-v1"),
        ):
            with self.assertRaisesRegex(ValueError, "collision"):
                catalog.catalog(self.packs)

    def test_variants(self):
        self.p.rename(self.root / "first")
        v = self.p / "variants"
        demo(v / "pcnnp744-v1", self.name, "pcnnp744-v1")
        (self.root / "first").rename(v / "pcnnp754-v1")
        entries = catalog.catalog(self.packs)
        self.assertEqual(
            catalog.resolve(entries, self.name + "@pcnnp744-v1")["template"], "pcnnp744-v1"
        )
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            catalog.resolve(entries, self.name)
        with self.assertRaisesRegex(ValueError, "one layout"):
            targets.stage(list(entries.values()), self.out)
        self.assertFalse(self.out.exists())

    def test_corrupt_external_zsp(self):
        (self.p / "S01.ZSP").write_bytes(b"incomplete")
        with self.assertRaisesRegex(ValueError, "differs"):
            validate(self.p, external=True)
        with self.assertRaisesRegex(ValueError, "unexpected"):
            validate(self.p)

    def test_locked_pairs(self):
        rules = metadata.rules()
        self.assertEqual(len(rules[0]["weights"]), 2)
        pack = validate(self.p)
        data, rank = pack["data"], b"curve"
        match = dict(
            id=self.name,
            template=pack["template"],
            rank_sha256=sha(rank),
            weights=[dict(sha256=sha(data[256:]), parameter_crc=f"{zlib.crc32(data[256:]):08x}")],
        )
        metadata.check_pair(pack, data, rank, [match])
        for bad in (
            dict(match, rank_sha256="f" * 64),
            dict(match, id="other.pack"),
            dict(match, weights=[dict(match["weights"][0], sha256="0" * 64)]),
            dict(match, weights=[dict(match["weights"][0], parameter_crc="12345678")]),
        ):
            with self.assertRaises(ValueError):
                metadata.check_pair(pack, data, rank, [bad])

    def test_rank_declaration(self):
        self.change("SUBJECT.JSON", minimum_capabilities=["rank_sidecar"])
        with self.assertRaisesRegex(ValueError, "RANK declaration"):
            validate(self.p)

    def test_coverage(self):
        base = matrix.SUPPORT
        extra = metadata.CAPS - base
        self.assertEqual(targets.coverage(base, extra, base), "Usable")
        self.assertEqual(targets.coverage(base, extra, metadata.CAPS), "Full Parity")
        self.assertEqual(targets.coverage(base, extra, extra), "Load-only / Degraded")

    def test_no_silent_degrade(self):
        self.change("SUBJECT.JSON", minimum_capabilities=["bh02d"])
        pack = validate(self.p)
        with self.assertRaisesRegex(ValueError, "missing minimum"):
            targets.stage([pack], self.out, "z8-c311", self.z8)
        self.assertFalse(self.out.exists())
        row = targets.stage([pack], self.out, "z8-c311", self.z8, True)["subjects"][0]
        self.assertEqual(row["missing_minimum"], ["bh02d"])
        self.assertEqual(row["coverage"], "Load-only / Degraded")
        self.assertEqual((self.out / "card/FWEXT/SUBJECT/S01.ZSP").read_bytes(), pack["data"])

    def test_capacity(self):
        pack = validate(self.p)
        self.z8["layouts"][pack["template"]]["max_body_bytes"] = len(pack["data"])
        with self.assertRaisesRegex(ValueError, "budget"):
            targets.stage([pack], self.out, "z8-c311", self.z8, True)
        self.assertFalse(self.out.exists())

    def test_report_targets_blocked(self):
        pack = validate(self.p)
        for key, t in self.ts.items():
            if t["status"] == "report":
                with self.assertRaisesRegex(ValueError, "report-only"):
                    targets.stage([pack], self.out, key, t, True)
        self.assertFalse(self.out.exists())

    def test_profile_fields(self):
        for field, value in (
            ("slots", True),
            ("directory", "../SUBJECT"),
            ("directory", "BADLONGDIR/SUBJECT"),
            ("directory", "CON/SUBJECT"),
            ("loading", "two-pass-in-place"),
            ("dsp_slots", [37, 37]),
            ("arena_bytes", -1),
        ):
            with self.assertRaises(ValueError):
                targets.profile(dict(self.z8, **{field: value}))

    def test_no_overwrite_or_partial_tree(self):
        pack = validate(self.p)
        with patch.object(Path, "write_bytes", side_effect=OSError("write error")):
            with self.assertRaises(OSError):
                targets.stage([pack], self.out)
        self.assertFalse(self.out.exists())
        targets.stage([pack], self.out)
        with self.assertRaises(ValueError):
            targets.stage([pack], self.out)

    def test_native_icon_conversion(self):
        stream = io.BytesIO()
        Image.new("RGBA", (72, 36), (255, 255, 255, 0)).save(stream, "PNG")
        raw = targets.native_png(stream.getvalue(), "gray8")
        self.assertEqual(raw[24:26], bytes((8, 0)))
        with Image.open(io.BytesIO(raw)) as im:
            self.assertEqual(im.getextrema(), (0, 0))
        self.assertEqual(raw, targets.native_png(raw, "gray8"))

    def test_unknown_evidence(self):
        row = matrix.records(self.ts)[0][1]
        with self.assertRaises(ValueError):
            matrix.validate_record(dict(row, results={"cold_hud": "assumed"}), self.ts)
        with self.assertRaises(ValueError):
            matrix.validate_record(
                dict(row, results={"field_tracking": "pass"}, revision="pending"), self.ts
            )

    def test_generated_matrix_matches(self):
        rows = matrix.records(self.ts)
        for zh, file in ((True, "MATRIX.zh-CN.md"), (False, "MATRIX.md")):
            self.assertEqual(
                (ROOT / file).read_text(encoding="utf8"), matrix.render(self.ts, rows, zh)
            )

    def test_hashes_before_source(self):
        source = self.p / "SOURCE.JSON"
        original = source.read_bytes()
        expected = validate(self.p, hashes_only=True)
        source.unlink()
        (self.p / "S01.ZSP").write_bytes(zsp.compile_pack(self.p))
        with patch("sys.argv", ["catalog.py", "hashes", str(self.p)]), patch(
            "sys.stdout", new_callable=io.StringIO
        ) as output:
            catalog.main()
        self.assertEqual(json.loads(output.getvalue()), expected)
        self.assertFalse(source.exists())
        source.write_bytes(original)
        self.assertEqual(validate(self.p, external=True, hashes_only=True), expected)

    def test_hashes_still_checks_assets(self):
        (self.p / "SOURCE.JSON").unlink()
        icon = self.p / "ICON.PNG"
        icon.rename(self.root / "ICON.PNG")
        with self.assertRaisesRegex(ValueError, r"missing \['ICON.PNG'\]"):
            validate(self.p, hashes_only=True)
        (self.root / "ICON.PNG").rename(icon)
        (self.p / "extra.txt").write_text("unexpected")
        with self.assertRaisesRegex(ValueError, r"unexpected \['extra.txt'\]"):
            validate(self.p, hashes_only=True)

    def test_missing_source_blocks_submission(self):
        (self.p / "SOURCE.JSON").unlink()
        with self.assertRaisesRegex(ValueError, "missing .*SOURCE.JSON"):
            catalog.catalog(self.packs)
        for action in ("check", "build", "export"):
            argv = ["catalog.py", action, "--pack", str(self.p)]
            if action != "check":
                argv += ["--out", str(self.out)]
            if action == "export":
                argv += ["--target", "z8-c311"]
            with self.subTest(action=action), patch("sys.argv", argv), patch(
                "sys.stdout", new_callable=io.StringIO
            ), patch("sys.stderr", new_callable=io.StringIO) as err:
                with self.assertRaises(SystemExit) as exited:
                    catalog.main()
                self.assertEqual(exited.exception.code, 2)
                self.assertIn("missing ['SOURCE.JSON']", err.getvalue())
                self.assertFalse(self.out.exists())

    def test_new_submission(self):
        p = self.root / "new"
        catalog.init(
            p, "example.new", "pcnnp754-v1", ROOT.parent / "optimized_models/ipu/PCNNP754.BIN"
        )
        shutil.copy(self.p / "ICON.PNG", p)
        src = read(p / "SOURCE.JSON")
        src["revision"] = "1.0"
        for k, hashes in validate(p, hashes_only=True).items():
            src[k].update(
                hashes,
                author="Test",
                source="https://example.org/source",
                license="CC-BY-NC-SA-4.0",
            )
        write(p / "SOURCE.JSON", src)
        self.assertEqual(validate(p)["revision"], "1.0")
        self.assertEqual(src["weights"]["weights_sha256"], sha((p / "WEIGHTS.F16").read_bytes()))
        write(p / "FOCUS.JSON", dict(read(p / "FOCUS.JSON"), sticky=False))
        with self.assertRaisesRegex(ValueError, "focus_json_sha256"):
            validate(p)

    def test_754_rules_cannot_be_removed(self):
        self.change("SUBJECT.JSON", id="ye602a.furrykon")
        with self.assertRaisesRegex(ValueError, "capability"):
            validate(self.p)

    def test_external_receipt_not_in_pack(self):
        data = validate(self.p)["data"]
        (self.p / "S01.ZSP").write_bytes(data)
        self.assertEqual(validate(self.p, external=True)["data"], data)
        with self.assertRaisesRegex(ValueError, "unexpected"):
            validate(self.p)

    def test_unknown_layout(self):
        self.change("SUBJECT.JSON", template="pcnnp754-v2")
        with self.assertRaises(ValueError):
            validate(self.p)

    def test_native_digest_and_dimensions(self):
        icons = self.p / "icons/native"
        icons.mkdir(parents=True)
        path = icons / "menu_72x36.png"
        Image.new("L", (36, 72)).save(path)
        with self.assertRaisesRegex(ValueError, "invalid native icon"):
            validate(self.p, hashes_only=True)
        Image.new("L", (72, 36)).save(path)
        dig = validate(self.p, hashes_only=True)
        self.assertEqual(dig["icon"]["native_png_sha256"][path.name], sha(path.read_bytes()))
        with self.assertRaisesRegex(ValueError, "legacy"):
            validate(self.p)

    def test_stage_uses_short_names(self):
        other = self.root / "second"
        demo(other, "example.second", "pcnnp740-v1")
        receipt = targets.stage([validate(self.p), validate(other)], self.out, "z8-c311", self.z8)
        self.assertEqual([r["fat83_name"] for r in receipt["subjects"]], ["S01.ZSP", "S02.ZSP"])
        self.assertEqual(len(list((self.out / "card/FWEXT/SUBJECT").iterdir())), 2)

    def test_slot_limit(self):
        self.z8["slots"] = 1
        pack = validate(self.p)
        with self.assertRaisesRegex(ValueError, "slot limit"):
            targets.stage([pack, pack], self.out, "z8-c311", self.z8)
