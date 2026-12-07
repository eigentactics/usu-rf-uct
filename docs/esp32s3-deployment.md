<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-S3: deploying our libphy and libcoexist

Date: 2026-12-06. This page says what the evidence covers when you ship ESP32-S3 nodes with our
`libphy` and `libcoexist` in place of Espressif's, and what it does not cover. The numbers come
from `ledger/esp32s3.json`, `ledger/esp32s3-revocations.json`, `tools/reach-receipts/esp32s3/`
and the link audit `targets/esp32s3/build_radio.py` writes for each image.

Everything here is pinned to **ESP-IDF v6.1.1** and its retail archives (`ledger/esp32s3.json`,
`archives`). A different ESP-IDF release is a different target. None of this evidence carries over
to it.

## In short

- **Ship:** retail Wi-Fi MAC, retail BLE, all of our `libcoexist`, and only the `strong` entries of
  our `libphy`. Build with `build_radio.py --phy --phy-set strong --coex`, check that the audit
  says `clean`, and run the soak below on the image you will ship. Every board run on this page
  used an image built when 193 or fewer `libphy` entries were `strong`; the 14 promoted since
  have not run on a board, and a build from today's ledger would link our C for 10 of them.
- **Do not ship our S3 Wi-Fi MAC: it is not recommended for deployment.** An independent audit
  found 9 definite port-glue bugs, and they are fixed now (deliverable 4b). The fixed MAC passes the
  10 s idle soak at 0/24, against 9/36 failures before the fixes. Two things remain open: soaks
  longer than minutes, and the S3/C3 power-save default differences (below). Retail MAC with our
  `libphy` and `libcoexist` remains the recommended configuration.
- **Tested:** Wi-Fi station on WPA2, with and without BLE advertising, one board, one AP, channels
  6 and 3, TX power up to 10 dBm.
- **Not tested:** LoRa, BLE connections, SoftAP, Wi-Fi channel 11 and above, high TX power, more
  than one board, other access points.

## The configuration the evidence covers

| Piece | What to ship | Evidence |
|---|---|---|
| `libcoexist` | All 97 bodies from C (`--coex`). 14 of them are bound to the mask ROM by the stock ROM script, as in retail, so the ROM copy runs. | 97/97 `strong`, 34 `whole` |
| `libphy` | The `strong` entries only (`--phy --phy-set strong`). Every other body stays retail. | 207 `strong`, 91 `whole`. The table below accounts for all 289 bodies against the image built when 193 were strong; the 14 promoted since (survivor reviews 03 and 04) ran retail code in it |
| Wi-Fi MAC (`libnet80211`, `libpp`, `libcore`) | **Retail** | Not covered. See "Our S3 MAC" |
| BLE (`libbtbb`, `libbtdm_app`) | Retail | Not covered |

What the grades mean:
- **`strong`:** the C was graded against the retail object code on two emulators: xtemu and our
  own Unicorn fork, which is not published yet (`docs/unicorn-xtensa.md`), so only the xtemu half
  can be reproduced. Each graded case also ran with stack-fill and arena-seed variants
  (`ledger/esp32s3-fill-variants.json`; entries promoted after the main run were graded the same way
  and are listed under `supplements`). The fixture rejected every mutant of the full mutation
  gate, except survivors approved as equivalent or outside the domain by a session other than
  the one that classified them (`oracle/xtensa/oracle/survivor-approvals.json`; all are Claude
  sessions, and the review reports are not published). And the fixture itself is validated:
  - by a C3 source or a coordinator smoke source, or
  - by the graded source plus wrong-C mutants of it (`graded-source`).
- **Who wrote the sources** (`source_kind`): 152 of the 304 `strong` entries, and 77 of the 125
  `whole` ones, are coordinator smoke sources, written by the author of the harness and
  fixtures. 92 come from the C3 reconstruction, 56 were written blind and 4 are coordinator fixes.
- **`whole`:** `strong`, and in addition a board ran exactly the graded source and reached the body
  from a caller the link map and a `call8`/`callx8` audit confirm (`evidence/s3-reach-01`).
- **A `strong` entry that is not `whole`** was graded but never seen running on silicon in our
  workload.

Some entries are graded only under limits, such as a domain-limited argument (survivor class (b))
or a slot-table condition (below). Those limits are in each entry's `notes`.

## libphy: all 289 bodies

Ledger states are as of 2026-12-06 (207 `strong`). The second column is from the image built for
deliverable 4b at commit `4a33f68a`, when 193 bodies were strong. Its audit is `clean`: 0 replaced
functions resolve to retail code, and 0 retail sections hold only replaced functions. No image has
been built or run since with the 14 bodies promoted after it (deliverable 3 is deferred, below).
That audit is not published. The published ones (`evidence/s3-reach-01/*/audits.json`) are for the
earlier reach images, built when 190 bodies were strong; they agree with this page on the 289
functions, the 212 the app references, the 22 ROM-bound, the 6 superseded and the whole
`libcoexist` table. The per-row split below, the "9 such functions" and the override counts under
"Conditions" come from the unpublished audit.

| Ledger state | How the body ends up in the image | Bodies |
|---|---|---|
| `strong`, `whole` | our C, linked and reached on the board | 91 |
| `strong` | our C, linked, but not reached by our workload | 19 |
| `strong` | bound to the mask ROM by the stock ROM script, so the ROM copy runs; our C is unused | 17 |
| `strong` | superseded by ESP-IDF's `esp_phy` (`phy_override.c`), as in retail; our C is unused | 6 |
| `strong` | not referenced by this app, so not linked | 60 |
| `strong`, promoted after that image (survivor reviews 03 and 04) | retail in that image: 10 linked, 4 ROM-bound or not linked. A rebuild would link our C for the 10; none has been run on the board | 14 |
| `provisional` | retail, linked | 1 |
| fixture-held (no approved fixture yet) | retail: 50 linked, 12 ROM-bound or not linked | 62 |
| no ledger entry (survivors pending or not yet graded) | retail: 13 linked, 6 ROM-bound or not linked | 19 |
| **Total** | | **289** |

Counted another way: the app references 212 of the 289 bodies.
- 110 run our C (91 `whole` + 19 not reached).
- 74 run retail.
- 22 are ROM-bound.
- 6 are superseded by `esp_phy`.

A rebuild with today's 207 `strong` bodies would move the 10 linked bodies promoted since from
retail to our C (120 our C, 64 retail), with none of the 10 reached on the board yet.

These counts depend on the application. Another app can link a different subset:
- A `strong` body that this app does not link is graded but never ran on silicon.
- A body this app leaves out can be linked by yours, and then it runs whatever the build gives it:
  our C if `strong`, retail otherwise.

**The mixed link is deliberate.** `libphy` is not archive-out: retail `libphy.a` stays linked for
every body that is not `strong`. Retail bytes of a replaced function can remain as dead code inside
a shared retail `.iram1` section. In this image there are 9 such functions; the audit reports them
and they are unreachable.

**The three formerly revoked bodies:** `pwr_limit_force`, `ram_tx_pwctrl_background` and
`wait_rfpll_cal_end`.
- They were `strong` until 2026-12-06. A fail-open in how fixtures decided whether a result is
  compared let a wrong return value through (`docs/esp32s3-result-policy-01.md`).
- Any image built before that date from the `strong` set contains them. **Rebuild such images.**
- Blind rewrites of all three passed the normal gates (graded-source fixture validation, survivor
  review 04, both engines) and are `strong` again as new sources. The rewrites have not run on the
  board.

## libcoexist: all 97 bodies

| State | Bodies |
|---|---|
| `strong`, `whole` (linked, reached on the board) | 34 |
| `strong`, linked from C, not reached | 5 |
| `strong`, bound to the mask ROM (ROM copy runs, as in retail) | 14 |
| `strong`, not referenced by this app | 44 |
| **Total** | **97** |

`libcoexist` is archive-out: no retail `libcoexist` code is linked.

## Conditions on the evidence

- **The g_phyFuns slot table.** The approved survivor classes of 8 `strong` libphy entries assume
  that some `g_phyFuns` slots keep the ROM functions `phy_get_romfunc_addr` installs. The entries
  are `chip_v7_set_chan`, `chip_v7_set_chan_offset`, `ram_bt_track_pll_cap`,
  `ram_chip_i2c_readReg`, `ram_chip_i2c_writeReg`, `rom_phy_reg_init`, `rom_phy_xpd_rf` and, since
  its rewrite was promoted in survivor review 04, `ram_tx_pwctrl_background`; the slots are listed
  in each entry's notes. Nothing in the pinned archives, the ROM or ESP-IDF v6.1.1
  rewrites those slots at run time. **Firmware that patches `g_phyFuns`, or an ESP-IDF that
  installs different overrides, voids those eight grades.** In the 4b image, 18 overrides
  resolve to our C and 12 to retail (unpublished audit); the audit checks this
  (`g_phyFuns_overrides_installed`).
- **Domain limits (class (b) survivors).** Some grades hold only for argument ranges the retail
  callers use: for example, a TX-gain index inside the table, or a channel number in range. The
  limits are listed in the entry notes. New code that calls a libphy function directly with other
  values is outside the evidence.
- **The emulators model the chip, but not completely.** Peripheral registers are modelled from
  fixtures, not from silicon. The board soak and the reach receipts are the check that the model
  matches the chip for the bodies they reach. The `strong` bodies that are not `whole` (116 in
  `libphy`, 60 of them not linked by this app; 63 in `libcoexist`) have no such check. (The 23 ROM-bound and
  superseded bodies run retail code anyway.)

## Board evidence

The board is one ESP32-S3 SuperMini against the lane's test AP:
- an AR9271 card fixed at 0 dBm;
- the board capped at 10 dBm;
- WPA2 with a throwaway key;
- channels 6 and 3.

| Run | Images | Workload | Result |
|---|---|---|---|
| `evidence/s3-reach-01` `reach1`, `reach2-none` | retail vs ours (`strong` libphy + libcoexist) | idle, HTTP load, TX-power steps 2/6/10 dBm with read-back, 4 resets with full and partial RF calibration, a channel change 6 -> 3 -> 6 | all passed (retail and ours) |
| `evidence/s3-reach-01` `reach2-adv` | same, with BLE advertising throughout | load, 2 resets | all passed |
| 10 s idle soak, 12 rounds (`evidence/s3-mac-dtim-01`) | retail vs our MAC (with our libphy and libcoexist), before and after 4b | 10 s idle, HTTP load, then 3 cycles of 10 s idle and a probe | our MAC with every 4b fix: 0/24 runs failed; before 4b: 9/36; retail: 0/36 |
| 10 s idle soak, recommended configuration, 12 rounds (`evidence/s3-mac-dtim-01/soak-radio`) | retail vs `ours_radio` (retail MAC, `strong` libphy, all libcoexist; built at 7b671e56) | as above | ours: 0/12 runs failed, 0 missed ARP probes, 0 probe or load failures; retail: 0/12 |

**A passing run does not show that every reached body is correct.** The `s3-reach-01` images were
built when 190 `libphy` entries were `strong`. Two of them, `pwr_limit_force` and
`wait_rfpll_cal_end`, were reached in every phase and revoked later the same day because their C
returned a wrong value (`docs/esp32s3-result-policy-01.md`). All 12 runs passed with them in the
image.

**Wi-Fi only:**
- Covered by `reach1` and `reach2-none`, and by the recommended configuration's 10 s idle soak
  with modem sleep on (the ESP-IDF default `WIFI_PS_MIN_MODEM`).
- Not covered: `WIFI_PS_MAX_MODEM`, light sleep, deep sleep, and listen intervals other than the
  default.

**Wi-Fi with BLE:**
- Covered: advertising only, during Wi-Fi load (`reach2-adv`).
- Not covered: BLE scanning under load, BLE connections, and any BLE throughput.
- `libcoexist`'s scheduler bodies are graded, but the BLE-connection paths of the schedule were
  not reached on the board.

## Our S3 MAC: fixed, not recommended for deployment

The reachability anomaly (deliverable 4) was in **our S3 MAC**, not in `libphy` or `libcoexist`:
- Images with our MAC failed the idle-reachability soak.
- Images with retail MAC passed: retail itself, and our `libphy` (all accepted entries) plus
  `libcoexist`, 0/4. The recommended configuration (`strong` libphy only) has its own soak in the
  board-evidence table.
- With modem sleep off, our MAC passed too: 0/8, and retail 0/8.
- The 0/4 and 0/8 soaks are not published; `evidence/s3-mac-dtim-01/` holds `soak-1` to `soak-3`,
  `soak-radio` and the ESP-NOW runs.

The first cause found was `pm_process_tim`'s Xtensa wrapper. The C3 source enters the body through
an RV32 `tail` call that forwards every argument register. The hand-written S3 wrapper passed a
constant 0 in place of the caller's multicast flag, so after a DTIM beacon the station did not
stay awake for buffered broadcast frames. Fixing it alone did not remove the board symptom (1/12
failures remained); the full set of fixes below did.

An independent audit of the whole S3 port glue then compared our Xtensa MAC with retail S3 objects.
It found 9 definite bugs of the same kind: an argument or a result lost between C and the windowed
Xtensa ABI.
- Three are in `#ifndef __riscv` wrappers: `pm_process_tim`, `pm_update_by_connectionless_status`
  and `lmacSetTxFrame`.
- Six are plain C thunks that forward arguments on RV32 only through a sibling call:
  `pm_on_data_tx`, `pp_register_tx_cb`, `pp_unregister_tx_cb`, `ic_set_ac_param`,
  `wdev_is_mgmt_hwdecr_enabled` and `wDev_record_ftm_data`.

Their effects on an S3, as the audit derived them from the code (on the board only the
reachability failure was observed):
- broadcast and ESP-NOW/NAN traffic missed in modem sleep;
- TX power management run on stale arguments;
- ESP-NOW init that can write out of bounds;
- garbage WMM TXOP limits and spurious RTS;
- SoftAP PMF checks on the wrong interface;
- FTM parsing a stale pointer.

All nine, plus L1, L2 and S2 from the same audit, are fixed on Xtensa only (deliverable 4b: 4a33f68a
and 3c2a0557). The RV32 objects are byte-identical. A tier-1 test (`tools/test_s3_glue.py`) now
compares our linked S3 MAC with retail S3 on every change.

**Board evidence** (`evidence/s3-mac-dtim-01`):
- **10 s idle soak (failed runs):** retail 0/36; ours before the fixes 9/36; D1 alone 1/12; **every
  fix 0/24** (p = 0.006).
- **The failure signature:** a dozing board that does not answer the host's unicast ARP probes. It
  occurred in 12 of 36 runs before the fixes and in 0 of 24 after.
- **ESP-NOW:** fixed, unfixed and retail images showed no difference beyond run-to-run spread,
  sending with re-initialisation and receiving while in power save (3 rounds per image; the
  fixed image has 2 complete sender runs). Median RTT varied several-fold between runs of the
  same image.
- **Not observed on the board:** D2, D5 and D6. In this build the stale registers happened to hold
  workable values ("register luck"), so these three rest on the static check, and the board shows no
  regression from them.
- **Not tested on the board:** D3, D7, D8 (SoftAP with PMF), D9, L1, L2 and S2.

**Still open, and the reasons our MAC is not recommended:**
- **No long soak.** The evidence covers minutes per run, not hours or days.
- **Retail S3 power-save defaults differ from C3's, and our MAC uses the C3 values on the S3.** The
  modem-sleep default is 135 on retail S3 and 220 on C3. The light-sleep parameters differ, and
  retail S3 also reads the maximum CPU frequency. `hal_is_sta_tsf_active` reads a register on S3
  where C3 computes it. `g_pm_cfg` is 72 bytes on retail S3 and 76 in ours. **Light sleep (automatic
  light sleep, `CONFIG_PM_ENABLE`) with our MAC is unverified**, and so is `WIFI_PS_MAX_MODEM`.
- **More C3-vs-S3 differences, found by the glue check and not fixed in 4b:**
  - `pm_beacon_monitor_tbtt_start/stop`: retail S3 uses a hardware TSF timer, ours an OSI
    software timer;
  - `misc_nvs_restore`: retail S3 reloads the misc NVS block, ours only clears the WPS status;
  - `lmacTxFrame`: its off-channel test reads a different state variable in ours.

  These stay listed as known defects in `targets/esp32s3/glue/glue-allow.json`.
- The audit compared C3 and S3 retail semantics only where they showed up in call sets, argument
  use or object sizes. A systematic comparison was not done.

**Why the oracle missed all of this:** the S3 MAC glue is outside every graded ledger.
- The S3 ledger grades `libphy` and `libcoexist` against retail.
- The MAC's C was graded on the C3 (RV32), against the C3 retail objects. The Xtensa wrappers and
  the sibling-call thunks behave differently only when compiled for the S3, and no oracle compared
  that build with anything.
- The only S3 check of our MAC was the board soak. The glue check now closes that gap for argument
  and result passing. It does not cover behaviour that differs between the C3 and S3 retail code.

## LoRa hosts

- **No LoRa board was used.** The XIAO S3 with Wio-SX1262 and the Heltec WiFi LoRa 32 V3 are
  untested with these libraries.
- `libcoexist` arbitrates only Wi-Fi and BLE. An SPI LoRa transceiver is outside it. If the LoRa
  radio and Wi-Fi share an antenna or a front-end switch, nothing here covers that. If they share a
  board, nothing here covers the RF interaction either.
- Our `libphy` changes only how the S3's own radio is calibrated and driven. It does not touch SPI,
  GPIO or the LoRa driver.
- **The evidence never ran with a LoRa radio transmitting.** The lane's radio rules kept the S3 at
  10 dBm or below, and a LoRa node may run Wi-Fi at higher TX power. Wi-Fi above 10 dBm was never
  run on the board.

**Before deploying a LoRa host:**
1. Build the exact image with `--phy --phy-set strong --coex`, and confirm the audit is `clean`.
2. Run the A/B soak (`targets/esp32s3/phy_ab/run.sh`) with retail and ours on that board, with
   LoRa transmitting on its own schedule.
3. Compare reachability and throughput against retail.

## Gaps, bluntly

1. **The MAC is retail.** Our S3 MAC is fixed but not recommended: it has had no long soak, it
   runs the C3 power-save defaults on the S3, light sleep is unverified, and D2/D5/D6 and several
   other fixes are evidenced statically only.
2. **82 of 289 `libphy` bodies have no `strong` entry, so they run retail code.** 62 wait on a
   fixture, 19 have no entry and 1 is provisional. `docs/esp32s3-libphy-triage.md` lists each one:
   6 are cheap next closes, the rest are parked with a reason and stay retail (64 of the 82 are
   linked by the test app).
3. **Only 91 `libphy` bodies and 34 `libcoexist` bodies were seen running on silicon.** Reach
   work (deliverable 3) is deferred by the owner until there is deployment firmware worth testing,
   so the 14 bodies promoted after the 4b image have no board run at all.
4. **One board, one AP, short runs.** No temperature sweep, and no long soak (hours or days).
   The periodic tracking entry point `rfpll_cap_track` is fixture-held, so it runs retail code;
   `phy_param_track` is `strong` but has not run on the board. Of the tracking helpers, `ram_wifi_track_tx_power` and
   `ram_bt_track_tx_power` are `whole`, but only over minutes, not across temperature.
5. **The two emulators share the decoder model of this lane.** The Unicorn build is an independent
   engine for integer, memory and register-window behaviour, but both run the same fixtures, and
   for floating point the two are not independent. It is our own fork and not published yet, so
   the second-engine half of each grade cannot be reproduced (`docs/unicorn-xtensa.md`).
6. **Half of the `strong` sources were written by the harness author** (152 of 304; see "What the
   grades mean").
