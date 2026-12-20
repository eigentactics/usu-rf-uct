<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: wifi_event_id2str +0x6, the "event id > 68" arm is infeasible on the C3

Body: `wifi_event_id2str` (`libmesh.a`, `mesh_utilities.o`). Ledger: partial, branch coverage
0/1, after libmesh domain screen (ii) (evidence/c3-snowball-08, "screen (ii)").

Site: +0x6, the bounds check that sends an event id above 68 to the default string (`.L59`) and
any id 0..68 through the body's jump table. The single conditional branch site of the body.

Claim: on every real call, the id (a0 at entry) is 1. So the branch at +0x6 always falls through
to the jump table, and its "taken" outcome (id > 68) is never reached.

## 1. The body has exactly one caller

- **Relocations.** `objdump -r` of every archive in `components/esp_wifi/lib/esp32c3` and
  `components/esp_phy/lib/esp32c3` (the pinned Wi-Fi and PHY archives) names `wifi_event_id2str` in
  one relocation outside its own sections: the
  `R_RISCV_CALL` at `mesh_wifi_event_cb` +0x2bc (`mesh_parent.o`). Its own `.text` and `.rodata`
  relocation sections are the body's internals (the jump table and strings).
- **Not address-taken.** No `R_RISCV_32` (data) relocation and no `%hi`/`%lo` pair names it
  (`tools/mesh_caller_args.py`: `w5x_caller_args.json` lists it with no `unconstrained` reason,
  so it is not public, not address-taken, not named in IDF source, and has a direct caller).
- **No other archive.** `nm -A` over every other pinned C3 archive (BT controller, coexist,
  openthread and the rest) finds no reference.
- **Not in ROM or IDF.** No ESP32-C3 ROM linker script (`components/esp_rom/esp32c3/ld`, all
  revisions) and no ESP-IDF C source or header names it.
- **Local to the archive.** The symbol is global but only `libmesh.a` uses it. It is in no header,
  so it is not public API. That rests on the coordinator's ruling that exported functions with no
  header are not public API, so an application calling it by name is out of domain.

## 2. That call passes 1

At `mesh_wifi_event_cb` +0x2ba, the instruction immediately before the call's `auipc` (+0x2bc) is
`li a0,1`. No branch targets +0x2bc or +0x2c0, so every path into the call executes it. The
argument census (`w5x_caller_args.json`) records the site as a0 ∈ {1}.

`mesh_live_args.json` lists a0 as the body's only live-in register, so no other argument reaches the
branch.

## 3. So +0x6 never takes the id > 68 arm

+0x6 compares a0 (the id) unsigned against 68 and branches to the default when 68 < id. With id = 1
on the only call, the branch falls through on every execution. The case that reached the other
arm was labelled beyond domain by screen (ii) ("argument a0 = …: no real call site passes these
arguments"), so the arm left the both-ways count.

## Residuals

- The proof rests on the pinned archives and ESP-IDF v6.1.1 tree as listed. Another build that
  adds a caller would void it.
- A concurrent write to a0 is impossible: it is a register of the calling task.

## Entry proposed for tools/infeasible_sites.json (after review)

    "wifi_event_id2str": [{"archive": "libmesh.a", "site": "0x6",
      "argument": "bounds check id > 68; the only caller (mesh_wifi_event_cb +0x2bc) passes li a0,1 on every path; no other reference in the pinned archives, ROM ld or ESP-IDF",
      "evidence": "evidence/c3-snowball-08/PROOF-wifi_event_id2str-0x6.md; oracle/rv32/w5x_caller_args.json",
      "author": "agent/c3-coex", "reviewer": "<reviewer>", "reviewed": "<date>"}]
