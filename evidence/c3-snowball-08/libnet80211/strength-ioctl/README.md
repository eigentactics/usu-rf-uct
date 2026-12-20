<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211 strength: ioctl, api, sta and supplicant members (fan-out lane strength-ioctl)

Scope: the 22 libnet80211 ledger entries with `evidence_strength: partial` in `ieee80211_ioctl.o`
(13), `ieee80211_api.o` (2), `ieee80211_sta.o` (4) and `ieee80211_supplicant.o` (3). Archive sha256
`ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`.

The ledger is unchanged. Promotion waits for the independent review of the proofs below, and for
the per-arm domain check (see "Before promotion").

## Census

All 22 bodies grade `accepted` at origin/main `bd890504`. Together they have 45 one-way sites, the
same set as `oracle/rv32/verify.py`'s exemption entries for them. Per site:
[`census.json`](census.json).

| Class | Sites | Bodies |
|---|---|---|
| proof written (for review) | 5 | wifi_set_channel_process 0x94, wifi_set_protocol_process 0xa0, wifi_station_set_config_local_2.constprop.0 0x34, wifi_scan_start_process 0x8a, sta_input 0x49c |
| held (private); see coordinator | 11 | esp_wifi_scan_sort_ap_records 0x164, 0x178; wifi_send_mgmt_frame 0x1c, 0x48; ieee80211_sta_new_state 0x240, 0x40e; sta_input 0x5c; sta_recv_assoc 0x22, 0x2a; sta_rx_eapol 0x14c; esp_wifi_wpa_ptk_init_done_internal 0xe |
| held: proof drafted, pending a coordinator ruling | 6 | wifi_send_mgmt_frame 0x128, 0x1a0, 0x272, 0x288, 0x2ca; wifi_softap_set_config 0x79e |
| open: case needs a re-entrant log-hook fixture | 7 | wifi_connect_process 0xf6, 0xfc, 0x104, 0x26e, 0x274; wifi_softap_set_config 0x586, 0x598 |
| open: proof candidate, not written | 9 | ieee80211_ioctl_process 0xc; wifi_connect_process 0x124; wifi_hw_start 0x1e, 0x54; wifi_hw_stop 0x1a, 0x50; wifi_rf_phy_disable 0x18; wifi_rf_phy_enable 0x1c; ieee80211_set_gtk 0x6 |
| open: case candidate, supplicant-adjacent | 2 | sta_rx_eapol 0x1e2, 0x1e8 |
| needs a ruling | 1 | wifi_get_sta_list_process 0xee |
| open: depends on other lanes' held sites | 1 | wifi_assert 0x0 |
| no in-domain caller (disabled-by-esp-idf, MBO) | 3 | esp_wifi_op_class_supported_internal 0x27a, 0x284, 0x290 |

## Proofs for review

- [PROOF-dead-branches.md](PROOF-dead-branches.md): wifi_set_channel_process 0x94,
  wifi_set_protocol_process 0xa0 and sta_input 0x49c. Each compare tests a register whose value
  earlier tests on every path already fix. The proof uses register dataflow only.
- [PROOF-strnlen-bound.md](PROOF-strnlen-bound.md): wifi_station_set_config_local_2 0x34,
  `strnlen(s, 32) > 32`. strnlen binds to the mask-ROM routine (identical in rev0/rev3/rev101),
  which returns at most its bound, and s is a heap message address plus 20.
- [PROOF-scan-msg-arg.md](PROOF-scan-msg-arg.md): wifi_scan_start_process 0x8a. The handler's
  argument is always the non-NULL, dereferenced ioctl message, so message + 20 is never 0.

None of the five relies on message contents, callbacks, task priorities or configuration. No
`tools/infeasible_sites.json` entry is added until the review approves them.

[`reachdef.py`](reachdef.py) prints reaching definitions and predecessors for one site from an
objdump listing. The dead-branch proofs quote its output.

## Before promotion (open)

1. **Independent review** of the five proofs.
2. **Per-arm domain check** (coordinator item 2026-12-18: every counted arm must be reached by at
   least one in-domain case). It has not been done for the four bodies the proofs would complete.
   A first look at wifi_set_protocol_process found two counted arms reached only by fixture cases
   whose message values look out of domain:
   - 0x22's taken arm: case 1, protocol code 5. The public wrappers encode codes 0..4.
   - 0x14's taken arm: case 0, protocol code 0. The wrappers produce 0 only when the stored band
     mode is not 2.4 GHz-only, and esp_wifi_set_band_mode accepts only that mode here. The band mode
     loaded from NVS has not been checked yet.

   Each of these needs a proof or an in-domain case, or the body stays partial. The other three
   bodies (wifi_set_channel_process, wifi_scan_start_process, wifi_station_set_config_local_2) have
   not been audited yet.
3. sta_input stays partial in any case, because 0x5c is held.

So no body moves to strong in this handover. The proofs remove 5 of the 45 sites once approved.

## Commands

```sh
# grade with per-case edges (rv32-capacity; needs the generated calleeargs tables, oracle/README.md)
python3 -B tools/regress.py --keys KEYS.txt --case-edges local/regress/edges --receipts local/regress/rc
# listings for the proofs (not committed)
A=~/esp/esp-idf/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-ar x "$A" ieee80211_ioctl.o ieee80211_api.o ieee80211_sta.o ieee80211_supplicant.o
riscv32-esp-elf-objdump -d --disassemble=NAME MEMBER.o > NAME.txt
python3 -B evidence/c3-snowball-08/libnet80211/strength-ioctl/reachdef.py NAME.txt REG SITE
```

Regrading the 22 bodies takes about 2 s with `-j 22` on a 24-core build host. No board time was used.
