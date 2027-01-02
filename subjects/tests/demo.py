# SPDX-License-Identifier: GPL-3.0-only
"""Create a deterministic host fixture. No detector or camera use."""
from pathlib import Path
import json
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sdk import zsp
from sdk.metadata import sha


def demo(folder, name="example.synthetic", layout="pcnnp754-v1"):
    zsp.init_folder(folder, layout, name)
    values = bytes.fromhex("003c") + bytes(zsp.MODELS[layout].packed - 2)
    (folder / "WEIGHTS.F16").write_bytes(values)
    im = Image.new("1", (32, 32))
    im.paste(1, (10, 10, 22, 22))
    im.save(folder / "ICON.PNG")
    source = {
        "author": "YCX81",
        "source": "https://github.com/YCX81/expeed7-models",
        "license": "CC-BY-NC-SA-4.0",
        "changes": "Synthetic test data only. Never install.",
        "weights_sha256": sha(values),
    }
    (folder / "SOURCE.JSON").write_text(json.dumps(source, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    demo(Path(sys.argv[1]))
