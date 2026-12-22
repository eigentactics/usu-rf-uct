#!/bin/bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# run D options (libnet80211 + libpp) with the fixed ptsto.py (n80-proofs2 d92d3211: convergence + memory fixes), plus slot and context tables
export PATH=$HOME/.espressif/tools/riscv32-esp-elf/esp-15.2.0_20251204/riscv32-esp-elf/bin:$PATH
cd ~/scratch/n80-proofs2-pt
O=~/scratch/pt-channels/objs
OBJS=$(ls $O/libnet80211/*.o $O/libpp/*.o)
ulimit -v 28500000
export PTSTO_JCACHE=50000
/usr/bin/time -v nice -n 10 ~/scratch/pt-channels/pypy fixed/ptsto.py --osi-arity osi.json --ext-table fixed/ext_table.json --alloc node=372:1008 --alloc vap=372:580 --channels --entry-list ~/scratch/pt-channels/entries-np.txt --rom-data-ld esp32c3.rom.ld --rom-data-ld esp32c3.rom.eco3.ld --rom-data-ld esp32c3.rom.eco7.ld --alloc ipc=372:24 --auto-alloc --exact-ret --zero-init --copy-exact --merge-writes --contexts-out npD2.ctx.json --slots-out npD2.slots.json $OBJS > out.npD2.txt 2> err.npD2.txt
echo done $? >> err.npD2.txt
