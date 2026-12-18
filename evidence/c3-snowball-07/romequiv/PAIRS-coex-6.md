<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# rom-equiv: six libcoexist pairs are equal once the system has booted

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. Per-pair read for the six bodies that
`tools/rom-override/rom_override.py` held in `PENDING_EQUIV` (rom-equiv-triage-04: "slot filled only
on coex_core_pre_init success; an early-init allocation failure leaves it empty"):
- `coex_core_pti_get`, `coex_core_request`, `coex_core_status_get`;
- `coex_schm_interval_set`, `coex_schm_lock`, `coex_schm_unlock`.

**Ruling** (coordinator, 2026-12-18, COORDINATOR-NOTES.md): an allocation failure inside the
`ESP_SYSTEM_INIT_FN` steps before `app_main` (`init_coexist` → `coex_pre_init` →
`coex_core_pre_init`, error ignored) is out of domain, because the domain is a system that booted
normally.

Archive: `libcoexist.a` sha256 `f0d97c7cd5bbad8d242c0c2decbd63414e968d6c24225b474de3d324fdab1ed5`.
ROM: `esp32c3_rev{0,3,101}_rom.elf`.

## The two ways the ROM copies differ

**P1: state through ROM pointers.**

| ROM copy | Archive copy |
|---|---|
| `*coex_env_ptr` (0x3fcdf848) | `coex_env` |
| `*coex_schm_env_ptr` (0x3fcdf840) | `coex_schm_env` |
| `*coex_pti_tab_ptr` (0x3fcdf844) | `coex_pti_tab` |

The archive reaches each object directly, through `.LANCHOR0`/`.LANCHOR1` of `coexist_core.o` and
`.LANCHOR0` of `coexist_scheme.o`; those anchors name exactly these objects.

**P2: calls through the ROM table `coexist_funcs` (0x3fcdf83c).** The archive copy makes the same
calls directly:

| Slot | Function |
|---|---|
| +0 | `coex_core_pti_get` |
| +4 | `coex_core_timer_idx_get` |
| +28 | `coex_hw_timer_set` |
| +32 | `coex_hw_timer_enable` |
| +40 | `coex_schm_lock` |
| +44 | `coex_schm_unlock` |

These slots are filled by `coex_rom_osi_funcs_init` (0x7a–0xf0) with the addresses of those same
symbols, as resolved in the image being linked.

## Per pair, with P1 and P2 holding

- **`coex_core_pti_get`**, **`coex_core_status_get`**, **`coex_schm_lock`**, **`coex_schm_unlock`**:
  instruction for instruction the same as the archive, except that the base comes from the ROM
  pointer (P1). The return conventions are the same: `coex_core_pti_get` 0 / 258 for a NULL out
  pointer; `coex_schm_lock`/`unlock` 0 / -1 / 259 for a NULL semaphore.
- **`coex_schm_interval_set`**: lock, store `a0` at schm env +12, unlock, and return 0, or -1 if
  the lock failed. ROM uses `coexist_funcs`+40/+44 and the env pointer; the archive calls
  `coex_schm_lock`/`unlock` directly.
- **`coex_core_request(a0, a1, a2, a3)`**:
  - Both call `coex_core_timer_idx_get(a1)` and return 258 on 255.
  - Otherwise both call `coex_hw_timer_set(idx, (u8)a0, pti, a2, a3)`, then
    `coex_hw_timer_enable(idx)`, and return 0.
  - The one non-mechanical difference is `pti`. The archive reads `coex_pti_tab[a1]` directly. ROM
    zeroes a stack byte and calls `coexist_funcs`+0 = `coex_core_pti_get(a1, &byte)`; with a
    non-NULL out pointer that stores `coex_pti_tab[a1]` there and returns 0. So the value passed is
    the same.
- **Revisions:** rev0 and rev3 are identical after normalising addresses. rev101 differs from rev3
  only in register allocation and scheduling for `coex_core_pti_get`, `coex_schm_interval_set`,
  `coex_schm_lock` and `coex_schm_unlock`. `coex_core_request` and `coex_core_status_get` are
  identical in all three.
- **Callees resolve to the same symbol in both copies** within any one image, because the table
  holds the same addresses the archive calls directly. Each callee is one of:
  - flash-only, so the same code runs either way (`coex_core_timer_idx_get`);
  - a pair already selected as equal (`coex_hw_timer_set` is in `TRIAGE_04_EQUAL`;
    `coex_hw_timer_enable` is selected);
  - one of these six.

## P1 and P2 hold on every booted system

- **Writers.** In all 19 esp32c3 archives, the only relocations that store to `coex_env_ptr`,
  `coex_schm_env_ptr` and `coex_pti_tab_ptr` are in `coexist_param.o` `coex_rom_data_init`
  (+0x1a, +0x2a, +0x3a). Each stores the address of the matching flash object.
  - The only stores to `coexist_funcs` are `coex_rom_osi_funcs_init` +0x48 (the table pointer, from
    a 48-byte allocation) and `coex_rom_osi_funcs_deinit` +0x1c (zero).
  - No ROM instruction (rev0, rev3, rev101) stores to any of the four ROM words.
  - `romflow` over `coexist_funcs` finds no store through the table in any ROM. Its findings are
    only loads and tail calls through slots.
- **When it runs.**
  - `coex_rom_osi_funcs_init` calls `coex_rom_data_init` first (+0x24), then allocates and fills
    the table.
  - It is called only from `coex_core_pre_init` +0x9c, which is reached unless that function's own
    semaphore creation (+0x28) or `coex_schm_init` (+0x5a) fails.
  - `coex_core_pre_init` is called only from `coex_pre_init`, which runs once, from ESP-IDF's
    `init_coexist` (`ESP_SYSTEM_INIT_FN`, `components/esp_coex/src/coexist.c`) before `app_main`.
  - So P1 and P2 fail only if an allocation fails in that boot step, which is out of domain by the
    ruling.
- **Never undone.** `coex_rom_osi_funcs_deinit` has no caller in the 19 archives: the only
  relocations naming it are inside its own section. `coex_schm_deinit` is unreferenced, and
  `coex_core_deinit` is `li a0,0; ret` (see `strength/forceflag/PROOF-0xae.md`, whose facts review
  21 confirmed). Nothing resets the pointers or the table after boot.

So on a system that booted normally, each of the six archive bodies computes what the ROM copy
computes. They leave `PENDING_EQUIV` for `TRIAGE_04_EQUAL` with this reason (`rom_override.py`).

## Scope

- Retail code; no memory corruption (the heap block that holds the table is not overwritten).
- In an override image, these bodies' C runs for direct calls, and for calls through
  `coexist_funcs` (the table holds the symbol addresses).
- Reach (candidate → whole) still needs a coex-active override board run.

## Regenerate

    C=$IDF_PATH/components/esp_coex/lib/esp32c3/libcoexist.a
    mkdir -p cx && (cd cx && riscv32-esp-elf-ar x $C)
    for f in coex_core_pti_get coex_core_request coex_core_status_get; do riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f cx/coexist_core.o; done
    for f in coex_schm_interval_set coex_schm_lock coex_schm_unlock; do riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f cx/coexist_scheme.o; done
    for f in coex_rom_osi_funcs_init coex_rom_osi_funcs_deinit coex_rom_data_init; do riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f cx/coexist_param.o; done
    for r in 0 3 101; do riscv32-esp-elf-objdump -d esp32c3_rev${r}_rom.elf > rom-rev$r.dis; done   # then compare each body across revisions with addresses normalised
    python3 evidence/c3-snowball-07/strength/infeasible-review-09/reviewer/romflow.py rom-rev$r.dis 3fcdf83c
