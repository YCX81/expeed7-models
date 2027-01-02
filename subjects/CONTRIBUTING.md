# Submit a subject or camera result

[简体中文](CONTRIBUTING.zh-CN.md) · [Library](README.md) · [Matrix](MATRIX.md) · [Field reference](templates/README.md)

### 1. Choose a stable identity

Use a lowercase ID such as `author.subject`. Keep the ID through weight updates. Put the revision in `SOURCE.JSON`. A single layout lives in `packs/<id>/`. For several layouts move **all** complete submissions into `packs/<id>/variants/<template>/`. Select a variant with `author.subject@pcnnp754-v1`. Only one layout per ID can appear in one export. A 744 experiment does not inherit 754 evidence.

### 2. Prepare the data

Run the first command from the repository root. Add your data and edit the generated JSON before the second command. Run `hashes` after finalizing icons and configuration. Copy its values into the matching sections of `SOURCE.JSON`, complete the credit fields, then check and build.

```sh
python3 subjects/catalog.py init author.subject --template pcnnp754-v1
python3 subjects/catalog.py hashes subjects/packs/author.subject
python3 subjects/catalog.py check
python3 subjects/catalog.py build --out candidate author.subject
```

External exporters can run `hashes <folder>` before creating [`SOURCE.JSON`](templates/SOURCE.JSON). The command prints digests without writing files. Complete the source file before running `check`, `build` or `export`.

For packs with `RANK.JSON`, find the subject ID, layout and `rank_curves.sha256` in [`templates/rank-pairs.json`](templates/rank-pairs.json). Match `weights.weights_crc32` to `parameter_crc` and `weights.weights_sha256` to `sha256` in the same weight entry.

For an existing compatible Z8M1 container, add `--model path/to/model.bin` to init. Only the parameters are extracted, after verifying the container, template and immutable graph. Supply a matching raw FP16 stream directly if available.

| File | Submission requirement |
|---|---|
| SUBJECT.JSON | Stable ID, model layout, display names, optional part map and feature lists |
| FOCUS.JSON | Scene, style and four explicit booleans |
| WEIGHTS.F16 | Little-endian physical coefficient stream for the named template |
| ICON.PNG | Static PNG, ideally monochrome 32×32. A visible foreground and background are required |
| SOURCE.JSON | Revision, author, public source, license, changes and file digests per asset |
| RANK.JSON | Only for a declared, registered calibration pair. Keep the original LF bytes |
| icons/native/ | Optional role-named PNGs, each with a source digest |

Include additional permissions when they apply. Check rights separately for each asset. No firmware, compiled rank tables, binaries other than the specified data, installation scripts, credentials, personal images or enrolled identities. Exclude generated ZSP files and export manifests. Only the external `--pack` check accepts an optional `S01.ZSP` for comparison.

### 3. Submit focused changes

- **Data PR**. Describe training data provenance, test split, failure modes and the differences from the previous revision. For 744 evaluations report both Idle (800/801) and AF-ON (600/400) negative clean-frame rates, including sample counts. Include the check output. Keep V3.3C and the V4.1 update in separate PRs.
- **Strategy PR**. Follow the [strategy checklist](strategies/). Code is built into a trusted project separately.
- **Target or test PR**. Copy a [profile](targets/) and a [record](records/), set the firmware and runtime, and link public evidence. Specify the card slot, medium, model revision, loading method, memory budget, isolation and recovery. Leave untested fields unknown. For delayed HUD redraw, report detection and icon refresh independently. Submit redacted summaries only.

When reusing an existing `RANK.JSON` with new weights, append the new pair to the matching `weights` array in [`templates/rank-pairs.json`](templates/rank-pairs.json) in the same PR if it is missing. Keep previous entries and link evidence for the new pairing. Submit changed curves for separate review.

Use `recovery` for the loader mechanism. Record `load_rollback` only for the revision and runtime actually tested. A cold-boot recovery path alone leaves that test unverified.

Regenerate both language versions after editing records or targets.

```sh
python3 subjects/catalog.py matrix --write
sh subjects/tests/run.sh
```

Reviewers check attribution, evidence and the scope of every capability. Passing the host tests does not certify a camera.
