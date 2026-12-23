#!/bin/bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-rompp scoped run: step-2 options (--rom-elf rev3 --rom-bound --rom-init) on a member subset; $1 name, $2 subset glob dirs, rest extra options
export PATH=$HOME/.espressif/tools/riscv32-esp-elf/esp-15.2.0_20251204/riscv32-esp-elf/bin:$PATH
cd ~/scratch/pt-rompp
n=$1; sub=$2; shift 2   # in/: copies of the step-2 inputs (n80-proofs2 s1/ and n80-proofs2-pt/); objs/: pt-channels objs
OBJS=$(for d in $sub; do ls objs/$d/*.o; done)
ulimit -v ${VLIM:-20000000}
echo 1000 > /proc/self/oom_score_adj
export PTSTO_CTX_DIAG=ppTask,ppRecycleRxPkt,ieee80211_ioctl_process,pm_tbtt_process,hostap_input
/usr/bin/time -v nice -n 15 python3 tool/ptsto.py --dispatch in/dispatch-c3.json --ctx-guard ieee80211_ioctl+0x1d4=task:ppTask --rom-elf in/esp32c3_rev3_rom.elf --rom-bound in/rom_bound_wifi.txt --rom-init --osi-arity in/osi.json --ext-table in/ext_table.json --alloc node=372:1008 --alloc vap=372:580 --channels --entry-list in/entries-c3-npm2.txt --rom-data-ld in/esp32c3.rom.ld --rom-data-ld in/esp32c3.rom.eco3.ld --rom-data-ld in/esp32c3.rom.eco7.ld --alloc ipc=372:24 --auto-alloc --exact-ret --zero-init --copy-exact --merge-writes --contexts-out $n.ctx.json --slots-out $n.slots.json "$@" $OBJS > out.$n.txt 2> err.$n.txt
echo done $? >> err.$n.txt
