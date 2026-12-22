<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# esp_mesh_ps_duty_cycle_get_process: exactly one of a0, a1 is non-NULL (for review)

Author: a1222-scmesh fork M-B (claude/a1222-scmesh-mb), 2026-12-22, for audit A-1222-full
(esp_mesh_ps_duty_cycle_get_process WRONG: log arms witnessed only by fill-pattern g_log_level).
Status: **for independent review**. Not in `tools/infeasible_sites.json`. The cases with a0 = a1 = NULL
(19, 20, 22) are labelled in `oracle/rv32/domain_overrides.json`, which only removes credit.

Archives: the pinned C3 `libmesh.a` (sha256 `5158635a2a8f8e81…`) and `libnet80211.a` (sha256
`ce1d11b74e544258…`). Offsets are from the named function.

## Claim

At every in-domain entry of `esp_mesh_ps_duty_cycle_get_process` (libmesh `mesh_quick.o`), exactly one of
a0 and a1 is NULL. Hence:

| Site | Test | Arm without in-domain execution |
|---|---|---|
| 0x2a | a branch when a0 is non-zero (reached only when a1 = 0, from 0xe) | fall-through 0x2c (a0 = a1 = 0) |
| 0x36 | a branch when 2 >= (unsigned) g_log_level | both arms: only reached from 0x2c |
| 0x48 | a branch when g_osi_funcs_p is zero | both arms: only reached through 0x36's fall-through |
| 0x4e | a branch when _log_write is zero | both arms: as 0x48 |

(0x48/0x4e are already one-way; 0x2a becomes one-way once the a0 = a1 = NULL cases are labelled.)

## 1. How the body is reached

- **Address only, never called directly.** A relocation scan of the 7 libraries of
  `components/esp_wifi/lib/esp32c3`, plus `libphy`/`libbtdm_app` (`objdump -r`, symbol name and its
  `.text.` section) finds one reference to `esp_mesh_ps_duty_cycle_get_process`:
  `esp_mesh_quick_funcs_init` +0x19c/+0x1a0 (`%hi/%lo`), stored at +0x1a4 into word 24 of the table at
  `esp_mesh_quick_funcs`+128, i.e. `esp_mesh_quick_funcs`+0x98 (a4 = `esp_mesh_quick_funcs`+128 at +0xce).
  ESP-IDF C sources do not name it.
- **The slot's readers.**
  - `libnet80211.a` `wifi_mesh_ps_duty_cycle_get_process` loads `esp_mesh_quick_funcs`+0x98 by an
    addend relocation (+0xc/+0x10) and tail-calls it (+0x1c an indirect jump through a5) with **a0 = msg[12], a1 = msg[20]**
    (+0x18/+0x1a), after a branch when a0 is zero on the message (+0x16).
  - No other relocation names `esp_mesh_quick_funcs+0x98`. The other `esp_mesh_quick_funcs` users in
    libnet80211 load other slots (12, 16, 28, 36, 40, 44, 48, 60, 112, 116; checked at each base load), and those in `libpp.a` load slots +0x78, +0x80, +0x84, +0x88, +0x8c and +0x94 (its an instruction of kind lw loads use bases that are not the table; review 74).
  - The ROM exposes the table through `g_esp_mesh_quick_funcs_ptr` (`esp32c3.rom.ld`: 0x3fcdf8f0;
    stored by `net80211_data_ptr_init`). In the rev0, rev3 and rev101 ROM ELFs the pointer is loaded
    three times and the slots read are 148, 40 and 28 only; never 152.
- **The messages.** `wifi_mesh_ps_duty_cycle_get_process` is referenced only by three senders in
  `libnet80211.a` `ieee80211_mesh_quick.o` (relocations at +0x44, +0x54, +0x22 below), each storing it
  into the ioctl message's handler word (+4) of a fresh 24-byte buffer and posting it with
  `ieee80211_ioctl`, which runs the handler with that message:

  | Sender (public API) | msg[12] (a0) | msg[20] (a1) |
  |---|---|---|
  | `esp_mesh_get_active_duty_cycle` | the word store of zero to a0+12 at +0x56 | the word store of sp to a0+20 at +0x5a: a stack buffer |
  | `esp_mesh_get_network_duty_cycle` | the word store of zero to a0+12 at +0x66 | the word store of sp to a0+20 at +0x6a |
  | `esp_mesh_get_running_active_duty_cycle` | the word store of a4 to a0+12, a4 = sp+15 (+0x2c, +0x38) | the word store of zero to a0+20 at +0x3a |

  So a0/a1 is either (0, stack address) or (stack address, 0). A stack address is never 0.

## 2. Consequence

From 0xe (a branch when a1 is zero) a1 = 0 leads to 0x28; there a0 is the stack address of the third sender, so 0x2a's
a branch when a0 is non-zero is always taken. Its fall-through, and 0x36/0x48/0x4e behind it, are never executed in domain.

## 3. What it does not claim

- It does not cover the arms reached with a1 non-NULL (0x10 memcpy) or with a0 non-NULL (0x90 onward).
- Concurrency: the message is built and consumed on one path; no other writer gets its address before the
  handler runs (the buffer comes from the adapter's malloc slot at +372 and is only reachable through the
  posted message).
- `ieee80211_ioctl`'s handler call (pass the message unchanged to its +4 handler) is cited, not
  re-derived here; reviewers of `ieee80211_ioctl_process` have read it.

## Effect

`esp_mesh_ps_duty_cycle_get_process`: 0x2a becomes one-way (was counted through case 19, a0 = a1 = 0).
With this proof approved, 0x2a (and 0x36, 0x48, 0x4e, which need an approved entry of their own or this
one) can enter `tools/infeasible_sites.json`.
