<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# TOUCH_Init_guide_glob 0x64 and sc_init_sniffer_glob 0x34, 0x3e, 0x44: the NULL re-check after a store through the pointer

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`); offsets are from each function.

## The sites

| Body | Site | Instruction | Seen | Missing |
|---|---|---|---|---|
| TOUCH_Init_guide_glob | 0x64 | `beqz a5,.L9` on `lw a5,0(s0)` = `pCHListHead` | fall-through | taken (head NULL) |
| sc_init_sniffer_glob | 0x34 | `bnez a5,.L29` on `lw a5,0(s0)` = `pAPListHead` | taken | fall-through (head NULL) |
| sc_init_sniffer_glob | 0x3e | `beqz a5,.L30` (`g_osi_funcs_p` load) | never executed | both |
| sc_init_sniffer_glob | 0x44 | `beqz s1,.L30` (its +332 `_log_write` slot) | never executed | both |

`.LANCHOR2` in `sc_esptouch.o` is `pCHListHead`, and `.LANCHOR3` in `sc_sniffer.o` is `pAPListHead`
(oracle/rv32/packet.py's wave49 anchor map).

## Claim

Each missing arm needs the head to read NULL at the re-check, right after the body stored through the
value it had just put there. On the C3 that is impossible in domain:
- a NULL allocation result is stored through before the re-check, which is a store access fault;
- no other context can clear the head between the store and the re-check.

0x3e and 0x44 lie only on the NULL arm of 0x34. They are also class A/B logging guards (review 26's
classes), which would make their NULL arms infeasible on their own.

## 1. The NULL arm passes through a store to the NULL pointer

- **TOUCH_Init_guide_glob.** At `.L7` (0x3a) the head is loaded (0x42). If it is non-NULL, 0x48
  `bnez a5,.L8` goes straight to the re-load at 0x62, which reads the same non-NULL value (see 2). If
  it is NULL, `_wifi_calloc(1, 16)` is called (0x56/0x5a) and its result stored to the head (0x5c
  `sw a0,0(s0)`). Then 0x5e `sw zero,12(a0)` stores through it. A NULL result reaches 0x62/0x64
  only after a 4-byte store to address 12.
- **sc_init_sniffer_glob.** The same shape, after the head load at 0xc and 0x16 `bnez a5,.L28`:
  `_wifi_calloc(1, 92)` (0x20..0x2a), stored to the head (0x2c `sw a0,0(s0)`), then 0x2e
  `sw zero,88(a0)`, then the re-load at 0x32 and 0x34. A NULL result
  reaches 0x34 only after a store to address 88. Allocation failure is in domain, and it is exactly
  the fault outcome the coordinator approved for `FAULT_TARGETS` (2026-12-18).
- **Each faulting path has its own graded fault-outcome case** (review 27 requirement), so the fault
  is a graded outcome and not only an argument. Both bodies are in `verify.FAULT_TARGETS`, and
  `targets.w49_alloc_fail_cases` adds one in-domain case each (case 12 of 13):
  - sc_init_sniffer_glob: pAPListHead NULL and `_wifi_calloc` failing. Retail's trace ends
    `('osi_slot_368', 92, 1), ('fault', 'store', 88)`, faulting at +0x2e.
  - TOUCH_Init_guide_glob: pETGuideGlob and pCHListHead NULL, the first allocation succeeding and the
    second failing (wave49 opt-in mask `ALLOC_FAIL_*` = 0b10). Retail's trace ends
    `('osi_slot_368', 92, 1), ('osi_slot_368', 16, 1), ('fault', 'store', 12)`, faulting at +0x5e.
    Both globals are set and cleared only together (TOUCH_Init_guide_glob / TOUCH_Free_guide_glob), so
    both NULL is the only real entry state.

  Both bodies are accepted with these cases. The fault marker is part of the compared call trace, so
  retail and our C fault with the same kind at the same address.
- **On the C3, addresses 12 and 88 are not writable memory.** The low address space below the
  internal memory regions is unmapped, so the store raises a store access fault and the body does
  not continue (the panic handler takes over). `oracle/rv32/verify.py` models exactly this:
  `FAULT_REGION = 0x10000` (lane 1, 8247b8fb).

## 2. No other context clears the head between the store and the re-check

The re-check could also see NULL if another context wrote NULL between the store (0x5c / 0x2c) and
the re-load (0x62 / 0x32).
- **Writers.** In the 13 pinned C3 Wi-Fi/PHY/BT archives:
  - `pCHListHead` is never referenced by name. Within `sc_esptouch.o` its anchor `.LANCHOR2` forms
    an address only in `TOUCH_Init_guide_glob` and `TOUCH_Free_guide_glob`. The only other use is a
    plain load, `lw a5,0(a5)` in `TOUCH_Find_sync_ht20_end.constprop.0`.
  - `pAPListHead`'s references outside `sc_sniffer.o` are plain loads (`lw a5,0(a5)` /
    `lw a5,0(s4)` / `lw a5,0(s11)`), in `KISS_Find_channel_*`, `KISS_Deal_with_ht20`, `TOUCH_*`,
    `sc_get_ssid_passwd`, `sc_get_apinfo*` and `sc_cmp_bssid_crc`.
  - Within `sc_sniffer.o` its anchor `.LANCHOR3` forms an address in `sc_init_sniffer_glob`,
    `sc_free_sniffer_glob` and `sc_wifi_scan_done`. `sc_wifi_scan_done`'s non-stack stores go to
    nodes (+88, +84, +46), `pAPListTral` (`sw ...,0(s4)`) and `SnifGlob`, never to the head.
- **Their callers.** `sc_init_sniffer_glob` and `TOUCH_Init_guide_glob` are called only from
  `esp_smartconfig_start_local`. `sc_free_sniffer_glob` and `TOUCH_Free_guide_glob` are called only
  from `esp_smartconfig_stop_local`. Those two are referenced only as the function pointer that
  `esp_smartconfig_internal_start` / `esp_smartconfig_internal_stop` pass to
  `esp_wifi_ipc_internal(cfg, sync=1)`.
- **Where those run.** `esp_wifi_ipc_internal` (libnet80211 `ieee80211_api.o`) hands the
  request to `ieee80211_ioctl`: a tail call at +0x7c (sync) and a call at +0xfc (async). That function checks `current_task_is_wifi_task` and otherwise
  posts the request to the Wi-Fi task with `pp_post`. So every writer runs on the Wi-Fi task, as does
  the body under proof. A task does not run concurrently with itself, and nothing between the store
  and the re-load blocks or yields: 0x5e / 0x2e is a plain store, with no call in between. Preemption
  by another task cannot run these writers either, since they run only on the Wi-Fi task. This relies
  on the pinned default sdkconfig, in which the Wi-Fi task is one FreeRTOS task on the single-core C3.

So the re-load reads the value the body itself just stored: non-NULL, or NULL only after the faulting
store.

## 3. 0x3e and 0x44

Both are reached only by falling through 0x34 (head NULL), which section 1 rules out. They are also
review 26's class A (`beqz` on a `g_osi_funcs_p` load, 0x3a/0x3e) and class B (`beqz` on its +332
slot, 0x40/0x44). Their NULL arms are infeasible in the domain on that ground too. Their non-NULL
arms are the ones this proof excludes.

## Domain boundary for the Wi-Fi-task premise (review 36)

This proof's serialisation premise, that smartconfig's callbacks and handlers run only on the
Wi-Fi task (ppTask), holds in domain. One path runs smartconfig scan code on another task. The
OBSS-scan timer `cnx_obss_scan_timeout` is an esp_timer callback, and it reaches
`scan_cancel` → `chm_cancel_op` → `scan_done` → `sc_wifi_scan_done` on the esp_timer task. It is
gated by `g_ic`+572 bit 0, which only `esp_wifi_internal_ioctl(WIFI_IOCTL_SET_STA_HT2040_COEX)` sets,
and that is declared in `esp_private/wifi.h`. Private headers are not public API, so the path is out of
domain (coordinator ruling, 2026-12-19), and this proof's verdict stands. See
`PROOF-sc_wifi_scan_done-list.md` §3.

## Regenerate

```sh
. ~/esp/esp-idf/export.sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3
riscv32-esp-elf-objdump -dr --disassemble=TOUCH_Init_guide_glob $A/libsmartconfig.a
riscv32-esp-elf-objdump -dr --disassemble=sc_init_sniffer_glob $A/libsmartconfig.a
riscv32-esp-elf-objdump -dr $A/libsmartconfig.a | grep -n "pAPListHead\|pCHListHead\|LANCHOR2\|LANCHOR3"   # with each member's anchor map
riscv32-esp-elf-objdump -dr --disassemble=esp_wifi_ipc_internal --disassemble=ieee80211_ioctl $A/libnet80211.a
```
