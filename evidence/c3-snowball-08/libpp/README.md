<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 08: libpp.a (C3 reach lane)

These sections moved here from `evidence/c3-snowball-08/README.md` on 2026-12-19, unchanged, so that the
shared fixture README stops conflicting between lanes. Paths in them are relative to
`evidence/c3-snowball-08/`.

## Case-pool reproducibility, stage S2: libpp (2026-12-19)

libpp has two searched pools (`case_search.py`, seed 2), `ppTxFragmentProc` and
`pm_handle_tbtt_interval`. Before this stage, both existed only as host-local copies, in old
checkouts on the pool host, and the receipts named no pool. The calibration followed S1's rule
(`pools-s2/calibration.json`):
- `ppTxFragmentProc`: the seeded search completes (23/23) at iteration 2,668. Its pool is
  byte-identical to the host-local copy, so the pool behind the current grade is recovered.
- `pm_handle_tbtt_interval`: the search finds one new case, at iteration 6, then goes stale. Its
  pool differs from the host-local copy.
- Two fresh runs of each pinned pool are byte-identical, and the grading host produces the same
  sha256.
- Regraded with the pinned pools, both equal the ledger: 23/23, and 6/8 (the new case's outcome at
  0x24 is not credited: that case sets the stored DTIM period, g_pm+11, to 0, which no writer stores after
  pm_attach, so domain_label.py marks it beyond-domain and the grade rolls back its outcomes).
  **No lowerings, no raises.** Both receipts are re-recorded at the pinning
  commit.

Tier 2 adds `pm_handle_tbtt_interval` as a `case_search.py` sample (`oracle/case-pool-pins.json`).

## libpp gaps, batch 1: cases, proofs for review, and two withdrawn premises (2026-12-19)

The open sites of libpp's 16 partial bodies were checked against the private libpp leads first. 4 arms
are held (private); see coordinator (no tracked case).

**Two premises turned out false.** Both came from symbol-only writer scans. Variables reached through
a section anchor (`.LANCHORn`) were missed. Every writer claim here is now anchor- and addend-aware.
- **`g_mesh_is_started` is written.** `ieee80211_mesh_quick.o` stores it through `.LANCHOR4`:
  `ieee80211_mesh_quick_init` +0x164 stores 1 and `_deinit` +0x80 stores 0, reached from
  `esp_mesh_start`. Review 09's lemma M is withdrawn.
  - 12 infeasible sites are withdrawn: pm_allow_tx 0x18 0x22 0x2c 0x30 0x38; rcReachRetryLimit
    0x9c 0xa4; pm_tbtt_process 0x14e; lmacSetTxFrame 0xa2 0xb2; ppTxPkt 0x16c 0x1b0.
  - Mesh cases replace them where the arm is reachable.
  - ppTxPkt 0x16c/0x1b0 are argued again without the lemma (M' below).
  - `PROOF-started`'s lemma-M step is marked for re-argument. Its sites, pm_coex_tbtt_process
    0x7c, 0xf8 and 0x11e (review 11), are also withdrawn: no case reaches them, so they stay one-way
    until a lemma-free argument is reviewed.
- **`g_offchan_packet_lifetime` is written.** `wl_offchan.o` `offchan_action_tx_req` stores the public
  request's `wait_time_ms` through the section anchor (+0x22e).
  - The ppProcessLifeTime 0x84 infeasible site (PROOF-offlife) is withdrawn, and the arm is cased.

The lemma file, `strength/AUDIT.md`, audit-B/C/D, `PROOF-txmap` and `PROOF-started` carry a dated
withdrawal note.

**New in-domain cases:**
- **lmacSetTxFrame (wave39):** trc NULL (0x148). Mesh on with mesh_quick_init's `lmacConfMib`+8
  (768/1280): 0xa2 and 0xb2.
- **esf_buf_alloc_dynamic (wave31):** a type-7 RX copy of a 3-descriptor frame, len 4800 (0x124).
- **ppProcessLifeTime (wave41):** an off-channel action frame with lifetime 200 (0x84).
- **pm_allow_tx and pm_tbtt_process (wave42):** mesh on. pm_allow_tx 0x18, 0x22, 0x2c and 0x30; mesh
  twins with +468 clear for pm_tbtt_process 0x14e.

**Proofs for review (`libpp-gaps/`):**
- **`PROOF-lmacSetTxFrame.md`:** 6 sites. a1 provenance through the review-23 slot map (+232; the
  ROM reader also passes 0). `lmacConfMib`+46: its only writer has no header, so it is not public
  API (ruling 2026-12-17). 0x130: the local bit-22 re-test.
- **`PROOF-ppTxPkt.md`:** 0x130 (every flash caller and both ROM +172 readers pass kick 1). 0x16c and
  0x1b0 (M'): `ppMapTxQueue` returns 0/1 on every path. Its mesh callback,
  `esp_mesh_quick_funcs`+0x80 = `esp_mesh_pm_tx_data_process`, stores only 0 or 1.
- **`PROOF-ppRxFragmentProc-0x66.md`:** every caller passes a dequeued frame it has already tested
  non-NULL.
- **`PROOF-hal_crypto_set_key_entry-0x5a.md`:** the copy buffer comes from `_wifi_malloc` → malloc
  → TLSF, which aligns every allocation to 4 bytes.

**Ledger (ledger_sync over the 852 bodies of wave31/39/41/42; receipts re-recorded at the oracle
commit):**
- **Lowered:** pm_allow_tx, strong → partial. 0x38 needs `g_mesh_is_root` to change between two
  reads, which the coordinator has not ruled on.
- **Lowered:** pm_coex_tbtt_process, strong → partial (13/16), from the three withdrawn sites.
- **Raised branch coverage:** esf_buf_alloc_dynamic 7→8/11; lmacSetTxFrame 18→21/27; pm_allow_tx
  1→5/6; pm_tbtt_process 12→13/18 (still strong); ppProcessLifeTime 5→6/8.

**Left open:**
- the review-25 provenance of ppEnqueueTxDone 0x0;
- ppTxPkt's TID/AC sites;
- esf_buf_alloc_dynamic 0x1d6 (the used-counter invariant);
- the TX word0 writer scan for ppProcessLifeTime's two hang arms.

**Dispositions to rule on:**
- ppAddTimCount and wDev_IndicateAmpdu have no caller. The latter's active binding is a ROM `ret`.
- ppResortTxAMPDU runs its ROM copy, so it belongs to the ROM-bound group (c).

## libpp dispositions: two no-c3-caller bodies; ppResortTxAMPDU to the ROM-bound group (2026-12-19)

These follow the coordinator's ruling of 2026-12-19 and are recorded in `libpp/dispositions.json`.
- **`ppAddTimCount`:** no reference outside its own body in the 11 pinned archives, no ROM symbol, no
  `pp_wdev_funcs` slot.
- **`wDev_IndicateAmpdu`:** `rom.ld` binds it to the ROM stub (0x400017c4). The stub jumps to a bare
  `ret` in rev3 and rev101, and nothing calls it in any revision. The libpp body has no reference
  (as in snowball 07's `wdevslots/NO-CALLER.md`).
- **`ppResortTxAMPDU`:** runs its ROM copy in both images, so it is handled with the ROM-bound
  bodies.

`libpp/refscan.py` is the anchor- and addend-aware reference scan. It counts relocations naming the
symbol, its section symbol or a `.LANCHORn` alias, with addends that land inside the function, and
data relocations too. Its controls (`ppTxPkt`, five callers plus `wdev_funcs_init`; the anchor
writes to `g_mesh_is_started` and `g_offchan_packet_lifetime`) are all found. Output:
`libpp/refscan.json`.

## libpp gaps: review 34 (2026-12-19)

The record is in `libpp-gaps/infeasible-review-34/`. Listings, extracted objects and the mutant
controls are not shipped; `reviewer/REGENERATE.md` rebuilds them. The reviewer's anchor-aware
`writers.py` found the `.LANCHOR4` mesh writes that name-only greps missed.

**Approved and added to `tools/infeasible_sites.json` (10 sites):**
- lmacSetTxFrame 0xc, 0x76, 0x80, 0x8c, 0x1b6 and 0x130;
- ppTxPkt 0x16c and 0x1b0 (M');
- ppRxFragmentProc 0x66;
- hal_crypto_set_key_entry 0x5a.

ppTxPkt 0x130 was already approved by review 14 (`PROOF-kick`).

**Not added:** one site, held (private); see coordinator (2026-12-20).

**Proof corrections made:**
- The 0x46 ROM side now rests on ROM `ppProcessTxQ` being dead. The rev0/rev3 copies do not test
  `eb`+36.
- `lmacConfMib` is `.data`, `lmacInit` writes up to +39, and the recipe is now anchor-aware.
- The hal_crypto osi-table point now cites the 2026-12-18 `wifi_init_config_t` ruling and the
  opaque `wifi_osi_funcs_t`.

**Method note from the reviewer:** window-based ROM slot scans missed a back-edge reader. Use
flow-insensitive scans.

**ledger_sync:** lmacSetTxFrame goes partial → strong (21 cased plus 6 approved infeasible, 27/27).
Its receipt and the README libpp row are updated.

## libpp reach round on the bench board (2026-12-19): no candidate reached; 194 bodies dead in any C3 build

Coordinator-approved design: one session, five images, `C3_COVERAGE=libpp.a`. Results are in
`libpp/reach-20261219T0840/`: per image `run.json`, `outcome.json` and `coverage.json`, with the AP
identity, MACs and host paths redacted.
- **Radio:**
  - our own throwaway AP on the bench host's card (channel 1, HT20, TX power at the card's floor,
    reported 3 dBm);
  - the C3 at ≤10 dBm, with the new opt-in `C3_REACH_HOME_CHANNELS` keeping the channel phase and
    the SoftAP channel switch on channels 1 and 6;
  - no captures stored.
- **Afterwards:** the board's flash was restored to its factory image (read-back hash equal), the
  card was returned to managed and disconnected, and the session's build outputs were deleted.
- **Images:**
  - R1: reach chain (PS modes, TX-power steps, fixed rates, channels 1/6, restart);
  - R2: light sleep;
  - R3: PS broadcast probe. Inconclusive: the host traffic helper timed out on this card.
  - R4: SoftAP with the card as client. Source passed; the retail image failed its own diagnostic.
  - R5: R1 with `C3_ROM_OVERRIDE`.
- **Coverage:** every image completed its coverage dump, with no overflow.

**Result: 0 of the 371 libpp candidates were entered, in any image.** `classification.json` explains
why:
- **119 are linked but never entered.** These need targeted workloads.
- **252 are not in the image at all.** `C3_LINK_GROUP` links a replacement only when something
  references it.
  - **194 have no reference anywhere:** none in the 11 pinned archives (`libpp/refscan.py`), no
    `esp32c3` ROM linker entry or ROM symbol, and no C3-relevant ESP-IDF source mention. They are
    no-c3-caller candidates (hal_tsf 58, hal_pwr 55, pp 19, pm 11, lmac 10, pp_debug 9, trc 9, …).
  - 3 exist only as ROM-internal symbols.
  - The rest are referenced from code this firmware does not link: debug dumps behind
    `esp_wifi_statis_dump`, `esp_wifi_config_11b_rate`, `pm_beacon_offset_funcs_init`, and the
    CONFIG_PM-gated `wifi_pm_sleep_lock_*` slots in `esp_adapter.c`. These need the API or
    configuration that pulls them in.

## libpp: 193 no-c3-caller dispositions (2026-12-19)

The 193 libpp candidates in `reach-20261219T0840/classification.json` (`unlinked_no_reference.dead`)
are recorded in `libpp/dispositions.json` as no-c3-caller. Every one has:
- **No archive reference:** no relocation outside its own body in the 11 pinned archives.
  `libpp/refscan-dead.json`; control `ppTxPkt`, 7 references found.
- **No ROM entry:** no esp32c3 ROM linker entry and no ROM symbol in rev0/rev3/rev101.
- **No ESP-IDF mention:** no ESP-IDF source or header mention. `libpp/romidf_check.py` →
  `romidf-dead.json`; controls `ppRecycleRxPkt` (active in rom.ld) and `esp_wifi_statis_dump`
  (`esp_wifi.h`) found.

By member: hal_tsf 58, hal_pwr 55, pp 19, pm 11, lmac 10, pp_debug 9, trc 9, hal_mac 7, if_hwctrl 7,
and others.

**Correction to the round's classification:** `offchan_in_progress@lmac.o` was first counted as
dead, because its ledger key carries a member suffix. It is linked under the shared name
`offchan_in_progress`, and coverage credits the one hit to both it and libnet80211's whole
`offchan_in_progress`. A rebuild of R1's source image (dummy PSK; deleted afterwards) settles it: the
global `offchan_in_progress` comes from `offchan_in_progress.c` (wl_offchan.o's C), so the hit was
libnet80211's.
- lmac.o's copy is a local symbol in retail, linked here as `lmac_offchan_in_progress`.
- Its only caller is `lmacTxFrame`, on frames with TX_DISCARD set. So it is not a no-caller body, and
  it stays candidate.
- `coverage_report.py` matches keys by name with the member suffix stripped, so it never looked up
  the renamed symbol. The next round needs that mapping, or a JTAG breakpoint.

## coverage_report.py attribution audit and fix (2026-12-19)

`tools/coverage_report.py` credited a probe hit to every ledger key whose name matched once suffixes
were stripped. The audit:
- **Suffixed keys:** 26 ledger keys carry an `@member` suffix, and all are `candidate`. The one whole
  key with such a sibling, `offchan_in_progress`, rests on trace receipts from a libnet80211 caller.
  lmac.o's copy is static there, so those receipts are unambiguous.
- **Split-body pairs:** keys like `X` beside `X.part.N`, where the source labels the split body with
  its dotted name. The old lookup tried the stripped name first, so a hit on `X` credited
  `X.part.N`. Each pair was checked against the retail callers (`libpp/refscan.py`):
  - `rfrx_sat_rst.part.1` and `esp_mesh_set_ie.constprop.0.isra.0`: the receipt caller is a real
    retail caller of the split body. Confirmed.
  - `bias_dreg_i2c_set.part.0`: a trace receipt, not affected.
  - **`sc_decode_data.part.0`** (caller `sc_get_ssid_passwd`) and **`esp_mesh_clear_parent.part.0`**
    (caller `esp_mesh_nwk_task_deinit`): the caller calls only the base in retail. Not
    attributable.
- **Demoted whole → candidate** with `reach_receipts.demote` and a dated note: those two receipts are
  removed. Their coverage.json rows (two snowball-06 smartconfig rounds and the reach-06 libmesh
  round) are moved to an `ambiguous` list with the reason. README: libmesh 272 whole / 288
  candidate, libsmartconfig 80/22, total 2,648 / 5,673. Strength is unchanged.

**The fix:**
- A `key@member` is looked up by its own source's linked symbol (the source stem, e.g.
  `lmac_offchan_in_progress`).
- A split key is looked up by its exact dotted name first. The stripped name is a fallback only when
  no ledger key has that name.
- A symbol two keys would claim, or that the image defines twice, credits no key: it goes to
  `ambiguous`. That includes the ble_mesh normal and log-compressed twins.
- `tools/test_coverage_report.py` covers the duplicate-name controls. The pre-fix lookup fails 4 of
  its 5 tests.

## libpp JTAG reach of linked, uninstrumented bodies (2026-12-19): 2 promoted

The reach round's measurement check found 7 linked libpp candidates that `C3_COVERAGE` leaves
uninstrumented (startup-hang exclusions).
- **Not breakpointed (2):** `ic_ebuf_recycle_tx` and `lmacRxDone`. A normal image binds them to ROM
  (`A` symbols at their rom.ld stubs), so they belong to group (c).
- **Breakpointed (5):** at their own entry, during the round's R1 workload. Conditions were as
  approved: our throwaway AP on the bench card at its floor, channel 1, C3 ≤10 dBm, no stored
  captures, factory image restored with an equal read-back hash.
  - The tools: `jtag_breakpoints.py --attach`, which halts the running source image without a reset,
    and `jtag_reach.py --plain`.
  - **Promoted candidate → whole** by `reach_receipts.py promote` through the new `JTAG_PLAIN_RUNS`
    registry: `pm_sleep` (from `pp_timer_sleep_delay`) and `pm_rx_data_process` (from
    `ppRxProtoProc`).
  - **Not hit (3):** `lmacProcessTxseckiderr` (a key-id error path), and the connectionless
    wake-window and send-wake-null-on-channel bodies. A host-side USB core reset (gdb reset cause 21)
    ended the armed window during the source run, so they were watched only up to it. That
    correction is in `round.json`.

Evidence: `libpp/jtag7-20261219T104525/` (`reached.json`, `round.json`, and the redacted
`outcome.json`). README: libpp 551 whole / 369 candidate; total 2,650 / 5,671.

## Correction to the reach round's classification (2026-12-19)

The round counted a candidate as linked when its symbol appeared in the source ELF. **31 of the 119
names counted that way are absolute (`A`) symbols** bound by active esp32c3 rom.ld entries, so a
normal image runs their ROM copy. They belong to the ROM-bound group (c):
- the 29 among the round's "linked, not entered" list (e.g. pm_mac_sleep/wakeup, the wdev MAC
  sleep/bank/register helpers, the lmac retry and TXOP-queue helpers, ppRecycleAmpdu,
  ppResortTxAMPDU, ppGetTxQFirstAvail_Locked, wDev_GetNoiseFloor);
- ic_ebuf_recycle_tx and lmacRxDone.

**Corrected counts** (`classification.json`): 83 linked and instrumented C bodies, none entered; 5
linked but uninstrumented (the JTAG pass reached 2); 31 ROM-bound. Later rounds combine
`C3_ROM_OVERRIDE` with the targeted workloads for the ROM-bound group (R5 ran only the default chain).

## libpp: two esf_buf default handlers out of domain (2026-12-19)

`esf_buf_alloc_default_handler` and `esf_buf_alloc_dynamic_default_handler` are recorded in
`libpp/dispositions.json` as out of domain.
- **Caller types:** every call of `esf_buf_alloc` passes a constant buffer type in
  {1,3,4,5,7,8,9,10} (`libpp/esf_types_callsites.py` → `esf-types-callsites.json`, with the two
  forwarding rows read by hand).
- **ROM paths:** the ROM paths are a pure forwarder (`ic_ebuf_alloc`) or dead (ROM
  `wDev_IndicateFrame`, `esf_buf_alloc` and `esf_buf_alloc_dynamic`: unbound or eco7-only, their
  stubs unreferenced).
- **The dynamic handler's arm:** review 10 approved it infeasible.

`esf_buf_recycle_default_handler` depends on the buffer's own type byte (+26) and waits for the typed
buffer census.

## libpp image 1: the targeted reach round (2026-12-19)

This round used the opt-in `C3_TARGETED_WORKLOADS` image with `C3_COVERAGE=libpp.a`. It ran on one board against our own throwaway AP at the bench card's TX floor. Conditions:
- channels 1 and 6, HT20;
- C3 TX capped at 10 dBm;
- no stored captures;
- factory image checked before the round and restored after it, with a matching read-back hash.

The promiscuous and CSI callbacks only count frames; the image logs no frame contents and no neighbour identity.

**Result:** the source image passed. The retail image failed at the default chain's "reconnect after restart" step, which is a link flake: try 1 failed at the same step in both images.

Evidence is in `libpp/tw1-20261219T121447/` (`run.json`, the redacted `outcome.json`, `coverage.json`, `reached.json` and `round.json`). The JTAG run is registered in `tools/reach_receipts.py` `JTAG_PLAIN_RUNS`.

- **Promoted candidate → whole (3):**
  - `pp_timer_connectionless_wake_window` (caller `pp_timer_do_process`, coverage);
  - `pm_connectionless_wake_window_timeout` (caller `timer_process_alarm`, coverage);
  - `pm_connectionless_wake_window_timeout_process` (caller `pp_timer_connectionless_wake_window`, JTAG).

  README counts: libpp 554 whole / 366 candidate; total 2,653 / 5,668.
- **Entered but not promoted:**
  - `chm_set_snd_chan` (wl_chm.o) belongs to libnet80211, which is outside this lane.
  - `offchan_in_progress@lmac.o` falls under the receipts tool's fail-closed rule for static names defined in two objects, so it needs a JTAG check on the linked `lmac_offchan_in_progress`.
- **Not hit:** `lmacProcessTxseckiderr` and `pm_enable_send_wake_null_on_channel`.
- **G1:** the round saw no AMPDU frames, so `wDev_SnifferRxAmpdu` needs sustained downlink to the C3. That is open: a host-side UDP stream through our AP, at minimum power and on our own link only, in a later image.
- **Dropped step:** the Wi-Fi deinit/reinit step was removed. A reinit after deinit returned 0x1101 because the diagnostic's own Wi-Fi init cannot be recreated mid-run. It needs its own image, with deinit as the last step.

## libpp group A: power save, and the offchan JTAG check (2026-12-19)

These rounds follow the design the coordinator approved. The first finding was that all 14 class-A bodies are ROM-bound in a normal image, so they need an override image. Their gate is `CONFIG_ESP_PHY_MAC_BB_PD`: with it, ESP-IDF registers `pm_mac_sleep` as the MAC/baseband power-down callback, and light sleep runs the store and reload chain.

All rounds ran on one board with our own throwaway AP, under these conditions:
- NetworkManager AP at the bench card's TX floor; channels 1/6, HT20; C3 capped at 10 dBm.
- No stored captures.
- Factory image checked before each round and restored after, with a matching read-back hash.
- Credentials and builds deleted afterwards.

In all three rounds both images passed.

### Rounds
- **A1** (`libpp/ps-a1-20261219T135513/`): a normal image built with `C3_LIGHT_SLEEP` and `C3_PS_WORKLOADS`, which adds MAC/BB power-down, beacon-lost optimisation and BSS max idle. The workload:
  - the light-sleep phase;
  - listen interval 3 under max modem sleep;
  - 15 s idle, past the keep-alive time;
  - a 2 s beacon pause through the AP's wpa_supplicant (`STOP_AP` / `UPDATE_BEACON`; the board stayed associated);
  - automatic light sleep at that listen interval.
- **A2** (`libpp/ps-a2-20261219T140518/`): the same image, plus `C3_ROM_OVERRIDE_ONLY` set to the 13 class-A ROM-bound bodies.
  - None of the 13 is pending or in a hazard set. `pm_enable_sleep_delay_timer` stays on ROM under triage-02 hazard 2 and stays candidate.
  - `reached.json` is `romov_reach.py`'s report.
  - The override image's coverage of linked C bodies is not shipped and gives no receipt.
- **oc** (`libpp/oc-jtag-20261219T141517/`): the image-1 configuration with a JTAG breakpoint on `lmac_offchan_in_progress`. That is the linked name of `offchan_in_progress@lmac.o`, mapped by `reach_receipts.JTAG_LINK_NAMES` only because the entry's own source file carries that name.

### Promoted candidate → whole (25, libpp)
- **A1, coverage (13):**
  - `pm_beacon_monitor_tbtt_start`, `pm_beacon_monitor_tbtt_timeout`, `pm_beacon_monitor_tbtt_timeout_process`, `pp_timer_beacon_monitor_tbtt`;
  - `tsf_hal_get_time`, `tsf_hal_get_counter_value`, `empty_func_p_u32_r_void` (caller `pm_update_next_tbtt`);
  - `ic_get_keep_alive_time`, `pm_get_keep_alive_time`;
  - `pm_mac_sleep_init`, `pm_mac_sleep_deinit`, `wdev_mac_sleep_init`, `wdev_mac_sleep_deinit`.
- **A2, override coverage (11):**
  - `pm_mac_sleep` (caller `mac_bb_power_down_cb_execute`) and `pm_mac_wakeup` (caller `mac_bb_power_up_cb_execute`);
  - `wdev_mac_sleep`, `wdev_mac_wakeup`;
  - `wdev_mac_reg_store`/`_load`, `wdev_mac_special_reg_store`/`_load`, `wdev_bank_store`/`_load`;
  - `wdev_is_data_in_rxlist`.
- **oc, JTAG (1):** `offchan_in_progress@lmac.o` (caller `lmacTxFrame`).

README counts: libpp 579 whole / 341 candidate; total 2,678 / 5,643.

### Not reached, and not promoted
- **Not reached in A2:** `pm_disable_dream_timer` and `pm_is_waked`.
- **Entered but outside this lane:** `chm_set_snd_chan` (libnet80211), entered again in oc.

### Changes and bench notes
- **Reconnect retry:** the reconnect after `esp_wifi_stop`/`start` now retries up to three times. The attempt count is CANDINFO; the outcome stays CAND. Before the retry, a single rejected authentication failed 3 of 5 runs. In oc, retail needed a second attempt.
- **Bench note (rig quirk):** on the rig's MT7921 bench card, a hostapd BSS (the `wpa2-plain` profile) beacons but never answered the board's authentication: the board went auth → init (0x200), and hostapd logged no station frames. The NetworkManager AP on the same card, with the same cloned BSSID, works. The power-save rounds therefore use the NetworkManager AP, with DTIM at wpa_supplicant's default of 2. The `wpa2-plain` profile and `--ap-dtim` remain for other rigs.

## libpp group D: TXOP, AMPDU, aging, retry exhaustion (2026-12-19)

These rounds follow the coordinator-approved design. As with group A, the 11 bodies first listed are ROM-bound:
- 9 are overridable;
- `rssi_margin` and `ppResortTxAMPDU` are `rom_override.ROM_ONLY` and stay candidate.

### Rounds
- **D1** (`libpp/txop-d1-20261219T151309/`) is a normal image with `C3_TXOP_WORKLOADS`. After the default chain it runs:
  - AC_VI and AC_VO uplink;
  - a single-TID burst;
  - a 1 Mbps aging backlog;
  - five unencrypted ESP-NOW frames to the rig AP's address only, on channel 6 while the AP is on the home channel. All five failed for lack of an ACK, which is the intent.
- **D2** (`libpp/txop-d2-20261219T152303/`) is the same image with `C3_ROM_OVERRIDE_ONLY` set to the 9 overridable bodies and `C3_ROM_OVERRIDE_TABLES=c`.
  - The tables mode is needed because four of the nine are reached only through `pp_wdev_funcs`. Only the selected slots point at the C; every other slot stays ROM.
  - The tables mode is recorded in `run.json` and `round.json`.
  - The override image's linked-C coverage is not shipped.

Both rounds passed in both images, under the usual board and radio conditions. Reconnect retries were 0 per image in D1 and 1 per image in D2, so neither round is flagged.

### Promoted candidate → whole (2, libpp; D2 override coverage)
- `rcClearCurStat`
- `trc_SetTxAmpduState`

Both were called from ROM code through the C table. README counts are now libpp 581 whole / 339 candidate; total 2,680 / 5,641.

### Not reached
- **D2:**
  - `lmacReachLongLimit` and `lmacReachShortLimit`: retry exhaustion did happen.
  - `lmacRequestTxopQueue` and `lmacReleaseTxopQueue`.
  - `lmacDiscardAgedMSDU`, `ppRecycleAmpdu` and `ic_reset_rx_ba`.
- **D1:** none of the linked TXOP/AMPDU bodies was entered.

`lmacSetTxFrame` reaches the TXOP queue request only for frames whose descriptor flags and per-node state meet conditions that AC_VI/AC_VO uplink alone did not. Finding which writer sets them is open.

## libpp downlink image: legacy TXOP, downlink AMPDU, busy stop, heap-exhausted teardown (2026-12-19)

This round follows the coordinator-approved design.

**TXOP gate (desk scan).** `lmacSetTxFrame` asks for a TXOP queue only when the peer's rate-control PHY type is the non-HT legacy code. `ic_set_trc` writes that code at association from `ieee80211_phy_type_get`, and only rate-control code writes it. Every earlier round associated HT, so this image associates once in 11b/g.

### Rounds
- **DL1** (`libpp/dl-dl1-20261219T164112/`) is a normal image with `C3_DOWNLINK_WORKLOADS`, last in the default chain:
  - (i) An 11b/g association, negotiated as 11g, with AC_VI and AC_VO uplink.
  - (ii) The host sent ordinary Ethernet frames through our AP to the board for 8 s.
    - The count-only promiscuous callback saw about 2,400 of about 2,480 frames aggregated.
    - The AP's own status showed a TX block-ack session on TID 0. CANDHOST delba then tore it down.
  - (iii) `esp_wifi_stop` ran with uplink frames still queued.
  - (iv) The final restore, stop and deinit ran with the heap exhausted through `malloc` to about 300 bytes. All returned 0 in both images.
- **DL2** (`libpp/dl-dl2-20261219T164751/`) is the same image with `C3_ROM_OVERRIDE_ONLY` set to the 9 group-D bodies and `C3_ROM_OVERRIDE_TABLES=c`, as in D2.

Both rounds passed in both images. Reconnect retries were 0/0 in DL1 and 1/0 in DL2, so neither round is flagged.

The `rig_traffic.py` helper now sends without blocking. Earlier, a stalled AP queue made a 1 s send outlast the capture tool's 30 s limit; that was the old "time-outs on the bench card".

### Promoted candidate → whole (4, libpp)
- **DL1, coverage:** `ppCalTxopDur` (caller `lmacSetTxFrame`).
- **DL2, override coverage:**
  - `lmacRequestTxopQueue` and `lmacReleaseTxopQueue` (caller `lmacSetTxFrame`);
  - `lmacDiscardAgedMSDU` (ROM caller).

README counts: libpp 585 whole / 335 candidate; total 2,684 / 5,637.

### Not reached
- `ic_reset_rx_ba`, although downlink AMPDU happened and the AP tore its session down.
- `lmacStopTransmit` and `ppDirectRecycleAmpdu`, although frames were queued at stop.
- `hal_mac_fill_hwtxop`, `lmacProcessTxopQComplete` and `lmac_record_txtime`.
- `ppRecycleAmpdu`, `lmacReachLongLimit` and `lmacReachShortLimit`.

### Disposition
`pp_delete_task_manually` is now **rig-gap** (`libpp/dispositions.json`). It is an allocation-failure or queue-full arm of `pp_delete_task`. Step (iv) exhausted the heap and still did not reach it, and failing exactly that allocation needs fault injection the public API does not offer.

## libpp group C: TKIP and PMF (2026-12-19)

These rounds follow the coordinator-approved design. Group C bodies are all linked C, so each round is a single normal image. Both rounds passed in both images with no reconnect retries.

### Rounds
- **C1** (`libpp/sec-c1-20261219T175441/`) uses `C3_SECURITY_WORKLOADS` against our own TKIP-only NetworkManager AP. The AP had a throwaway PSK, was saved nowhere and was deleted on teardown. No fragmentation threshold was set on either side.
  - Under this option only, the station's threshold is WPA_PSK. The stack grades an RSN TKIP-only BSS as WPA_PSK and refused it at the default WPA2_PSK threshold.
  - The count-only callback saw about 936 TKIP data frames per image, **0 fragmented**.
  - Two more steps followed: a disconnect with uplink queued, and a stop while unacknowledged ESP-NOW frames to the rig AP's address were still retrying on channel 6.
  - The SoftAP-client step (`C3_SOFTAP_PMF`) ran on channel 6. The probe moves its SoftAP from the scan channel to the other home channel before the host joins; the coordinator accepted this as a bench channel.
- **C2** (`libpp/sec-c2-20261219T182031/`) uses `C3_SOFTAP_CLIENT`, `C3_SOFTAP_PMF` and `C3_SOFTAP_STAY`. The board SoftAP required PMF and stayed on channel 1. Our card was its only client:
  - it joined with PMF required;
  - it left with its own protected deauth;
  - it rejoined.

### Results
- **Promotions:** none.
- **Held:** 3 bodies, held (private); see coordinator.
- **Rig-gap** (`libpp/dispositions.json`, with the reasons and attempts):
  - `lmacStopTransmit` and `ppDirectRecycleAmpdu`. The drain analysis shows the final `esp_wifi_stop` idles the hardware queues before they are checked, and two busy-stop attempts failed.
  - `lmacProcessTxseckiderr`.
  - `ppTxFragmentProc`, `ppAssembleMicHdr`, `getle32`, `putle32` and `xswap`. Transmit fragmentation is not configurable through the public API.
  - `ic_is_mgmt_hwdecr_enabled`, `wdev_is_mgmt_hwdecr_enabled` and `hal_crypto_mgmt_rx_enabled`. They were not entered in C1 or C2.

## libpp power-save leftovers (2026-12-19)

### `pm_disable_dream_timer`: promoted candidate → whole
- **How it is reached.** It is ROM-bound, and the flash `pm_rx_data_process` calls it directly. The call happens when a station in power save receives the last DTIM-buffered group frame (More Data clear). A2 sent no group traffic, which is why it was missed there.
- **Round.** The round is `libpp/pm-p1-20261219T190028/`. It combined:
  - the existing `C3_PS_BCAST_PROBE` workload (modem sleep, with ARP broadcasts from our AP's own interface held for DTIM);
  - `C3_ROM_OVERRIDE_ONLY=pm_disable_dream_timer` with ROM tables.
- **Result.** Both images passed with no reconnect retries. The body was reached with caller `pm_rx_data_process`.
- **Counts.** README counts are now libpp 586 whole / 334 candidate; total 2,685 / 5,636.

### Parked: `pm_is_waked` and `ppCheckTxQIdle`
Both need a non-root mesh node in mesh power save:
- In flash, `pm_is_waked` is reached only on a non-root mesh node, from `ppProcessTxQ` and the `esp_mesh_*` power-save paths.
- `pm_sleep` calls `ppCheckTxQIdle` only on a non-root mesh node with a mesh power-save type set.
- The ROM readers of their table slots are unbound ROM copies.

The rig can build a two-node mesh (the meshscen rounds), so this is a matter of board availability, not a rig gap. They ride on the libmesh mesh power-save round.

## libpp remaining items: desk gate analyses (2026-12-19)

- **`lmacReachLongLimit` and `lmacReachShortLimit` are no-c3-caller** (`libpp/dispositions.json`). Their only references are table slots, and only ROM `lmacDiscardMSDU` and ROM `lmacEndFrameExchangeSequence` read those slots. Both readers are unbound in a normal image. Neither is called from anywhere in ROM rev0, rev3 or rev101: each is referenced only by its own jump stub, and nothing references the stubs.
- **`lmac_record_txtime` joins group E (FTM)**, deferred with it. `lmacTxDone` calls it only when `g_wifi_menuconfig` word +64 has bit 3 set. That word is `feature_caps`: the FTM and BSS max idle checks read bits 2, 3 and 8 of the same word, matching `CONFIG_FEATURE_*_BIT`. Bit 3 is `CONFIG_FEATURE_FTM_RESPONDER_BIT`.
- **`pm_is_waked` and `ppCheckTxQIdle` stay parked** until a two-node mesh round with a second board of the same kind.
  - The new opt-in mesh scenario g makes this board the non-root child of a stock fixed root, with mesh power save.
  - With an ESP32-C6 as the stock root, the mesh did not form in two attempts, and the child's network search never saw a mesh AP from the root. In the second attempt the root ran without mesh power save.
  - **Likely cause** (inferred from the later C3-to-C3 attempts, not tested on the C6): a child with mesh power save enabled does not see a network whose root has it off.
    - With a second C3 as root and power save off, the child again saw no mesh AP.
    - With power save on at the root, it joined.
    - The earlier interop guess is withdrawn.
  - **A second problem:** in that C3-to-C3 attempt the child lost its parent after the first data batch under power save (a weak link, with both boards on one bench at ≤10 dBm). A blocking mesh send then stalled the run before the coverage dump.
    - Scenario g now sends without blocking and passes once joined.
  - Both boards were restored to their factory images, with read-back.

## libpp TXOP bookkeeping: saturating legacy round, two rig-gaps (2026-12-19)

**Round.** `libpp/dl-dl1s-20261219T220334/` is the downlink image (normal build) with the new opt-in `C3_TXOP_SATURATE`. After the 11g association it sends an unpaced AC_VI burst: 2,000 frames, with the TX queue full 101 times. Both images passed (source 1 reconnect retry, not flagged).

**Result.** `hal_mac_fill_hwtxop` and `lmacProcessTxopQComplete` were not entered, so both are now **rig-gap** (`libpp/dispositions.json`). Both act only in a TXOP queue state that no public sequence produced.

## libpp mesh scenario g: pm_is_waked and ppCheckTxQIdle whole (2026-12-19)

**Setup.** Two C3 boards: the board under test is the non-root child, and a second C3 runs stock ESP-IDF as the fixed root with mesh power save. Conditions:
- channel 1 with no channel switch;
- both nodes capped at 10 dBm, read back;
- a random mesh ID and password per round, and no router;
- both boards' images checked before the round and restored after, with read-back.

The child joins at device duty 100 and then sets 10. With the scenario's non-blocking sends, both images passed in both rounds. Pings were not answered under power save, but the child stayed joined, and the targets do not need data.

**Rounds.**
- **gnorm** (`libpp/meshg-gnorm-20261219T233130/`; instruments `libpp.a@2/8`): `ppCheckTxQIdle` entered, caller `esp_mesh_pm_tbtt_timeout_process`.
- **gover** (`libpp/meshg-gover-20261219T233930/`; `C3_ROM_OVERRIDE_ONLY=pm_is_waked`, ROM tables, instruments `libpp.a@5/8`): `pm_is_waked` entered, caller `ppProcessTxQ`.

**Counts.** README counts are now libpp 588 whole / 332 candidate; total 2,687 / 5,631.

## libpp strength: esf_buf_alloc_dynamic partial -> strong (2026-12-19)

**The open site.** 0x1d6 is the zero arm of the failure undo: an allocation that incremented the used counter, then failed, finds the counter at 0. The census answered how that can happen:
- **An unmatched decrement: impossible.** Every runtime write of a limit is nonzero: init writes the configured value or a default, and mesh start writes 64 or 128. So a limit never changes from 0 at runtime.
- **The counter reset: possible.** `esf_buf_free_static` resets the counter to 0. It runs only from Wi-Fi deinit (after `esp_wifi_stop`) or an init failure. An application task's socket TX can still be inside the allocation when another task's stop and deinit reach that reset.

**Ruling.** The coordinator ruled the race in domain (2026-12-19).

**The case.** `oracle/rv32/case_families/wave31.py` adds the witness: a type-2 allocation (limit 32) that fails, with `read_seq` modelling the reset (the counter reads 0 before the increment and 0 again at the undo). The outcome is a skipped decrement only.

**Result.** 9/11 both ways. The two remaining one-way sites (0x166, 0xa8) already had approved infeasibility proofs, so the body is now strong (`tools/ledger_sync.py`; receipt reproduced after the 0x1d6 exemption entry was removed). README counts: libpp strong 904 / partial 16; total strong 6,127 / partial 1,787.

## libpp strength: PROOF-started without lemma M (2026-12-20; review 46)

`strength/PROOF-started-lemmafree.md` re-argues `pm_coex_tbtt_process` without lemma M. Review 46
ruled:
- **0x7c: approved** (`tools/infeasible_sites.json`). Under the default sdkconfig
  `coex_status_get_wrapper` returns 0, so the block holding 0x7c never runs.
- **0x11e: approved.**

The body stays partial (13/16).

## libpp strength: pm_allow_tx partial -> strong (2026-12-20)

0x38 (the re-read of `g_mesh_is_root`) is reached both ways by wave42's read_seq race case, which
now counts (coordinator ruling, 2026-12-20). The writer is a caller of the public
`esp_mesh_set_parent`/`esp_mesh_set_type` during `esp_mesh_start`'s window: `g_mesh_is_started` is
already 1, but the mesh network task (priority 15) has not yet run. In that window both APIs write
directly in the caller's task. The case comment cites each precondition, including the stated
assumption that app tasks at priorities 16-22 keep the network task waiting through the
association and the first doze. The outcome is benign. 6/6 both ways (`tools/ledger_sync.py`;
receipt reproduced at the case commit). README counts: libpp strong 905 / partial 15; total strong
6,128 / partial 1,786.

## libpp hal_tsf.o desk pass (2026-12-21, pp-desk-1)

All 61 hal_tsf.o entries with a coverage other than whole were checked. The details are in
[`libpp/hal-tsf-desk/README.md`](hal-tsf-desk/README.md).

**Results:**
- **58 no-c3-caller bodies:** reconfirmed (refscan and romidf re-run).
- **`tsf_hal_set_counter_value`:** no-c3-caller (transitive; coordinator 2026-12-21). Its only referrer is the
  dead `tsf_hal_set_time`.
- **`hal_set_sta_tbtt_interval` and `hal_set_sta_tbtt_ahead_time`:** disabled-by-esp-idf under the
  coordinator's 2026-12-21 ruling, "gates whose only nonzero source is compiled-out code". Each
  is called only from a live `pm.o` body, behind the `_coex_status_get` OS-adapter gate, which is
  0 without coexistence (default sdkconfig). For the second body, a writer census rules out the
  non-coex trigger.

If coexistence images are ruled in domain, the alternative is board scenario "coex-tbtt".

No board proposals in the default domain, and nothing held.

## libpp strength census: 15 partial bodies, one proof for review (2026-12-21)

Lane `claude/pp-strength`. `tools/regress.py --archive libpp.a --case-edges` at origin/main
`5a37421b` grades all 15 partial bodies (15/15 pass). They have 31 one-way sites and no
never-executed sites. `strength/census.json` classifies every site:

| Class | Sites |
|---|---|
| infeasible (approved, `tools/infeasible_sites.json`) | 9 |
| held (private); see coordinator | 17 |
| terminal (`no-c3-caller`: ppAddTimCount ×3, wDev_IndicateAmpdu ×1) | 4 |
| proof for review | 1 |

- **For review:** `strength/PROOF-hal_crypto_set_key_entry-0x160.md`. 0x160 (`beq s0,s1`) is an
  intraprocedural corollary of the approved 0x24 entry: on the aligned-key path, s0 and s1 both hold
  the caller's key pointer and nothing in the shared tail writes either. The proof stands or falls
  with 0x24.
- **No body can become strong in this pass.** Every body with a caller keeps at least one site that
  cannot close in this pass.
- No in-domain case is possible for any non-held site: 0x160's fall-through exists only on the
  beyond-domain unaligned-key path.
- **Ledger:** unchanged.

## libpp strength: review 60 recorded; hal_crypto_set_key_entry partial -> strong (2026-12-21)

Infeasible review 60 (`strength/infeasible-review-60/REVIEW.md`) ruled:
- **0x160: approved** with text changes, which the proof now applies (the `wifi_log` reach on the
  aligned path, 0x160's sole predecessor 0x15c, and the retail `memcpy` leaf).
- **0x3a: unreached** under the approved 0x24 entry, by dominance alone. This is a control-flow
  fact only, and it is withdrawn with 0x24.

Both sites are in `tools/infeasible_sites.json` (reviewer `infeasible-review-60`). After
`tools/ledger_sync.py` (regress 1/1 pass; `--without-evidence`), hal_crypto_set_key_entry is strong
at 5/9, with infeasible sites 0x24, 0x3a, 0x5a and 0x160. README libpp row: strong 906, partial 14.

## Triage (2026-12-21): one status for every candidate, and the libpp board queue

[`triage-20261221.json`](triage-20261221.json) gives each of the 328 libpp ledger candidates on main
exactly one status. [`triage-20261221/build_triage.py`](triage-20261221/build_triage.py) builds it
from the ledger, `dispositions.json`, `desk-3.json`, and the decisions in the script. It is the libpp
counterpart of `../libnet80211/triage-20261221.json`. The script also writes this triage's terminal
entries, and desk 3's, into `dispositions.json`. No unmerged ref carries libpp state:
`claude/c3-reach`'s rounds apiz5 and apiz6 instrument libnet80211 only, and every pp-desk branch is
merged.

The coordinator ruled on this triage's questions on 2026-12-21, and the second commit applies the
rulings:
- `wdev_process_tsf_timer`: rig-gap, accepted.
- `wDev_ftm_record_t2t3`: disabled-by-esp-idf.
- Desk 3's 28 terminal entries are copied into `dispositions.json` with source tags.
- No opt-in round for the MAC power-down callees. A caller census decides them instead (below).
- PP4: only our own devices' control frames count.
- Two held bodies get no reach round (held (private); see coordinator).

| Status | Bodies | Meaning |
|---|---:|---|
| disposed | 275 | in `dispositions.json`. 247 cite their commit and README section (2 are the ROM-equivalence R3 rulings, `5588f8a9`). 28 come from `desk-3.json` (15 no-c3-caller, 11 disabled-by-esp-idf, 2 rig-gap), copied with source tags |
| disposed-new | 8 | `wdev_process_tsf_timer` (rig-gap), `wDev_ftm_record_t2t3` and the six MAC power-down callees (disabled-by-esp-idf); below |
| reached-pending-merge | 0 | |
| held | 8 | held (private); see coordinator |
| already-run-not-entered | 7 | a libpp-instrumented round ran the route; the row says why it missed and what fixes it |
| board-route | 25 | no libpp-instrumented round has run the route; the row names its queue round |
| blocked | 5 | PP-D1 desk census (3 `rcGet*HighestRateIdx`), analysis debt (`esf_buf_recycle_default_handler`, `wDev_ftm_set_t1t4`) |
| untriaged | 0 | |

A round counts as having run a route only if it instrumented the body. Before apiz3, libnet80211
rounds carried no libpp coverage, so those that called a libpp route's public API (apih for
`esp_wifi_config_11b_rate`, apiy and apiz1 for `esp_wifi_statis_dump`, apiy and apiz5 for LR) are
noted in the rows, not counted. apiz3 and apiz3b carried libpp shards 1, 4, 5, 7 and 8.

### New dispositions

- **`wdev_process_tsf_timer`, rig-gap.** `wDev_ProcessFiq` calls it on interrupt-status bits 0x1e0.
  That is the trigger of `pm_on_tsf_timer`, which this body posts. Desk 3's store census of the
  enable register found only no-c3-caller writers, and the coordinator ruled `pm_on_tsf_timer`
  rig-gap on that census.
- **`wDev_ftm_record_t2t3`, disabled-by-esp-idf** (the 2026-12-21 ruling "the FTM initiator API
  does not link in a default build"). It needs a received unicast FTM frame addressed to the board.
  `wDev_ProcessRxSucData` passes only interface-matched frames to `wDev_record_ftm_data`. A peer
  sends such a frame only in reply to the board's own FTM request, and that code does not link by
  default. apiz3b instrumented the body and did not enter it.
- **The six MAC power-down callees, disabled-by-esp-idf:** `hal_beacon_ie_crc_get`/`_set`,
  `hal_disable_mac`, `hal_enable_mac` and `hal_ba_session_store`/`_restore`.
  - **Flash callers.** Each is called only from `wdev_mac_special_reg_store`/`_load` or
    `wdev_mac_sleep`/`_wakeup`. Those are called only from `pm_mac_sleep`/`_wakeup`, or through
    `pp_wdev_funcs` slots read only by their own ROM copies.
  - **ROM binding.** All of these callers are ROM-bound.
  - **How `pm_mac_sleep`/`_wakeup` are entered:**
    - from ESP-IDF's MAC/BB power-down callbacks, which are registered only under `CONFIG_MAC_BB_PD`
      (renamed `ESP_PHY_MAC_BB_PD`; default n);
    - from libnet80211's `wifi_hw_start`/`_stop` and `wifi_rf_phy_enable`/`_disable` (flash, and the
      ROM copies through slots +592/+588). Each call is gated on `g_mac_sleep_en`. Its only writer is
      `esp_wifi_internal_set_mac_sleep`, which ESP-IDF calls only under that option, and ROM only
      reads it;
    - from rev0 ROM `ppTask`'s +592 read. That read is gated on a flag that only
      `wdev_mac_sleep`/`_wakeup` write.
  - **Tools.** The census used `refscan.py`, `desk-3/wdevslots.py`, `romslots.py` and
    `romcallers.py`, plus anchor scans of `g_mac_sleep_en` and `wDevMacSleep`.
  - **ps-a2** was an opt-in image, which is why it could run them. P-MACSLEEP is dropped from the
    queue.

### What the earlier rounds missed

- **tw1 step H** ran APSTA with the SoftAP on 6 and the STA joining our AP on 1, under full libpp
  coverage.
  - It entered none of `ic_get_next_bcnoffset`, `wDev_Get_Next_BcnOffset` or `is_off_channel`, and
    the JTAG breakpoint on `pm_enable_send_wake_null_on_channel` did not hit.
  - libnet80211 was not instrumented, so which gate failed is not shown.
  - tw1 set `WIFI_PS_NONE` just before the step, and no station was associated with the SoftAP.
    PP1-C changes the first, and Q2's ride-along changes the second.
- **meshg-gnorm** reached `pm_is_dream`'s caller with only `libpp.a@2/8` instrumented.
  `pm_is_dream` is in shard 6.
- **The coex-station round** (snowball 07) ran `pm_coex_go_to_sleep` with the retail body linked.
- **dl1 and dl1s** associated in 11g with saturating uplink. `rcUpdatePhyMode` and `rcUpdateRate`
  ran, but `rcUpdateRate`'s rc+14 == 2 arm did not, so `rc11GRate2SchedIdx` waits on the PP-D1
  writer census.

### Board queue (it waits while board work is paused)

Shard numbers are `libpp.a@K/8` under the current ledger (`tools/coverage_sources.py`). They match
apiz3/apiz3b.

| Order | Round | Bodies | What |
|---:|---|---:|---|
| 1 | **PP1** | 24 | One board and our AP, full libpp coverage, JTAG attached. I: `esp_wifi_statis_dump` (P-STATIS), `esp_mesh_set_6m_rate` (P-6M), `esp_wifi_config_11b_rate` (P-11B) before start. J: join (`ic_set_bssid`, JTAG). P: 11b-only, 11bg and LR protocols with uplink (P-LR; the 11b/11g `Rate2SchedIdx` pair if rc+14 allows). B: `esp_wifi_set_band_mode` while connected. C: APSTA with default PS, SoftAP on 1, STA to our AP on 6, scan at CONNECTED (P-CSA and the wake-null pair). K: keep-alive during a long passive scan (P-KEEPALIVE-SCAN). R, last: smallest `static_rx_buf_num` and a downlink burst (P-RXEXHAUST). |
| 2 | **PP2** | 2 | A normal image with `C3_ROM_OVERRIDE_ONLY=ic_ebuf_recycle_tx,lmacRxDone` and JTAG plain breakpoints on the default chain (P-ROMOV-JTAG). No light sleep, no opt-in Kconfig. |
| 3 | **Q2+pp** | 2 (+4) | Rides on n80 Q2 (measured SoftAP, two C3 stations, LR) with shards 2, 4, 6 and 8: `rcLoRaRate2SchedIdx` (LR phymode). Extra last step: the measured STA joins our AP on 6 with stations associated, giving CSA (`ic_get_next_bcnoffset`, `wDev_Get_Next_BcnOffset`) and `ic_update_trc_params` (P-SOFTAP-CHAN). Also P-LR on the AP side. |
| 3 | **Q3+pp** | 1 (+2) | Rides on n80 Q3 (mesh): a scenario-g phase with shard 6 (`pm_is_dream`); M4 with shard 8 gives `is_off_channel` from the wake-null timer that apif-b entered on the child (plus JTAG `pm_enable_send_wake_null_on_channel`). |
| 4 | **PP3** | 1 | Rerun `apps/coex-station` with `pm_coex_go_to_sleep`'s C linked. |
| 5 | **Q1+pp** | 1 | Rides on n80 Q1 (our hostapd AP) with shard 4: `pm_on_probe_resp_rx` (beacons stopped, probes answered; precheck, else rig-gap). Q1's phase S could also carry P-KEEPALIVE-SCAN as an idle variant. |
| 6 | **PP4** | 1 | P-CTRLFRAME. Only our own devices' control frames count. A count-only bench check comes first: do our AP card or C3 peers send subtypes 0-7, 14 or 15? If none do, `wDev_IndicateCtrlFrame` is rig-gap with no round. |

Q4 (OWE) carries no libpp route. The queue covers all 32 board-route and already-run-not-entered
bodies.

**Prerequisites.**
- **PP-D1 (desk):** an anchor-aware writer census of rc+14 and of `ic_set_trc` config byte +25.
- **AD-1, AD-2 (points-to):** analysis debt.

**Not queued.**
- **P-MACSLEEP:** disposed.
- **P-FTM-INIT/RESP:** done in apiz3/apiz3b; the rest is disposed.
- **`pm_illegal_beacon_logger`:** rig-gap.

**Rig constraints.**
- Nothing in the queue injects or crafts frames, and only our own devices' frames count.
- No libpp route needs a power-on reset, so none waits on an owner replug (unlike P-SAR2-COLD).

**Regenerate** (this also rewrites `dispositions.json` and is idempotent):

```sh
python3 -B evidence/c3-snowball-08/libpp/triage-20261221/build_triage.py
```
## libpp refresh: one-way-site census of the 14 partial bodies (2026-12-21)

Lane `claude/pp-refresh`. This applies the libnet80211 refresh method to libpp; the details are in
[`libpp/refresh/README.md`](refresh/README.md). A full regrade of libpp.a at 046e03f5 (920/920
accepted) leaves `tools/ledger_sync.py` nothing to apply, so the 14 ledger partials are libpp's
whole partial set. Their 27 one-way sites:

| Class | Sites |
|---|---:|
| approved (`tools/infeasible_sites.json`) | 7 |
| no-c3-caller (body) | 4 |
| held (private); see coordinator (counts only) | 16 |

No site closes by a case or a proof in this pass, and the ledger is unchanged. The approved sites'
premises were re-checked with the 2026-12-21 tools: a flow-insensitive slot-reader census (ROM and
flash), an anchor-aware direct-store scan of `g_pm`, and the writers' call contexts. Every check
agrees with the reviewed arguments.

**g_pm escape census (2026-12-22).** With globflow.py fixed (termination, worklist-order
independence, untracked values and frame escapes; `libnet80211/globals/rerun-20261222/`), the census
of `g_pm`+11 and +15 over all archives and ROMs has 155 escape sites, the same in every order tried.
52 timer-object sites are now settled by the ets_timer extent (the ETSTimer at +180 or higher), 47
by the OS-adapter slots' declared arity and 1 as console text; 48 stay open (1 timer argument, 5
mesh-quick, 42 ROM) and 7 are candidates. So `pm_handle_tbtt_interval` 0x24 and
`pm_coex_tbtt_process` 0x11e still need a re-review. The table and what would close each group are in
the refresh README.

**Hold (coordinator ruling, 2026-12-22).** `pm_handle_tbtt_interval` and `pm_coex_tbtt_process`
carry `strength_hold` "re-review pending: g_pm escape rows (2026-12-22)" in the ledger, with a
dated note. Both were already `partial` (held sites), so strength and the README counts do not
change; the hold keeps `tools/ledger_sync.py` from raising them on the 0x24 and 0x11e approvals
until the re-review.

## libpp sweep2: post-audit census of the partial bodies (2026-12-22)

Lane `claude/pp-sweep`; details in [`libpp/sweep2/README.md`](sweep2/README.md). The 14 partial
bodies were regraded at a6f195e8 (14/14 passed, coverage equal to the ledger), and their 27 one-way
sites classed under the 2026-12-22 rulings:

| Class | Sites |
|---|---:|
| approved (`tools/infeasible_sites.json`) | 4 |
| domain-excluded: terminal no-c3-caller (body) | 4 |
| case debt / guarded-args (review 78) / analysis debt | 0 |
| held (private); see coordinator (counts only) | 14 |
| `strength_hold` bodies of another lane (counts only) | 5 |

No site closes, and the ledger is unchanged. The one global-writer premise outside the holds,
M' for `ppTxPkt` 0x16c/0x1b0 (the `esp_mesh_quick_funcs`+128 callback slot), was re-run with the
order-independent globflow. It finds the proof's two writers and no INDEXED or escape row.

## libpp board round pp1 (triage PP1): 15 bodies whole (2026-12-22)

Round PP1 of the libpp triage board queue (`triage-20261221.json` on `claude/pp-triage-2`), run as
probe scenario `pp1` (`tools/leaf-campaign/probe.c`, `C3_MESH_SCENARIO=pp1`). Evidence:
`pp1-20261222T012248/` (`run.json`, `outcome.json`, `coverage.json`, `reached.json`, `round.json`); the JTAG
run is registered in `tools/reach_receipts.py` `JTAG_PLAIN_RUNS`.

**Conditions.** One board (the measured board) and our own hostapd AP (`security_ap` wpa2-plain) on channel 6 at the
bench card's floor (reported 3.0 dBm). The board's SoftAP ran on channel 1 (phase C) or 6 (phase P) only.
After every init the board sets a manual country of channels 1-6, and every scan names channels 1 and/or
6. C3 TX is capped at 10 dBm and read back after every start and mode change (40 quarter-dBm each time).
AP-to-board traffic is ordinary EtherType 0x88b5 frames through the AP's data path (`rig_traffic.py`,
10 s). Nothing is crafted or injected; counts only. The SSID and passphrase were per-round random and
deleted with the builds and build logs. The factory image was read back before the round and written
back and read back afterwards (factory-ok).

**Image.** One image carries both `C3_COVERAGE_ARCHIVES=libpp.a;libnet80211.a;!ieee80211_sta_new_state`
(1,161,264 bytes), so phase C's libnet80211 gate is visible without a second run. JTAG plain breakpoints
(`jtag_breakpoints.py --attach`) on `ic_set_bssid` and `pm_enable_send_wake_null_on_channel`, source
image only. Retail and source both passed every phase (8 joins each).

**JTAG note.** openocd reset the target when it attached (its log: "Memory protection is enabled. Reset
target to disable it"; reset cause 3). The source image's first boot therefore stopped in phase J, and the
board ran the whole scenario again from phase I with the breakpoints armed. That complete second pass passed;
the coverage dump and the `ic_set_bssid` hit (phase J) both come from it. After that hit gdb's batch script
ended and detached, so `pm_enable_send_wake_null_on_channel` was armed only until phase J. Its caller
`send_wake_null_timeout_process` was not entered in the pass either (coverage).

**Promoted candidate → whole (15, libpp):**
- I (P-STATIS): `dbg_lmac_statis_dump` (caller `esp_wifi_statis_dump`), `dbg_lmac_rxtx_statis_dump`,
  `dbg_lmac_hw_statis_dump`, `dbg_lmac_diag_statis_dump`, `dbg_lmac_ps_statis_dump`, `esf_buf_statis_dump`
  (caller `dbg_lmac_statis_dump`);
- I (P-11B): `ic_set_bar_rate`, `ic_trc_update_def_rate` (caller `esp_wifi_config_11b_rate`), `ppSetBarRate`,
  `rcSetBarRate`, `trc_update_def_rate`;
- I (P-6M): `esp_mesh_set_6m_rate` (the app's call);
- P (P-LR): `wDev_enable_low_rate` (caller `ieee80211_phy_init`), `hal_mac_enable_low_rate`;
- J: `ic_set_bssid` (JTAG, caller `wifi_set_rx_policy`).

**Ran, not entered (9 of the 24 PP1 bodies):**
- C: `cnx_softap_csa` ran, but `ic_get_next_bcnoffset` and `wDev_Get_Next_BcnOffset` were not entered.
  No station was associated with the SoftAP, which is what Q2+pp adds.
- B and C: `wifi_set_band_mode_process` ran, but `is_off_channel` was not entered.
  `send_wake_null_timeout_process` did not run, so `pm_enable_send_wake_null_on_channel` was not
  reached either (see the JTAG note). Both go next to Q3+pp (M4).
- K: `pm_keep_alive_timeout_process` and `scan_op_end` both ran (25 scans of 1,500 ms on channel 6 across
  the keep-alive time), but `pm_coex_customized_wifi_time_slice` was not entered.
- R: with `static_rx_buf_num` 2 (the Kconfig minimum; no smaller value was tried), `rx_ba_win` 4 and 10 s
  of AP-to-board frames (3,000 sent), `wDev_AppendRxBlocks` ran but `hal_mac_rx_set_base` was not entered.
  `wdev_dump_rx_linked_list` was not entered either; the triage makes that rig-gap (a MAC stall the
  rig cannot induce).
- P: neither `rc11BRate2SchedIdx` (11b-only join, 10 s of uplink) nor `rc11GRate2SchedIdx` (11b/g) was
  entered. `rcUpdateRate` ran, so the rc+14 == 2 arm is left to the PP-D1 census, as the triage planned.

## libpp board rounds pp2 and pp2b (triage PP2, P-ROMOV-JTAG): 2 bodies whole (2026-12-22)

The two PP2 bodies are ROM-bound and coverage does not instrument them. They were measured with JTAG plain
breakpoints on a ROM-override image. The image is `C3_ROM_OVERRIDE_ONLY=ic_ebuf_recycle_tx;lmacRxDone`,
`C3_ROM_OVERRIDE_TABLES=rom`, with no coverage instrumentation, no light sleep and no opt-in Kconfig. Both
breakpoints resolve to IRAM (0x4038xxxx), so they sit on our linked C, not on the mask-ROM copy.

The workload is the station chain of scenario `pp1`: start, joins, uplink and AP-to-board frames, on our
hostapd AP on channel 6. The conditions are those of round pp1 (channels 1 and 6 only, TX 10 dBm read back,
factory image restored and read back). Retail and source passed in both rounds. Evidence:
`pp2-20261222T013715/` and `pp2b-20261222T014851/` (`run.json`, `outcome.json`, `reached.json`, `round.json`);
both runs are registered in `tools/reach_receipts.py` `JTAG_PLAIN_RUNS`.

**Promoted candidate → whole (2, libpp):**
- `lmacRxDone` (pp2; caller `wDev_IndicateFrame`);
- `ic_ebuf_recycle_tx` (pp2b; caller `ieee80211_free_beacon_eb`, at the phase P disconnect).

**JTAG notes (`round.json`).**
- In both rounds openocd reset the target when it attached ("Memory protection is enabled. Reset target
  to disable it"). The first boot stopped in phase J, and the whole scenario then ran again with the
  breakpoints armed.
- In pp2, after the `lmacRxDone` hit, gdb reported the next halt at `ic_ebuf_recycle_tx`'s entry and
  detached without resuming, because its batch script had ended. The chip stayed halted until the
  operator removed the breakpoint and resumed it through openocd's telnet port. That halt is in
  openocd's log only, so it gives no receipt.
- pp2b re-measured `ic_ebuf_recycle_tx` alone. With one breakpoint per run, gdb prints the hit and the
  board runs on.

## libpp board round pq2 (triage Q2+pp): the SoftAP CSA pair whole (2026-12-22)

This is the Q2 ride-along: probe scenario `pq2` is z8 (n80-triage Q2 without the A-MSDU sender, as
round apiz8) plus a last step. With both of our C3 stations associated, the board's STA joins our hostapd
AP on channel 6. The SoftAP then moves from channel 1 to 6 with a channel switch announcement. Both
stations stayed associated through it (2 before, 2 after, in retail and source).

The coverage is `libnet80211.a;!ieee80211_sta_new_state;libpp.a`: all of libpp in one image (1,279,696
bytes), not the four shards the triage allowed for. Retail and source passed. TX was 10 dBm, read back
on all three boards. Every board was restored and read back (factory-ok / as-found-ok). Evidence:
`pq2-20261222T020038/`.

**Promoted candidate → whole (2, libpp):** `ic_get_next_bcnoffset` (caller `cnx_softap_csa`) and
`wDev_Get_Next_BcnOffset` (caller `ic_get_next_bcnoffset`). Round pp1's phase C had no associated station,
so it did not open this gate.

**Not entered:**
- `ic_update_trc_params` (P-SOFTAP-CHAN): `ieee80211_update_channel` ran (its first recorded caller was
  `ieee80211_ht_updatehtcap`; coverage records only the first caller). The triage's open question (the
  writer of node+172) decides whether this is rig-gap.
- `rcLoRaRate2SchedIdx`: not entered, although `rcUpdateRate` ran. The rc+14 arm is left to the PP-D1
  census.

## libpp board rounds q3m4 and q3g (triage Q3+pp): 2 bodies whole (2026-12-22)

These are the Q3 ride-alongs: the n80-triage mesh scenarios M4 and g. In both, the measured board is the
child of our peer C3's fixed root on channel 1, with no AP. Both rounds instrument
`libnet80211.a;!ieee80211_sta_new_state;libpp.a`, i.e. all of libpp, not the shards. Retail and source
passed in both. TX was 10 dBm, read back on both boards. Both boards were restored and read back
(factory-ok / as-found-ok). Evidence: `q3m4-20261222T021208/` and `q3g-20261222T022855/`.

**Promoted candidate → whole (2, libpp):**
- `is_off_channel` (q3m4; caller `send_wake_null_timeout_process`, which apif-b had entered on the child);
- `pm_is_dream` (q3g; caller `esp_mesh_pm_tbtt_timeout_process`).

**Not measured: `pm_enable_send_wake_null_on_channel` (naked source, JTAG only).** In q3m4 its caller
`send_wake_null_timeout_process` ran. Two JTAG attempts both failed for the same reason: after "C3JTAG
armed", gdb's final `continue` found the target already running ("Cannot execute this command while the
target is running"), so gdb exited and removed the breakpoint.
- The first attempt was attached to the running app (`--attach`); openocd's memory-protection reset
  intervened.
- The rerun used gdb's own `monitor reset halt`. It left the target running in the same way.

The same failure appears in earlier JTAG runs on this bench. The body stays open until the JTAG
procedure is fixed. The rerun's files are kept locally only; it adds nothing to the receipts.

## JTAG without gdb, and pm_enable_send_wake_null_on_channel re-measured (2026-12-22)

The gdb flow (`jtag_breakpoints.py` plus `riscv32-esp-elf-gdb -batch`) loses its breakpoints. openocd
resets the C3 when it examines a running app with memory protection on. gdb's final `continue` then finds
the target running and the batch script ends, so gdb detaches and removes every breakpoint. The log still
says "C3JTAG armed".

`tools/rom-override/jtag_ocd.py` (with `tools/test_jtag_ocd.py`) replaces gdb with openocd's Tcl port:
1. `reset halt`;
2. one hardware `bp` per target;
3. `resume`.

It prints "C3JTAG armed" only after every breakpoint was accepted and the target resumed. It then polls,
records each first hit as a `C3HIT` line, removes that breakpoint and resumes. The log format is
unchanged, so `jtag_reach.py` reads it as before.

**Round q3m4j** (`q3m4j-20261222T045906/`) is mesh M4 as in q3m4, with JTAG on
`pm_enable_send_wake_null_on_channel` and, as a positive control, `ic_set_bssid`.
- The control hit after "armed", so the breakpoints were live.
- The target was not hit, although coverage shows its caller `send_wake_null_timeout_process` and
  `is_off_channel` entered in the same pass.
- So the body stays a candidate: its own gate in `send_wake_null_timeout_process` did not open in M4.
- Retail and source passed, and both boards were restored and read back.
