#!/bin/bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# n80-proofs2: pt-channels ptsto.py (claude/pt-channels af299e1b) over libnet80211 + libpp + libmesh members,
# the pt-channels npD options, plus the slot and context tables. CPython (no pypy on this host).
export PATH=$HOME/.espressif/tools/riscv32-esp-elf/esp-15.2.0_20251204/riscv32-esp-elf/bin:$PATH
cd ~/scratch/n80-proofs2-pt
n=$1; shift
O=pt-channels/objs
OBJS=$(ls $O/libnet80211/*.o $O/libpp/*.o $O/libmesh/*.o)
ulimit -v 40000000
/usr/bin/time -v nice -n 10 python3 n80-proofs2-pt/ptsto.py --osi-arity n80-proofs2-pt/osi.json --ext-table n80-proofs2-pt/ext_table.json --alloc node=372:1008 --alloc vap=372:580 --channels --entry-list n80-proofs2-pt/entries-npm.txt --rom-data-ld n80-proofs2-pt/esp32c3.rom.ld --rom-data-ld n80-proofs2-pt/esp32c3.rom.eco3.ld --rom-data-ld n80-proofs2-pt/esp32c3.rom.eco7.ld --alloc ipc=372:24 --auto-alloc --exact-ret --zero-init --copy-exact --merge-writes --contexts-out $n.ctx.json --slots-out $n.slots.json "$@" $OBJS > out.$n.txt 2> err.$n.txt
echo done $? >> err.$n.txt
