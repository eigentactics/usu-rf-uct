<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# radar/: agent brief

`radar/` holds Wi-Fi sensing work: channel state information (CSI) capture, motion detection and
related radar ideas on our own ESP32 boards. It grew from a two-link C3 CSI rig (ESP-NOW beacons
at 100 Hz, receivers with fixed AGC/FFT gain). Several agents may work here at once. The
coordinator merges all of it.

## Workflow

- One worktree and lane per agent:
  `git -C ~/code/github/usu-rf-uct worktree add ~/code/github/usu-rf-uct-wt/radar-<name> -b claude/radar-<name> origin/main`.
  Work only there. Never `git stash` (the stash list is shared across worktrees), never
  `git add -A`, never touch other worktrees.
- **Change files under `radar/` only.** The merge script rejects anything else. If you need a
  change elsewhere (a README row, a tool, reconstructed C), ask the coordinator.
- Hand over with `git -C ~/code/github/usu-rf-uct branch -f ready/claude-radar-<name> <full sha>`
  after merging origin/main, then tell the coordinator the SHA and what changed. Do not push.
- Before each handover run tier 1 without ESP-IDF sourced: `tools/check.sh 1 > log 2>&1; rc=$?`.
  It passes only if rc is 0 and the log says the tiers passed. Don't pipe check.sh into tail.
- Commits are small and named, and end with your model's `Co-Authored-By:` line.
- Route rulings, board claims, sudo and anything physical to the coordinator, not the owner.

## What may be committed

- **Code, firmware sources, docs and small synthetic test vectors.** Every file needs an SPDX
  header. Our own code is `LicenseRef-Palladium-Rule-1.0`. Code derived from ESP-IDF examples is
  `Apache-2.0` with Espressif credited (`NOTICE.d/espressif-derived.txt`).
- **Never commit recordings.** CSI captures (`.cbin`, `.csv`, `.npz`), spectrograms, serial logs
  and anything recorded in the owner's home are personal data: they show who was where and moving
  how. Keep them in `radar/local/` (ignored). Publish only figures the owner has chosen.
- **No host names, MAC addresses, SSIDs or room descriptions** in tracked text. Name boards by role
  (beacon A, receiver B), not by MAC. `tools/privacy_check.py` runs in tier 1 and fails on vendor
  bytes and private data.
- **Code from other repositories:** the first rig was copied from a separate, shared repository. Check
  who wrote each file you carry over and keep its licence. If you can't tell, ask the coordinator
  rather than relicensing it.
- No retail disassembly or transcribed vendor tables.

## Radio and hardware rules

- Our own devices only. Wi-Fi on channels 1 and 6 only, never 11-14 on air.
- C3 TX power at most 10 dBm, set and read back in firmware. BLE at most 0 dBm.
- ESP-NOW only between our own boards. No crafted or injected frames toward any other device.
  Promiscuous reception is fine; filter to our own beacon addresses and keep counts or CSI only,
  never other devices' payloads or addresses.
- Boards are tracked in `~/code/local/esp32c3-prime/analysis/hardware/inventory.json`. Ask the
  coordinator before taking one. Back up a board's flash before the first write, and restore it
  when you finish.
- Never `pkill -f` or kill by pattern: record the PIDs you start, check cmdline and cwd, and kill
  them in a separate step.
- Opening a C3's USB serial port can reset it. Some boards need a manual BOOT+RST to flash; that's a
  physical request for the owner, routed through the coordinator.

## Gain control

The receiver's AGC gain (rx_ctrl word 5 bits 24-31) and FFT scale (bits 16-23, signed) can be
pinned with `phy_force_rx_gain` and `phy_fft_scale_force`. Both are reconstructed in
`targets/esp32c3/baseline/main/rate_helpers/`. Pin both: the automatic FFT scale compensates for
a fixed AGC. A radar change that needs different behaviour from those functions is a
reconstruction change and goes through the normal oracle grading, not this lane.
