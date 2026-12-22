#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-index controls (c_idx.S): --index resolves a call through an indexed table only when the index is bounded
# inside the table (guard, mask, loop bound) or A-TIDX is applied at the site; the injected wrong index (f_wrong),
# the inverted guard, the too-wide mask and the off-by-one loop stay unresolved. Without --index all are unresolved.
# Needs riscv32-esp-elf binutils on PATH.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/c_idx.o" c_idx.S || exit 1
echo '{"372": ["_wifi_zalloc", 1, false]}' > "$D/osi.json"
printf 'f_guard\tcontrol\tvoid\nf_wrong\tcontrol\tvoid\nf_inverted\tcontrol\tvoid\nf_mask3\tcontrol\tvoid\nf_mask7\tcontrol\tvoid\nf_byte\tcontrol\tvoid\nf_loop\tcontrol\tvoid\nf_loop5\tcontrol\tvoid\nf_swap\tcontrol\tvoid\nf_store\tcontrol\tvoid\n' > "$D/refs.txt"
echo 'f_byte+0x32' > "$D/tidx.txt"
fail=0
F="--osi-arity $D/osi.json --alloc node=372:1008 --exact-ret --fnptr --entry-refs $D/refs.txt --zero-init"
run() { python3 ../ptsto.py $F "$@" "$D/c_idx.o" 2>"$D/err"; }
# functions with an indirect-unresolved escape site
unres() { run "$@" | awk -F'\t' '$1=="ESCAPE" && $2=="indirect-unresolved"{print $4}' | grep -o "'f_[a-z0-9_]*'" | tr -d "'" | sort -u | xargs; }
has()  { [[ " $2 " == *" $3 "* ]] && echo "ok   $1: has $3" || { echo "FAIL $1: [$2] lacks $3"; fail=1; }; }
lacks(){ [[ " $2 " != *" $3 "* ]] && echo "ok   $1: no $3" || { echo "FAIL $1: [$2] has $3"; fail=1; }; }
T="--gtable g_ic2:8:4:4 --gtable g_neg:8:4:4 --gtable g_byte:8:4:4 --gtable g_st:16:4:4"
u=$(unres)
for f in f_guard f_wrong f_inverted f_mask3 f_mask7 f_byte f_loop f_loop5 f_swap; do has base "$u" $f; done
u=$(unres --index $T)
for f in f_guard f_mask3 f_loop f_swap; do lacks index "$u" $f; done
has index-default "$u" f_byte                                     # default: A-TIDX nowhere (ruling 2026-12-21)
u=$(unres --index $T --tidx-sites all); lacks tidx-all "$u" f_byte
run --index $T --tidx-sites all | grep -q '^## DIAGNOSTIC --tidx-sites all' && echo "ok   tidx-all: DIAGNOSTIC line" || { echo "FAIL tidx-all: no DIAGNOSTIC line"; fail=1; }
for f in f_wrong f_inverted f_mask7 f_loop5; do has index "$u" $f; done
u=$(unres --index $T --tidx-sites /dev/null)
lacks tidx-none "$u" f_guard; has tidx-none "$u" f_byte          # f_byte needs A-TIDX: refused, so unresolved
t=$(run --index $T --tidx-sites /dev/null | awk -F'\t' '$1=="TIDX"{print $2 ":" $4}' | xargs)
has tidx-none-line "$t" f_byte+0x32:refused; has tidx-bounded-line "$t" f_guard+0x34:bounded
lacks tidx-none-line "$t" f_wrong+0x34:bounded                     # the wrong range is not in the table
u=$(unres --index $T --tidx-sites "$D/tidx.txt"); lacks tidx-listed "$u" f_byte
t=$(run --index $T --tidx-sites "$D/tidx.txt" | awk -F'\t' '$1=="TIDX"{print $2 ":" $4}' | xargs); has tidx-listed-line "$t" f_byte+0x32:applied
# without a --gtable the byte index is clipped to the object only: unresolved, no TIDX line
u=$(unres --index); has index-notable "$u" f_byte; lacks index-notable "$u" f_guard
# element-set store: g_st+40 is not written with --index, g_st+20 is; without --index both are (unknown offset)
gw() { run "$@" | awk -F'\t' '$1=="GWRITE"{split($3,x,"+"); print x[1]}' | sort -u | xargs; }
has store-base "$(gw --gfield g_st:40:4)" f_store
lacks store-index "$(gw --index $T --gfield g_st:40:4)" f_store
has store-index-elt "$(gw --index $T --gfield g_st:20:4)" f_store
# resolved calls bind the node: f_k0 and f_k1 are node+0 writers
w=$(run --index $T --field node:0:4 | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs)
has resolved-writer "$w" f_k0; has resolved-writer "$w" f_k1
# the same table checks under pt-channels' function-pointer model (--channels instead of --fnptr): coexistence
cut -f1 "$D/refs.txt" > "$D/entries.txt"
cun() { python3 ../ptsto.py --channels --entry-list "$D/entries.txt" --osi-arity "$D/osi.json" --alloc node=372:1008 --exact-ret --zero-init "$@" "$D/c_idx.o" 2>/dev/null |
        awk -F'\t' '$1=="ESCAPE" && $2=="indirect-ext"{print $4}' | grep -o "'f_[a-z0-9_]*'" | tr -d "'" | sort -u | xargs; }
u=$(cun)
for f in f_guard f_wrong f_inverted f_mask3 f_mask7 f_byte f_loop f_loop5 f_swap; do has chan-base "$u" $f; done
u=$(cun --index $T)
for f in f_guard f_mask3 f_loop f_swap; do lacks chan-index "$u" $f; done
for f in f_wrong f_inverted f_mask7 f_loop5 f_byte; do has chan-index "$u" $f; done
exit $fail
