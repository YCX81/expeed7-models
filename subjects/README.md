# Community subject library

[简体中文](README.zh-CN.md) · [Camera matrix](MATRIX.md) · [Contribute](CONTRIBUTING.md) · [SDK](sdk/README.md) · [RFC v0.2](https://github.com/YCX81/z8-extended/tree/6f3a1d7dd9ce2228d9a8e30794f2d892c7ca393d/docs/rfc/subject-service) · [#7](https://github.com/YCX81/expeed7-models/issues/7)

**First preview · offline tools and lab staging.** A contributor maintains one subject ID. Each camera port declares the layouts and functions it can use. A compatible package still needs a loader and AF integration. Stock firmware cannot use the files directly.

| Goal | Start here |
|---|---|
| Submit a subject | [Data packs](packs/) and [templates](templates/) |
| Add a camera | [Profiles](targets/) and [evidence](records/) |
| Integrate an AF strategy | [Strategy review](strategies/) |
| Check a weight update | [Calibration pairs](templates/rank-pairs.json) and the host reader |

### Try the SDK

Run from the repository root with Python 3.10+ and Clang. Use new output directories. The initial catalog intentionally leaves the reference submission to its author. The demo creates synthetic coefficients for testing only.

```sh
python3 -m pip install -r subjects/requirements.txt
python3 subjects/catalog.py list
python3 subjects/catalog.py check
python3 subjects/tests/demo.py demo-input
python3 subjects/catalog.py build --pack demo-input --out demo-output
sh subjects/tests/run.sh
```

Open `demo-output/manifest.json` for the package digest, parameter CRC, ID and sizes. The host package is `demo-output/packages/S01.ZSP`. Keep the demo off cameras.

### Review a FurryKON export

Set `PACK` to an unpacked [upstream export](https://github.com/ye602a/FurryKON/tree/e403232fb39aba075ba1ff0dc53ca0814b46c22c). Run each command with a fresh output path. The optional last command produces a **degraded load test** for the Z8 prototype. Eye switching and missed small eyes are possible. No camera, card or NAND writes are performed by the SDK itself.

```sh
python3 subjects/catalog.py check --pack "$PACK"
python3 subjects/catalog.py build --pack "$PACK" --out review-output
python3 subjects/catalog.py export --target z8-c311 --allow-degraded --pack "$PACK" --out lab-output
```

The exporter compares a supplied `S01.ZSP` byte for byte. Keep the four native icons and declarative calibration in the submission. They appear separately under `review/` and never extend the ZSP2 v2 file. The SDK does not install RANK or AF code. No report-only target can export a card tree. See [verification limits](MATRIX.md).

On the Z8 C3.11 prototype, selecting Airplane restores the stock model from ROM at runtime. A cold start may reapply a saved card selection. The [internal storage experiment](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8246932465) covers an optional resource source. ZSP2 v2 loads from the card. Writable internal copies never serve as the stock recovery source.

Host code and C headers carry their own [GPL-3.0-only](sdk/GPL-3.0-only.txt) notices. See [asset attribution](../NOTICE.md) and the source records for each submission.
