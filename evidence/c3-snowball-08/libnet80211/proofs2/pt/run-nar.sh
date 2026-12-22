#!/bin/bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# n80-proofs2: npD2 options with a narrowed entry list (entries.py --target esp32c3). usage: gonar.sh NAME ENTRIES LIB...
export PATH=$HOME/.espressif/tools/riscv32-esp-elf/esp-15.2.0_20251204/riscv32-esp-elf/bin:$PATH
cd ~/scratch/n80-proofs2-pt
n=$1; e=$2; shift 2
O=~/scratch/pt-channels/objs
OBJS=$(for l in "$@"; do ls $O/$l/*.o; done)
ulimit -v 28500000
export PTSTO_JCACHE=50000
/usr/bin/time -v nice -n 10 ~/scratch/pt-channels/pypy fixed/ptsto.py --osi-arity osi.json --ext-table fixed/ext_table.json --alloc node=372:1008 --alloc vap=372:580 --channels --entry-list $e --rom-data-ld esp32c3.rom.ld --rom-data-ld esp32c3.rom.eco3.ld --rom-data-ld esp32c3.rom.eco7.ld --alloc ipc=372:24 --auto-alloc --exact-ret --zero-init --copy-exact --merge-writes --contexts-out $n.ctx.json --slots-out $n.slots.json $OBJS > out.$n.txt 2> err.$n.txt
echo done $? >> err.$n.txt
