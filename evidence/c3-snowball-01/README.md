<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 01: libbtbb.a

The snowball method finishes C3 verification one archive at a time, starting with the smallest
balance. This is archive 1: `libbtbb.a`, 35 bodies, all graded `strong`. All 35 were `candidate`
of class `linked-reach-unshown`.

| Outcome | Bodies |
|---|---|
| `whole`, with a reach receipt from a paired board round | 19 |
| proposed **no caller in any C3 configuration** | 13 |
| proposed **reachable only in a cert-test build** (`CONFIG_ESP_PHY_ENABLE_CERT_TEST`) | 3 |

The 16 proposals are in `dispositions.json`. Each gives the callers found, the sources searched and
the gate. They are proposals. The ledger keeps those 16 as `candidate`, and the coordinator decides
how to record them.

## Step 1: census before the board

`tools/caller_census.py --archive libbtbb.a` (new) wrote `census.json`. For each body it records:
- every relocation naming the body in the 15 pinned C3 archives, including data and rodata
  function tables and section-relative references, attributed to the function whose section holds it;
- the transitive roots;
- word matches in ESP-IDF v6.1.1 `components/` and `examples/` sources;
- the C3 ROM linker scripts and the rev0/rev3/rev101 ROM ELF symbols.

None of the 35 has a ROM name or a ROM address.

The census predicted three groups:
- 19 bodies on the normal BLE start-up path, one of them (`bt_bb_tx_cca_set`) only with BLE CCA mode on;
- 3 cert-test-only;
- 13 with no C3 caller.

The board rounds confirmed every prediction.

**Linked is not reached, and here not even linked.** The archive-out BLE image links only 20 of
the 35: the 19 above plus `bt_bb_v2_version`. The other 15 are absent from the link. This
corroborates the census but does not replace it.

Why the 15 are absent even though the libbtbb CMake block (`targets/esp32c3/baseline/CMakeLists.txt`,
`btbb_edits`) adds `LINKER:--undefined=` for all 35:
- The block does run for the BLE removed build: its `wifi-abi/btbb-<hash>` archive is generated.
- But `CMakeLists.txt` l.7480-7506 strip every `LINKER:--undefined=<sym>` from the `.elf`'s
  `LINK_OPTIONS` when `C3_LINK_GROUP=ON`, which `check-ble-workload.sh` always passes. The pins
  survive only as a response file with `C3_LINK_GROUP=OFF`.
- In `build.ninja` there is no `--undefined` for any libbtbb (or libcoexist) body.

The ledger's `linked-reach-unshown` class for those 15 is therefore stale for today's images.

## Step 2: images

All images were built with `tools/check-ble-workload.sh` on the build host, with `C3_BLE_ADV_ONLY=ON`,
in two configurations:

```sh
. ~/esp/esp-idf/export.sh
sdk/fetch-and-verify.sh && targets/esp32c3/gen/regen-data.py      # a git-archive copy lacks gen/data/
export C3_BLE_ADV_ONLY=ON                                        # and C3_BLE_HWCCA=ON for the hwcca set
tools/check-ble-workload.sh retail removed                       # retail + removed-plain
python3 -B tools/wrap_trace.py --elf <removed-plain>/c3_diagnostic.elf --archive libbtbb.a \
    --stems <the 35 ledger keys> [--first-caller] --out <wrap dir>
C3_WRAP_TRACE_DIR=<wrap dir> tools/check-ble-workload.sh removed  # removed-traced
```

`audits-and-limits.json` has the image SHA-256s and every audit. For every reconstructed image:
- link owners: 0 retail-owned, 0 of unknown owner;
- 0 bytes of retail radio code;
- libbtbb.a out of the link;
- data-verify PASS and bt-regions PASS.

`graded-built` passes on the default set. On the hwcca set it reports these 7 findings, verbatim,
and nothing else:

```
RUNS_FROM       r_ble_sw_cca_check_isr: ledger runs_from=stub; build resolved to rom: mark it "runs_from": "rom"
RUNS_FROM       r_lld_cca_alloc: ledger runs_from=stub; build resolved to rom: mark it "runs_from": "rom"
RUNS_FROM       r_lld_cca_data_reset: ledger runs_from=stub; build resolved to rom: mark it "runs_from": "rom"
RUNS_FROM       r_lld_cca_free: ledger runs_from=stub; build resolved to rom: mark it "runs_from": "rom"
RUNS_FROM       r_lld_hw_cca_end_isr: ledger runs_from=stub; build resolved to rom: mark it "runs_from": "rom"
RUNS_FROM       r_lld_hw_cca_evt_handler: ledger runs_from=stub; build resolved to rom: mark it "runs_from": "rom"
RUNS_FROM       r_lld_sw_cca_evt_handler: ledger runs_from=stub; build resolved to rom: mark it "runs_from": "rom"
```

These are `libbtdm_app` rows whose `runs_from` depends on the configuration:
- by default, `esp32c3.rom.ble_cca.ld` binds the names to 0 (stub);
- with BLE CCA mode on, that script is not applied and the names resolve to mask ROM, the same ROM
  code in retail and reconstructed images.

None of these is a libbtbb body. The coordinator ruled (2026-12-17) that they do not affect the
libbtbb receipt, and kept the ledger-model question as a coordinator item.

The hwcca layer changes the set of linked ledger bodies:
- 716 → 720 in total;
- libbtdm_app.a goes from 490 to 494 of 1,515;
- libbtbb.a is unchanged, with the same 20 bodies linked and wrapped.

## Step 3: board rounds (one C3, advertise-only)

Two paired rounds ran on one ESP32-C3 SuperMini (rev v0.4), each with three images in order:
retail, removed-plain (uninstrumented, for parity), and removed-traced. Each image:
1. initialises and enables the controller;
2. syncs NimBLE;
3. advertises connectably for 20 s at 0 dBm;
4. stops and prints its completion line.

No peer is used. `tools/ble-board-pair.py --adv-only` passes an image on its own markers and
requires every image to print the same `BLE PASS` step list (`pass_markers_match`).

**Why there is no peer.** The host adapter (hci0, through BlueZ) did not see the board in a retail
GATT check: the firmware reached `advertising`, but the scan found no advertiser under the board's
name within 30 s. The user-channel route was not tried, on the coordinator's instruction. Every
libbtbb body the census places on a C3 path runs at controller init or enable, so the coordinator
accepted an advertise-only workload instead.

| Round | Configuration | retail | removed-plain | removed-traced | Step lists match |
|---|---|---|---|---|---|
| `ble-adv-default-trace-20261217T165344` | default | passed | passed | passed | yes |
| `ble-adv-hwcca-trace-20261217T170508` | `sdkconfig.ble-hwcca` (`CONFIG_BT_BLE_CCA_MODE_HW=y`) | passed | passed | passed | yes |

Each round directory keeps the reduced `outcome.json`, `run.json` (image SHA-256s and workload
flags) and `coverage.json` (`tools/wrap_trace_report.py --tail-chains`, with the traced ELF's SHA-256).

Trace results:
- **default:** 20 linked, 18 entered. 17 are attributable: 16 by a direct call, and
  `bt_bb_rx_inter_opt` by the tail rule below. `bt_bb_tx_cca_set` was not entered, which the
  census predicted for the default configuration.
- **hwcca:** this round used `--first-caller` slots. 20 linked, 19 entered, all 19 attributable:
  - `bt_bb_tx_cca_set` ← `r_rf_rw_v9_le_init`;
  - `bt_agc_gain_max` ← `bt_bb_gain_set`, by a plain `jal`.
- **Negative control:** `bt_bb_v2_version` is linked and wrapped, and its slot stayed empty in
  both rounds. Both retail controllers call `bt_bb_v2_init_cmplx` with `li a0,0`, and retail
  `bt_bb_v2_init_cmplx` reaches `bt_bb_v2_version` only when that argument is non-zero.
- No traced body reads t0-t6 on entry.

## Two trace-method additions (shared scripts, opt-in, tested)

**`--tail-chains` (`tools/wrap_trace_report.py`; coordinator ruling 2026-12-17).** A body F entered
by a tail jump carries the return address of its grand-caller's call. Suppose the instruction ending
at that RA is a direct call in H to G (G or its trampoline). The report then walks G's tail closure
in the linked ELF the receipt cites:
- every direct jump or branch that leaves the function being walked;
- through trampolines (`j __wrap_X` → X) as well as plain functions.

F is attributed only when all three hold:
1. exactly one site in the closure jumps to F or `__wrap_F`;
2. nothing in the closure jumps indirectly, other than `ret`, and every target resolves to a sized
   symbol (an indirect *call* writes a fresh `ra` inside the closure, so it cannot produce an F
   entry carrying H's RA);
3. G itself was traced in the same run with the same RA.

The receipt then says method `trace`, `how: "tail via G"`. `tools/reach_receipts.py` accepts `how`
only in that form. The closure walked for each chain is recorded in the round's `coverage.json`
(`wrap_trace.tail_chains`).

In these rounds the rule:
- attributed `bt_bb_rx_inter_opt`: `bt_bb_v2_rx_set` → `j bt_bb_v2_rx_set_impl` →
  `j __wrap_bt_bb_rx_inter_opt`;
- **refused** `bt_agc_gain_max` in the default round: `bt_bb_set_max_gain` reaches it from two
  sites, one directly and one through its static helper.

Tests: `tools/test_wrap_tail_chains.py`, with the two positives and negative controls for:
- a second site;
- a second route behind a trampoline;
- an indirect jump;
- an unknown target;
- an untraced G and an RA mismatch.

**`--first-caller` (`tools/wrap_trace.py`).** Each slot keeps the first return address instead of the
latest. The trampoline also saves and restores t1, and stays register-neutral
(`tools/test_wrap_trace_first_caller.py`; the default trampoline is unchanged byte for byte).

This is how `bt_agc_gain_max` gets its plain-call caller, `bt_bb_gain_set` at controller init.
Without it, the later tail entry from the HCI-reset path overwrote the slot.

## Proposed dispositions (16 bodies, `dispositions.json`)

**No caller in any C3 configuration (13).** In these 8, nothing in any pinned C3 archive, ESP-IDF
source or C3 ROM names the body:
- `bt_get_channel_pwr`, `bt_get_channel_pwr_set`, `bt_get_channel_pwr_unset`;
- `bt_rx_sat_gain`, `bt_set_chn`;
- `force_coex_timer1_bt_v2`, `force_coex_timer1_bt_pti_v2`;
- `ieee802154_set_rx_sense`.

These 2 are called only by those orphans:
- `force_coex_timer11_bt_v2`;
- `force_coex_timer11_bt_pti_v2`.

These 3 have callers only in code the C3 never builds:
- `bt_bb_tx_pwr_table_get`: IDF's `porting_btdm`, built only with `SOC_ESP_NIMBLE_CONTROLLER`;
- `bt_bb_get_tx_pwr_table`: the same, and the 802.15.4 driver, whose menu is
  `visible if SOC_IEEE802154_SUPPORTED`;
- `coex_pti_print`: only `phy_reg_check`, whose sole caller is IDF's 802.15.4 debug example
  (not a C3 target).

**Reachable only in a cert-test build (3).** The coordinator ruled out a test-mode workload:
libbttestmode is "not pursued", and cert test transmits continuously.
- `bt_bb_v2_version`: see the negative control above;
- `force_coex_timer0_wifi_v2` and `force_coex_timer0_wifi_pti_v2`: callers only in libbttestmode.

## Shared-script changes in this slice (all opt-in; defaults unchanged)

- `targets/esp32c3/baseline/main/ble_diagnostic.c`, `main/CMakeLists.txt`, `CMakeLists.txt`:
  the `C3_BLE_ADV_ONLY` option.
- `tools/check-ble-workload.sh`: the `C3_BLE_ADV_ONLY` and `C3_BLE_HWCCA` options; the latter
  layers the new `targets/esp32c3/baseline/sdkconfig.ble-hwcca` and checks `CONFIG_BT_BLE_CCA_MODE=1`
  in the built sdkconfig. `CONFIG_BT_CTRL_HW_CCA`, which `BT_CTRL_HW_CCA_EFF` names, is not
  defined for the C3 in v6.1.1, so it cannot be the switch.
- `tools/ble-board-pair.py`: `--adv-only`.
- `tools/wrap_trace.py`: `--first-caller`.
- `tools/wrap_trace_report.py`: `--tail-chains`.
- `tools/reach_receipts.py`: optional observation key `how`, accepted only as a trace's `tail via G`.
- New files: `tools/caller_census.py`, `tools/test_ble_adv_only.py`, `tools/test_wrap_tail_chains.py`,
  `tools/test_wrap_trace_first_caller.py`.

## Cost of this archive (per-archive loop)

| Step | Time |
|---|---|
| Reading and census by hand (before the board) | ~32 min |
| `caller_census.py` (scripted census, build host) | 249 s |
| Builds: default set (3 images, incremental) / hwcca set / first-caller traced | 101 s / 90 s / 32 s |
| Board: hci0 check / default round (3 images) / hwcca round (3 images) | 94 s / 271 s / 272 s |
| Receipts (`reach_receipts.py promote`) and evidence | ~25 min |
| Rulings and method additions (adv-only, CCA layer, tail chains, first caller) | ~60 min |

The method additions are one-off costs. With them in place, an archive like this one needs about
10 minutes of build host and board time, plus the census and the write-up.
