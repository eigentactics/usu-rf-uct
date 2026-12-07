<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust timer, FTM, NVS, core and off-channel batch 19

> **Unpublished records.** This directory holds only this README. The linked-body counts,
> ownership-audit results, board results, durations and line-match counts below come from build and
> run records that are not published, so they cannot be checked from this repository. The ledger
> arithmetic (ports of 1,222, and bridge bodies) can be recomputed from `ledger/esp32c3-rust.json`
> at the round's commit.

This batch adds 51 independently graded Rust bodies from six linked libnet80211 groups: the
fourteen selected FTM bodies, ten selected NVS bodies, ten selected timer bodies, eight core
ieee80211 bodies, eight selected off-channel bodies, and the variadic `wifi_log` ABI entry. "Selected"
is a subset of each member: after this batch the members stood at FTM 15 of 52, NVS 21 of 29,
timer 11 of 30, core 21 of 28 and off-channel 12 of 14. The Rust ledger now
contains 548 of the 1,222 libnet80211 bodies, leaving 674 bodies in its explicit reconstructed-C
bridge. The default selectable build links 419 Rust bodies and 301 bridge bodies, alongside five
expected platform overrides. Its ownership audit found no wrong owner, surviving retail
libnet80211 section, misplaced body, or Rust panic symbol.

The workload build enabled the candidates-01, candidates-02, reach and scan-profile phases. It
linked 49 of the 51 new Rust objects; ESP-IDF's two named strong platform implementations supplied
`ftm_initiator_cleanup` and `ieee80211_ftm_attach`, as they do for every selection. Overall the
image linked 475 Rust bodies and 358 C bridge bodies plus the five expected platform overrides.
The generated configuration and non-net80211 owners were identical to reconstructed C, and both
images were explicitly confirmed at the 10 dBm Wi-Fi maximum before flashing.

One workload-matched open-network run compared the complete reconstructed-C archive with the Rust
selection. The AP used channel 1 at 0 dBm. Both scenarios passed in 167.6 seconds, all 161 stable
candidate/reach result lines matched, scan profiles matched, and every requested host traffic,
aggregation and DELBA action completed successfully.

An earlier setup attempt was discarded: although its build-directory configuration requested the
10 dBm limit, the fresh IDF invocation had not bound `SDKCONFIG` to that file and regenerated the
project's 20 dBm default. A known-good/current-C diagnostic isolated that configuration error. The
evidence run above used rebuilt images whose generated configurations report 10 dBm and match the
known-good configuration hash.

The timer image passed its self-check after the run, the transient AP profile was deleted, and the
AP interface was left administratively disconnected. The complete-archive objects in this run
were the receipt-bound uninstrumented objects, so the run supplies functional parity but no new
per-body Rust caller receipts. Raw logs and local machine, interface, network and board identifiers
are not published.
