#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-recheck: one control per separate ROM/flash census tool for the load_rom addend pattern. A ROM access
# `lui 0x3fce0` + negative immediate must land on the real address (0x3fcdf968 = p_set, 0x3fcdf86c =
# net80211_funcs), not 0x698/0x794 higher (the old ptsto load_rom model); a flash access whose offset is only in the
# relocation addend (objdump also prints it as the immediate) must be counted once.
#   globflow.py (n80-globals)          rom_set's store is a writer of p_set+0, not of p_set+1688
#   romcfg.py (libbtdm_app strength)   the store's effective address is 0x3fcdf968, not 0x3fce0000
#   taint56.py (review 56)             rom_slot's `lw -1940` seeds the net80211_funcs pointer (slot 8 read);
#                                      the same load at -1936 seeds nothing
#   fieldflow.py (lemma Q, flash only) f_ctl's store is a writer of s_obj+8, not of s_obj+0 or s_obj+16
# Needs riscv32-esp-elf binutils on PATH. romcfg.py is taken from main if this tree lacks it (ROMCFG= overrides).
set -uo pipefail
cd "$(dirname "$0")"
REPO=$(git rev-parse --show-toplevel)
E=$REPO/evidence
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
fail=0
ok() { echo "ok   $1"; }
bad() { echo "FAIL $1"; fail=1; }
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/rom.o" rom_ctl.S || exit 1
riscv32-esp-elf-ld -nostdlib -Ttext=0x40040000 -e rom_set -o "$D/rom_rev3_ctl.elf" "$D/rom.o" || exit 1
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/f.o" flash_ctl.S || exit 1
mkdir -p "$D/idf" "$D/lst"
riscv32-esp-elf-ar rcs "$D/idf/libctl.a" "$D/f.o"
riscv32-esp-elf-objdump -dr --no-show-raw-insn "$D/idf/libctl.a" > "$D/lst/libctl.a.s"
riscv32-esp-elf-objdump -d --no-show-raw-insn "$D/rom_rev3_ctl.elf" > "$D/lst/rom_rev3.s"
riscv32-esp-elf-objdump -d "$D/rom_rev3_ctl.elf" > "$D/rom_raw.s"
riscv32-esp-elf-objdump -dr --no-show-raw-insn "$D/f.o" > "$D/f.s"
# globflow
G=$E/c3-snowball-08/libnet80211/globals/globflow.py
gf() { python3 -B "$G" --lst "$D/lst" --idf "$D/idf" --archives "$D/idf/libctl.a" --rom-elf "$D/rom_rev3_ctl.elf" \
       --rom-ld rom_ctl.ld --target "$1" 2>&1; }
gf p_set:0-3 | grep -q 'STORE rom_rev3 rom_set 0x40040004' && ok "globflow: p_set+0 writer rom_set" || bad "globflow: p_set+0 writer missing"
gf p_set:1688-1691 | grep -q 'rom_set' && bad "globflow: rom_set reported at p_set+1688" || ok "globflow: nothing at p_set+1688"
# romcfg
RC=${ROMCFG:-$E/c3-snowball-08/libbtdm_app/strength/tools/romcfg.py}
if [ ! -f "$RC" ]; then git -C "$REPO" show main:evidence/c3-snowball-08/libbtdm_app/strength/tools/romcfg.py > "$D/romcfg.py" && RC=$D/romcfg.py; fi
( cd "$D" && python3 -B "$RC" rom_rev3_ctl.elf 0x3fcdf968 0x3fcdf96c 0x3fcdf800 0x3fce0100 ) | grep -q '"ea": "0x3fcdf968", "func": "rom_set", "kind": "store"' \
  && ok "romcfg: store at 0x3fcdf968" || bad "romcfg: store at 0x3fcdf968 missing"
( cd "$D" && python3 -B "$RC" rom_rev3_ctl.elf 0x3fce0000 0x3fce0004 0x3fcdf800 0x3fce0100 ) | grep -q '"kind": "store"' \
  && bad "romcfg: store reported at 0x3fce0000" || ok "romcfg: no store at 0x3fce0000"
# taint56
T=$E/c3-snowball-08/infeasible-review-56/tools/taint56.py
python3 -B "$T" rom "$D/rom_raw.s" > "$D/t.out"
grep -q $'rom_slot\t0x4004000e\tSEED\tP' "$D/t.out" && grep -q $'SLOT-READ\t8' "$D/t.out" && ok "taint56: seed at -1940, slot 8 read" || bad "taint56: seed/slot missing"
sed 's/-1940(a5)/-1936(a5)/' "$D/rom_raw.s" > "$D/rom_neg.s"
python3 -B "$T" rom "$D/rom_neg.s" | grep -q SEED && bad "taint56: seed at -1936" || ok "taint56: no seed at -1936"
# fieldflow (flash only)
F=$E/c3-snowball-07/strength/lemma-Q/fieldflow.py
python3 -B "$F" "$D/f.s" s_obj 8 4 | grep -q 'STORE_FIELD  f_ctl' && ok "fieldflow: s_obj+8 writer f_ctl" || bad "fieldflow: s_obj+8 writer missing"
for x in 0 16; do python3 -B "$F" "$D/f.s" s_obj $x 4 | grep -q 'STORE_FIELD  f_ctl' && bad "fieldflow: f_ctl at s_obj+$x" || ok "fieldflow: nothing at s_obj+$x"; done
exit $fail
