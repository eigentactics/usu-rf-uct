<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# power-trace: software power proxies for the ESP32-C3 radio

The C3 has no current sensor. This component measures *what the radio does*, from software, so
an energy model can be fitted against real current measurements and then used as a fast KPI for
power tuning. A power referee measures that current with an INA219 or an oscilloscope shunt,
on a board with no USB data connection.

## How it hooks in, without touching reconstructed bodies

`power_trace/` is an ESP-IDF component. Its `CMakeLists.txt` adds `-Wl,--wrap=` for each
transition function. Every wrapper:
1. records an event;
2. calls `__real_<name>`;
3. adds up the time spent.

The reconstructed (and retail) bodies stay byte-identical. That matters because codegen-changing
edits need strong evidence plus strict regress, and some libphy bodies are still being raised to
strong (`agent/phy-power`). The wrappers and their data are in IRAM and DRAM, like the
`http-station-pmdiag` wraps, because several wrapped bodies run from IRAM.

| Hook | Both images | Ours only |
|---|---|---|
| `esp_phy_enable` / `esp_phy_disable`: RF on/off; `rf_on_ms` comes from their reference count | ✓ | |
| `phy_wakeup_init`: PHY wake-up after modem sleep | ✓ | |
| `phy_close_rf`: RF power-down | ✓ | |
| `register_chipv7_phy`: PHY init and calibration, by mode (partial, none, full) | ✓ | |
| `esp_light_sleep_start`: chip light sleep | ✓ | |
| `pm_on_tbtt`, `pm_on_beacon_rx`, `pm_wake_up`, `pm_wake_done` | ✓ (called across objects in retail too) | |
| `pm_send_nullfunc`, `pm_go_to_sleep`, `pm_sleep` | | ✓ (internal to retail's `pm.o`, so they read 0 there) |
| `hal_mac_tx_set_ppdu`: per-frame TX setup (rate, length), phase 2 | ✓ (`hal_mac.o`, called from `lmac.o` and the `wdev_funcs_init` table) | |
| `hal_mac_txq_enable`: every TX attempt, retries included, phase 2 | ✓ (`hal_mac.o`, called from `lmac.o`) | |
| `ram1_wifi_set_tx_gain`: target TX power refresh, phase 2 | ✓ (`phy_tx_gain.o`, called from 5 other libphy objects) | |
| `lmacProcessTxSuccess`, `lmacProcessAckTimeout`, `lmacProcessTxError`, `lmacProcessTxRtsError`, `lmacProcessCtsTimeout`: TX result per attempt, phase 2 | | ✓ (internal to retail's `lmac.o`) |
| `esp_mesh_pm_go_to_sleep`, `_go_to_wake`, `_rx_beacon_process`, `_tbtt_timeout_process`, `_tx_data_process`, `_tx_null_process`: mesh power save, phase 2, `C3_POWER_TRACE_MESH=ON` only | ✓ (`mesh_sleep.o`, stored by `mesh_quick.o`'s callback table) | |
| `mesh_ps_control_set_awake`, `mesh_ps_control_set_sleep`, `mesh_ps_set_new_duty`, phase 2, `C3_POWER_TRACE_MESH=ON` only | | ✓ (internal to retail's `mesh_parent.o` / `mesh_quick.o`) |

**Phase 2 wrappers are register-preserving trampolines.** Some bodies read argument registers
their prototype does not name (`esp_mesh_pm_tx_null_process` reads `a2`). Some callers use what
a callee leaves in caller-saved registers (`lmacTxDone` passes on the `a2` that
`ppEnqueueTxDone` leaves). So each new `__wrap_x` is a few lines of IRAM assembly:
1. save `ra`, `t0`-`t6` and `a0`-`a7`;
2. call a C hook with the original `a0`-`a3`;
3. restore everything;
4. tail-jump to `__real_x`.

The wrapped body sees the caller's exact registers and returns straight to the caller. Only
`t1` can change, used by a far tail jump as in any GCC tail call. IRAM-to-IRAM jumps relax to
a plain `j`. The phase 1 wrappers are unchanged.

**Hot-path cost:** per TX attempt, the two trampolines and hooks are about 250 RV32 instructions,
one of them a divide (about 1-2 µs at 160 MHz). At about 1,100 attempts per 10 s under load,
that is roughly 0.02% of the CPU.

`mesh_ps_control_set_awake` cannot fire: its only caller, `esp_mesh_process_ps_awake`, is
referenced by nothing, so neither is linked ([power-trace-03](../fixtures/power-trace-03/)).

**Output:**
- **`PWR` line:** one per report period, with the counters since the last report and
  `model_mJ`. The model is a **placeholder** linear model with nominal currents
  (`model=nominal-v0`, *not calibrated*).
- **`power_trace_dump_events()`:** prints the last 1,024 events as `PWREV <t_us> <event> <arg>`,
  for lining up with oscilloscope captures.
- **`power_trace_tx_events(1)`:** also puts every TX attempt in the ring (`tx`, with arg
  `rate << 10 | airtime in 8 µs units`, capped at 1023 = 8.18 ms). It is off by default, because
  under load it fills the ring in about 1.5 s. `tx_gain` events carry `channel << 8 | highest
  per-rate target power` (quarter dBm), so a calibration can tell TX power levels apart.

### PWR fields added in phase 2

They are appended after `model=nominal-v0`, so the phase 1 prefix is unchanged.

| Field | Meaning |
|---|---|
| `tx=A/F` | `A` = TX attempts (`hal_mac_txq_enable`). `F` = new frames: PPDU setups whose txdesc retry counters (`word1` bytes 5–7) are all zero. `F` is an upper bound if a rate-schedule step resets those counters. |
| `txb` | Bytes over all attempts (the PLCP length: `hdr_len + len`) |
| `txair_us` | Estimated airtime over all attempts (model below) |
| `txgain` | `ram1_wifi_set_tx_gain` calls this window (init, channel set, `phy_set_most_tpw`, temperature tracking) |
| `tpw` | `phy_param.most_tpw` at the last refresh, quarter dBm (100 when the app never set a max TX power) |
| `txp=P:A/us,...` | Attempts and airtime by the target TX power in effect, in quarter-dBm buckets. `-` if none. |
| `tpt=t0,...,t13` | The 14 per-rate target powers, quarter dBm, as `ram1_wifi_set_tx_gain` computes them: `wifi_init_power` capped by the channel/regulatory limit and `most_tpw` |
| `txr=R:A,...` | Attempts by txdesc rate (`WIFI_PHY_RATE_*` numbering: 0–7 DSSS/CCK, 8–15 OFDM, 16–23 MCS0–7 long GI, 24–31 short GI) |
| `txok`, `ackto`, `txerr`, `rtserr`, `ctsto` | Result of each attempt; ours only, 0 in retail. In ours they sum to `A`. |
| `mpm_sleep=N/ms`, `mpm_now`, `mpm_wake`, `mpm_bcn`, `mpm_tbtt`, `mpm_txdata`, `mpm_txnull` | Mesh power save: sleep entries and time asleep (from `go_to_sleep` to the next `go_to_wake`), whether asleep at the report, and callback counts. Only with `C3_POWER_TRACE_MESH=ON`. |
| `mps_awake`, `mps_sleep`, `mps_duty` | `mesh_ps_control_set_awake`/`_set_sleep` and `mesh_ps_set_new_duty` counts; ours with mesh only |

**Airtime model:** `pre + ceil(ceil((svc + 8 * len) / ndbps) * symbol)`.

| Rates | Preamble | Symbols |
|---|---|---|
| DSSS/CCK | 192 µs long (rates 0–3), 96 µs short (5–7) | |
| ERP-OFDM | 20 µs + 6 µs signal extension | 22 service/tail bits, 4 µs symbols |
| HT20 | 36 µs mixed preamble + 6 µs | 4 µs symbols (3.6 µs with short GI) |
| ESP LR | 192 µs assumed | |

The model leaves out:
- RTS/CTS, ACKs and inter-frame spacing;
- a CTS-timeout attempt, which counts the data airtime although only the RTS went out;
- A-MPDU and TXOP bursts, counted by their first MPDU;
- HT40.

**Power per rate is a hypothesis:**
- `rom1_get_chan_target_power` groups the 14 target powers 0–1, 2–5, 6–9 and 10–13 for its
  regulatory limits (11b, 11g, HT20, HT40).
- ESP-IDF's C3 init data lowers the power as the rate rises inside each group.
- So rates are mapped:
  - 11b: {1, 2}, {5.5, 11};
  - 11g: {6, 9}, {12, 18}, {24, 36}, {48, 54};
  - HT20: MCS {0, 1}, {2, 3}, {4, 5}, {6, 7}.

The PHY's own rate-to-power map, the nibble table at `DR_REG_FE_BASE + 0x180` that
`get_tx_rate_pwr` reads, is keyed by a PHY rate code that is not the txdesc rate. So the map
above is not read from the hardware. `txr` lets a model re-map. At a uniform cap such as the
rigs' 10 dBm, all 14 targets are equal (`tpt` is all 40) and the question is moot.

## Test app: `bench/app-ab/apps/ps-station`

This is `http-station` with three additions:
- the trace;
- a power-save mode setting: none, min modem or max modem;
- optional automatic light sleep.

Build it like any app A/B app (`bench/app-ab/build.sh`). Both images link and pass the
"ours" audits, with zero retail Wi-Fi code.

**Light sleep needs the UART console and no USB data.** On a USB-attached rig, automatic light
sleep powers down the USB-Serial-JTAG peripheral, and the board drops off the bus. This happened
on k1a on 2026-12-03 (`can't set config #1, error -71`). It was recovered by re-authorizing the
USB device in sysfs, reflashing the timer firmware, and checking `timer_check=pass`.

So the rig default has no power management, and the app refuses at build time to combine light
sleep with the USB-Serial-JTAG console. `sdkconfig.lightsleep` is the variant for the referee's
externally powered board.

## First result: smoke test, 2026-12-03 ([fixtures/power-trace-01](../fixtures/power-trace-01/))

**Setup:**
- rig k1a: ch 1, board capped at 10 dBm, AP at 0 dBm;
- ps-station in min-modem power save, no power management;
- 120 s connected and idle, then a small HTTP load;
- one run per image (`run_ab.py`, both passed).

**Steady-state idle**, per 10 s window, retail and ours alike:
- about **49 TBTT wakes**, about 5 per second, consistent with DTIM 2 at 102.4 ms beacons;
- about **51 RF on/off cycles**;
- **RF on 300–480 ms per 10 s**, a 3–5% duty cycle, roughly 6–9 ms per wake;
- **`phy_wakeup_init` about 150 µs per wake**, and about 245 µs per `esp_phy_enable` in total;
- **full calibration** about 28–29 ms, once at boot;
- ours sends about 1 null-data frame per 10 s (retail's is invisible to the hooks).

**Retail vs ours:** the steady-state RF-on times overlap (ours 302–479 ms, retail 349–431 ms).
One run each is a smoke test, not a comparison.

**Without light sleep, the CPU dominates the nominal model:** about 660 of the roughly 725 mJ
per 10 s. Radio duty cycle alone can't reach low power; light sleep (or deep sleep with LoRa
wake) is where the big savings are. The measured rig has to cover that.

## Phase 2 smoke test: TX accounting, 2026-12-03 ([fixtures/power-trace-02](../fixtures/power-trace-02/))

**Setup:**
- rig k6b: ch 6, new AR9271 AP at 0 dBm, board capped at 10 dBm;
- ps-station in min-modem power save, no power management;
- 120 s idle, then the same HTTP load as phase 1;
- one run per image (`run_ab.py`), both passed;
- k6b restored afterwards (`timer_check=pass`).

| Window | Ours | Retail |
|---|---|---|
| Idle, 11 × 10 s: attempts / new frames / airtime | 17 / 12 / 1.4 ms | 21 / 12 / 1.5 ms |
| Load window: attempts / new frames | 1128 / 827 | 1226 / 664 |
| Load window: bytes / airtime | 924 kB / 629 ms | 1062 kB / 976 ms |
| Load window: RF on | 3763 ms | 3980 ms |
| Load window: results | 557 OK, 525 ACK timeouts, 46 CTS timeouts (sum = 1128) | not visible |

- **Idle TX is one 28-byte null-data frame at 6 Mb/s (70 µs) every 10 s, in both images.**
  Retail's keepalive was invisible to the phase 1 hooks; the TX hooks see it.
- **Under load, about 47% of attempts hit an ACK timeout** (ours), and rate control falls back
  hard: about 25% of attempts go at 1 Mb/s. In airtime, the board's TX is about 6% of the 10 s
  window, and about 17% of RF-on time (ours), so RX and idle listen dominate RF-on.
- **`tpt` is 40 on all 14 rates** (10 dBm) and `tpw=100`, because the rig cap comes from the
  init data (`CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10`), not from `esp_wifi_set_max_tx_power`.
- One run per image is a smoke test, not a comparison. The k6b link is lossy at these powers,
  so this measures the instrumentation, not the images.

## Mesh power save (phase 2): two-board run, 2026-12-03 ([fixtures/power-trace-03](../fixtures/power-trace-03/))

`bench/app-ab/apps/ps-mesh` is an ESP-WIFI-MESH node with mesh power save. Its role comes
from `CONFIG_APP_MESH_ROLE`: fixed root or node. The trace is built with
`C3_POWER_TRACE_MESH=ON`:

```sh
C3_APP_SDKCONFIG=<rig file + CONFIG_APP_MESH_ROLE> C3_APP_DEFINES="C3_POWER_TRACE_MESH=ON" \
  C3_APP_RETAIL_DEFINES="C3_POWER_TRACE_PM=OFF C3_POWER_TRACE_MESH=ON" \
  bench/app-ab/build.sh bench/app-ab/apps/ps-mesh OUT
```

**Setup:**
- k6b's board B as root, with k6b's AP at 0 dBm as router;
- spare board C as the child, with 10% duty;
- ch 6, 10 minutes per image.

**Results** (child, per 10 s):

| | Ours | Retail |
|---|---|---|
| `mpm_sleep` entries | 16.2 | 16.2 |
| Time asleep | 4989 ms | 4997 ms |
| RF on | 5094 ms | 5103 ms |
| `mpm_tbtt` | 32.6 | 32.6 |
| `mpm_txdata` | 21.9 | 21.9 |

- The root never sleeps.
- Ours and retail agree within 0.2%.
- **`mesh_ps_control_set_awake` is dead code in this build.** Its only caller,
  `esp_mesh_process_ps_awake`, is referenced by nothing, so the linker drops both and the wrap
  cannot fire.
- `mesh_ps_control_set_sleep` (timer path) and `esp_mesh_pm_rx_beacon_process` did not fire in
  this topology.

These are ESP-WIFI-MESH (`libmesh`) hooks. 802.11s, our own MAC on the explore branches, has no
power-save path to hook yet.

## Power referee: calibration and scoring tools (2026-12-03, ahead of the hardware)

These tools are written and tested against synthetic data and recorded runs. The referee
hardware does not exist yet.

### What the owner provides

- **One C3 powered from 5 V through the current sensor, with no USB data.** Its console goes to
  UART0 (GPIO21 TX, GPIO20 RX) through a USB-serial adapter that does **921600 baud**.
- **It runs ps-station built with `sdkconfig.lightsleep`.** That variant has automatic light
  sleep and a UART console, dumps the event ring every 500 ms, and records TX events.
- **A current instrument, one of:**
  - an **INA219** on a Linux I2C bus: a Raspberry Pi, or a USB-I2C adapter with a kernel driver
    (CH341, MCP2221, CP2112). An FT232H/MPSSE needs a small `I2CBus` class first;
  - a **SCPI scope** on the LAN. Rigol DS1000Z and Keysight-style profiles exist; other models
    need a profile, about 30 lines.
- **Which adapter and which scope model** are the open questions.
- **Shunt choice matters for light sleep.** The INA219's LSB is 10 µV: 0.1 mA through 0.1 Ω.
  C3 light sleep is a few LSBs, so either a larger shunt for light-sleep calibration runs, or an
  INA226 (2.5 µV LSB).

### Workflow

```sh
# 1. record (one host clock for both streams)
python3 -B bench/power-trace/referee_capture.py ina219:1:0x40:0.1 \
  --serial /dev/serial/by-id/<your-board> --baud 921600 --seconds 1800 --out local/referee/run1
# 2. fit; writes the coefficients file and the C header power_trace compiles in
python3 -B bench/power-trace/calibrate.py --serial local/referee/run1/serial.log \
  --current local/referee/run1/current.csv --out bench/power-trace/models/fit-....json \
  --header bench/power-trace/power_trace/include/power_model.h
# 3. score runs with it
python3 -B bench/power-trace/score.py CANDIDATE_RUN --baseline BASELINE_RUN \
  --model bench/power-trace/models/fit-....json --json verdict.json
```

**Modules:**
- `pwrlog.py` parses PWR and PWREV lines. It unwraps the 32-bit µs event clock against the PWR
  `t_ms`, and tracks which time spans the event dumps cover.
- `model.py` applies a coefficients file to PWR windows. `models/nominal-v0.json` reproduces the
  board's own `model_mJ` (within 0.5 mJ per 10 s window, from ms truncation).
- `instruments.py` holds the adapters; `synth.py` generates synthetic sessions.

### calibrate.py

**1. Clock alignment** (host = offset + (1 + drift) × board):
- **Coarse:** the PWR lines' board `t_ms` against their host receive times, minus each line's
  UART time. The lower envelope gives the offset; a linear fit gives the drift.
- **Fine:** RF-on and light-sleep edges matched to current steps, with a robust fit.
- **Final:** the offset that minimises the fit residual, within ±2 edge-RMS.
- **Fallback without host-stamped PWR lines:** cross-correlation (needs numpy) or
  `--offset-guess`.
- **Reported:** edge residual RMS and offset standard error.
- **`alignment.ok` is false**, and the exit code is 2, if:
  - the edge residual exceeds 3 sample periods;
  - the residual-minimising offset sits at the edge of its search range; or
  - the controls are not clearly worse.

**2. Fit:** charge per 20 ms host-time bin against the time in each state from the events: RF
on, CPU awake with RF off, light sleep, wake count, and TX airtime per power level.
- A state that never occurs is reported **not identifiable** and written as `null`.
- So is a state that is (almost) a linear combination of the others (Gram–Schmidt with a
  tolerance).

**3. Intervals:** `ci95` combines a 2 s block bootstrap (noise) with the coefficient change
under a ±100 µs (or ±2 standard error) clock shift (alignment). A coefficient whose interval is
wider than its value is flagged **poorly determined**.

**4. Controls:** bins' regressors shuffled, and events shifted by 37 ms. Both must fit clearly
worse than the real alignment.

**5. Window check:** the fitted model applied to each PWR line's aggregates (what `score.py`
does), against the energy measured over that window.

**Output:**
- a coefficients JSON, with the model id `fit-YYYYMMDD-<input hash>`, intervals, alignment,
  controls, window check and input hashes;
- optionally `power_model.h`. power_trace compiles it in when it is present and then prints
  `model=fit-...`, adding the wake and TX terms to `model_mJ`. Without it, power_trace is the
  unchanged `nominal-v0`. Both images build with a generated header (checked on $BUILD_HOST).

**Synthetic recovery** (`synth.py` truth: RF 78, CPU 22, light sleep 0.9, TX +95 at 10 dBm and
+140 at 15 dBm mA, wake 6 µC; INA219-like sampling at 1 kHz with a 532 µs conversion, 0.4 mA
noise and 0.1 mA LSB; clock offset 12.3456 s and drift +37 ppm):
- **5 seeds, 165 s each:** RF, CPU, light-sleep and both TX coefficients within 2% of the
  truth. **All 30 intervals contain the true value.**
- **Clock:** offset within 2–142 µs, drift within 0.8 ppm.
- **PWR-window check:** within 0.15%.
- **Controls:** shuffled is ×678–748 worse in residual sum of squares, misaligned ×121–137.
- **Wake charge:** a 150 µs pulse that rides on the RF-on edge is **poorly determined** at 1 kHz
  (−78% to +46% across seeds, always flagged). A 10 kHz scope sharpens the alignment and the TX
  terms, but a short run still doesn't pin the wake charge down. It needs a long or wake-heavy
  capture.
- **Without light sleep in the data:** `i_ls_mA` is reported "not identifiable: state never
  occurs".
- **PWREV times shifted 50 ms:**
  - `alignment.ok` is false (edge residual 4.6 ms, refinement at its search edge);
  - R² drops from 0.9985 to 0.83;
  - the CPU and TX coefficients go 16–27% wrong.

### score.py

Energy is modeled J/h from the PWR windows (boot window dropped), over all windows and split
into idle and busy (≥ 20 TX attempts per window), per node for a mesh run.

**Hard constraints,** each pass/fail/unknown with evidence:
- the run passed;
- no resets or panics;
- no disconnects (no parent loss, for a mesh);
- the HTTP load completed;
- hello p50/p90 within 25% + 20 ms of the baseline, and blob throughput within 25% of it;
- mesh delivery ≥ 95%;
- the model has a coefficient for every state the run uses.

**The verdict:** only a run whose constraints all pass, against a baseline that also passes,
gets **better/worse/same** (±2%); anything else is **no-score**, with the blocking constraints
listed. Verdicts on the recorded runs (`nominal-v0`; fixtures `power-score-01` from
rig-linkq-01's raw runs, and power-trace-01/02/03):

| Candidate vs baseline | Verdict |
|---|---|
| k6b PS none vs min-modem | **worse, +208%**: RF on 10 s of 10 s; all constraints pass |
| k6b ours vs retail, PS none | **same, 0.0%** |
| k6b min-modem round 2 vs round 1 | **no-score**: blob 62 vs 158 KiB/s fails the throughput bound |
| power-trace-03 mesh, ours vs retail | **same, −0.04%**: delivery 117/118, no parent loss |
| power-trace-01/02 smoke tests, ours vs retail | **no-score**: only PWR lines were kept; resets, disconnects and load are "unknown" |

**Lesson from the no-score row:** on the $RIG_HOST rigs, identical runs vary 62–219 KiB/s in
blob throughput (rig-linkq-01). Score fanout candidates over 3 or more rounds each (the
constraints use medians), or on a cleaner link.

## Next

1. **Calibrate:** the referee's rig, externally powered with no USB data, using
   `sdkconfig.lightsleep`. Fit coefficients for RF on, CPU, light sleep and per-wake energy
   against INA219 and shunt captures, using the `PWREV` ring for alignment.
2. **More hooks:** done in phase 2 (TX and ESP-WIFI-MESH power save). The two-board mesh run is
   done (power-trace-03). Still open: confirming the rate-to-power mapping above
   off the 10 dBm cap (for example with `esp_wifi_set_max_tx_power(80)` on an isolated rig).
3. **The power fanout** then optimizes calibrated model energy, under correctness constraints
   and measured-rig gating (see the integrator's plan).
