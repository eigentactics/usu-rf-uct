<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# [P-abort] citation: a C3 data access below 0x20000000 is a precise, terminal access fault

Status: **Approved**: independent Claude reviewer (coordinator-run), infeasible-review-70, 2026-12-22 (`../REVIEW-70.md`).
Written for audit A-1222 ( coordinator ruling 2026-12-22 "Public calls before
esp_wifi_init stay in domain ... A NULL-adapter dereference before a guard may count as [P-abort]
only with a hardware citation that the C3 load from that address deterministically traps").
Author: a1222-espnow (Claude). Board test: **not required** in the author's view (see "Board
confirmation" at the end); none was run.

## Claim

In every application built with ESP-IDF v6.1.1 for the ESP32-C3 (any sdkconfig in the domain), a
load or store executed by the application CPU whose data address lies in `[0x0000_0000, 0x2000_0000)`
does not complete. It raises a precise load (store) access fault, `mcause` 5 (7), with the address
in `mtval`, and the trap enters ESP-IDF's panic handler, which ends the execution (default: print and
reset). So "loads `76(NULL)` = 0x4c" is a defined terminal outcome of the same kind as [P-abort]
(the ESP_ERROR_CHECK abort, ruling 2026-12-18): execution after that instruction does not exist.

## 1. Hardware: what a locked PMP entry does on the C3

ESP32-C3 Technical Reference Manual, Version 1.4 (2026-03-26; PDF sha256
`90ef825653e7a2657dc1bb294041aace9f9b69da87d775c2f1b5bd11eb317423`, fetched 2026-12-22 from
documentation.espressif.com), Chapter 1 ESP-RISC-V CPU:

- §1.8.2 Features: "The PMP unit can be used to restrict access to physical memory. It supports
  16 regions and a minimum granularity of 4 bytes." Non-conformances: no static priority
  (overlapping regions), NAPOT ≤ 1 GB. "If software still tries to program multiple PMP entries
  with overlapping region having contradicting permissions, then access will succeed if it matches
  at least one of enabled PMP entries. An exception will be generated, if access matches none of
  the enabled PMP entries."
- §1.8.3 Functional Description: "By default, PMP grants permission to all accesses in machine-mode
  ... In cases where PMP checks are also required in machine-mode, software can set the lock bit of
  required PMP entry to enable permission checks on it. Once lock bit is set, it can only be cleared
  through CPU reset." ... "any load/store access without valid read/write permissions, will result
  in exception generation with mcause updated as load access and store access fault respectively.
  In case of load/store access faults, violating address is captured in mtval CSR."
- §1.4.2 Register Description, Register 1.10 mcause (0x342), Exception Code: "0x5: PMP Load access fault", "0x7: PMP Store
  access fault".
- Chapter 3 System and Memory, Figure 3.2-1 (System Structure and Address Mapping): `0x0000_0000 –
  0x3BFF_FFFF` Reserved.

RISC-V Privileged Architecture (v1.10, which §1.8.1 names as the reference): a locked (`L`) entry's
permissions are enforced for M-mode accesses; a load that fails the PMP check raises a precise load
access-fault exception (cause 5) and the faulting instruction does not complete (no register write).

## 2. ESP-IDF v6.1.1 programs a locked no-access entry over [0, 0x20000000)

- `components/esp_hw_support/port/esp32c3/cpu_region_protect.c`, `esp_cpu_configure_region_protection()`:
  `const unsigned NONE = PMP_L | PMP_TOR;` then `PMP_ENTRY_SET(0, SOC_DEBUG_LOW, NONE);` ("1. Gap at
  bottom of address space"). `SOC_DEBUG_LOW` is `0x20000000` (`components/soc/esp32c3/include/soc/soc.h:190`).
  TOR entry 0 covers `[0, pmpaddr0)` = `[0, 0x20000000)` with L set and R/W/X clear. Every other
  entry (1..13 TOR, 14 TOR, 15 NA4 at `0xFFFFFFFC`) lies above `0x20000000` (the file's
  `_Static_assert` chain orders them), so an address below `0x20000000` matches entry 0 only; the
  C3's "succeeds if it matches at least one enabled entry" non-conformance therefore does not apply.
  The file has no preprocessor condition around entry 0, and it is built unconditionally
  (`components/esp_hw_support/CMakeLists.txt:27`, `port/${IDF_TARGET}/cpu_region_protect.c`).
- Called from `bootloader_init_mem()` (`components/bootloader_support/src/bootloader_mem.c`, under
  `#if !BOOTLOADER_BUILD || CONFIG_BOOTLOADER_REGION_PROTECTION_ENABLE`, i.e. always in the app),
  which `system_early_init()` calls (`components/esp_system/port/cpu_start.c:703`, under
  `#if !CONFIG_SECURE_ENABLE_TEE`), which `call_start_cpu0()` calls (`cpu_start.c:1017`) before any
  application code. `CONFIG_SECURE_ENABLE_TEE` cannot be set on the C3: its menu
  `components/esp_tee/Kconfig.projbuild:2` `depends on IDF_TARGET_ESP32C6 || IDF_TARGET_ESP32H2 ||
  IDF_TARGET_ESP32C5 || IDF_TARGET_ESP32C61`. (The bootloader also runs the same function with the
  default `CONFIG_BOOTLOADER_REGION_PROTECTION_ENABLE`; either way the entry is locked before the app's
  first instruction of user code.)
- Nothing reprograms it: a search of `components/` for `PMP_ENTRY_SET`, `pmpaddr`/`PMPADDR`,
  `pmpcfg`/`PMPCFG` outside `esp_tee` and other targets' ports finds only `riscv/include/riscv/csr.h`
  (the macro), this file, and `ulp/lp_core/lp_core/lp_core_pmp.c` (the LP core of other chips; the C3
  has no LP core). Locked entries could not be changed anyway (§1.8.3, until CPU reset).
  `esp_gdbstub` only refuses reads outside valid regions ("see esp_cpu_configure_region_protection");
  it does not reprogram PMP.
- The pinned radio archives cannot change it either: PMP CSRs are M-mode CSRs written with `csrw`;
  locked entries ignore writes.

## 3. The trap is terminal

ESP-IDF's RISC-V exception vector routes synchronous exceptions to the panic handler
(`components/riscv/vectors.S`, `_panic_handler` -> `panicHandler`; `components/esp_system/port/arch/riscv/panic_arch.c`). `CONFIG_ESP_SYSTEM_PANIC`
(`components/esp_system/Kconfig:30`) has the default `ESP_SYSTEM_PANIC_PRINT_REBOOT`; its other
choices (print and halt, silent reboot, GDB stub) are all terminal for the faulting execution. There
is no public API that resumes the faulting instruction.

## 4. Use in proofs

A proof may name **[P-abort-PMP]**: "an instruction whose data address is below 0x20000000 does not
complete; the execution ends in ESP-IDF's panic handler". Proof obligations when using it:
1. show the address is a NULL-derived pointer plus an offset < 0x20000000 (so no wrap above);
2. show the access is a data load/store executed by the app CPU (not DMA, not ROM-code-only paths
   that run before `call_start_cpu0`), after `system_early_init`;
3. the oracle grades the outcome where a case exists (`verify.FAULT_TARGETS`: retail and candidate
   must fault with the same kind at the same address after the same calls).

## Scope notes (review 70)

- "Any sdkconfig in the domain" holds because the 2026-12-22 ruling puts non-default Kconfig out of
  domain. The one non-default route found that could change PMP state is CPU power-down in light sleep:
  it happens only through `esp_pm_configure()`, which needs CONFIG_PM_ENABLE=y (default n), and the PMP
  is then restored only by the retention DMA (TRM §9.5 does not list the PMP CSRs). That path is out of
  the default domain and not covered by this note.
- The bootloader is taken to be the same ESP-IDF v6.1.1 build (the pinned build). An app's writes to an
  entry an older bootloader had locked differently would be ignored, so such a bootloader is not covered.

## Board confirmation

Not run (the board is not this agent's). The author's view is that the citations suffice: the
behaviour follows from the TRM's description of locked PMP entries plus ESP-IDF source that is
compiled unconditionally for the C3. If a reviewer wants silicon evidence, a one-line test app
(`volatile uint32_t *p = (uint32_t *)0x4c; (void)*p;` from `app_main` on a C3 with the default
sdkconfig) should print `Guru Meditation Error: Core 0 panic'ed (Load access fault)`, `MCAUSE
0x00000005`, `MTVAL 0x0000004c`, then reboot.
