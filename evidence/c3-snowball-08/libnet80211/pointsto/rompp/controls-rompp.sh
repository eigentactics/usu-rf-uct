#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-rompp controls (rom_lf.S, rom_lf.ld, c_lf.S): --rom-lui-flow names a ROM store through a lui base exactly when
# every path into it carries the same base (positives rom_lf_call, rom_lf_join; negatives rom_lf_disagree,
# rom_lf_clob, rom_lf_mid, rom_lf_dw, rom_lf_dwn (review 90: data word in a non-ALLOC section)). MUTANTS=1 also runs four mutants of ptsto.py that must fail.
# ROM_ELF=path (optional): also checks the counts on the real rev3 ROM with ROM_BOUND (the 143 bound names).
# Needs riscv32-esp-elf binutils on PATH.
set -uo pipefail
SELF="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/c.o" c_lf.S || exit 1
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/rom.o" rom_lf.S || exit 1
riscv32-esp-elf-ld -nostdlib -Ttext=0x40040000 --section-start=.rodata=0x3ff1ee40 -e rom_lf_call -o "$D/rom.elf" "$D/rom.o" || exit 1
printf '%s\n' rom_lf_call rom_lf_join rom_lf_disagree rom_lf_clob rom_lf_mid rom_lf_jumper rom_lf_dw rom_lf_dwn > "$D/bound.txt"
PT=${PT:-../ptsto.py}
fail=0
run() { python3 "$PT" --rom-elf "$D/rom.elf" --rom-bound "$D/bound.txt" --rom-ld rom_lf.ld --gfield p_set:0:4 --gfield q_other:0:4 "$@" "$D/c.o" 2>"$D/err"; }
gw() { run "$@" | awk -F'\t' '$1=="GWRITE"{split($3,x,"+"); print x[1]}' | sort -u | xargs; }
has()  { [[ " $2 " == *" $3 "* ]] && echo "ok   $1: has $3" || { echo "FAIL $1: [$2] lacks $3"; fail=1; }; }
lacks(){ [[ " $2 " != *" $3 "* ]] && echo "ok   $1: no $3" || { echo "FAIL $1: [$2] has $3"; fail=1; }; }
w=$(gw)
lacks off "$w" rom_lf_call; lacks off "$w" rom_lf_join; lacks off "$w" rom_lf_disagree; lacks off "$w" rom_lf_clob
w=$(gw --rom-lui-flow)
has on "$w" rom_lf_call; has on "$w" rom_lf_join
lacks on "$w" rom_lf_disagree; lacks on "$w" rom_lf_clob; lacks on "$w" rom_lf_mid; lacks on "$w" rom_lf_dw; lacks on "$w" rom_lf_dwn
grep -q '^# rom-lui-flow: ' "$D/err" && echo "ok   count line: $(grep '^# rom-lui-flow: ' "$D/err")" || { echo "FAIL count line missing"; fail=1; }
python3 "$PT" --rom-lui-flow "$D/c.o" >/dev/null 2>&1 && { echo "FAIL guard: --rom-lui-flow without --rom-elf accepted"; fail=1; } || echo "ok   guard: --rom-lui-flow needs --rom-elf"
if [ -n "${ROM_ELF:-}" ] && [ -z "${INNER:-}" ]; then
  # real ROM: the flow only adds relocations where the per-label tracking had none, and never changes one it had
  python3 - "$(cd .. && pwd)" "$ROM_ELF" "$ROM_BOUND" <<'PY' || fail=1
import sys; sys.path.insert(0, sys.argv[1]); import ptsto
B = set(open(sys.argv[3]).read().split())
old = {f.name: f for f in ptsto.load_rom(sys.argv[2], B, [])}
new = {f.name: f for f in ptsto.load_rom(sys.argv[2], B, [], luiflow=True)}
assert set(old) == set(new)
add = sum(1 for n in new for b, i in new[n].ins.items() if set(i['rel']) - set(old[n].ins[b]['rel']))
bad = [(n, hex(b)) for n in new for b, i in new[n].ins.items() if not set(old[n].ins[b]['rel']) <= set(i['rel'])]
print('ok   real ROM: %d bodies, relocations %d -> %d, %d instructions gain one, %d lose one' % (len(new), ptsto.ROMLUI[0], ptsto.ROMLUI[1], add, len(bad)))
sys.exit(1 if bad else 0)
PY
fi
if [ "${MUTANTS:-0}" = 1 ] && [ -z "${INNER:-}" ]; then
  set +o pipefail
  cp ../channels.py "$D/"
  echo "== mutant 1: a call keeps every register; expect FAIL on rom_lf_clob"
  sed "s/        if mn in ('jal', 'jalr'): s = {r: v for r, v in s.items() if r in CALLEE_SAVED}/        pass/" ../ptsto.py > "$D/m1.py"
  [ "$(diff ../ptsto.py "$D/m1.py" | grep -c '^>')" = 1 ] || echo "MUTANT 1 NOT APPLIED EXACTLY"
  PT="$D/m1.py" INNER=1 bash "$SELF" | grep -E '^FAIL' || echo "MUTANT 1 NOT CAUGHT"
  echo "== mutant 2: the join keeps either path's value; expect FAIL on rom_lf_disagree"
  sed "s/                m = {r: v for r, v in IN\[t\].items() if out.get(r) == v}/                m = {**IN[t], **out}/" ../ptsto.py > "$D/m2.py"
  [ "$(diff ../ptsto.py "$D/m2.py" | grep -c '^>')" = 1 ] || echo "MUTANT 2 NOT APPLIED EXACTLY"
  PT="$D/m2.py" INNER=1 bash "$SELF" | grep -E '^FAIL' || echo "MUTANT 2 NOT CAUGHT"
  echo "== mutant 3: entries from outside the body ignored; expect FAIL on rom_lf_mid and rom_lf_dw"
  sed "s/    IN = {b: {} for b in \[lo\] + sorted(midin) if b in at}/    IN = {b: {} for b in [lo] if b in at}/" ../ptsto.py > "$D/m3.py"
  [ "$(diff ../ptsto.py "$D/m3.py" | grep -c '^>')" = 1 ] || echo "MUTANT 3 NOT APPLIED EXACTLY"
  PT="$D/m3.py" INNER=1 bash "$SELF" | grep -E '^FAIL' || echo "MUTANT 3 NOT CAUGHT"
  echo "== mutant 4 (review 90): data-word entries only from ALLOC sections; expect FAIL on rom_lf_dwn"
  sed "s/                if luiflow: ROMWORDLOC.append/                if luiflow and sflags \& 2: ROMWORDLOC.append/" ../ptsto.py > "$D/m4.py"
  [ "$(diff ../ptsto.py "$D/m4.py" | grep -c '^>')" = 1 ] || echo "MUTANT 4 NOT APPLIED EXACTLY"
  PT="$D/m4.py" INNER=1 bash "$SELF" | grep -E '^FAIL' || echo "MUTANT 4 NOT CAUGHT"
fi
exit $fail
