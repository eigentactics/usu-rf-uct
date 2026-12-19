<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# C3 snowball 07: libsmartconfig stub and fixture audit

Lane claude/c3-coex, 2026-12-18. Coordinator approval for the batch (fixture models, out-of-table
labels, regrade) and for the band-mode fixture word came the same day. This file records what changed
in the wave49 fixture and the libsmartconfig pipeline, why, and what the regrade did.

## 1. Stub results the real callees can return

`tools/stub_retsets.py` derives each external callee's possible return values from the pinned
archives. It takes the reaching definitions of a0 at every exit (review 05's `rd.py`), following
direct calls, tail calls and `seqz`/`snez`/`neg`, and for the `ieee80211_ioctl`-based APIs adds the
handler's set. Our graded C agrees wherever it covers the same function.

| Callee | Returns (retail) |
|---|---|
| `esp_wifi_set_promiscuous`, `_set_promiscuous_rx_cb` | 0, 0x3001 |
| `esp_wifi_set_promiscuous_filter` | 0, 0x3001 (0x102 only for a NULL filter; libsmartconfig passes a stack address) |
| `esp_wifi_get_mode` | 0, 0x3001; stores the mode at `*mode` on 0 (0x102 only for NULL) |
| `esp_wifi_set_channel`, `esp_wifi_disconnect` | 0, -1, 0x101, 0x102, 0x3001, 0x3002, 0x3012, 0x3014 |
| `esp_wifi_scan_stop` | as set_channel, plus 0x3006 |
| `esp_wifi_promiscuous_scan_start` | 0, -1, 0x101, 0x102, 0x3001, 0x3006, 0x3012, 0x3014 |
| `esp_wifi_clear_ap_list` | as set_channel, plus 0x3005 |
| `esp_wifi_ipc_internal` | 0 (runs the function), 0x101, 0x102, 0x3001, 0x3012, 0x3014, -1 |
| `chm_get_band_from_chan` | 1 (`li a0,1; ret`, libnet80211 `wl_chm.o`) |
| `esp_crc8` (ROM) | computed: CRC-8/MAXIM over a1 bytes at a0 |

The tables live in `wave49_callbacks.STUB_RETURNS`. `sc_pipeline.EXTERNAL_RESULTS` is the same
object.

## 2. What was wrong before

- `esp_crc8` returned its constant stub slot. The ROM CRC was computed only for
  `sc_cmp_bssid_crc`, and for `TOUCH_Deal_with` cases that opted in with `CRC8_MODEL`.
  `TARGET_RETURN_MODEL` is keyed by Machine name, so whole-archive pipeline images never matched it.
  - 80 accepted per-body cases in 5 bodies called `esp_crc8` with a value their input does not
    produce: `KISS_Deal_with_ht20` 8, `KISS_Get_sequ_data` 39, `TOUCH_Deal_with` 26,
    `sc_get_ssid_passwd` 3 and `sc_recv_completed` 4.
  - In the pipeline, every CRC compare saw 0. That is why ESP-Touch v2 never completed there: the
    "board-trace" conclusion of the two v2 board rounds is replaced by "the pipeline's CRC was wrong".
    With the ROM CRC, v2 completes in the pipeline.
- `chm_get_band_from_chan` returned 0, and `esp_wifi_get_mode` never wrote `*mode`.
- All `esp_wifi_*` results came from one shared set, {0, -1, 0x102, 0x103, 0x3001, 0x3002}. 90
  per-body cases in 20 bodies used a result their callee cannot return. Of the 33 stored pipeline
  captures, 2 passed a result check.

## 3. Fixture and pipeline changes

- **Models for every wave49 target** (`wave49_callbacks.observe`):
  - `esp_crc8` computes the ROM CRC (`crc8_rom`; the `CRC8_MODEL` opt-in is retired, and a marker
    left in a case is ignored);
  - `chm_get_band_from_chan` returns 1;
  - `esp_wifi_get_mode` stores the Wi-Fi mode at `*a0` when it returns 0. The mode is STA, or a
    case's `MODE_OFF`/`MODE_MAGIC` opt-in; `targets.w49_mode_cases` adds NULL, AP and APSTA cases for
    `esp_smartconfig_start_local`.
- **Out-of-table results are beyond domain** (`targets._w49_stub_domain`). A case whose body calls a
  tabled stub (`w49_stub_callers.json`, from the archive's relocations) with a result outside its
  table is labelled beyond domain. The label names the callee and the value. Such a case still runs
  and is compared, but its outcomes do not count.
- **Band-mode label.** For `TOUCH_Deal_with` and `sc_recv_completed`, a case whose band word (read
  through its own `g_wifi_nvs` pointer) is not 1 is labelled. A word outside {0, 1} is beyond
  domain. A word of 0 is in domain but reaches held arms, so it is labelled "held (private); see
  coordinator", and no tracked case counts toward those arms. Searched-pool diffs and one hand case
  had overwritten the fixture's 1, with 3 or 0xffffff97: 7 cases, found by the spot check; none has 0.
  The pools stay byte-identical; only their grading changes.
- **In-domain twins.** Each labelled case also yields an in-domain twin: every out-of-table result is
  replaced by the callee's first non-zero real result. Twins run after all the body's other cases.
  Without them, 29 sites that only impossible results reached would become never executed in
  domain, which the strength audit's never-executed ratchet rejects. After the band-mode label (next
  bullet), the count is 1,228 against a ratchet of 1,229.

  Twins are derived, not searched. `targets._w49_stub_domain` builds each twin from one labelled
  case. It is the same bytes, except that every out-of-table stub slot holds
  `min(v for v in STUB_RETURNS[callee] if v)`, and for the band-mode bodies the band word is 1.
  A twin is a complete in-domain case in its own right: every result is one the callee returns, and
  the band word is the C3's. So the branch outcomes it reaches are legitimate coverage. Twins run
  after all the body's generic, extra, searched and stored cases. They are not in any searched pool
  or `sc_chains` file, and a reviewer regenerating pools will not find them there.
- **Band mode.** `g_wifi_nvs->+1480` is set to 1 for `TOUCH_Deal_with` and `sc_recv_completed`,
  the only libsmartconfig bodies that read a `g_wifi_nvs` field (6 references, all to +1480).
  Review 29 (`infeasible-review-29/`) found the word is in {0, 1} on the C3, not "exactly 1" as
  proof revision 1 had it (see coordinator for the 0 path). 1 is an in-domain value, so the fixture
  is right; the arms only 0 reaches (`sc_recv_completed` 0x228, `TOUCH_Deal_with` 0x1388) are held.
  - For the cross-wave audit: the fixture's NVS object (arena+0x1600) is 0x400 bytes, while the real
    struct is 0x5cc. So the band word, at arena+0x1bc8, lies outside the fixture's object, in memory
    other fixtures use. `sc_get_ssid_passwd`'s config buffer covers it, which is why the word is
    written only for the two bodies that read it.
  - A read/write watch over every case of both bodies showed no access to +0x1bc4..+0x1bcf other
    than the band loads (`TOUCH_Deal_with` 0x10da and 0x1382, `sc_recv_completed` 0x220).
  - The pipeline heap skips the word (`sc_pipeline.BAND_OFF`), and `pristine()` sets it to 1.
- **Held base cases.** `sc_get_ssid_passwd` base cases 24 and 25 are held out of grading:
  held (private); see coordinator. They stay in the base list, because searched cases diff against
  base indexes; `case_search` skips them without counting them.
- **Pipeline:**
  - every recorded stub result is checked against its table (`check_results`);
  - `x_alloc_fail` fails the n-th allocation of a step;
  - `fault_at` captures: the chain's last step must fault exactly there, after the capture, and
    strict replay fails closed otherwise. `prune` keeps fault cases.

## 4. Review-28 fault material

`KISS_Find_channel_end` and `KISS_Find_channel_trans` join `FAULT_TARGETS`. Each has two stored
`sc_chains` cases, captured from legal chains with `fault_at`.
- `KISS_Find_channel_end` +0xb8 is a store to NULL+24 after `KISS_Init_Glob_Trans`'s calloc(216)
  failed.
- `KISS_Find_channel_trans` +0x40 is a load from NULL+30. In this path:
  1. In type 2 (ESP-Touch + AirKiss), `TOUCH_Deal_with` sets `sc_restart_flag` directly
     (.L417: 0xe70 `li s1,1`, 0xe72 `sb s1`).
  2. The app stops and starts smartconfig, and `KISS_Init_guide_glob`'s calloc(34) fails.
  3. The posted `sc_smartconfig_restart_local` sees the flag and only re-arms the 5000 ms delay
     timer, so `pAKGuideGlob` stays NULL.
  4. After the scan, an AirKiss frame reaches `trans`.

Retail faults at the same kind and data address in every stored case, and the candidates are
accepted.

**The delay-restart flag.** `set_delay_restart_flag` has no caller: no relocation in any pinned
archive, and no ESP-IDF source. That says nothing about the flag itself. `TOUCH_Deal_with` writes
`sc_restart_flag` directly, and `restart_delay_cb_local` and the `TOUCH_Find_sync_ht20` pair clear
it. No current exemption comment, proof or infeasible-site argument relies on the flag staying
clear. Its only recorded sites are the class A/B log guards at `sc_smartconfig_restart_local`
0x7c/0x82.

Next batch: `KISS_Find_channel_direct` (not yet reached with `pAkDiret` NULL), and
`sc_channel_timer_cb_local`'s NULL guide-block reads (+0x74, +0xa2, +0xd0, +0xf6), approved for
`FAULT_TARGETS`.

## 5. Exemption shrink: a tool fix

`case_exemptions.one_way_sites` treated every site in a receipt's `beyond_domain_sites` as needing no
exemption. It needs none only when its in-domain outcomes plus the labelled ones are both outcomes
(verify's `domain_label.completes`). A site that only labelled cases reach, one way, still needs
one. Fixed, with a unit test (`KISS_Find_channel_end` 0x10c is the motivating site).

## 6. Regrade

Filled in from the regrade at the batch commit: see `LOWERINGS.md`.
