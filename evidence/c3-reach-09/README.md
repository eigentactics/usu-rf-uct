<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 09: the trace route on the BLE controller

This applies c3-reach-08's register-neutral `--wrap` trampolines to the BLE controller
(`libbtdm_app.a`). It covers the candidates `C3_COVERAGE` cannot instrument: naked bodies, and
pass-through bodies flagged by `tools/coverage_unsafe.py`.

## Round

One paired BLE round ran on a C3 SuperMini with the rich workload of `targets/esp32c3/ble-peer`.
A second C3 acted as the NimBLE central. It never scans, connects only to allow-listed bench
boards, and runs at 0 dBm, like the board.

The central drove the board through MTU 247, data-length extension, 2M PHY, connection intervals
of 30, 7.5, 100 and 30 ms, just-works pairing with encryption (`C3_BLE_SMP=ON`), 100 echo rounds of
64 bytes, the coded PHY with 26 more rounds, and back to 1M.

The retail image ran first, then the traced reconstructed image. Both passed, and the central's
12-step lists were identical.

## Method and checks

The trampolines and the attribution rule are those of c3-reach-08. The BLE image has no diagnostic
probe to dump the slots at the end. A generated task prints them every 2 seconds instead
(`c3w_task.c`, which wraps `app_main`). The report counts each body once.

**Function-pointer tables.** `--wrap` rewrites every reference to a wrapped function, including
the controller's C function-pointer tables (`btdm::r_plf_funcs_ro` and others). Those slots now hold
the trampoline, which jumps straight to the function. `tools/data_verify.py` accepts a slot that
points at the same symbol's trampoline, and only that (tested). This is also what makes calls
through the tables traceable: 104 of the attributable callers are indirect `jalr`s, and 19 come
from mask-ROM code (checked against `esp32c3_rev3_rom.elf`). For an indirect `jalr` the target is
not known, so for those 104 of the 141 receipts the named caller is the function that holds the
return address; the record cannot rule out an indirect call to another function that then
tail-jumped into the body (c3-reach-08, "Method"). Entry into the body is certain in every case.

The coordinator's checks:
- **Registers on entry.** No retail controller body reads t0, or any temporary t0-t6, on its entry
  path (374 scanned). The trampoline preserves every register in any case.
- **Attribution.** 375 trampolines were linked and 150 entered; 141 have an attributable caller.
  The other 9 are not counted. Three are tail entries through a ROM routine, for example ROM's
  `r_lld_adv_frm_isr` jumping into `r_lld_adv_end_hack`. Six have a return address after a ROM
  instruction objdump cannot decode (`.insn`), so they are left unattributed.
- **Negative control.** `r_lld_sync_start_eco` (periodic-advertising sync, which this workload
  never uses) is linked and was wrapped. Its slot stayed empty.

## Images and audits

The images were built by `tools/check-ble-workload.sh` (`C3_BLE_SMP=ON`, `C3_WRAP_TRACE_DIR`) from
branch `claude/c3-reach` at 3b09506c. `audits-and-limits.json` records:
- 716 linked ledger bodies, 0 retail-owned, 0 of unknown owner;
- 0 bytes of retail radio code;
- `libbtdm_app.a` out of the link;
- graded-built, data-verify and bt-regions audits pass.

## Result and limits

141 libbtdm_app candidates become whole, with receipts of method `trace`. Of the traced set, these
stay candidate, each listed in `audits-and-limits.json`:
- 122 bodies are not linked in this configuration;
- 224 were wrapped but never entered through the wrapper (features this workload does not use, or
  calls from mask-ROM tables or from inside their own object);
- 9 were entered with no attributable caller.

The ROM-bound controller bodies are outside this route. They need the ROM-override coverage
build. The ledger marks 810 `libbtdm_app` bodies `runs_from: rom`; 479 of them were still
candidates at this round, and 331 already had reach receipts from earlier override runs.

**Later results (ledger at main `063c2982`, 2026-12-06, while the reproduction sweep was still running).** Of the 141
bodies this fixture made whole, 16 were
`unreproduced` and one, `r_lld_adv_pkt_rx_connect_ind_hack`, was `revoked`: today's oracle shows its
C diverging from retail (`evidence/c3-strength-audit-01/` and `evidence/c3-reproduce-01/`; the
ledger has the current labels). Reach is unaffected. The round above passed with that divergent C
in the image, so a passing round is not evidence that every reached body is correct.
