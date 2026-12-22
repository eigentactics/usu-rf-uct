#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-ppbases controls (c_pp.S, rom_mini.S, rom_mini.ld): --count-loops, --data-zero, --rom-init, --ctz-range and the
# load_rom addend fix. Each option removes exactly the escape it targets; the negatives keep theirs.
# MUTANTS=1 also runs three mutants of ptsto.py that must fail (FAIL lines expected, exit status ignored).
# Needs riscv32-esp-elf binutils on PATH.
set -uo pipefail
SELF="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/c_pp.o" c_pp.S || exit 1
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/rom.o" rom_mini.S || exit 1
riscv32-esp-elf-ld -nostdlib -Ttext=0x40040000 --section-start=.rodata=0x3ff1ee40 -e rom_set -o "$D/rom.elf" "$D/rom.o" || exit 1
echo '{"372": ["_wifi_zalloc", 1, false]}' > "$D/osi.json"
grep -o '^FN f_[a-z0-9]*' c_pp.S | awk '{printf "%s\tcontrol\tvoid\n", $2}' > "$D/refs.txt"
echo rom_set > "$D/bound.txt"
PT=${PT:-../ptsto.py}
fail=0
F="--osi-arity $D/osi.json --alloc node=372:1008 --exact-ret --fnptr --entry-refs $D/refs.txt --zero-init --rom-elf $D/rom.elf --rom-bound $D/bound.txt --rom-ld rom_mini.ld"
run() { python3 "$PT" $F "$@" "$D/c_pp.o" 2>"$D/err"; }
# functions with an escape site of the given reason
esc() { local why=$1; shift; run "$@" | awk -F'\t' -v w="$why" '$1=="ESCAPE" && $2==w{print $4}' | grep -o "'f_[a-z0-9_]*'" | tr -d "'" | sort -u | xargs; }
has()  { [[ " $2 " == *" $3 "* ]] && echo "ok   $1: has $3" || { echo "FAIL $1: [$2] lacks $3"; fail=1; }; }
lacks(){ [[ " $2 " != *" $3 "* ]] && echo "ok   $1: no $3" || { echo "FAIL $1: [$2] has $3"; fail=1; }; }
T="--gtable g_cl4:8:4:4 --gtable g_cl5:8:4:4 --gtable g_clstart:8:4:4 --gtable g_cldef:8:4:4 --gtable g_clstep:8:4:4 --gtable g_clinner:8:4:4 --gtable g_ctz:0:4:33 --gtable g_ctzn:0:4:32 --gtable g_ctzlo:4:4:32"
# --count-loops
u=$(esc indirect-unresolved --index $T)
for f in f_cl4 f_cl5 f_clstart f_cldef f_clstep f_clinner; do has cl-off "$u" $f; done
u=$(esc indirect-unresolved --index $T --count-loops)
lacks cl-on "$u" f_cl4
for f in f_cl5 f_clstart f_cldef f_clstep f_clinner; do has cl-on "$u" $f; done
c=$(run --index $T --count-loops | awk -F'\t' '$1=="CLOOP"{print $2 ":" $4}' | xargs)
has cl-line "$c" f_cl4+0x38:4; lacks cl-line "$c" f_cldef+0x3e:4
# --data-zero
u=$(esc store-through-untracked)
for f in f_dz f_dnz f_dzst; do has dz-off "$u" $f; done
u=$(esc store-through-untracked --data-zero)
lacks dz-on "$u" f_dz; has dz-on "$u" f_dnz; has dz-on "$u" f_dzst
# --rom-init
u=$(esc store-through-untracked)
for f in f_rz f_rnz f_rro; do has ri-off "$u" $f; done
u=$(esc store-through-untracked --rom-init)
lacks ri-on "$u" f_rz; lacks ri-on "$u" f_rro; has ri-on "$u" f_rnz
gw() { run "$@" | awk -F'\t' '$1=="GWRITE"{split($3,x,"+"); print x[1]}' | sort -u | xargs; }
has ri-field "$(gw --rom-init --gfield rom_obj:0:4)" f_rro
grep -q '^# rom-init: 1 zeroed ranges, 1 read-only names' "$D/err" && echo "ok   ri-table: 1 range, 1 name" || { echo "FAIL ri-table: $(grep '^# rom-init' "$D/err")"; fail=1; }
# load_rom addend: rom_set's `sw a0,-1688(a5)` (a5 = 0x3fce0000) writes p_set+0, not p_set+0x698
has addend "$(gw --gfield p_set:0:4)" rom_set
lacks addend-off "$(gw --gfield p_set:1688:4)" rom_set
# --ctz-range
u=$(esc indirect-unresolved --index $T)
has ctz-off "$u" f_ctz; has ctz-off "$u" f_ctzn
u=$(esc indirect-unresolved --index $T --ctz-range)
lacks ctz-on "$u" f_ctz; has ctz-on "$u" f_ctzn; has ctz-on-lo "$u" f_ctzlo
# option guards
python3 "$PT" --rom-init "$D/c_pp.o" >/dev/null 2>&1 && { echo "FAIL guard: --rom-init without --rom-elf accepted"; fail=1; } || echo "ok   guard: --rom-init needs --rom-elf/--zero-init"
python3 "$PT" --count-loops "$D/c_pp.o" >/dev/null 2>&1 && { echo "FAIL guard: --count-loops without --index accepted"; fail=1; } || echo "ok   guard: --count-loops needs --index"
if [ "${MUTANTS:-0}" = 1 ] && [ -z "${INNER:-}" ]; then
  set +o pipefail
  echo "== mutant 1: the old load_rom addend (k - imm); expect FAIL addend lines"
  # only the load/store line (pt-recheck: the addi line below it has the same text and was always NAME+k)
  sed "/if mn in STORES else 'R_RISCV_LO12_I', '%s%+#x' % (nm, k) if k else nm))/s/'%s%+#x' % (nm, k) if k else nm))/'%s%+#x' % (nm, k - int(mm[1])) if k - int(mm[1]) else nm))/" ../ptsto.py > "$D/m1.py"
  [ "$(diff ../ptsto.py "$D/m1.py" | grep -c '^>')" = 1 ] || echo "MUTANT 1 CHANGES OTHER LINES"
  cp ../channels.py "$D/"; PT="$D/m1.py" INNER=1 bash "$SELF" | grep -E '^FAIL' || echo "MUTANT 1 NOT CAUGHT"
  echo "== mutant 2: count_loop accepts every loop; expect FAIL cl-on lines"
  sed "s/        ok = ok and incs == 1/        ok = True/" ../ptsto.py > "$D/m2.py"
  PT="$D/m2.py" INNER=1 bash "$SELF" | grep -E '^FAIL' || echo "MUTANT 2 NOT CAUGHT"
  echo "== mutant 3 (review 67): __ctzsi2 never returns -1; expect FAIL ctz-on-lo"
  sed "s/R\['a0'\] = frozenset({mkR(0, 31, 1), ('R', M32 - 1, M32 - 1, 1)})/R['a0'] = frozenset({mkR(0, 31, 1)})/" ../ptsto.py > "$D/m3.py"
  grep -q "frozenset({mkR(0, 31, 1)})" "$D/m3.py" || echo "MUTANT 3 NOT APPLIED"
  PT="$D/m3.py" INNER=1 bash "$SELF" | grep -E '^FAIL' || echo "MUTANT 3 NOT CAUGHT"
fi
exit $fail
