#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# eb-lane ptsto.py controls (--alloc TYPE=SLOT:*@FN, --layout, --static-obj, NULL, escapes).
# c_eb.S: positives (a header field, interior pointers loaded and computed, a block write into the
# descriptor, static objects with a stride) and negatives (a buffer write through an unknown amount,
# another field). c_esc.S: once the eb escapes, an untracked load may return it and a store at +4 through
# it must be reported. Needs riscv32-esp-elf binutils on PATH.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
mkdir -p "$D/a" "$D/b"
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/a/esf_buf.o" c_eb.S || exit 1
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/b/esf_buf.o" c_esc.S || exit 1
run() { python3 ../ptsto.py ${KEEP:-} --alloc 'ebd=360:*@esf_buf_alloc_dynamic' --layout 'ebd=eb@0,lld@48,txd@60,buf@96' \
    --static-obj 'eb5=esf_buf.o:eb_space:48' --static-obj 'txd5=esf_buf.o:eb_txdesc_space:36' --field "$2" "$D/$1/esf_buf.o" 2>/dev/null \
    | awk -F'\t' '/^WRITE/{print $3}' | sort -u | xargs; }
fail=0
check() { got=$(run "$1" "$2"); [[ $got == "$3" ]] && echo "ok   $1 $2: [$got]" || { echo "FAIL $1 $2: got [$got] want [$3]"; fail=1; }; }
check a ebd:4:4   'esf_buf_alloc_dynamic+0x1a'
check a ebd:64:4  'c_interior+0x3e c_interior+0x5a'
check a ebd:76:4  'c_interior+0x44 c_interior+0x5a'
check a ebd:100:4 'c_interior+0x4c'
check a eb5:4:4   'c_static+0x70'
check a eb5:40:4  'c_static+0x7e'
# After the merge with the vap lane's OS-adapter model: without --osi-arity the slot-360 call in
# esf_buf_alloc_dynamic is an unknown slot, which may write through every argument register; its
# global parameters carry the escaped eb, so +0x10 (the jalr) is a conservative writer too.
check b ebd:4:4   'c_escape+0x32 esf_buf_alloc_dynamic+0x10'
check b ebd:100:4 'c_escape+0x32 esf_buf_alloc_dynamic+0x10'
# A-EXT (--esc-keep-offsets): the escaped eb comes back at offset 0, so the store is +4 only
KEEP=--esc-keep-offsets check b ebd:4:4   'c_escape+0x32 esf_buf_alloc_dynamic+0x10'
KEEP=--esc-keep-offsets check b ebd:100:4 ''
exit $fail
