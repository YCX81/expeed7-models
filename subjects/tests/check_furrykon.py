# SPDX-License-Identifier: GPL-3.0-only
"""Offline interoperability with two explicit author exports, independent of the catalog."""
from pathlib import Path
import argparse
import json
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sdk.metadata import ROOT, read, validate
from sdk.targets import profiles, stage
from sdk.zsp import require


def run(first, update, out):
    reference = read(ROOT / "templates/furrykon-754.json")
    results = []
    profile = profiles()["z8-c311"]
    for version, folder, expected in [("V3.3C", first, "0ecc1cda"), ("V4.1", update, "59fe7bc6")]:
        require(read(folder / "SUBJECT.JSON") == reference, "unexpected subject metadata")
        pack = validate(folder, external=True)
        require(pack["revision"].lower() == version.lower(), "wrong revision")
        dest = out / version
        receipt = stage([pack], dest, "z8-c311", profile, allow_degraded=True)
        row = receipt["subjects"][0]
        require(row["parameter_crc"] == expected and row["id_key"] == "6fd05601", "unexpected key")
        require(
            row["coverage"] == "Load-only / Degraded" and not receipt["rank_installed"],
            "incorrect lab capability",
        )
        staged = dest / "card/FWEXT/SUBJECT/S01.ZSP"
        require(
            staged.read_bytes() == pack["data"]
            and pack["data"][256:] == (folder / "WEIGHTS.F16").read_bytes(),
            "payload mismatch",
        )
        require(not list((dest / "card").rglob("*.JSON")), "metadata leaked into card path")
        require((dest / "review/S01/RANK.JSON").read_bytes() == pack["rank"], "curve mismatch")
        require(len(pack["icons"]) == 4, "native icon set incomplete")
        results.append(row)
    require(results[0]["rank_sha256"] == results[1]["rank_sha256"], "unexpected curve change")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("v33c", type=Path)
    parser.add_argument("v41", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        run(args.v33c, args.v41, Path(temp))
