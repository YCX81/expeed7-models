# Subject SDK

[Usage](../README.md) · [中文](../README.zh-CN.md) · [Schema](../templates/README.md) · [Frozen format](https://github.com/YCX81/z8-extended/blob/6f3a1d7dd9ce2228d9a8e30794f2d892c7ca393d/docs/rfc/subject-service/02-subject-package.md)

The Python packer validates the five physical layouts in [subject_layout.inc](subject_layout.inc). Z8M1 import compares immutable bytes against the repository baseline. All layouts reject non-finite FP16. For pcnnp754-v1 only, both the packer and [freestanding C11 reader](zsp2.h) additionally reject subnormals and nonzero unused lanes (77,592 bytes). ZSP2 v2 contains a 256-byte header and the coefficient stream.

| CLI command | Effect |
|---|---|
| init | Create editable starter files, optionally import a local Z8M1 |
| hashes | Print digests for a draft without certifying its provenance |
| check | Verify registered packs, targets, pairs, records and generated tables. Optional --pack checks an external directory |
| list | Print target status and unambiguous ID@layout selectors |
| build | Create offline packages and a receipt in a new directory |
| export | Stage only the selected lab target, checking layouts, expanded sizes, slots and required features |
| matrix | Print the table in English or with --zh. Use --write to regenerate both |

The manifest records `file_crc32` for the entire file, `header_crc` for bytes 0–251 and `parameter_crc` for the ZSP2 payload (WEIGHTS.F16). `body_bytes` is the reconstructed size, distinct from `parameter_bytes` and `file_bytes`. No original firmware is reconstructed or shipped. Only S01.ZSP through S08.ZSP go under the target card directory. Host review assets are separate.

The reader borrows a caller-owned complete buffer. Pass a supported layout table and preflight the actual target first. Check the return value before using the view. A successful read validates file structure, checksums and numeric constraints. It cannot grant strategy activation, reserve hardware or confirm focus. See the [C test](../tests/reader.c) for unaligned input and malformed cases.

The label Load-only / Degraded is a warning. `--allow-degraded` only bypasses the missing-feature check on an otherwise valid lab target. It cannot waive a failed checksum, a calibration mismatch or a missing target budget. The proof of model rollback remains a target responsibility.

### Optional upstream interoperability check

Use the unmodified V3.3C and V4.1 export directories from [the reference exporter](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/model/src/pcnnp_tools/subject_pack.py), including S01.ZSP for byte comparison. Run this from the repository root. Both inputs stay outside the catalog.

```sh
python3 subjects/tests/check_furrykon.py "$V33C" "$V41"
```

This checks the stable ID, per-version parameter CRCs, the same Design B digest, a complete native icon set and isolation of the lab card tree. It does not execute third-party code.
