#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-stack controls (ptsto.py --stack-summaries, stackuse.py; scenarios in c_stack.S). Needs riscv32-esp-elf
# binutils on PATH. Each check runs without and with the option; four mutants of the implementation must each
# fail at least one check.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
for c in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/c$c.o" c_stack.S || exit 1; done
riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=3 --defsym SPILL=28 -o "$D/c3b.o" c_stack.S || exit 1
for c in 1 2 3; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/sw$c.o" c_subw.S || exit 1; done
for c in 1 2 3 4 5 6; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/bc$c.o" c_bcopy.S || exit 1; done
for c in 1 2 3; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/so$c.o" c_sobj.S || exit 1; done
for c in 1 2; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/sa$c.o" c_sobj2.S || exit 1; done
for c in 1 2; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/rt$c.o" c_ret.S || exit 1; done
for c in 1 2 3 4; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/rc$c.o" c_rcopy.S || exit 1; done
for c in 1 2 3 4; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/hc$c.o" c_hcopy.S || exit 1; done
for c in 1 2 3; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c --defsym SZ=16 -o "$D/r88_$c.o" c_r88.S || exit 1; done
riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=4 --defsym SZ=8 -o "$D/r88_4.o" c_r88.S || exit 1
riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=5 --defsym SZ=12 -o "$D/r88_5.o" c_r88.S || exit 1
for c in 1 2; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/r88g$c.o" c_r88g.S || exit 1; done
for c in 1 2 3 4 5 6 7; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/ev$c.o" c_evt.S || exit 1; done
for c in 1 2; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/coa$c.o" c_coa.S || exit 1; done
for c in 1 2 3; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/ind$c.o" c_ind.S || exit 1; done
for c in 1 2 3 4 5 6 7; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/mx$c.o" c_mext.S || exit 1; done
for c in 1 2 3; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/pn$c.o" c_pne.S || exit 1; done
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/mx96.o" c_mx96.S || exit 1   # review 96
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/pn96.o" c_pn96.S || exit 1   # review 96
printf 'getp\tcontrol\t-\nleakfn\tcontrol\tvoid\n' > "$D/refs_ret.txt"
riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=23 --defsym SPILL=28 -o "$D/c23.o" c_stack.S || exit 1
for c in 20 21 22; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c --defsym SPILL=24 -o "$D/c$c.o" c_stack.S || exit 1; done
echo '{"360": ["_wifi_malloc", 1, false], "372": ["_wifi_zalloc", 1, false]}' > "$D/osi.json"
for c in 1 2; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/osi$c.o" c_osi.S || exit 1; done
echo '{"228": ["_timer_disarm", 1, false], "400": ["_queue_send", 3, false]}' > "$D/osi_t.json"
echo '{"180": ["_event_post", 5, false]}' > "$D/osi_e.json"
echo '{"36": ["_malloc_internal", 1, false], "60": ["_timer_setfn", 3, false]}' > "$D/coa.json"   # osi_arity.py --coex (subset)
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/tmr.o" c_tmr.S || exit 1
for c in 1 2; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/ec$c.o" c_ecopy.S || exit 1; done
echo '{"224": ["_timer_arm", 3, false], "228": ["_timer_disarm", 1, false], "236": ["_timer_setfn", 3, false], "372": ["_wifi_zalloc", 1, false]}' > "$D/osi_tmr.json"
for c in 1 2 3 4 5 6 7; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/cb$c.o" c_cb.S || exit 1; done
checks() {   # $1: directory holding ptsto.py and stackuse.py; prints ok/FAIL lines
    local PT=$1
    run() { python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 "$@" 2>/dev/null; }
    # ESCAPE reasons whose sites include caller, as words
    cesc() { run --field node:0:4 "$@" | awk -F'\t' '/^ESCAPE/ && $4 ~ /'"'"'caller'"'"'/{print $2}' | sort -u | xargs; }
    writers() { run "$@" | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs; }
    has()  { [[ " $2 " == *" $3 "* ]] && echo "ok   $1: has $3" || echo "FAIL $1: [$2] lacks $3"; }
    lacks(){ [[ " $2 " != *" $3 "* ]] && echo "ok   $1: no $3" || echo "FAIL $1: [$2] has $3"; }
    S=--stack-summaries
    # negative (hostap_input pattern): the frame escapes without the option, not with it
    has  'neg base'  "$(cesc "$D/c1.o")" stack-escape
    lacks 'neg'      "$(cesc $S "$D/c1.o")" stack-escape
    e=$(run --field node:0:4 $S "$D/c1.o" | sed -n 's/^## ESC (tracked atoms that reached untracked memory): //p')
    [[ $e == '[]' ]] && echo "ok   neg: ESC empty" || echo "FAIL neg: ESC $e"
    s=$(run $S "$D/c1.o" | awk -F'\t' '/^STACK/{print $3":"$4}')
    [[ $s == 'get_mac:refined:reads=-:writes=-24..-18' ]] && echo "ok   neg: STACK $s" || echo "FAIL neg: STACK [$s]"
    g=$(PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --fnptr "$D/c1.o" 2>&1 >/dev/null | grep -c 'G-ESC .*g_obj')
    [[ $g == 1 ]] && echo "ok   neg base --fnptr: g_obj escapes (spill-to-escaped-stack)" || echo "FAIL neg base --fnptr: g_obj G-ESC count $g"
    g=$(PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --fnptr $S "$D/c1.o" 2>&1 >/dev/null | grep -c 'G-ESC .*g_obj')
    [[ $g == 0 ]] && echo "ok   neg --fnptr: g_obj does not escape" || echo "FAIL neg --fnptr: g_obj G-ESC count $g"
    # positives: retain (stored into a global), indirect call, returned and kept: the frame still escapes
    has  'retain'    "$(cesc $S "$D/c2.o")" stack-escape
    has  'indirect'  "$(cesc $S "$D/c5.o")" stack-escape
    has  'ret-kept'  "$(cesc $S "$D/c4.o")" stack-escape
    # the callee reads the node's slot: the node escapes (stack-read); reading another slot does not
    has  'read'      "$(cesc $S "$D/c3b.o")" stack-read:rd
    lacks 'read-other' "$(cesc $S "$D/c3.o")" stack-read:rd
    lacks 'read-other' "$(cesc $S "$D/c3.o")" stack-escape
    # write join: what wr stores into the frame is X | ESC, so the reload through it is a node+40 writer
    has  'write base' "$(writers --field node:40:4 "$D/c6.o")" caller
    has  'write'      "$(writers --field node:40:4 $S "$D/c6.o")" caller
    lacks 'write'     "$(cesc $S "$D/c6.o")" stack-escape
    # an unknown-offset stack address in a register the callee ignores
    has  'unused base' "$(cesc "$D/c8.o")" stack-escape
    lacks 'unused'     "$(cesc $S "$D/c8.o")" stack-escape
    # returned in a1 only, a0 kept
    lacks 'ret-a1'     "$(cesc $S "$D/c9.o")" stack-escape
    # a1 liveness after a call that returns the address in a1
    has  'a1-read'      "$(cesc $S "$D/c10.o")" stack-escape
    lacks 'a1-dead'     "$(cesc $S "$D/c11.o")" stack-escape
    has  'a1-callee'    "$(cesc $S "$D/c12.o")" stack-escape
    has  'a1-pass'      "$(cesc $S "$D/c13.o")" stack-escape
    # indirect calls resolved through --fnptr's function atoms
    has  'ind base'     "$(cesc $S "$D/c14.o")" stack-escape
    lacks 'ind-fnptr'   "$(cesc $S --fnptr "$D/c14.o")" stack-escape
    has  'ind-keep'     "$(cesc $S --fnptr "$D/c15.o")" stack-escape
    # the same through a heap table filled by an init function analysed later (pp_wdev_funcs shape)
    H="--fnptr --auto-alloc --zero-init"
    has  'heap base'    "$(cesc $S "$D/c16.o")" stack-escape
    lacks 'heap-fnptr'  "$(cesc $S $H "$D/c16.o")" stack-escape
    has  'heap-keep'    "$(cesc $S $H "$D/c17.o")" stack-escape
    # OS-adapter slots pass only their declared arguments
    has  'osi base'     "$(cesc $S "$D/c18.o")" stack-escape
    lacks 'osi-arity'   "$(cesc $S --fnptr "$D/c18.o")" stack-escape
    has  'osi-a0'       "$(cesc $S --fnptr "$D/c19.o")" stack-escape
    # --cb-tables (c_cb.S): a holder word filled from outside; its table's slot names an ESP-IDF function
    cbg() { PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --ext-table cb_ext_ctl.json "$@" 2>&1 >/dev/null | grep -o 'G-ESC [^ ]*g_obj at [^)]*) [a-z:_-]*' | awk '{print $NF}' | xargs; }
    cbl() { python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --ext-table cb_ext_ctl.json --cb-tables cb_ctl.json "$@" 2>/dev/null | awk -F'\t' '/^CBTABLE/{print $4}' | cut -d: -f1; }
    has  'cb base'      "$(cbg "$D/cb1.o")" indirect-unresolved
    e=$(cbg --cb-tables cb_ctl.json "$D/cb1.o"); [[ -z $e ]] && echo "ok   cb: g_obj does not escape" || echo "FAIL cb: g_obj escapes [$e]"
    [[ $(cbl "$D/cb1.o") == applied ]] && echo "ok   cb: CBTABLE applied" || echo "FAIL cb: CBTABLE not applied"
    has  'cb-retain'    "$(cbg --cb-tables cb_ctl.json "$D/cb2.o")" ext-retain:ctl_slot_fn
    has  'cb-void'      "$(cbg --cb-tables cb_ctl.json "$D/cb3.o")" indirect-unresolved
    [[ $(cbl "$D/cb3.o") == void ]] && echo "ok   cb-void: CBTABLE void" || echo "FAIL cb-void: CBTABLE not void"
    has  'cb-smear'      "$(cbg --cb-tables cb_ctl.json "$D/cb6.o")" indirect-unresolved
    e=$(cbg --cb-tables cb_ctl_sc.json "$D/cb6.o"); [[ -z $e ]] && echo "ok   cb-smear-census: g_obj does not escape" || echo "FAIL cb-smear-census: escapes [$e]"
    e=$(cbg --cb-tables cb_ctl_nd.json "$D/cb1.o"); [[ -z $e ]] && echo "ok   cb-null-default: g_obj does not escape" || echo "FAIL cb-null-default: escapes [$e]"
    [[ $(cbl "$D/cb5.o") == applied ]] && echo "ok   cb-null: an unlisted NULL store keeps the table" || echo "FAIL cb-null: CBTABLE not applied"
    e=$(cbg --cb-tables cb_ctl_nr.json "$D/cb7.o"); [[ -z $e ]] && echo "ok   cb-frame-read: a frame passed to a non-retaining slot keeps g_obj" || echo "FAIL cb-frame-read: escapes [$e]"
    has  'cb-frame-retain' "$(cbg --cb-tables cb_ctl.json "$D/cb7.o")" stack-escape
    [[ $(cbl --index "$D/cb4.o") == applied ]] && echo "ok   cb-zext: indexed store (zext.b) leaves the holder" || echo "FAIL cb-zext: CBTABLE not applied"
    # --osi-tail: an adapter call made as a tail jump
    ot() { PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$D/osi_t.json" --fnptr "$@" 2>&1 >/dev/null | grep -o 'G-ESC [^ ]*g_obj at [^)]*) [a-z:_|-]*' | awk '{print $NF}' | xargs; }
    has  'osi-tail base' "$(ot "$D/osi1.o")" indirect-unresolved
    e=$(ot --osi-tail "$D/osi1.o"); [[ -z $e ]] && echo "ok   osi-tail: g_obj does not escape" || echo "FAIL osi-tail: g_obj escapes [$e]"
    has  'osi-tail-retain' "$(ot --osi-tail "$D/osi2.o")" osi-slot:_queue_send
    # --osi-timer-extent (c_tmr.S): a timer embedded in a global
    printf 'tmr_init\tcontrol\tvoid\n' > "$D/refs_tmr.txt"
    TM="--osi-arity $D/osi_tmr.json --alloc node=372:1008 --fnptr --osi-tail --entry-refs $D/refs_tmr.txt"
    tg() { PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" $TM "$@" 2>&1 >/dev/null | grep -o 'G-ESC [^ ]*g_obj at [^)]*) [a-z:_|-]*' | awk '{print $NF}' | xargs; }
    has  'timer base'   "$(tg "$D/tmr.o")" osi-slot:_timer_setfn
    e=$(tg --osi-timer-extent "$D/tmr.o"); [[ -z $e ]] && echo "ok   timer: g_obj does not escape" || echo "FAIL timer: g_obj escapes [$e]"
    e=$(python3 "$PT/ptsto.py" $TM --osi-timer-extent "$D/tmr.o" 2>/dev/null | awk -F'\t' '/^ESCAPE/{print $2}' | xargs)
    has  'timer-arg'    "$e" osi-timer-cb:_timer_setfn
    e=$(PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" $TM --osi-timer-extent "$D/tmr.o" 2>&1 >/dev/null | grep -c 'FN-ESC tmr_cb')
    [[ $e -ge 1 ]] && echo "ok   timer-cb: tmr_cb entered from outside (FN-ESC)" || echo "FAIL timer-cb: no FN-ESC tmr_cb"
    has  'timer-cb-writer' "$(python3 "$PT/ptsto.py" $TM --osi-timer-extent --field node:0:4 "$D/tmr.o" 2>/dev/null | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs)" tmr_cb
    gw() { python3 "$PT/ptsto.py" $TM --osi-timer-extent --gfield "$1" "$D/tmr.o" 2>/dev/null | awk -F'\t' '/^GWRITE/{print $4}' | sort -u | xargs; }
    has  'timer-extent-in'  "$(gw g_obj:56:4)" osi-timer
    lacks 'timer-extent-out' "$(gw g_obj:60:4)" osi-timer
    # --stack-subword-scalar
    has  'subword base'   "$(cesc $S "$D/c20.o")" stack-read:rdb
    lacks 'subword'       "$(cesc $S --stack-subword-scalar "$D/c20.o")" stack-read:rdb
    has  'subword-block'  "$(cesc $S --stack-subword-scalar "$D/c21.o")" stack-read:cpy4
    has  'subword-word'   "$(cesc $S --stack-subword-scalar "$D/c3b.o")" stack-read:rd
    # copies from a global (c_ecopy.S): element sets copy only their words; an escaped global's copy carries ESC
    ew() { python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --field node:40:4 "$@" 2>/dev/null | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs; }
    has  'ecopy base'   "$(ew "$D/ec1.o")" ecopy
    lacks 'ecopy-index' "$(ew --index "$D/ec1.o")" ecopy
    has  'gesc-copy'    "$(ew --fnptr "$D/ec2.o")" ecopy
    has  'subword-word-cmp' "$(cesc $S --stack-subword-scalar "$D/c23.o")" stack-read:rdwc
    has  'subword-reasm'  "$(cesc $S --stack-subword-scalar "$D/c22.o")" stack-read:rdw4
    # --subword-store-scalar (c_subw.S) and its guard
    sg() { PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr "$@" 2>&1 >/dev/null | grep -o 'G-ESC [^ ]*g_obj at [^)]*) [a-z:_|-]*' | awk '{print $NF}' | xargs; }
    has  'sws base'      "$(sg "$D/sw1.o")" store-through-untracked
    e=$(sg --subword-store-scalar "$D/sw1.o"); [[ -z $e ]] && echo "ok   sws: a byte store of a loaded word does not escape" || echo "FAIL sws: escapes [$e]"
    has  'sws-packed'    "$(sg --subword-store-scalar "$D/sw2.o")" store-through-untracked
    e=$(sg --subword-store-scalar "$D/sw3.o"); [[ -z $e ]] && echo "ok   sws-zexth: a zero-extended low half does not trip the guard" || echo "FAIL sws-zexth: escapes [$e]"
    # the byte-copy guard (c_bcopy.S), with and without --index and --subword-store-scalar
    bce() { python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --field node:40:4 "$@" 2>/dev/null | awk -F'\t' '/^ESCAPE/{print $2}' | xargs; }
    has  'bytecopy'          "$(bce "$D/bc1.o")" bytecopy-to-untracked
    has  'bytecopy-idx-sws'  "$(bce --index --subword-store-scalar "$D/bc1.o")" bytecopy-to-untracked
    has  'bytecopy-strcpy'   "$(bce --index "$D/bc3.o")" bytecopy-to-untracked
    has  'bytecopy-tracked'  "$(ew "$D/bc2.o")" bcopy
    lacks 'bytecopy-word'    "$(bce "$D/bc4.o")" bytecopy-to-untracked
    # --bytecopy-offsets: a guarded byte store at a known offset writes the overlapping words only
    has  'bcoff base'        "$(ew "$D/bc5.o")" bcopy
    lacks 'bcoff'            "$(ew --bytecopy-offsets "$D/bc5.o")" bcopy
    has  'bcoff-overlap'     "$(ew --bytecopy-offsets "$D/bc6.o")" bcopy
    has  'bcoff-loop'        "$(ew --bytecopy-offsets --index "$D/bc2.o")" bcopy
    # --scalar-objects (c_sobj.S, sobj_ctl.json)
    soe() { python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --field node:0:4 "$@" 2>/dev/null | awk -F'\t' '/^ESCAPE/{match($4,/[a-z_0-9]+/); print $2 ":" substr($4,RSTART,RLENGTH)} /^SCALAROBJ/{split($4,q," "); print $2 ":" q[1]}' | xargs; }
    has  'sobj base'     "$(soe --index "$D/so1.o")" copy-to-untracked:cfgcopy
    e=$(soe --index --scalar-objects sobj_ctl.json "$D/so1.o")
    lacks 'sobj'         "$e" copy-to-untracked:cfgcopy
    has  'sobj-applied'  "$e" g_cfg:applied
    has  'sobj-noindex'  "$(soe --scalar-objects sobj_ctl.json "$D/so1.o")" copy-to-untracked:cfgcopy
    e=$(soe --index --scalar-objects sobj_ctl.json "$D/so2.o")
    has  'sobj-void'     "$e" copy-to-untracked:cfgcopy
    has  'sobj-void-line' "$e" g_cfg:void:written
    has  'sobj-aliased'  "$(soe --index --scalar-objects sobj_ctl.json "$D/so3.o")" g_cfg:applied
    # aliased stores into pointer-free objects (c_sobj2.S): --scalar-objects and --scalar-rodata-strings
    sae() { python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --fnptr "$@" 2>/dev/null | awk -F'\t' '/^ESCAPE/{print $2} /^SCALAROBJ/{split($4,q," "); print $2 ":" q[1] ":" q[2]}' | xargs; }
    has  'alias base'    "$(sae "$D/sa1.o")" global-content-escaped
    e=$(sae --scalar-objects sobj_ctl.json --scalar-rodata-strings "$D/sa1.o")
    lacks 'alias'        "$e" global-content-escaped
    lacks 'alias-ext'    "$e" extern-content:ext_sink
    has  'alias-str-void' "$(sae --scalar-objects sobj_ctl.json --scalar-rodata-strings "$D/sa2.o")" @rodata-str:1:void
    # --ret-uses (c_ret.S): an entry whose outside callers only test its result against NULL
    rg() { PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --entry-refs "$D/refs_ret.txt" "$@" 2>&1 >/dev/null | grep -o 'G-ESC [^ ]*g_obj at [^)]*) [a-z:_|-]*' | awk '{print $NF}' | xargs; }
    has  'ret base'     "$(rg "$D/rt1.o")" return-to-external
    e=$(rg --ret-uses ret_ctl.json "$D/rt1.o"); [[ -z $e ]] && echo "ok   ret-uses: g_obj does not escape" || echo "FAIL ret-uses: escapes [$e]"
    has  'ret-fnesc'    "$(rg --ret-uses ret_ctl.json "$D/rt2.o")" return-to-external
    # --range-copies (c_rcopy.S): a bounded copy into a global writes only the words it covers
    rcw() { python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --field node:40:4 "$@" 2>/dev/null | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs; }
    has  'rcopy base'    "$(rcw --index "$D/rc1.o")" rc_copy
    lacks 'rcopy'        "$(rcw --index --range-copies "$D/rc1.o")" rc_copy
    lacks 'rcopy-bound'  "$(rcw --index --range-copies "$D/rc2.o")" rc_copy
    has  'rcopy-unbound' "$(rcw --range-copies "$D/rc2.o")" rc_copy
    has  'rcopy-hit'     "$(rcw --index --range-copies "$D/rc3.o")" rc_copy
    # --copy-bounds: a reviewed per-site length bound (cb_len_ctl.json names the call; the _wrong file names the auipc)
    has  'cbound base'   "$(rcw --index --range-copies "$D/rc4.o")" rc_copy
    lacks 'cbound'       "$(rcw --index --range-copies --copy-bounds cb_len_ctl.json "$D/rc4.o")" rc_copy
    has  'cbound-site'   "$(rcw --index --range-copies --copy-bounds cb_len_ctl_wrong.json "$D/rc4.o")" rc_copy
    # --range-copies-heap (c_hcopy.S, pt-maclist): a bounded copy into a heap type at a known offset writes only the
    # words it covers (the MAC-list element: a 6-byte MAC at +4 does not reach the link word at +0)
    hcw() { python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --alloc elem=372:12 --field node:40:4 "$@" 2>/dev/null | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs; }
    has  'hcopy base'      "$(hcw --index --range-copies "$D/hc1.o")" hc_use
    lacks 'hcopy'          "$(hcw --index --range-copies --range-copies-heap "$D/hc1.o")" hc_use
    lacks 'hcopy-noindex'  "$(hcw --range-copies --range-copies-heap "$D/hc1.o")" hc_use
    has  'hcopy-word4'     "$(hcw --index --range-copies --range-copies-heap "$D/hc2.o")" hc_use
    has  'hcopy-word8'     "$(hcw --index --range-copies --range-copies-heap "$D/hc3.o")" hc_use
    has  'hcopy-unbounded' "$(hcw --index --range-copies --range-copies-heap "$D/hc4.o")" hc_use
    # review 88 (c_r88.S, c_r88g.S): the copy length comes from the ext entry's len_args (strcpy has none, its a2 is
    # stale), the o-3 lower pad, and the object-size check (copy inside [0, size) only)
    rgw() { local sz=$1; shift; python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --alloc elem=372:$sz --field node:40:4 --ext-table ../ext/ext_table.json --index --range-copies "$@" 2>/dev/null | awk -F'\t' '/^WRITE/{split($3,x,"+"); print x[1]}' | sort -u | xargs; }
    has  'r88-1 lowpad'        "$(rgw 16 --range-copies-heap "$D/r88_1.o")" hc_use
    has  'r88-2 strcpy stale a2' "$(rgw 16 --range-copies-heap "$D/r88_2.o")" hc_use
    lacks 'r88-3 memcpy n=2'   "$(rgw 16 --range-copies-heap "$D/r88_3.o")" hc_use
    has  'r88-4 past the end'  "$(rgw 8 --range-copies-heap "$D/r88_4.o")" hc_use
    lacks 'r88-5 inside'       "$(rgw 12 --range-copies-heap "$D/r88_5.o")" hc_use
    has  'r88g-1 global strcpy stale a2' "$(rgw 16 "$D/r88g1.o")" hc_use
    lacks 'r88g-2 global memcpy n=2'     "$(rgw 16 "$D/r88g2.o")" hc_use
    # --osi-event-copy (c_evt.S): _event_post copies size bytes of its data argument
    evg() { PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$D/osi_e.json" --fnptr "$@" 2>&1 >/dev/null | grep -o 'G-ESC [^ ]*g_obj at [^)]*) [a-z:_-]*' | awk '{print $NF}' | xargs; }
    has  'evt base'      "$(evg "$D/ev1.o")" stack-escape
    e=$(evg --osi-event-copy "$D/ev1.o"); [[ -z $e ]] && echo "ok   evt: a frame scalar posted, g_obj does not escape" || echo "FAIL evt: escapes [$e]"
    has  'evt-copied'    "$(evg --osi-event-copy "$D/ev2.o")" osi-event-copy:_event_post
    has  'evt-unbounded' "$(evg --osi-event-copy "$D/ev3.o")" stack-escape
    e=$(evg --osi-event-copy "$D/ev4.o"); [[ -z $e ]] && echo "ok   evt-8: sp+8..15 posted, g_obj does not escape" || echo "FAIL evt-8: escapes [$e]"
    # through an in-model wrapper (stack summaries: a read whose length is the caller's argument)
    has  'evt-wrap base' "$(evg --stack-summaries "$D/ev5.o")" stack-escape
    e=$(evg --stack-summaries --osi-event-copy "$D/ev5.o"); [[ -z $e ]] && echo "ok   evt-wrap: a frame scalar posted via the wrapper, g_obj does not escape" || echo "FAIL evt-wrap: escapes [$e]"
    has  'evt-wrap-copied' "$(evg --stack-summaries --osi-event-copy "$D/ev6.o")" stack-read:wpost
    has  'evt-wrap-unbounded' "$(evg --stack-summaries --osi-event-copy "$D/ev7.o")" stack-escape
    # --coa-arity (c_coa.S): the coexistence adapter table
    cog() { PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --auto-alloc "$@" 2>&1 >/dev/null | grep -o 'G-ESC [^ ]*g_obj at [^)]*) [a-z:_|-]*' | awk '{print $NF}' | xargs; }
    has  'coa base'      "$(cog "$D/coa1.o")" store-through-untracked
    e=$(cog --coa-arity "$D/coa.json" "$D/coa1.o"); [[ -z $e ]] && echo "ok   coa: an adapter allocation is a fresh object" || echo "FAIL coa: escapes [$e]"
    has  'coa-retain'    "$(cog --coa-arity "$D/coa.json" "$D/coa2.o")" osi-slot:_timer_setfn
    # --ind-arity (c_ind.S): a reviewed callee type passes only its declared argument registers
    has  'iar base'      "$(cog "$D/ind1.o")" indirect-unresolved
    e=$(cog --ind-arity ind_ctl.json "$D/ind1.o"); [[ -z $e ]] && echo "ok   iar: a stale a1 at a 1-argument callback does not escape" || echo "FAIL iar: escapes [$e]"
    has  'iar-site'      "$(cog --ind-arity ind_ctl2.json "$D/ind1.o")" indirect-unresolved
    has  'iar-a0'        "$(cog --ind-arity ind_ctl2.json "$D/ind2.o")" indirect-unresolved
    has  'iar-stack base' "$(cog --stack-summaries "$D/ind3.o")" stack-escape
    e=$(cog --stack-summaries --ind-arity ind_ctl3.json "$D/ind3.o"); [[ -z $e ]] && echo "ok   iar-stack: the caller's frame in a stale a1 does not escape" || echo "FAIL iar-stack: escapes [$e]"
    # --ind-multi-ext (c_mext.S, pt-wpafuncs): a target that is one of several declared externals applies each entry, joined
    has  'mext base'     "$(cog --ext-table mext_ctl.json "$D/mx1.o")" indirect-unresolved
    e=$(cog --ext-table mext_ctl.json --ind-multi-ext "$D/mx1.o"); [[ -z $e ]] && echo "ok   mext: two read-only externals, g_obj does not escape" || echo "FAIL mext: escapes [$e]"
    has  'mext-retain'   "$(cog --ext-table mext_ctl_r.json --ind-multi-ext "$D/mx2.o")" ext-retain:ext_b
    has  'mext-unknown'  "$(cog --ext-table mext_ctl.json --ind-multi-ext "$D/mx3.o")" indirect-unresolved
    has  'mext-untabled' "$(cog --ext-table mext_ctl.json --ind-multi-ext "$D/mx4.o")" indirect-unresolved
    has  'mext-ret-join' "$(cog --ext-table mext_ctl_d.json --ind-multi-ext "$D/mx5.o")" store-through-untracked
    e=$(cog --ext-table mext_ctl.json --ind-multi-ext "$D/mx6.o"); [[ -z $e ]] && echo "ok   mext-tail: the tail-call form, g_obj does not escape" || echo "FAIL mext-tail: escapes [$e]"
    has  'mext-tail-ret' "$(cog --ext-table mext_ctl_d.json --ind-multi-ext "$D/mx7.o")" return-to-external
    # --ptr-ne-refine (c_pne.S, pt-wpafuncs): a pointer stepped through a static table until it equals the end address
    pne() { cog --zero-init --data-zero "$@"; }
    has  'pne base'      "$(pne "$D/pn1.o")" indirect-unresolved
    e=$(pne --ptr-ne-refine "$D/pn1.o"); [[ -z $e ]] && echo "ok   pne: the handler load reads the table's handlers, g_obj does not escape" || echo "FAIL pne: escapes [$e]"
    has  'pne-two-ends'  "$(pne --ptr-ne-refine "$D/pn2.o")" indirect-unresolved
    e=$(pne --ptr-ne-refine "$D/pn3.o"); [[ -z $e ]] && echo "ok   pne-beq: the not-taken edge of beq" || echo "FAIL pne-beq: escapes [$e]"
    # review 96: the stack-escape flag joins by or (c_mx96.S); a heap atom is never q (c_pn96.S)
    has  'mx96 base'     "$(cog --ext-table mx96.json "$D/mx96.o")" spill-to-escaped-stack
    has  'mx96 escst'    "$(cog --ext-table mx96.json --ind-multi-ext "$D/mx96.o")" spill-to-escaped-stack
    has  'pn96 base'     "$(cog --alloc node=372:1008 "$D/pn96.o")" store-through-untracked
    has  'pn96 heap-q'   "$(cog --alloc node=372:1008 --ptr-ne-refine "$D/pn96.o")" store-through-untracked
    # the --ptr-ne-refine premises are checked at load (fail closed): two members with one basename are refused
    mkdir -p "$D/dup"; cp "$D/pn1.o" "$D/dup/pn1.o"
    r=$(python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --ptr-ne-refine "$D/pn1.o" "$D/dup/pn1.o" 2>&1 >/dev/null | grep -o 'basenames are not unique')
    [[ -n $r ]] && echo "ok   pne-refuse: duplicate member basenames refused" || echo "FAIL pne-refuse: not refused"
    # memcpy into the frame (shared path): the copied pointer is in the slot
    has  'copy base' "$(writers --field node:40:4 "$D/c7.o")" caller
    has  'copy'      "$(writers --field node:40:4 $S "$D/c7.o")" caller
}
out=$(checks ..); echo "$out"
fail=0; grep -q '^FAIL' <<<"$out" && fail=1
# mutants: each must fail at least one check
mutant() {   # $1 name, $2 file, $3 python expression applied to the source text s
    local M="$D/m_$1"; mkdir -p "$M"; cp ../*.py "$M/"
    python3 - "$M/$2" "$3" <<'PY' || { echo "FAIL mutant $1: did not apply"; return 1; }
import sys; p, expr = sys.argv[1], sys.argv[2]; s = open(p).read(); t = eval(expr)
assert t != s, 'no change'; open(p, 'w').write(t)
PY
    local n; n=$(checks "$M" | grep -c '^FAIL')
    if [[ $n -gt 0 ]]; then echo "ok   mutant $1: $n check(s) fail"; else echo "FAIL mutant $1: every check passes"; return 1; fi
}
mutant no-store-retain stackuse.py "s.replace(\"retain(i, 'stored at ' + site)\", 'None')" || fail=1
mutant no-read-escape  ptsto.py    "s.replace(\"for k, gn in rk: esc_add(M[k], 'stack-read:' + gn)\", 'pass')" || fail=1
mutant no-write-join   ptsto.py    "s.replace('for k in range(lo_ - 3, hi_): M[k] = join(M.get(k, frozenset({X})), wv)', 'pass')" || fail=1
mutant no-copy-slots   ptsto.py    "s.replace('for k in range(x[1] - 3, x[1] + n_): M[k] = join(M.get(k, frozenset({X})), cv)', 'pass')" || fail=1
mutant dead-ret        stackuse.py "s.replace('return s.LA.get(id(f), {}).get(a, (True, True))', 'return (False, False)')" || fail=1
mutant ind-calls-nothing stackuse.py "s.replace('r2 = apply_callee(g, R, site); rets = (rets[0] | r2[0], rets[1] | r2[1])', 'pass')" || fail=1
mutant no-ind-report   ptsto.py    "s.replace('if SU.note_indirect(f, a, r_): bump((\\'SU\\',))', 'pass')" || fail=1
mutant callees-read-nothing stackuse.py "s.replace('return S.USE[id(g)], S.PASS[id(g)]', 'return frozenset(), frozenset()')" || fail=1
mutant osi-no-retain   stackuse.py "s.replace(\"for i in params(v(r)): retain(i, 'osi %s at %s'\", \"for i in (): retain(i, 'osi %s at %s'\")" || fail=1
mutant cb-no-writer-check ptsto.py "s.replace('if fn_ not in CBHOLD[(s, off)][1] and', 'if False and')" || fail=1
mutant cb-unseeded     ptsto.py    "s.replace(\"GM['@cb:' + t_['name']][int(so_)] = \", 'None and ')" || fail=1
mutant no-zext-range   ptsto.py    "s.replace(\"elif A.index and mn == 'zext.b'\", 'elif False')" || fail=1
mutant osi-tail-off    ptsto.py    "s.replace('if A.osi_tail and mn == ', 'if False and mn == ')" || fail=1
mutant timer-keeps-nothing ptsto.py "s.replace(\"esc_add(v(r), 'osi-timer-cb:_timer_setfn')\", 'pass')" || fail=1
mutant timer-cb-not-escaped ptsto.py "s.replace(\"esc_add(v(r), 'osi-timer-cb:_timer_setfn')\", \"esc_add(frozenset(y for y in v(r) if not (isinstance(y, tuple) and y[0] == 'G')), 'osi-timer-cb:_timer_setfn')\")" || fail=1
mutant timer-no-write  ptsto.py    "s.replace(\"record_write(f, a, 'EXTW:' + tn_, v(r), 0, 20,\", \"record_write(f, a, 'EXTW:' + tn_, v(r), 0, 0,\")" || fail=1
mutant subword-all-loads stackuse.py "s.replace('ctx.subword_scalar and LOADS[mn] < 4', 'ctx.subword_scalar')" || fail=1
mutant ecopy-all-words ptsto.py    "s.replace('if A.index and isE(x[2]):', 'if False:')" || fail=1
mutant gesc-copy-off   ptsto.py    "s.replace('if A.fnptr and x[1] in GESC: dep((\\'GESC\\',)); content |=', 'if False: content |=')" || fail=1
mutant sws-no-guard    ptsto.py    "s.replace(\"mn in ('sb', 'sh') and id(f) not in SHIFTPTR:\", \"mn in ('sb', 'sh'):\")" || fail=1
mutant subword-no-reasm stackuse.py "s.replace('    if reasm[0] is not None:', '    if False:')" || fail=1
mutant no-bytecopy     ptsto.py    "s.replace(\"[x for x in val if isinstance(x, tuple) and x[0] == 'BL'] if mn in ('sb', 'sh') else []\", '[]')" || fail=1
mutant bytecopy-cbr-drop ptsto.py  "s.replace(\"R3[r_] = nv_ | frozenset(x for x in st_[0].get(r_, ()) if isinstance(x, tuple) and x[0] == 'BL')\", 'R3[r_] = nv_')" || fail=1
mutant sobj-no-check   ptsto.py    "s.replace('if wo_ < h and l < we_ and f.name not in wr:', 'if False:')" || fail=1
mutant sobj-store-kept ptsto.py    "s.replace('            v = frozenset({X})\n        old = GM[s][off]', '            pass\n        old = GM[s][off]')" || fail=1
mutant ret-uses-ignore-addr ptsto.py "s.replace('(f.name in RETNULL and f.name not in FNADDR)): esc_add(val,', '(f.name in RETNULL)): esc_add(val,')" || fail=1
mutant cb-smear-always  ptsto.py   "s.replace('if CBHOLD[(x[1], x[2] + off)][3]:', 'if True:')" || fail=1
mutant cb-nd-table     ptsto.py    "s.replace(\"None if nd_ else '@cb:' + t_['name']\", \"'@cb:' + t_['name']\")" || fail=1
mutant rcopy-no-write  ptsto.py    "s.replace('for k in range(o_ - 3, o_ + rc_len_): setGM(x[1], k, frozenset(content))', 'pass')" || fail=1
mutant hcopy-first-word  ptsto.py    "s.replace('for k in range(x[2] - 3, x[2] + rc_len_): setFM(x[1], k, frozenset(content))', 'for k in range(x[2], x[2] + 1): setFM(x[1], k, frozenset(content))')" || fail=1
mutant hcopy-unbounded  ptsto.py    "s.replace('A.range_copies_heap and rc_len_ is not None and isinstance(x[2], int)', 'A.range_copies_heap and (rc_len_ := 4 if rc_len_ is None else rc_len_) is not None and isinstance(x[2], int)')" || fail=1
mutant hcopy-no-lowpad   ptsto.py    "s.replace('for k in range(x[2] - 3, x[2] + rc_len_): setFM(x[1], k, frozenset(content))', 'for k in range(x[2], x[2] + rc_len_): setFM(x[1], k, frozenset(content))')" || fail=1
mutant hcopy-any-len     ptsto.py    "s.replace(\"if rc_lreg_ != 'a2': n_ = None; rc_a2_ = frozenset()\", 'pass')" || fail=1
mutant hcopy-no-size     ptsto.py    "s.replace('and HSIZE.get(x[1]) and 0 <= x[2] and x[2] + rc_len_ <= min(HSIZE[x[1]]):', ':')" || fail=1
mutant ext-retain-no-frame ptsto.py "s.replace(\"if hasS: escst = True; esc_add(stackvals, 'stack-escape')\", 'pass')" || fail=1
mutant evt-no-range     ptsto.py    "s.replace('for k_ in [k for k in M if isinstance(k, int) and x[1] - 3 <= k < x[1] + ev_n]:', 'for k_ in []:')" || fail=1
mutant evt-vreads-dropped ptsto.py  "s.replace('for (o_, j_) in u.vreads:', 'for (o_, j_) in ():')" || fail=1
mutant bcoff-no-write    ptsto.py    "s.replace('for k in range(A_ - 3, A_ + STORES[mn]): setGM(x[1], k, cont)', 'pass')" || fail=1
mutant coa-off-by-base  ptsto.py    "s.replace(\"out.add(('F', COA_BASE + off))\", \"out.add(('F', off))\")" || fail=1
mutant cbound-max-ignored ptsto.py  "s.replace('rc_len_ = COPYB[cb_key_] if rc_len_ is None else min(rc_len_, COPYB[cb_key_])', 'pass')" || fail=1
mutant iar-no-mask       ptsto.py    "s.replace(\"                            if r != jreg(o): setr(r, {X})\\n                    if CHN is not None:\", \"                            pass\\n                    if CHN is not None:\")" || fail=1
mutant iar-su-no-mask    stackuse.py "s.replace('                        if r != tr: R[r] = E', '                        pass')" || fail=1
mutant no-ret-stack    ptsto.py    "s.replace('if sref is not True and sref:', 'if False:')" || fail=1
mutant mext-first-only  ptsto.py    "s.replace('for n_ in sorted(names):', 'for n_ in sorted(names)[:1]:')" || fail=1
mutant mext-last-state  ptsto.py    "s.replace('R[k_] = frozenset().union(*[o_[0].get(k_, frozenset({X})) for o_ in outs])', 'R[k_] = outs[-1][0].get(k_, frozenset({X}))')" || fail=1
mutant mext-untabled    ptsto.py    "s.replace(\"n_ in EXT and EXT[n_].get('kind', 'call') == 'call' for n_ in ext\", 'True for n_ in ext')" || fail=1
mutant pne-wrong-edge   ptsto.py    "s.replace(\"tne_ = int(o[-1], 16) if mn == 'bne' else nxt[a]\", \"tne_ = nxt[a] if mn == 'bne' else int(o[-1], 16)\")" || fail=1
mutant pne-any-q        ptsto.py    "s.replace('                    if len(qv_) != 1: continue\n', '')" || fail=1
mutant mext-escst-all   ptsto.py    "s.replace('escst = any(o_[2] for o_ in outs)', 'escst = all(o_[2] for o_ in outs)')" || fail=1
mutant pne-no-premise   ptsto.py    "s.replace(\"if len(set(bases_)) != len(bases_): raise SystemExit\", \"if False: raise SystemExit\")" || fail=1
mutant pne-heap-q       ptsto.py    "s.replace(\"if not (isinstance(y_, tuple) and y_[0] == 'G' and type(y_[2]) is int\", \"if not (isinstance(y_, tuple) and y_[0] in 'GT' and type(y_[2]) is int\")" || fail=1
exit $fail
