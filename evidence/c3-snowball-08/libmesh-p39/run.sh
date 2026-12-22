#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# P-39 census: listings of the seven pinned C3 radio archives, then p39flow.py rooted at mesh_nwk_task_main
# (frame 864) with the follow-up type word sp+616 watched. Needs riscv32-esp-elf binutils on PATH and
# IDF_PATH (the archives are checked against tools/c3-radio-archives.sha256). Light: about 35 s, < 1 GB.
#   bash run.sh OUTDIR        -> OUTDIR/census.txt (+ census.json), controls, mutations, pct_n
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd)
OUT=${1:?OUTDIR}; mkdir -p "$OUT/lst"
L=$IDF_PATH/components/esp_wifi/lib/esp32c3
(cd "$IDF_PATH" && grep -E 'lib(mesh|net80211|pp|core|espnow|smartconfig|wapi)\.a' "$ROOT/tools/c3-radio-archives.sha256" | sha256sum -c -)
for a in libmesh libnet80211 libpp libcore libespnow libsmartconfig libwapi; do
    riscv32-esp-elf-objdump -dr --no-show-raw-insn "$L/$a.a" > "$OUT/lst/$a.s"
    riscv32-esp-elf-objdump -r "$L/$a.a" > "$OUT/lst/$a.r"
done
python3 -B "$HERE/p39flow.py" --lst "$OUT/lst" --osi-arity "$HERE/osi_arity.json" \
    --ext-table "$HERE/../libnet80211/pointsto/ext/ext_table.json" --watch 616:4 \
    --osi-write _queue_recv:1:184 --osi-read _queue_send_to_back:1:184 --osi-read _queue_send_to_front:1:184 \
    --summary wifi_mesh_router_bssid_set_progress --summary wifi_mesh_roots_ie_set_progress \
    --summary ieee80211_vnd_mesh_roots_set --summary ieee80211_ioctl --summary ieee80211_ioctl_process \
    --summary mesh_parent_insert_candidate --summary scan_result_print \
    --json "$OUT/census.json" > "$OUT/census.txt"
python3 -B "$HERE/pct_n.py" "$L"/lib{mesh,net80211,pp,core,espnow,smartconfig,wapi}.a
bash "$HERE/controls/controls.sh"
bash "$HERE/controls/mutations.sh" "$OUT/lst"
