#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/.."
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
py=${PYTHON:-python3}
cc=${CC:-clang}
"$py" catalog.py check
"$py" -m unittest discover -s tests -v
"$py" tests/demo.py "$t/pack"
"$py" catalog.py build --pack "$t/pack" --out "$t/stage" >/dev/null
"$cc" -std=c11 -Wall -Wextra -Werror -pedantic -I sdk -fsanitize=address,undefined \
    -fno-sanitize-recover=all tests/reader.c -o "$t/reader"
"$t/reader" "$t/stage/packages/S01.ZSP"
printf '#include "zsp2.h"\n' | "$cc" --target=aarch64-none-elf -ffreestanding -std=c11 \
    -Wall -Wextra -Werror -pedantic -Isdk -x c -fsyntax-only -
echo "PASS freestanding AArch64 syntax"
