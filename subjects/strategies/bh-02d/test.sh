#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only OR CC-BY-NC-SA-4.0
set -eu
dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT

py=${PYTHON:-python3}
cc=${CC:-clang}
inc=${INCLUDE_DIR:-$dir}
aarch64_cc=${AARCH64_CC:-clang}

"$py" -B "$dir/vectors.py" > "$t/test_bh02d.c"
"$cc" -std=c11 -Wall -Wextra -Werror -pedantic -I "$dir" -I "$inc" \
    -fsanitize=address,undefined -fno-sanitize-recover=all \
    "$dir/bh02d.c" "$t/test_bh02d.c" -o "$t/test_bh02d"
"$t/test_bh02d"

"$aarch64_cc" --target=aarch64-none-elf -ffreestanding -mgeneral-regs-only \
    -std=c11 -Wall -Wextra -Werror -pedantic -I "$dir" -I "$inc" \
    -c "$dir/bh02d.c" -o "$t/bh02d_aarch64.o"
echo "PASS bh02d freestanding AArch64 (-mgeneral-regs-only) compile"
