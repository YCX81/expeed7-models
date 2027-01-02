# Field reference · 字段说明

The [CLI](../catalog.py) generates a matching SUBJECT.JSON and FOCUS.JSON per layout and copies the [source template](SOURCE.JSON). See [中文投稿说明](../CONTRIBUTING.zh-CN.md). JSON keys are case-sensitive. Use UTF-8 and LF. Omit unknown optional fields.

### Subject and focus

- `schema` is 2. `id` uses lowercase ASCII letters, digits, underscores and hyphens separated into at least two dot-delimited segments, up to 64 bytes. The CRC32 lookup key is stable across revisions. Collisions within the catalog are rejected.
- `template` selects pcnnp700-v1, pcnnp740-v1, pcnnp744-v1, pcnnp750-v1 or pcnnp754-v1. A template describes a physical layout. It grants no hardware support.
- `name.en` is required. `zh-CN`, `zh-TW` and `ja` default to English. Use 1–11 display characters from printable ASCII, kana or basic CJK. A Port must still check its font.
- `parts` maps destination to source. Use face, head, eye_left, eye_right, body_alt or body once per source. Omit the field to keep the original mapping.
- `scene` takes wildlife, portrait, sports or vehicle. `style` takes standard, panasonic, sony or fusion. `sticky`, `coast`, `stabilize` and `depth` are booleans.
- The [FurryKON example](furrykon-754.json) describes the stable ID and capability floor. A single-model ZSP2 does not encode these capability lists. The target must enforce them independently.

### Provenance and calibration

Use schema 2 with a revision and separate weights, config, icon and optional rank_curves sections. Each has an author, HTTPS source, license and optional additional_permission URL. Use `hashes` to compute the exact values after edits. The legacy five-field form is readable for basic submissions only. Reference code can be cited in runtime_code with its own author, URL and license. No referenced code is fetched.

The [pair registry](rank-pairs.json) links an exact curve digest to one or more weight CRC32 and SHA-256 pairs for one ID and layout. The initial Design B registrations reproduce upstream export fixtures. They do not certify optical performance. A changed curve set needs separate review. Use a verified local baseline for expansion. Never append data to ZSP2.

Optional `icons/native/` roles are menu_72x36.png, imenu_64x32.png, hud_fill_24x32.png and hud_outline_28x36.png. Supply grayscale or RGBA. Conversion to 8-bit gray uses a black background. Retain camera icon IDs and redraw behavior in each Port.

### Camera and evidence

Start from [a report](../targets/z50ii-c103.json) or [the lab profile](../targets/z8-c311.json). `max_body_bytes` limits the reconstructed body. `slots` limits the number of exported subjects. `dsp_slots`, `arena_bytes` and `io_buffer_bytes` describe the specific loader and are independent of the subject count. Unknown limits stay null. This SDK stages single-model IPU packages only. It does not allocate DSP or CDNN resources.

Set storage to card, card+optional-internal or unknown. A writable internal copy is never a trusted recovery source. The two-pass-in-place loader is a separate low-memory experiment. A failed second read can require isolation and cold boot. No lab export is allowed for that path. A staged Port finishes file I/O before closing submissions.

Set `recovery` to the loader's documented fallback. Use `cold-boot` if a cold start restores stock weights, even when a menu action can also restore them. Use `runtime` if the loader can restore stock weights during a session but a cold start may reapply a selection. Use `unknown` without evidence. Record emulator results under `simulation`. Reserve `load_rollback` for on-camera tests of that revision and runtime. Mark it `pass` only when both loading and rollback were verified. A startup check or a rejected write alone leaves that result untested.

Each [result](../records/z6iii-v41.json) is scoped to one camera profile, runtime, revision, layout, card slot and media type. Mark features present, absent or unknown. FurryKON 754 requires bh02d, min_eye_px_2 and rank_sidecar for Usable. Full Parity adds coproc_top32, dynamic_roi and hud_icon. Known missing prerequisites give Load-only / Degraded. Missing evidence stays unverified. Field tracking is a separate result.

Use pass, partial, fail, untested or na for tests. The supported keys are listed in [matrix.py](../sdk/matrix.py). `bad_input_clean` covers a rejection before any write. Describe partial writes and cold recovery separately. Link results to a reproducible public source. Do not count long recordings or icon changes as eye-focus evidence.
