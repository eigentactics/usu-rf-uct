<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: esp_wifi_mesh_tx +0x4c, the jump-table bound is never exceeded (for review)

Body: `esp_wifi_mesh_tx` (`libnet80211.a` sha256 `ce1d11b7…6791290`, `ieee80211_output.o`,
`.text.esp_wifi_mesh_tx`, 0x94 bytes). Ledger: whole, partial, branch coverage 4/5. The only
one-way site is +0x4c; the fixture reaches its fall-through (+0x50) and never its taken arm (+0x3c).

Claim: at +0x4c, a5 is in 0..20 on every execution, so `bltu a4,a5` with a4 = 20 is never taken.
The argument uses only registers of the running task and the body's own control flow. It does not
depend on the caller, on memory, on concurrency or on the domain.

Regenerate the listing (not committed):

    riscv32-esp-elf-ar p components/esp_wifi/lib/esp32c3/libnet80211.a ieee80211_output.o > o.o
    riscv32-esp-elf-objdump -dr --disassemble=esp_wifi_mesh_tx o.o
    riscv32-esp-elf-objdump -r -j .rodata.esp_wifi_mesh_tx o.o

## 1. The instructions

    +0x14  call ieee80211_output_do          ; result in a0
    +0x1c  lui  a5,0x3                       ; a5 = 0x3000
    +0x1e  addi a4,a5,22                     ; a4 = 0x3016
    +0x22  blt  a4,a0,+0x3c                  ; 0x3016 < a0  -> return
    +0x26  addi a5,a5,1                      ; a5 = 0x3001
    +0x28  blt  a5,a0,+0x44                  ; 0x3001 < a0  -> .L828
    ...
    +0x44  lui  a5,0xffffd
    +0x46  addi a5,a5,-2                     ; a5 = -0x3002
    +0x48  add  a5,a5,a0                     ; a5 = a0 - 0x3002
    +0x4a  li   a4,20
    +0x4c  bltu a4,a5,+0x3c                  ; the site
    +0x50  (index the 21-entry table at .L831 with a5, then jr)

## 2. +0x44 is entered only from +0x28's taken edge

- `tools/argchain.py --preds 44` (output in `argchain-output.txt`) lists one predecessor of +0x44:
  the taken edge of `blt a5,a0` at +0x28. That listing includes jump-table targets.
- The instruction before +0x44 is `ret` (+0x42), so there is no fall-through into it.
- The relocation records name `.L828` (+0x44) once, as the R_RISCV_BRANCH at +0x28.
  The jump table `.rodata.esp_wifi_mesh_tx` holds 21 R_RISCV_32 entries (offsets 0x0..0x50), naming
  `.L826`, `.L830`, `.L832`, `.L833`, `.L834`, `.L835` and `.L837`. It never names `.L828`.
- +0x26 has one predecessor, the fall-through of +0x22 (`--preds 26`).

## 3. The bound

- a0 at +0x22 and at +0x28 is the value `ieee80211_output_do` returned. Its only reaching
  definition is the call at +0x14/+0x18 (`--reach 22:a0`, `--reach 28:a0`: CALL@0x18). No
  instruction between +0x1c and +0x28 writes a0.
- To reach +0x44, +0x22 must fall through, so a0 <= 0x3016 (signed). Then +0x28 must be taken, so
  a0 > 0x3001 (signed). Together, 0x3002 <= a0 <= 0x3016.
- At +0x48, a5 = a0 - 0x3002, so 0 <= a5 <= 20 (`--reach 4c:a5`: DEF@0x48). Both bounds come from
  signed comparisons on the same a0. The subtraction cannot wrap, and as an unsigned value a5 is
  also 0..20.
- So `bltu a4,a5` at +0x4c compares 20 < a5, which is false for every a5 in 0..20. The taken arm
  (+0x3c) is never reached. The returned value never matters, so the proof holds for every
  `ieee80211_output_do` result, including allocation failure and every error code.

This is a compiler range check: the switch on the return code covers 0x3002..0x3016 with a
21-entry table, and the check repeats bounds that +0x22/+0x28 already established.

## Residuals

- Registers belong to the running task. Interrupts and context switches save and restore them, so
  no other task can change a0 or a5 between +0x14 and +0x4c.
- The proof is caller-independent. It holds for the three libmesh callers
  (`esp_mesh_best_effort_tx`, `mesh_tx_task_main`, `mesh_xon_task_main`) and for any other caller.
- A codegen-changing edit to our C that touches this switch needs fresh evidence (the
  infeasible_sites policy).

## Entry proposed for tools/infeasible_sites.json (after review)

    "esp_wifi_mesh_tx": [{"site": "0x4c",
      "argument": "jump-table bound a0 - 0x3002 > 20: +0x44 is entered only from blt 0x3001 < a0 (+0x28) after blt 0x3016 < a0 (+0x22) fell through, on the same a0 (ieee80211_output_do's return), so a5 is 0..20",
      "evidence": "evidence/c3-snowball-08/libnet80211/strength-out/PROOF-esp_wifi_mesh_tx-0x4c.md; evidence/c3-snowball-08/libnet80211/strength-out/argchain-output.txt",
      "author": "claude/n80-s-out", "reviewer": "<reviewer>", "reviewed": "<date>"}]
