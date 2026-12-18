<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 06: libsmartconfig.a

`libsmartconfig.a` has 102 bodies. Before this slice all 102 were `candidate`
(`linked-reach-unshown`), with 66 graded `strong`, 35 `partial` and 1 `unreproduced`. The
archive was `not-pursued` for archive-out: the C was complete, but there was no workload.

| Outcome | Bodies |
|---|---:|
| `whole`, with a reach receipt from a paired archive-out board round (74 coverage, 7 trace) | 81 |
| proposed **no caller in any C3 configuration** (`no-c3-caller`; coordinator-approved) | 16 |
| proposed **unreachable on the C3** (`unreachable-on-c3`; coordinator-approved) | 1 |
| **gap: reachable on the C3, but this rig cannot produce the frames** (`gap-rig`; open debt) | 4 |

libsmartconfig.a is now 81 `whole` and 21 `candidate`, and it is `out` in
`tools/archive-out/archives.json` (method `board`). The 21 are in `dispositions.json`, with the
gate for each. The ledger keeps them as `candidate`; the coordinator decides how to record
dispositions.

Strength: `sc_is_sync_frame` went from `unreproduced` to `partial` (16/24); the cause and the fix
are under "Grades" below. Otherwise, grades are unchanged: 66 `strong`, 36 `partial`.

## Step 1: census and dead code

- `tools/caller_census.py --archive libsmartconfig.a` wrote `census.json`, plus an intra-archive
  call graph from `objdump -dr`.
- **16 bodies have no caller on the C3.** 13 are named by no relocation in any section of any
  pinned ESP32-C3 archive, and by no ROM linker script, ROM ELF or ESP-IDF source:
  - `sc_get_apinfo_by_ssid`, `sc_get_encrypt_type`, `sc_get_status`, `sc_ieee80211_aplist_process`;
  - `sc_is_invalid_pkg`, `sc_recv_callback_action`, `sc_recv_callback_wps`, `sc_recv_callback_ht40_ctrl`;
  - `sc_time_elapsed_ms_since`, `set_delay_restart_flag`, `ht40_init`;
  - `esp_smartconfig_get_type`, `esp_smartconfig_internal_set_encrypt`.

  `ht40_scanning_sync_frame`, `sc_ht40_get_qos_auth_group_info` and `ht40_lock_channel` are reached
  only from the dead root `sc_recv_callback_ht40_ctrl`.
- The relocation search behind this is independent of the census: `reloc_search.py`, lane 1's
  snowball 04 script copied unchanged, gives `reloc-search.txt`. It runs `readelf -rW` over all 17
  C3 archives (461 objects), every relocation section, matching both the body symbol and its
  `.text.<name>` section symbol.
  - Known positives are found, including data-table pointers: `sms4_encap` (.data), `agg_cli_init`
    (.srodata), `wapi_get_bssid`, and libsmartconfig's own `sc_PackCallback` and `restart_delay_cb`.
  - The coordinator checked the `sc_recv_callback_*` bodies independently before ruling.

## Step 2: workload

`bench/app-ab/apps/smartconfig-station` runs a fixed plan of smartconfig sessions, one per phase,
and starts unprovisioned. `bench/app-ab/sc_round.py` drives a round on the rig:
- it flashes each image and starts the rig AP: channel 6, WPA2, a locally administered BSSID, a
  throwaway SSID and PSK, AP txpower 0 dBm;
- for each `APP sc phase` line it runs the matching sender (`bench/app-ab/sc_sender.py`);
- it records the phase results.

A credential phase passes when the board receives the rig's SSID and passphrase (compared on the
board, never printed), joins, gets an IP and sends the smartconfig ACK. For AirKiss the driver
plays the phone's half of the ACK: ESP-IDF's `smartconfig_ack.c` waits 1.5 s for one UDP datagram
on port 10001.

| Phase | Protocol | What it reaches |
|---|---|---|
| `t` | ESP-Touch v1 | TOUCH_* sync and decode, channel hopping, ACK |
| `a` | AirKiss | KISS_* "trans" path (FromDS) |
| `b` | ESP-Touch + AirKiss | both decoders active |
| `v` | ESP-Touch v2 | sc_recv_callback_broadcast, sc_get_ssid_passwd, sc_recv_completed, ... |
| `c` | ESP-Touch v2, encrypted (throwaway key, security v1) | sc_aes_crypt_init, sc_set_key, sc_get_key |
| `n` | ESP-Touch v2, no SSID, reserved data | the "len error" rejection (no credentials expected) |
| `p` | ESP-Touch v2 after `esp_wifi_set_band_mode(AUTO)` | records that the C3 rejects AUTO (err 258) |
| `w` | ESP-Touch v2 sync packets for 4 s only | lock lost: sc_restart_switch_channel (no credentials expected) |
| `x` | ESP-Touch v2, first 10 passes alternate damaged and clean | sc_try_to_sync_pos, sc_try_to_replace_same_pos, sc_get_data_len |
| `f` | ESP-Touch v1, fast mode | esp_smartconfig_fast_mode path |
| `r` | ESP-Touch v1 guide codes only | timeout and restart (no credentials expected) |
| `l` | ESP-Touch v2 with smartconfig's own log on | sc_dec_to_bin (only reached from its debug dumps) |
| `d` | ESP-Touch v2 from a second BSSID whose beacons name channel 5 | attempt at sc_set_dst_chan (not reached) |

In the damaged passes of `x`, about 1 in 10 data frames is lost (the 802.11 sequence number skips
one, as for a frame lost on air), about 1 in 20 carries a different value at the same index, and
about 1 in 10 adjacent pairs is swapped. The damage is seeded.

**Frames.** The senders encode in frame lengths:
- ESP-Touch v1: EsptouchForAndroid's layout;
- ESP-Touch v2: Espressif's Apache-2.0 lib-esptouch-v2-android `EspProvisioningParams`;
- AirKiss: lengths checked against our decoder's magic, prefix and sequence handling.

The AP's own broadcasts never reach the air while no station is associated, because mac80211
drops group-addressed data then. So every phase uses **synthetic FromDS relay frames**: QoS data,
protected bit set, random body, injected through a monitor interface on the AP's card. Each frame
is sized like the CCMP UDP broadcast it stands for, with transmitter = the rig AP's own BSSID and
SA = a locally administered "phone" address. No real AP relayed them. Each round's `run.json`
says so under `workload.frames`.

**Radio guard** (coordinator ruling), linked into every image (`main/CMakeLists.txt` wraps):
- `esp_wifi_set_country`: "01", channels 1–6, manual policy;
- `esp_wifi_set_channel` refuses any primary channel above 6 and counts the refusals;
- `esp_wifi_promiscuous_scan_start` becomes a passive 120 ms scan on channel bitmap 0x7E.

Smartconfig itself asks for an active scan on every channel. Refusals in both rounds: 0, so no
channel switch was cut short. Board Wi-Fi is capped at 10 dBm
(`CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10`, `esp_wifi_set_max_tx_power(40)`).

**Privacy.** `smartconfig_start_config_t.enable_log` is off except in `l`.
- `sc_round.py` redacts the serial log before it writes it: any MAC address other than the board's,
  the BSSIDs and the phone's; any line naming a foreign SSID; passphrase lines; hex dumps (the v2
  key and decrypted bytes).
- Nothing foreign is stored. Serial logs stay on the rig; only the reduced JSON here is
  committed, and it holds no SSID, BSSID, MAC, IP or host name.
- The board-side frame counter used in development (`CONFIG_APP_SC_RXDIAG`) counts only frames
  from our own phone address.

### Images

`tools/check-sc-workload.sh` builds four images from one rig layer:
- **retail**;
- **ours**, with libsmartconfig.a out of the link;
- **cov**, ours with `C3_COVERAGE` over libsmartconfig.a;
- **traced**, ours with `tools/wrap_trace.py` trampolines.

The traced image covers the 19 stems coverage cannot see: naked bodies, the top-level-asm
`esp_smartconfig_get_rvd_data`, and the rest. It uses `--first-caller` with the control
`phy_11p_set`. On every ours image the script runs link_owners, blob_bytes (`--require-no-code`;
`--require-out` with libsmartconfig.a), placement_audit and data_verify against retail, then
graded_built over all of them. All passed; data_verify gave whole 95, fail 0.

```sh
. ~/esp/esp-idf/export.sh
sdk/fetch-and-verify.sh && targets/esp32c3/gen/regen-data.py --only libsmartconfig
# rig layer (not committed): CONFIG_APP_WIFI_SSID/PASSWORD (throwaway), CONFIG_APP_SC_V2_KEY
# (throwaway, 16 characters), CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10, CONFIG_APP_SC_PLAN="tabvcnpwxfr"
C3_APP_SDKCONFIG=rig.sdkconfig tools/check-sc-workload.sh local/sc-check     # about 2 min on the build host

bench/app-ab/sc_round.py --port /dev/serial/by-id/<board> --interface <AR9271> --channel 6 \
    --ssid <ssid> --bssid 02:c3:5c:00:00:06 --psk-file <psk> --aes-key-file <key> --board-mac <mac> \
    --image retail=... --image ours=... --image cov=... --image traced=... \
    --senders v1-rel,ak-rel,v1-rel,v2-rel,v2c-rel,v2n-rel,v2p-rel,v2w-rel,v2x-rel,v1-rel,guide-rel \
    --phase-s 90 --output runs/sc-guard-ch1-6-injected-fromds-<UTC>
tools/sc_round_reduce.py ROUND --order retail ours cov traced --source cov --output DIR   # and --source traced
tools/coverage_report.py COV.elf ROUND/cov/serial.log --output DIR/coverage.json
tools/wrap_trace_report.py TRACED.elf ROUND/traced/serial.log wrapped.json --output DIR/coverage.json --tail-chains
tools/reach_receipts.py promote --fixture c3-snowball-06 --archive libsmartconfig.a --date 2026-12-17 --label "C3 snowball 06"
```

### Rounds

The supplemental round ran with plan `ld` (`--senders v2-rel,v2-relb --phase-s 60`), with images
built from `dad76dc5`. Each round is reduced twice here: `sc-cov-*` (source = the coverage image)
and `sc-trace-*` (source = the traced image).

| Round | Phases | Images | Result | Time |
|---|---:|---|---|---|
| `sc-guard-ch1-6-injected-fromds-20261218T065504` | 11 | retail, ours, cov, traced | all passed, identical phase lists, 0 refusals | 25 min 49 s |
| `sc-guard-ch1-6-injected-fromds-log-beaconB-20261218T072143` | 2 | retail, ours, cov, traced | all passed, identical phase lists, 0 refusals | 9 min 1 s |

The trace reports are clean: 20 of 20 trampolines linked, 15 and 6 seen, every caller
attributable, and the control slot empty.

The main round's images were built before `1963f553`, which only renames a constant in
`sc_recv_completed.c`. The `.text.sc_recv_completed` bytes of the object file are identical
before and after (2,392 bytes).

## Leftovers (`dispositions.json`)

- **`sc_cmp_bssid_crc`: `unreachable-on-c3`.** `sc_recv_completed` calls it only in two cases:
  - (a) the band mode in `g_wifi_nvs` (+1480; previously misnamed `NVS_AP_MODE` in our C, now
    `NVS_BAND_MODE`) is AUTO, and the header's BSSID CRC mismatches;
  - (b) no BSSID was recorded from the frames.

  (a) cannot hold. The C3 rejects `esp_wifi_set_band_mode(WIFI_BAND_MODE_AUTO)` with
  ESP_ERR_INVALID_ARG (phase `p`), and `wifi_nvs_load` clamps a stored band_mode to its range [1, 1].
  (b) never happens: every data frame carries a BSSID.
- **`KISS_Init_Glob_Diret`, `KISS_Find_channel_direct`: gap.** The AirKiss direct path needs ToDS
  frames. ToDS frames injected on this rig never reached the board. The board-side
  own-phone-address counter read 0, with addr1 = our BSSID or an unused LA address, while FromDS
  frames transmitted as the AP's own address arrived (5,135 in one phase).
- **`TOUCH_Find_sync_ht40`: gap.** It receives only `WIFI_PKT_MISC` packets (HT40 or MIMO frames the
  C3 cannot fully decode). The AR9271 is 1×1 on 20 MHz, and 40 MHz would span channel 11.
- **`sc_set_dst_chan`: gap.** It runs when a v2 sync frame arrives on a channel other than its AP's
  channel in the scan list. Phase `d` tried the coordinator's route: injected beacons for a second
  BSSID naming channel 5, then its v2 frames on channel 6. Nothing reached the board, the same
  limit as ToDS: only frames transmitted as the AP interface's own address get out.

## Grades

- **`sc_decode_data`: our C relied on an untouched register.** `sc_get_ssid_passwd` passes the
  8-bit/ascii decode mode in a3. Retail `sc_decode_data` tail-calls `.part.0` with a3 untouched,
  and `.part.0` tests it (`beqz a3`). Our `sc_decode_data` declared three parameters.
  - Symptom: in the coverage image, the entry hook clobbered a3, and encrypted v2 decoding failed
    (every byte lost bit 7). Retail and plain ours passed.
  - Fix in `78b52a2a`: the mode is a declared parameter all the way through.
  - The regrade accepts the body at strong 2/2, with a raw receipt (`52b08866`). The final coverage
    image instruments `sc_decode_data` and passes the encrypted phase.
- **`sc_is_sync_frame`: unreproduced → partial (16/24).** `oracle/rv32/sc_cases.py` drives the
  shared `case_search.mutate()`, but never set `s.fixed_args` or `s.null_words`, which `mutate()`
  reads. Every search raised AttributeError, so the manifest's pool could not be regenerated.
  - Fix in `28d99b44`: they are set from the config as `case_search.py`'s own driver sets them,
    so the mutation domain is unchanged.
  - With the pool regenerated (seed 1, 300 s, 2 new cases), regress accepts the body. Label and
    receipt are in `dad76dc5` (coordinator ruling).
- **wave49 observer arity (`1963f553`).** Eight callees that read no argument register were recorded
  with one or two: `sc_get_encode_len` and seven `*_free_*` / `*_Free_*` bodies. Retail
  disassembly and `calleeargs_live.json` agree that they read none. On searched cases this gave
  false divergences in `sc_recv_completed` and `esp_smartconfig_stop_local`. With arity 0, all
  102 bodies pass.
- **Searches (development).** 300 s `sc_cases.py` searches for the 35 partial bodies raised branch
  coverage for several of them, for example `KISS_Deal_with_ht20` 36 → 62 of 84 and
  `TOUCH_Deal_with` 164 → 179 of 245. None is promotable without reviewed infeasibility proofs.
  Those pools are not in `oracle/case-manifest.json` (time-bound, not iteration-bound), and no
  label depends on them.

## Files

- `census.json`, `reloc_search.py`, `reloc-search.txt`: step 1.
- `dispositions.json`: the 21 leftovers, with gates.
- `sc-{cov,trace}-guard-*/`: per round and source image, `outcome.json`, `run.json` and
  `coverage.json`, read by `tools/reach_receipts.py`.
