<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211 strength: ioctl, api, sta and supplicant members (fan-out lane strength-ioctl)

Scope: the 22 libnet80211 ledger entries with `evidence_strength: partial` at origin/main
`bd890504`, in four members:
- `ieee80211_ioctl.o` (13)
- `ieee80211_api.o` (2)
- `ieee80211_sta.o` (4)
- `ieee80211_supplicant.o` (3)

Archive sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`.

## Status

- **Batch 1 (claude/n80-s-ioctl).** Census of 45 one-way sites, and five proofs. Infeasible review 51
  approved all five; two needed text changes, which are applied here.
- **Batch 2 (claude/n80-s-ioctl2).**
  - The five review-51 sites are now in `tools/infeasible_sites.json`.
  - The per-arm domain check is done for the four bodies those proofs complete. See
    [DOMAIN-NOTES.md](DOMAIN-NOTES.md).
  - Four counted arms are reached only by out-of-domain fixture cases. They are proved infeasible in
    [PROOF-domain-arms.md](PROOF-domain-arms.md), which is for review. Until it is approved, three
    bodies keep a `strength_hold`.
  - One arm got a new in-domain case: wifi_station_set_config_local_2 0x44c→0x44e.
  - Seven more one-way sites have proofs for review:
    [PROOF-msg-reread.md](PROOF-msg-reread.md) and [PROOF-sta-list-max-conn.md](PROOF-sta-list-max-conn.md).

**Ledger effect of batch 2:**
- wifi_scan_start_process: partial → strong (0x8a reviewed; all counted arms in domain).
- wifi_set_channel_process, wifi_set_protocol_process and wifi_station_set_config_local_2.constprop.0
  stay partial, each with a `strength_hold` that names the pending PROOF-domain-arms.md section.
- sta_input stays partial, because 0x5c is held.

## Census

Per site: [`census.json`](census.json).

| Class | Sites |
|---|---|
| Reviewed infeasible (review 51) | wifi_set_channel_process 0x94, wifi_set_protocol_process 0xa0, wifi_station_set_config_local_2.constprop.0 0x34, wifi_scan_start_process 0x8a, sta_input 0x49c |
| Proof for review | wifi_send_mgmt_frame 0x128, 0x1a0, 0x272, 0x288, 0x2ca; wifi_softap_set_config 0x79e; wifi_get_sta_list_process 0xee |
| Held (private); see coordinator | esp_wifi_scan_sort_ap_records 0x164, 0x178; wifi_send_mgmt_frame 0x1c, 0x48; ieee80211_sta_new_state 0x240, 0x40e; sta_input 0x5c; sta_recv_assoc 0x22, 0x2a; sta_rx_eapol 0x14c; esp_wifi_wpa_ptk_init_done_internal 0xe |
| Open; see coordinator | ieee80211_ioctl_process 0xc |
| Open: case needs a re-entrant log-hook fixture | wifi_connect_process 0xf6, 0xfc, 0x104, 0x26e, 0x274; wifi_softap_set_config 0x586, 0x598; sta_rx_eapol 0x1e2, 0x1e8 |
| Open: proof candidate, not written | wifi_connect_process 0x124; wifi_hw_start 0x1e, 0x54; wifi_hw_stop 0x1a, 0x50; wifi_rf_phy_disable 0x18; wifi_rf_phy_enable 0x1c; ieee80211_set_gtk 0x6 |
| Open: depends on other lanes' held libpp sites | wifi_assert 0x0 |
| No in-domain caller (disabled-by-esp-idf, MBO) | esp_wifi_op_class_supported_internal 0x27a, 0x284, 0x290 |

The sta_rx_eapol 0x1e2 and 0x1e8 sites are not frame-driven. 0x1c8 re-reads the connection authmode
(`g_ic+509`) that 0x108 and 0x116 already tested; `.L51` is reached only when that value is outside
{4, 10, 13}. So the other arm needs the byte to change across the wifi_log at 0x1c0, and ordinary
EAPOL frames cannot reach it.

## Proofs

| File | Sites | Status |
|---|---|---|
| [PROOF-dead-branches.md](PROOF-dead-branches.md) | set_channel 0x94, set_protocol 0xa0, sta_input 0x49c | approved, review 51 |
| [PROOF-strnlen-bound.md](PROOF-strnlen-bound.md) | set_config_local_2 0x34 | approved with text changes (applied), review 51 |
| [PROOF-scan-msg-arg.md](PROOF-scan-msg-arg.md) | scan_start 0x8a; also the signal-6 dispatcher census used by the others | approved with text changes (applied), review 51 |
| [PROOF-msg-reread.md](PROOF-msg-reread.md) | send_mgmt_frame 0x128, 0x1a0, 0x272, 0x288, 0x2ca; softap_set_config 0x79e | for review |
| [PROOF-sta-list-max-conn.md](PROOF-sta-list-max-conn.md) | get_sta_list 0xee | for review |
| [PROOF-domain-arms.md](PROOF-domain-arms.md) | counted arms set_protocol 0x14, 0x22; set_channel 0x170; set_config_local_2 0x1ca | for review |

[`reachdef.py`](reachdef.py) prints reaching definitions, predecessors and forward reachability
for one body's objdump listing (`--exit OFF` marks an indirect tail call or cuts an edge). The
proofs quote its output.

## Commands

```sh
# grade with per-case edges (rv32-capacity; needs the generated calleeargs tables, oracle/README.md)
python3 -B tools/regress.py --keys KEYS.txt --case-edges local/regress/edges --report local/regress/r.json
python3 -B tools/ledger_sync.py local/regress/r.json --without-evidence [--apply]
# listings for the proofs (not committed)
A=~/esp/esp-idf/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-ar x "$A" ieee80211_ioctl.o ieee80211_api.o ieee80211_sta.o ieee80211_nvs.o ieee80211_hostap.o wl_chm.o
riscv32-esp-elf-objdump -d --disassemble=NAME MEMBER.o > NAME.txt
python3 -B evidence/c3-snowball-08/libnet80211/strength-ioctl/reachdef.py NAME.txt REG SITE
python3 -B evidence/c3-snowball-08/libnet80211/strength-ioctl/reachdef.py NAME.txt --forward FROM TARGET... [--exit OFF]
```

"Arms reached only by out-of-domain cases" means: for each site with both outcomes recorded in the
`--case-edges` output, the outcome whose set of reaching case indices lies within the body's
out-of-domain cases (DOMAIN-NOTES.md). Regrading the 22 bodies takes about 2 s with `-j 22` on a
24-core build host. No board time was used.
