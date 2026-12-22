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
- wifi_scan_start_process: partial → strong.

**Batch 3 (claude/n80-s-ioctl3):**
- **Review 57 applied.**
  - wifi_set_protocol_process 0x14 was rejected: case 0 is in domain, because wifi_nvs_cfg_init
    clears the band mode on every init.
  - Approved: 0x22, 0x170 and 0x1ca (counted arms), wifi_send_mgmt_frame ×5, wifi_softap_set_config
    0x79e and wifi_get_sta_list_process 0xee. These are recorded in `tools/infeasible_sites.json`.
    The text changes are applied, citing the 2026-12-20 rulings "API message lifetime UB window"
    and "app races on caller-owned buffers".
- **Signal-6 census.** Reproduced from the coordinator's verification (`sig6/`; ROM slot callers
  re-counted with `romslots2.py`). New proof for review: [PROOF-ioctl-null-msg.md](PROOF-ioctl-null-msg.md)
  (ieee80211_ioctl_process 0xc). The census citations in PROOF-scan-msg-arg.md and in the scan_start
  infeasible_sites entry are corrected.
- **Item 5.**
  - [PROOF-set-gtk.md](PROOF-set-gtk.md) (ieee80211_set_gtk 0x6), for review.
  - The g_ic+581/+582 asserts are analysis debt ([DEBT-gic-state-masks.md](DEBT-gic-state-masks.md)).
  - wifi_connect_process 0x124 is analysis debt (see below).

**Ledger effect of batch 3:**
- **Raised from partial to strong** (holds removed): wifi_set_channel_process,
  wifi_set_protocol_process and wifi_station_set_config_local_2.constprop.0.
- **wifi_get_sta_list_process** stays partial, with a new `strength_hold`. 0xee is approved, but
  three counted arms are reached only by cases not shown in domain (DOMAIN-NOTES.md).
- **wifi_send_mgmt_frame and wifi_softap_set_config** stay partial. Their remaining sites are held
  or open.
- sta_input stays partial (0x5c is held).
- After review 58: ieee80211_ioctl_process and ieee80211_set_gtk partial → strong (their only
  one-way sites, 0xc and 0x6).

**wifi_connect_process 0x124.** The arm needs a negative stored STA SSID length other than −1 (the
0xe4 test excludes −1 and 0). Item 1 (s_wifi_nvs+4, a 36-byte blob) is loaded with no length
validation. On a read failure it is filled from the loader's 0xff buffer, which gives the −1 sentinel
that wifi_station_get_config_local tests. The config setters store strnlen ≤ 32. So the length is
in {−1, 0..32} only if every RAM writer of +4..+7 is one of those. A dataflow census of those writers
did not close: its positive control missed the known `sw a0,4(s0)` in
wifi_station_set_config_local_2, so it is not reliable. This site is recorded as debt.

## Census

Per site: [`census.json`](census.json).

| Class | Sites |
|---|---|
| Reviewed infeasible (review 51) | wifi_set_channel_process 0x94, wifi_set_protocol_process 0xa0, wifi_station_set_config_local_2.constprop.0 0x34, wifi_scan_start_process 0x8a, sta_input 0x49c |
| Reviewed infeasible (review 57) | wifi_send_mgmt_frame 0x128, 0x1a0, 0x272, 0x288, 0x2ca; wifi_softap_set_config 0x79e; wifi_get_sta_list_process 0xee |
| Reviewed infeasible (review 58) | ieee80211_ioctl_process 0xc; ieee80211_set_gtk 0x6 |
| Analysis debt | wifi_hw_start 0x1e, 0x54; wifi_hw_stop 0x1a, 0x50; wifi_rf_phy_disable 0x18; wifi_rf_phy_enable 0x1c; wifi_connect_process 0x124 |
| Held (private); see coordinator | esp_wifi_scan_sort_ap_records 0x164, 0x178; wifi_send_mgmt_frame 0x1c, 0x48; ieee80211_sta_new_state 0x240, 0x40e; sta_input 0x5c; sta_recv_assoc 0x22, 0x2a; sta_rx_eapol 0x14c; esp_wifi_wpa_ptk_init_done_internal 0xe |
| Two-way: re-entrant app log hook cases ([log-reentry](../log-reentry/README.md)) | wifi_softap_set_config 0x586, 0x598 |
| Open: case needs a STA effect for the log-hook fixture (not linked in this image) | wifi_connect_process 0x26e |
| Open: proof candidate; no hook-reaching wifi_log in the window under the default CONFIG_LOG_MAXIMUM_LEVEL ([log-reentry](../log-reentry/README.md)) | wifi_connect_process 0xf6, 0xfc, 0x104, 0x274; sta_rx_eapol 0x1e2, 0x1e8 |
| Open: depends on other lanes' held libpp sites | wifi_assert 0x0 |
| No in-domain caller (disabled-by-esp-idf, MBO) | esp_wifi_op_class_supported_internal 0x27a, 0x284, 0x290 |

The sta_rx_eapol 0x1e2 and 0x1e8 sites are not frame-driven. 0x1c8 re-reads the connection authmode
(`g_ic+509`) that 0x108 and 0x116 already tested; `.L51` is reached only when that value is outside
{4, 10, 13}. So the other arm needs the byte to change across the wifi_log at 0x1c0, and ordinary
EAPOL frames cannot reach it. That wifi_log is at level 5 (VERBOSE), so it never runs the app's log
hook under the default CONFIG_LOG_MAXIMUM_LEVEL (a Kconfig boundary) (2026-12-21, [log-reentry](../log-reentry/README.md)).

## Proofs

| File | Sites | Status |
|---|---|---|
| [PROOF-dead-branches.md](PROOF-dead-branches.md) | set_channel 0x94, set_protocol 0xa0, sta_input 0x49c | approved, review 51 |
| [PROOF-strnlen-bound.md](PROOF-strnlen-bound.md) | set_config_local_2 0x34 | approved with text changes (applied), review 51 |
| [PROOF-scan-msg-arg.md](PROOF-scan-msg-arg.md) | scan_start 0x8a; also the signal-6 dispatcher census used by the others | approved with text changes (applied), review 51 |
| [PROOF-msg-reread.md](PROOF-msg-reread.md) | send_mgmt_frame 0x128, 0x1a0, 0x272, 0x288, 0x2ca; softap_set_config 0x79e | approved (review 57; three with text changes, applied) |
| [PROOF-sta-list-max-conn.md](PROOF-sta-list-max-conn.md) | get_sta_list 0xee | approved with text changes (applied), review 57 |
| [PROOF-domain-arms.md](PROOF-domain-arms.md) | counted arms set_protocol 0x22; set_channel 0x170; set_config_local_2 0x1ca (0x14 rejected, now in domain) | approved (review 57; text changes applied) |
| [PROOF-ioctl-null-msg.md](PROOF-ioctl-null-msg.md) | ioctl_process 0xc | confirmed, review 58 (census additions applied) |
| [PROOF-set-gtk.md](PROOF-set-gtk.md) | set_gtk 0x6 | confirmed, review 58 |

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
