<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 07: the ESP-NOW API sweep

This is one paired round on a C3 SuperMini against the host test AP on channel 1. The board was
capped at 10 dBm and the AP card at 0 dBm. The round ran the extra and candidates-01 phases, then
the reach phase built with `C3_ESPNOW_SWEEP` (`tools/leaf-campaign/reach_workloads.c`).

The sweep makes the ESP-NOW API calls that the candidates-03 exchange in c3-reach-04 never made:
- version, and callback registration and unregistration;
- peer add, exist, get, fetch, count, modify (to encrypted, with a local master key) and delete;
- per-peer rate configuration, wake window, and user OUI set and read back;
- remain-on-channel and a switch-channel transmit on the rig channel;
- deinit.

Its only peer is the rig AP's own BSSID, so the one switch-channel frame goes to the rig AP on
channel 1.

The retail image ran first, then the archive-out source image, with the same workload. Both passed,
and all 102 `CAND` lines matched retail, the sweep's results included. The leaf-campaign caller
audit passed. It now trusts the libespnow LMK helper `mt_set_lmk_impl` in sweep runs as well as in
peer runs: the first try of this round stopped there, on a real caller.

## Instrumentation and parity

The source image instruments `libespnow.a` with `C3_COVERAGE`; only the naked body is left out.
18 of the reached candidates were flagged by `tools/coverage_unsafe.py` and are listed in
`instrumented-despite-flag.json`. Under the coordinator's ruling of 2026-12-06 they count, because
the same workload also passed with 102/102 `CAND` parity on the *uninstrumented* archive-out image
(`audits-and-parity.json`).

## Images and audits

The images were built by `tools/check-wifi-workloads.sh` from branch `claude/c3-reach` at
30710b44, with the caller-audit change of the next commit. The coverage build, and the parity
build alike:
- 1,616 linked ledger bodies, 0 retail-owned, 0 of unknown owner;
- 0 bytes of retail Wi-Fi code;
- `libespnow.a` out of the link;
- graded-built, shadow and data audits: 0 findings.

## Result

22 more libespnow candidates got a first caller. Together with c3-reach-04, 49 of the 51 libespnow
bodies are now whole. The two left are `mt_set_lmk`, a wrapper around the `mt_set_lmk_impl` helper
the sweep does reach, and `wifi_sta_restore_default_mac_wrapper`. A libpp body reached in the same
round shares its name with another ledger body, so it is not credited.

The published files record the 102-line `CAND` match for the uninstrumented parity round only
(`audits-and-parity.json`); the match in the coverage round, the caller-audit result and the
board's 10 dBm cap are from the unpublished serial log and build records.
