#!/bin/bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# n80-proofs2 context step 3 (CPython, large-memory host): step 2 plus registration tables (dispatch-c3-s3.json), --osi-tail, fixed OS-adapter table (195fa0f7)
export PATH=$HOME/.espressif/tools/riscv32-esp-elf/esp-15.2.0_20251204/riscv32-esp-elf/bin:$PATH
cd ~/scratch/n80-proofs2-pt
n=$1; shift
O=pt-channels/objs
OBJS=$(ls $O/libnet80211/*.o $O/libpp/*.o $O/libmesh/*.o)
ulimit -v 110000000
export PTSTO_JCACHE=50000
export PTSTO_CTX_DIAG=hostap_input,cnx_node_join,ieee80211_hostap_attach,wifi_softap_start,wifi_softap_set_config,ieee80211_hostapd_beacon_txcb,pm_stop,sta_rx_eapol,sta_input,wifi_connect_process,ieee80211_crypto_encap,pp_process_hmac_waiting_txq,ieee80211_send_beacon,ieee80211_hostap_send_beacon_process,esp_mesh_pm_tbtt_timeout_process,pm_mesh_set_next_tbtt,pm_tbtt_process,ieee80211_ioctl_process,wifi_set_config_process,_do_wifi_start,esp_wifi_set_ap_key_internal
/usr/bin/time -v nice -n 10 python3 s3/ptsto.py --osi-tail --dispatch s3/dispatch-c3-s3.json --ctx-guard ieee80211_ioctl+0x1d4=task:ppTask --rom-elf s1/esp32c3_rev3_rom.elf --rom-bound s1/rom_bound_wifi.txt --rom-init --osi-arity s3/osi-fixed.json --ext-table n80-proofs2-pt/ext_table.json --alloc node=372:1008 --alloc vap=372:580 --channels --entry-list s1/entries-c3-npm2.txt --rom-data-ld n80-proofs2-pt/esp32c3.rom.ld --rom-data-ld n80-proofs2-pt/esp32c3.rom.eco3.ld --rom-data-ld n80-proofs2-pt/esp32c3.rom.eco7.ld --alloc ipc=372:24 --auto-alloc --exact-ret --zero-init --copy-exact --merge-writes --contexts-out $n.ctx.json --slots-out $n.slots.json "$@" $OBJS > out.$n.txt 2> err.$n.txt
echo done $? >> err.$n.txt
