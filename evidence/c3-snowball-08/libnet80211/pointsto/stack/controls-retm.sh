#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie controls: ptsto.py --ret-uses with use 'read-bytes', --null-edges, --null-index, --const-add, --a1-live,
# --su-quiet-frame, --su-copy-bounds, --event-types, --bl-arith-clears and --queue-items (RETM.md; scenarios in c_retm.S,
# c_nidx.S, c_cadd.S, c_r83.S, c_r83b.S, c_a1.S, c_qf.S, c_r86.S, c_evtype.S, c_blarith.S, c_queue.S). Needs
# riscv32-esp-elf-as on PATH. Each check runs without and with the option; every mutant of the implementation must
# fail at least one check.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT; fail=0
for c in 1 2 3 4 5 6 7 8 9 10 11 12; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/r$c.o" c_retm.S || exit 1; done
for c in 1 2 3 4; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/n$c.o" c_nidx.S || exit 1; done
for c in 1 2 3; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/ca$c.o" c_cadd.S || exit 1; done
for c in 1 2 3 4 5 6 7; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/a1c$c.o" c_a1.S || exit 1; done
printf 'c1\tcontrol\tscalar\nc2\tcontrol\tscalar\n' > "$D/refs_a1s.txt"; printf 'c1\tcontrol\t-\nc2\tcontrol\tscalar\n' > "$D/refs_a1n.txt"
for c in 1 2 3 4 5 6 7 8 9; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/q$c.o" c_r83.S || exit 1; done
printf 'rset\tcontrol\tvoid\nrclear\tcontrol\tvoid\nixa\tcontrol\tvoid\nixb\tcontrol\tvoid\nnput\tcontrol\tvoid\n' > "$D/refs_q.txt"
for c in 1 2 3 4 5; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/qf$c.o" c_qf.S || exit 1; done
printf 'cad\tcontrol\tscalar\n' > "$D/refs_qf.txt"
echo '{"336": ["_log_writev", 4, false], "400": ["_queue_send", 3, false]}' > "$D/osi_qf.json"
for c in 1 2 3; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/b$c.o" c_r83b.S || exit 1; done
for c in 1 2 3 4; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/x$c.o" c_r86.S || exit 1; done
printf 'c\tcontrol\tscalar\ninit\tcontrol\tvoid\nc1\tcontrol\tscalar\ncad\tcontrol\tscalar\n' > "$D/refs86.txt"
for c in 1 2 3 4 5 6; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/ev$c.o" c_evtype.S || exit 1; done
echo '{"180": ["_event_post", 5, false]}' > "$D/osi_ev.json"
for c in 1 2 3 4; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/bl$c.o" c_blarith.S || exit 1; done
for c in 1 2 3; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/qu$c.o" c_queue.S || exit 1; done
echo '{"104": ["_queue_send_from_isr", 3, false], "112": ["_queue_send_to_front", 3, false], "120": ["_set_isr", 3, false]}' > "$D/osi_qu.json"
printf 'qpost\tcontrol\tscalar\n' > "$D/refs_qu.txt"
for c in 1 2 3 4; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/r95_$c.o" c_r95.S || exit 1; done
riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=1 -o "$D/qfr.o" c_qframe.S || exit 1
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/qpa.o" c_qparam.S || exit 1
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/qpa3.o" c_qparam3.S || exit 1
for c in 1 2 3; do riscv32-esp-elf-as -march=rv32imc -mno-relax --defsym CASE=$c -o "$D/qmo$c.o" c_qmore.S || exit 1; done
printf 'qcall4\tcontrol\tvoid\nqpost5\tcontrol\tvoid\nqcall6\tcontrol\tvoid\nqcall\tcontrol\tvoid\nqcall3\tcontrol\tvoid\nqpost\tcontrol\tscalar\n' > "$D/refs_qm.txt"
printf 'bput\tcontrol\tvoid\n' > "$D/refs_c.txt"
printf 'rset\tcontrol\tvoid\nrclear\tcontrol\tvoid\nnput\tcontrol\tvoid\n' > "$D/refs_n.txt"
printf 'getie\tcontrol\t-\nrinit\tcontrol\tvoid\nleakfn\tcontrol\tvoid\n' > "$D/refs.txt"
echo '{"372": ["_wifi_zalloc", 1, false]}' > "$D/osi.json"
checks() {   # $1: directory holding ptsto.py; prints ok/FAIL lines
    local PT=$1
    # escaped names: node/buf (ESC-TYPE) and the globals' short names (G-ESC), each as NAME:REASON
    esc() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --alloc buf=372:64 \
              --fnptr --exact-ret --entry-refs "$D/refs.txt" "$@" 2>&1 >/dev/null |
            awk '/^ESC-TYPE/{print $2 ":" $NF} /^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF}' | sort -u | xargs; }
    has()  { [[ " $2 " == *" $3 "* ]] && echo "ok   $1: has $3" || echo "FAIL $1: [$2] lacks $3"; }
    lacks(){ [[ " $2 " != *" $3"* ]] && echo "ok   $1: no $3" || echo "FAIL $1: [$2] has $3"; }
    R='--ret-uses retm_ctl.json'
    # CASE=1: an interior pointer node+600
    e=$(esc "$D/r1.o")
    has   'base'          "$e" node:return-to-external
    has   'base'          "$e" g_past:field-of-escaped
    e=$(esc $R "$D/r1.o")
    lacks 'read'          "$e" node:
    has   'read-inside'   "$e" g_in:ret-read-content
    has   'read-edge'     "$e" g_edge:ret-read-content
    lacks 'read-past'     "$e" g_past:
    lacks 'read-before'   "$e" g_lo:
    lacks 'read-buf'      "$e" buf:
    lacks 'read-bin'      "$e" g_bin:
    # CASE=2: getie's address escapes, so outside code may call it anywhere: the claim is void
    e=$(esc $R "$D/r2.o")
    has   'fnaddr'        "$e" node:return-to-external
    has   'fnaddr'        "$e" g_past:field-of-escaped
    # CASE=3: a pointer loaded from the node (an IE buffer): only its read words' contents escape
    has   'loaded base'   "$(esc "$D/r3.o")" buf:return-to-external
    e=$(esc $R "$D/r3.o")
    lacks 'loaded'        "$e" buf:
    lacks 'loaded'        "$e" node:
    has   'loaded'        "$e" g_bin:ret-read-content
    # CASE=4: an unknown offset into the node: every word's contents escape, the node itself does not
    e=$(esc $R "$D/r4.o")
    lacks 'unknown-off'   "$e" node:
    has   'unknown-off'   "$e" g_past:ret-read-content
    has   'unknown-off'   "$e" g_lo:ret-read-content
    has   'unknown-off'   "$e" buf:ret-read-content
    # CASE=8: a1 is outside the claim (A-PROTO is not assumed for a1): the node in a1 escapes
    e=$(esc $R "$D/r8.o")
    has   'a1'            "$e" node:return-to-external
    # review 82 (CASE=9..12): unaligned k, a --layout sub-object view, a global, the node's smear
    e=$(esc $R "$D/r9.o")
    has   'r82 unaligned'     "$e" g_ov:ret-read-content
    lacks 'r82 unaligned'     "$e" g_lo:
    lacks 'r82 unaligned'     "$e" node:
    has   'r82 layout base'   "$(esc --layout node=a@0,b@512 "$D/r10.o")" g_sub:field-of-escaped
    e=$(esc $R --layout node=a@0,b@512 "$D/r10.o")
    has   'r82 layout'        "$e" g_sub:ret-read-content
    lacks 'r82 layout'        "$e" node.a:
    e=$(esc $R "$D/r11.o")
    has   'r82 global'        "$e" g_y:ret-read-content
    lacks 'r82 global'        "$e" g_x:
    lacks 'r82 global'        "$e" g_tab:
    e=$(esc $R --index "$D/r12.o")
    has   'r82 smear'         "$e" g_sm:ret-read-content
    lacks 'r82 smear'         "$e" node:
    # --null-edges (CASE=5..7): the register a beqz/bnez found zero holds 0 on that edge only
    for c in 5 6 7; do has "null-edges base $c" "$(esc "$D/r$c.o")" node:return-to-external; done
    lacks 'null-edges beqz'    "$(esc --null-edges "$D/r5.o")" node:
    lacks 'null-edges bnez'    "$(esc --null-edges "$D/r6.o")" node:
    has   'null-edges nonzero' "$(esc --null-edges "$D/r7.o")" node:return-to-external
    # --null-index (c_nidx.S): NULL plus a bounded index below 0x1000 is a no-access address, not X
    nesc() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --exact-ret --entry-refs "$D/refs_n.txt" \
               --index "$@" 2>&1 >/dev/null | awk '/^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF}' | sort -u | xargs; }
    for c in 1 2 3 4; do has "null-index base $c" "$(nesc "$D/n$c.o")" g_obj:store-through-untracked; done
    lacks 'null-index bounded'   "$(nesc --null-index "$D/n1.o")" g_obj:
    has   'null-index unbounded' "$(nesc --null-index "$D/n2.o")" g_obj:store-through-untracked
    has   'null-index past-page' "$(nesc --null-index "$D/n3.o")" g_obj:store-through-untracked
    has   'null-index unknown-base' "$(nesc --null-index "$D/n4.o")" g_obj:store-through-untracked
    if python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --null-index "$D/n1.o" >/dev/null 2>&1; then echo "FAIL null-index without --index: accepted"
    else echo "ok   null-index without --index: refused"; fi
    # --const-add (c_cadd.S): a pointer plus an exact constant is the pointer moved by it (as addi)
    cesc() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --exact-ret --entry-refs "$D/refs_c.txt" \
               --index --gfield g_big:4068:4 --gfield g_big:4:4 "$@" 2>&1 |
             awk '/^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF} /^GWRITE/{print "w@" $6}' | sort -u | xargs; }
    for c in 1 2 3; do has "const-add base $c" "$(cesc "$D/ca$c.o")" g_obj:store-through-untracked; done
    e=$(cesc --const-add "$D/ca1.o")
    lacks 'const-add'            "$e" g_obj:
    has   'const-add offset'     "$e" w@off=4068
    has   'const-add non-const'  "$(cesc --const-add "$D/ca2.o")" g_obj:store-through-untracked
    e=$(cesc --const-add "$D/ca3.o")
    lacks 'const-add signed'     "$e" g_obj:
    has   'const-add signed'     "$e" w@off=4
    # --a1-live (c_a1.S): a register dead into a call carries nothing into the shared callee; a1 dead after a call is X
    aesc() { local r=$1; shift; PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --exact-ret \
               --stack-summaries --entry-refs "$D/$r" "$@" 2>&1 | awk '/^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF}' | sort -u | xargs; }
    has   'a1 base 1'        "$(aesc refs_a1s.txt "$D/a1c1.o")" g_obj:extern:ext_sink
    lacks 'a1 dead'          "$(aesc refs_a1s.txt --a1-live "$D/a1c1.o")" g_obj:
    has   'a1 read'          "$(aesc refs_a1s.txt --a1-live "$D/a1c2.o")" g_obj:extern:ext_sink
    has   'a1 callee-read'   "$(aesc refs_a1s.txt --a1-live "$D/a1c3.o")" g_obj:extern:ext_sink
    has   'a1 base 4'        "$(aesc refs_a1s.txt "$D/a1c4.o")" g_obj:extern:ext_sink
    lacks 'a1 tail dead'     "$(aesc refs_a1s.txt --a1-live "$D/a1c4.o")" g_obj:
    has   'a1 tail read'     "$(aesc refs_a1s.txt --a1-live "$D/a1c7.o")" g_obj:extern:ext_sink
    has   'a1 entry'         "$(aesc refs_a1n.txt --a1-live "$D/a1c5.o")" g_obj:return-to-external
    has   'a1 taken'         "$(aesc refs_a1s.txt --a1-live "$D/a1c6.o")" g_obj:extern:ext_sink
    if python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --stack-summaries --a1-live "$D/a1c1.o" >/dev/null 2>&1; then echo "FAIL a1-live without --exact-ret: accepted"
    else echo "ok   a1-live without --exact-ret: refused"; fi
    # review 83 (c_r83.S): a non-zero NULL-page base, an index set, ranged and mixed const-add addends, the bounds check
    q() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --exact-ret --entry-refs "$D/refs_q.txt" \
            --index --gfield g_big:28:4 --gfield g_big:4096:4 "$@" 2>&1 |
          awk '/^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF} /^GWRITE/{print "w@" $6}' | sort -u | xargs; }
    has   'r83 ni base-value'   "$(q --null-index "$D/q1.o")" g_obj:store-through-untracked
    lacks 'r83 ni base-small'   "$(q --null-index "$D/q5.o")" g_obj:
    has   'r83 ni index-set'    "$(q --null-index "$D/q2.o")" g_obj:store-through-untracked
    has   'r83 ca ranged'       "$(q --const-add "$D/q3.o")" w@off=E0..28/4
    has   'r83 ca partial'      "$(q --const-add "$D/q4.o")" g_obj:store-through-untracked
    has   'r83 ca zero-or-X'    "$(q --const-add "$D/q6.o")" g_obj:store-through-untracked
    has   'r83 ca lui-or-range' "$(q --const-add "$D/q7.o")" g_obj:store-through-untracked
    has   'r83 ca in-bounds'    "$(q --const-add "$D/q8.o")" w@off=4096
    lacks 'r83 ca in-bounds'    "$(q --const-add "$D/q8.o")" g_obj:
    has   'r83 ca out-of-bounds' "$(q --const-add "$D/q9.o")" g_obj:store-through-untracked
    # --su-quiet-frame / --su-copy-bounds (c_qf.S): the wifi_log va_list and the strcpy-of-constants callee
    qf() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi_qf.json" --fnptr --exact-ret --stack-summaries \
             --ext-table ../ext/ext_table.json --entry-refs "$D/refs_qf.txt" "$@" 2>&1 |
           awk '/^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF} /^COPYBOUND/{print "cb:" $2 ":" $4}' | sort -u | xargs; }
    for c in 1 2 3 4 5; do has "qf base $c" "$(qf "$D/qf$c.o")" g_obj:spill-to-escaped-stack; done
    lacks 'qf quiet va_list'     "$(qf --su-quiet-frame "$D/qf1.o")" g_obj:
    has   'qf loud slot'         "$(qf --su-quiet-frame "$D/qf2.o")" g_obj:spill-to-escaped-stack
    has   'qf global store'      "$(qf --su-quiet-frame "$D/qf3.o")" g_obj:spill-to-escaped-stack
    has   'qf reloaded'          "$(qf --su-quiet-frame "$D/qf4.o")" g_obj:spill-to-escaped-stack
    e=$(qf --range-copies --copy-bounds qf_ctl.json --su-copy-bounds "$D/qf5.o")
    lacks 'qf copy bound'        "$e" g_obj:
    has   'qf copy bound'        "$e" cb:pm+0xe:used
    e=$(qf --range-copies --copy-bounds qf_ctl_wrong.json --su-copy-bounds "$D/qf5.o")
    has   'qf copy bound wrong'  "$e" g_obj:spill-to-escaped-stack
    has   'qf copy bound wrong'  "$e" cb:pm+0xa:unused
    # review 83 re-check (c_r83b.S): the bounds check's ends (negative global offset, past an allocation, inside one)
    bq() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 --fnptr --exact-ret \
             --entry-refs "$D/refs_c.txt" --index --null-edges "$@" 2>&1 | awk '/^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF}' | sort -u | xargs; }
    has   'r83b G negative'     "$(bq --const-add "$D/b1.o")" g_obj:store-through-untracked
    has   'r83b T past alloc'   "$(bq --const-add "$D/b2.o")" g_obj:store-through-untracked
    lacks 'r83b T in alloc'     "$(bq --const-add "$D/b3.o")" g_obj:
    # review 86 (c_r86.S)
    x86() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi_qf.json" --fnptr --exact-ret --stack-summaries \
              --ext-table ../ext/ext_table.json --entry-refs "$D/refs86.txt" "$@" 2>&1 |
            awk '/^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF} /^COPYBOUND/{print "cb:" $2 ":" $4}' | sort -u | xargs; }
    has   'r86 a1 indirect cascade base' "$(x86 "$D/x1.o")" g_obj:extern-untabled:ext_sink
    has   'r86 a1 indirect cascade'      "$(x86 --a1-live "$D/x1.o")" g_obj:extern-untabled:ext_sink
    has   'r86 a1 chain'          "$(x86 --a1-live "$D/x2.o")" g_obj:extern-untabled:ext_sink
    has   'r86 qf unknown-offset' "$(x86 --su-quiet-frame "$D/x3.o")" g_obj:spill-to-escaped-stack
    has   'r86 cb other fn'       "$(x86 --range-copies --copy-bounds qf_ctl.json --su-copy-bounds "$D/x4.o")" g_obj:spill-to-escaped-stack
    # --event-types (c_evtype.S): a pointer-free event payload read from the frame does not escape its contents
    evt() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi_ev.json" --fnptr --exact-ret --stack-summaries \
              --osi-event-copy --index --entry-refs "$D/refs_qf.txt" "$@" 2>&1 | awk '/^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF}' | sort -u | xargs; }
    for c in 1 2 3 4; do has "evt base $c" "$(evt "$D/ev$c.o")" g_obj:stack-read:wep; done
    lacks 'evt typed'        "$(evt --event-types evt_ctl.json "$D/ev1.o")" g_obj:
    has   'evt other id'     "$(evt --event-types evt_ctl.json "$D/ev2.o")" g_obj:stack-read:wep
    has   'evt too large'    "$(evt --event-types evt_ctl.json "$D/ev3.o")" g_obj:stack-read:wep
    has   'evt unknown id'   "$(evt --event-types evt_ctl.json "$D/ev4.o")" g_obj:stack-read:wep
    has   'evt frame addr'   "$(evt --event-types evt_ctl.json "$D/ev5.o")" g_obj2:spill-to-escaped-stack
    # review 92: a non-wrapper callee with the same body, and a file whose data_arg is not the payload register
    has   'evt not the wrapper' "$(evt --event-types evt_ctl.json "$D/ev6.o")" g_obj:stack-read:wep2
    has   'evt data_arg'     "$(evt --event-types evt_ctl_d2.json "$D/ev1.o")" g_obj:stack-read:wep
    # --bl-arith-clears (c_blarith.S): a loaded halfword plus a constant is not a copy of memory bytes
    bla() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --alloc node=372:1008 "$@" 2>&1 |
              awk '/^ESC-TYPE/{print $2 ":" $NF}' | sort -u | xargs; }
    for c in 1 2 3 4; do has "blarith base $c" "$(bla "$D/bl$c.o")" node:bytecopy-to-untracked; done
    lacks 'blarith increment'  "$(bla --bl-arith-clears "$D/bl1.o")" node:
    has   'blarith plain copy' "$(bla --bl-arith-clears "$D/bl2.o")" node:bytecopy-to-untracked
    has   'blarith move'       "$(bla --bl-arith-clears "$D/bl3.o")" node:bytecopy-to-untracked
    has   'blarith source kept' "$(bla --bl-arith-clears "$D/bl4.o")" node:bytecopy-to-untracked
    # review 95 (c_r95.S): half a pointer copied after an addi on the other half, a byte-copy loop with addi on the
    # pointer registers, a join of the tagged and the added value: each still escapes; CASE 2 (addi 1; addi -1, a
    # net-identity chain) is the rule's documented limit: no escape with the option
    for c in 1 3 4; do has "blarith r95 $c" "$(bla --bl-arith-clears "$D/r95_$c.o")" node:bytecopy-to-untracked; done
    lacks 'blarith r95 2 (documented limit)' "$(bla --bl-arith-clears "$D/r95_2.o")" node:
    # --queue-items (c_queue.S): a reviewed queue send copies the item's bytes and keeps nothing
    que() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi_qu.json" --fnptr --exact-ret --stack-summaries \
              --entry-refs "$D/refs_qu.txt" "$@" 2>&1 | awk '/^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF} /^QUEUEITEMS/{print "q:" $2 ":" $4}' | sort -u | xargs; }
    for c in 1 2 3; do has "queue base $c" "$(que "$D/qu$c.o")" g_out:stack-escape; done
    e=$(que --queue-items queue_ctl.json "$D/qu1.o")
    has   'queue item'       "$e" g_in:osi-queue-copy:_queue_send_from_isr
    lacks 'queue item'       "$e" g_out:
    has   'queue item'       "$e" q:qpost+0x32:used
    e=$(que --queue-items queue_ctl.json "$D/qu2.o")
    has   'queue to-front'   "$e" g_in:osi-queue-copy:_queue_send_to_front
    lacks 'queue to-front'   "$e" g_out:
    has   'queue 16 bytes'   "$(que --queue-items queue_ctl16.json "$D/qu1.o")" g_out:osi-queue-copy:_queue_send_from_isr
    e=$(que --queue-items queue_ctl_wrong.json "$D/qu1.o")
    has   'queue wrong site' "$e" g_out:stack-escape
    has   'queue wrong site' "$e" q:qpost+0x30:unused
    has   'queue not a send' "$(que --queue-items queue_ctl.json "$D/qu3.o")" g_out:stack-escape
    # review 100: a frame address inside the item, the caller's frame as the queued parameter (spilled, or the item
    # itself), an item at an unknown own-frame offset, a pointer in the out slot (conditional write: kept)
    qm() { PTSTO_DEBUG=esctype python3 "$PT/ptsto.py" --osi-arity "$D/osi_qu.json" --fnptr --exact-ret --stack-summaries \
             --entry-refs "$D/refs_qm.txt" --queue-items queue_more.json "$@" 2>&1 | awk '/^G-ESC/{n=$2; sub(/.*\.bss\./, "", n); print n ":" $NF}' | sort -u | xargs; }
    has   'queue frame in item'   "$(qm "$D/qfr.o")" g_out:stack-escape
    has   'queue param spilled'   "$(qm "$D/qpa.o")" g_m:stack-escape
    has   'queue param is item'   "$(qm "$D/qpa3.o")" g_m:stack-read:qpost3
    has   'queue unknown offset'  "$(qm "$D/qmo1.o")" g_m:stack-escape
    has   'queue out slot kept'   "$(qm "$D/qmo2.o")" g_obj:extern:ext_sink
    has   'queue frame in item 2' "$(qm "$D/qmo3.o")" g_m:stack-escape
    # the schema refuses a read-bytes entry without a bound
    echo '{"schema": "ret-uses/1", "functions": {"getie": {"use": "read-bytes"}}}' > "$D/nomax.json"
    if python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --exact-ret --entry-refs "$D/refs.txt" --ret-uses "$D/nomax.json" \
         "$D/r1.o" >/dev/null 2>&1; then echo "FAIL no-max: accepted"
    else echo "ok   no-max: refused"; fi
    # read-bytes without --exact-ret is refused (a1 would join a0 under the claim)
    if python3 "$PT/ptsto.py" --osi-arity "$D/osi.json" --fnptr --entry-refs "$D/refs.txt" --ret-uses retm_ctl.json \
         "$D/r1.o" >/dev/null 2>&1; then echo "FAIL no-exact-ret: accepted"
    else echo "ok   no-exact-ret: refused"; fi
}
out=$(checks ..); echo "$out"; [[ $out == *FAIL* ]] && fail=1
echo "checks: $(grep -c '^ok' <<<"$out") ok, $(grep -c '^FAIL' <<<"$out") failed"
mutant() {   # $1 name, $2 python expression applied to ptsto.py's text s ('-': none); optional $3 FILE $4 expression for it
    local M; M=$(mktemp -d); cp ../*.py "$M/"; mkdir -p "$M/node"; cp ../node/*.py "$M/node/" 2>/dev/null
    local name=$1; shift; set -- ptsto.py "$@"
    while [[ $# -ge 2 ]]; do
        if [[ $2 != - ]]; then
            python3 - "$M/$1" "$2" <<'PY' || { echo "FAIL mutant $name: did not apply ($1)"; rm -rf "$M"; return 1; }
import sys
p, e = sys.argv[1], sys.argv[2]; s = open(p).read(); t = eval(e)
assert t != s, 'no change'; open(p, 'w').write(t)
PY
        fi
        shift 2
    done
    set -- "$name"
    local n; n=$(checks "$M" | grep -c '^FAIL'); rm -rf "$M"
    if [[ $n -gt 0 ]]; then echo "ok   mutant $1: $n check(s) fail"; else echo "FAIL mutant $1: every check passes"; return 1; fi
}
mutant retread-ptr-escapes  "s.replace(\"esc_add(c | SMEAR[('T', b)], why)\", 'esc_add(frozenset({x}), why)')" || fail=1
mutant retread-no-content   "s.replace('ret_read(val, RETREAD[f.name])', 'pass')" || fail=1
mutant retread-fnaddr-kept  "s.replace('f.name in RETREAD and f.name not in FNADDR: ret_read', 'f.name in RETREAD: ret_read')" || fail=1
mutant retread-short-range  "s.replace(\"x[2] - 3 <= o < x[2] + n]) if FM[b]\", \"x[2] - 3 <= o < x[2] + n - 1]) if FM[b]\")" || fail=1
mutant retread-no-low-overlap "s.replace(\"x[2] - 3 <= o < x[2] + n]) if FM[b]\", \"x[2] <= o < x[2] + n]) if FM[b]\")" || fail=1
mutant retread-no-smear-T   "s.replace(\"esc_add(c | SMEAR[('T', b)], why)\", 'esc_add(c, why)')" || fail=1
mutant retread-G-no-content "s.replace(\"esc_add(c | SMEAR[('G', x[1])], why)\", 'pass')" || fail=1
mutant retread-G-ptr-escapes "s.replace(\"esc_add(c | SMEAR[('G', x[1])], why)\", 'esc_add(frozenset({x}), why)')" || fail=1
mutant retread-sub-narrow   "s.replace(\"else: dep(('FM', b)); c = frozenset().union(*FM[b].values()) if FM[b] else frozenset()\", 'else: c = fm_union(x[1])')" || fail=1
mutant retread-low-overlap  "s.replace(\"x[2] - 3 <= o < x[2] + n]) if FM[b]\", \"x[2] - 4 <= o < x[2] + n]) if FM[b]\")" || fail=1
mutant retread-a1-covered   "s.replace(\"(f.name in RETNULL and f.name not in FNADDR)): esc_add(val1, 'return-to-external')\", \"(f.name in RETNULL and f.name not in FNADDR) or f.name in RETREAD): esc_add(val1, 'return-to-external')\")" || fail=1
mutant retread-no-exact-ret "s.replace(\"if RETREAD and not (A.fnptr and A.exact_ret):\", \"if False:\")" || fail=1
mutant retread-no-max-check "s.replace(\"assert isinstance(e_.get('max'), int) and 0 < e_['max'] <= 4096, ('ret-uses read-bytes max', n_)\", \"e_.setdefault('max', 4096)\")" || fail=1
mutant null-edge-swapped    "s.replace(\"((mn == 'beqz' and t == int(o[-1], 16) and t != nxt[a]) or (mn == 'bnez' and t == nxt[a] and t != int(o[-1], 16))): st_ = nsz\", \"((mn == 'bnez' and t == int(o[-1], 16) and t != nxt[a]) or (mn == 'beqz' and t == nxt[a] and t != int(o[-1], 16))): st_ = nsz\")" || fail=1
mutant null-edge-off        "s.replace('if A.null_edges and mn in', 'if False and mn in')" || fail=1
# (Dropping the < 0x1000 guard is an equivalent mutant: an R base past the page is untracked at its use, like X;
# the guard only keeps the rule's scope to the A-NULL page. Not listed.)
mutant null-index-x-as-null "s.replace('y_ = sc(y)\n', 'y_ = sc(y) or (\\'R\\', 0, 0, 1)\n').replace('elif A.null_index and sc(y) is not None and sc(y)[2] is not None', 'elif A.null_index and (sc(y) or (\\'R\\', 0, 0, 1))[2] is not None')" || fail=1
mutant r83-ni-base-ignored  "s.replace('out.add(mkR(y_[1] + r[1], y_[2] + r[2],', 'out.add(mkR(r[1], r[2],').replace('and sc(y)[2] + max(r[2] for r in rs) < 0x1000', 'and max(r[2] for r in rs) < 0x1000')" || fail=1
mutant r83-ca-ranged        "s.replace('elif r is not None and r[1] == r[2]: ds.add(r[1])', 'elif r is not None: ds.add(r[1])')" || fail=1
mutant r83-ca-partial       "s.replace('                        else: ds = None; break\n', '                        else: continue\n')" || fail=1
mutant const-add-unchecked  "s.replace('if ok_: out.add(z); CADD[0] += 1', 'if True: out.add(z); CADD[0] += 1')" || fail=1
mutant null-index-off       "s.replace('elif A.null_index and sc(y) is not None', 'elif False and sc(y) is not None')" || fail=1
mutant const-add-unsigned   "s.replace('d = d - (1 << 32) if d >= (1 << 31) else d', 'd = d')" || fail=1
mutant const-add-no-shift   "s.replace('for z in shift(frozenset({y}), d):', 'for z in shift(frozenset({y}), 0):')" || fail=1
mutant const-add-off        "s.replace('            if A.const_add:\n', '            if False:\n')" || fail=1
mutant a1-bind-always       "s.replace('dead_in = {r for r in ARGS if r not in SU.USE[id(g)] and not (r in SU.PASS[id(g)] and r in lo_)}', 'dead_in = set()')" || fail=1
mutant a1-no-pass           "s.replace(' and not (r in SU.PASS[id(g)] and r in lo_)}', '}')" || fail=1
mutant a1-site-always-dead  "s.replace('if not SU.live_after(f, a)[1]: R[\\'a1\\'] = frozenset({X})', 'R[\\'a1\\'] = frozenset({X})')" || fail=1
mutant a1-tail-dead         "s.replace(\"if tail_: lo_ = {'a0'} | ({'a1'} if SU.A1 is None or SU.A1.get(id(f), True) else set())\", \"if tail_: lo_ = {'a0'}\")" || fail=1
mutant a1-entry-unforced    "s.replace('(id(f) in entry_ext and f.name not in ENTRY_VOID) or id(f) in taken', 'id(f) in taken')" || fail=1
mutant a1-taken-unforced    "s.replace('(id(f) in entry_ext and f.name not in ENTRY_VOID) or id(f) in taken', '(id(f) in entry_ext and f.name not in ENTRY_VOID)')" stackuse.py "s.replace('if s.A1 is not None and not s.A1.get(id(g), True): s.A1[id(g)] = True', 'if False:')" || fail=1
mutant a1-tail-a1-not-propagated - stackuse.py "s.replace('(s.A1.get(id(c), True) if tail else', '(False if tail else')" || fail=1
mutant qf-any-slot-quiet    - stackuse.py "s.replace('and not (ctx.quiet_frame and r_[2] <= OSI_QUIET)', 'and not ctx.quiet_frame')" || fail=1
mutant qf-any-store         - stackuse.py "s.replace(\"and mn == 'sw' and sps and not others and all(x[1] is not None for x in sps))\", \"and mn == 'sw')\")" || fail=1
mutant cb-any-site          - stackuse.py "s.replace('if ln is None and at is not None and at in ctx.copy_bounds: ln = ctx.copy_bounds[at]', 'if ln is None and ctx.copy_bounds: ln = next(iter(ctx.copy_bounds.values()))')" || fail=1
mutant r83b-G-neg-ok        "s.replace('(z[0] == \\'G\\' and z[1] in GSIZE and 0 <= z[2] <= GSIZE[z[1]])', '(z[0] == \\'G\\' and z[1] in GSIZE and z[2] <= GSIZE[z[1]])')" || fail=1
mutant r83b-T-no-upper      "s.replace('TSIZE.get(z[1]) is not None and 0 <= z[2] <= TSIZE[z[1]]', '0 <= z[2]')" || fail=1
mutant r83b-G-no-upper      "s.replace('0 <= z[2] <= GSIZE[z[1]])', '0 <= z[2])')" || fail=1
mutant r86-a1-fix-no-rerun   - stackuse.py "s.replace('            work = [s.byid[gid] for gid in grow]\n            s._run(work)', '            work = [s.byid[gid] for gid in grow]')" || fail=1
mutant r86-qf-unknown-offset - stackuse.py "s.replace(\"and mn == 'sw' and sps and not others and all(x[1] is not None for x in sps))\", \"and mn == 'sw' and sps and not others)\")" || fail=1
mutant r86-cb-addr-only     - stackuse.py "s.replace('if ln is None and at is not None and at in ctx.copy_bounds: ln = ctx.copy_bounds[at]', 'if ln is None and at is not None and any(k_[1] == at[1] for k_ in ctx.copy_bounds): ln = next(v_ for k_, v_ in ctx.copy_bounds.items() if k_[1] == at[1])')" || fail=1
mutant evt-any-id           "s.replace(\"and str(y[1]) in EVT['ids'] for y in ids_)\", 'for y in ids_)')" || fail=1
mutant evt-no-size          "s.replace(\"and all(y[2] is not None and y[2] <= min(EVT['ids'][str(z[1])]['size'] for z in ids_) for y in szs_)\", '')" || fail=1
mutant evt-no-addr-check    "s.replace('for k, gn in rk + tk:', 'for k, gn in rk:')" || fail=1
mutant m92-any-wrapper      "s.replace(\"target_fns[0].name == EVT['wrapper']\", 'True')" || fail=1
mutant m92-data-any-arg     "s.replace('rd_ = treads if i_ == evt_ else reads', 'rd_ = treads if evt_ is not None else reads')" || fail=1
mutant blarith-off          "s.replace('if A.bl_arith_clears and int(o[2]) % 256 != 0:', 'if False:')" || fail=1
mutant blarith-source-cleared "s.replace(\"                    setr(o[0], r_); succ = [nxt[a]]\", \"                    setr(o[0], r_); succ = [nxt[a]]\\n                    if A.bl_arith_clears and int(o[2]) != 0: setr(o[1], frozenset(x for x in v(o[1]) if not (isinstance(x, tuple) and x[0] == 'BL')) or frozenset({X}))\")" || fail=1
mutant r100-su-queue-no-retain - stackuse.py "s.replace(\"for i in params(S[k_]): retain(i, 'queued at ' + site)\", \"pass\")" || fail=1
mutant r100-su-queue-no-leak-unknown - stackuse.py "s.replace(\"elif x[0] == 'SP': leak[0] = leak[0] or ('own-frame-osi at ' + site)\\n                            access\", \"elif False: pass\\n                            access\")" || fail=1
mutant r100-pt-out-as-scalar "s.replace(\"for k_ in range(x[1] - 3, x[1] + 4): M[k_] = join(M.get(k_, frozenset({X})), frozenset({X}))\", \"for k_ in range(x[1] - 3, x[1] + 4): M[k_] = frozenset({X})\")" || fail=1
mutant queue-frame-in-item-off "s.replace(\"if any(isinstance(y, tuple) and y[0] == 'S' for k_ in qk2_ for y in M[k_]):\", 'if False:')" || fail=1
mutant queue-off            "s.replace('qmode = QITEMS is not None and qk_ in QITEMS', 'qmode = False and qk_ in QITEMS')" || fail=1
mutant queue-size-ignored   "s.replace('x[1] - 3 <= k < x[1] + qn_]', 'x[1] - 3 <= k < x[1] + 4096]')" || fail=1
mutant queue-any-slot       "s.replace('and names <= QSEND and chan is None', 'and chan is None')" || fail=1
exit $fail
