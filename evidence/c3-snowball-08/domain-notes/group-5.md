<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh domain notes, group 5 (the two bodies unblocked by infeasible-review-22)

Arm tags (LOG, MEMCMP) as in group-3.md. Reviewed sites that the oracle counts both ways (generic
cases reach the infeasible arm) are listed with their review.

## mesh_nwk_io_process

- 0x14, 0xa8: LOG.
- 0x6e: the subtype bound. Its taken arm is reviewed infeasible (infeasible-review-22). The oracle
  counts it both ways through generic cases.
- The jump-table dispatch at +0x80 is not a conditional site.

## mesh_set_router

The argument is the application's mesh_router_t (esp_mesh.h): ssid[32] at +0, ssid_len at +32,
bssid[6] at +33, password[64] at +39. mesh_set_router has two callers:
- esp_mesh_set_router (public, +0x7e), directly;
- mesh_nwk_io_process subtype 9, which carries the same pointer.

esp_mesh_set_router tests only the pointer (+0x8) before either path. No field is validated, so every
field value is the application's choice. Rule: public API arguments are judged from real callers,
and the caller here is the application.

The arms:
- 0xa: the NULL arm is reviewed infeasible (infeasible-review-22). The oracle counts it both ways.
- 0x16, 0xb4, 0x13a: LOG.
- 0x8e `bgeu 31, (u8)(ssid_len - 1)`: ssid_len in 1..32 or not. Both are application choices.
- 0xa8 and 0x1e8: MEMCMP. memcmp(router + 33, MESH_ZERO_ADDR, 6) compares the application's bssid
  with MESH_ZERO_ADDR, a 6-byte .bss object of mesh_io.o that no store writes (address-of scan), so
  it is all zero. A zero bssid ("any AP") and a set bssid are both application choices.
- 0x196: MEMCMP over the stored router config, as in callee-returns.md (setting the same router
  again).
- 0x124 `beqz strnlen(password, 64)`: an empty password (open router) or not. Application choice.
- 0x12c `bgeu 56, len - 8`: a password length in 8..64 or in 1..7. Application choice; nothing
  rejects it beforehand.

## Domain note for the two review-22 sites (coordinator ruling: retail UB is outside the domain)

mesh_nwk_io_process +0x6e and mesh_set_router +0xa: the domain excludes the retail UB window after an aborted esp_mesh_stop exit wait (queue deleted while task_main may block on it). Executions that pass through
undefined behaviour in retail are outside the domain, as memory corruption already is.
