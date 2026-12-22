<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Pre-init lemma for the libespnow class A/B log guards (audit A-1222 DOUBT A)

Status: **Approved**: independent Claude reviewer (coordinator-run), infeasible-review-70, 2026-12-22 (`../REVIEW-70.md`). Author: a1222-espnow (Claude). It extends the domain of the approved
class A/B sites (infeasible-review-02, as amended by infeasible-review-05) from "call entered after
esp_wifi_init() returned" to **every call**, for these bodies and sites:

| body | sites (tools/infeasible_sites.json) | public entry and line into the body |
|---|---|---|
| esp_now_add_peer | 0x3e, 0x44, 0x90, 0x96 | itself (public) |
| esp_now_unregister_send_cb | 0x3a, 0x40, 0x88, 0x8e | itself (public) |
| mt_register_send_cb | 0x1a, 0x20 | esp_now_register_send_cb +0xcc |
| mt_register_recv_cb | 0x1a, 0x20 | esp_now_register_recv_cb +0xcc |
| mt_get_user_oui | 0x1a, 0x20 | esp_now_get_user_oui +0x84 |
| mt_get_key_idx.constprop.0 | 0x4a, 0x56 | mt_set_lmk +0x38 <- mt_add_peer +0x2b6 <- esp_now_add_peer +0xcc; mt_mod_peer +0x92, and mt_set_lmk <- mt_mod_peer +0xe6, <- esp_now_mod_peer +0xcc |

Class A sites test `g_osi_funcs_p == NULL` (a fresh `lw` of the symbol, LO12 relocation); class B
sites test the adapter's `_log_write` slot (+332) loaded from it. Review 02/05/40 classified them.

## Premises (each already established, cited)

- **W1, writers of `g_osi_funcs_p`** (infeasible-review-40 §2, anchor-aware, all 17 pinned archives,
  ROM rev0/rev3/rev101): the symbol is defined only by the ROM linker script (0x3fcdf954), its
  address never escapes, and its only store is `wifi_osi_funcs_register` +0x60, which stores only
  while the pointer is 0, with a non-NULL argument, and never clears it. So its value over a run is
  0 until one store of a non-NULL adapter pointer, then that pointer forever (also across
  esp_wifi_deinit, which does not store it).
- **A-ROMBSS** (coordinator 2026-12-21, named premise with its mechanical check): the ROM `.bss`
  clear leaves it 0 and nothing writes it between ROM reset and the first app store. So it is 0 when
  app code starts.
- **Domain of the adapter** (review-05 wording, unchanged): the registered adapter is ESP-IDF's
  default `g_wifi_osi_funcs`, whose `_log_write` (+332) is the static `esp_log_write_wrapper`, and no
  store reaches +332 (review 40 §3-4).
- **[P-abort-PMP]** (PROOF-P-abort-pmp-null.md): a data access below 0x20000000 does not complete;
  the execution ends in the panic handler.

## Caller census (relocation scan, all 17 pinned archives, every relocation section)

References to the four mt_ bodies and to their transitive callers mt_set_lmk, mt_add_peer and
mt_mod_peer are only the `R_RISCV_CALL`s listed in the table (no data relocation, no address
formation, no ROM alias in any `esp32c3.rom*.ld`, no ESP-IDF source reference). esp_now_add_peer
and esp_now_unregister_send_cb are public (`esp_now.h`) and have no archive caller.

## Entry sequence (retail disassembly, `objdump -dr`, relocations resolved)

All seven public wrappers involved (esp_now_add_peer, esp_now_unregister_send_cb,
esp_now_register_send_cb, esp_now_register_recv_cb, esp_now_get_user_oui, esp_now_mod_peer, and
esp_now_set_peer_rate_config for the other audit item) begin the same way (offsets for
esp_now_add_peer; esp_now_unregister_send_cb is 2 bytes earlier, esp_now_set_peer_rate_config
2..8 bytes later):

```
0x0e  lw   a4, 0(%lo .LANCHOR0)        ; g_espnow_lock
0x1c  lw   a5, 0(%lo g_osi_funcs_p)    ; P
0x26  bnez a4, L                      ; lock exists
0x28  lw   a5, 76(a5)                 ; P->_recursive_mutex_create (address P+76)
0x2a  jalr a5
0x2c  sw   a0, 0(.LANCHOR0)
0x30  bnez a0, L
0x32  lw   a5, 0(%lo g_osi_funcs_p)    ; class A site 0x3e tests this reload
...
L: 0x78 lw a5, 0(%lo g_osi_funcs_p)    ; reload P
   0x7e lw a5, 84(a5)                  ; P->_mutex_lock    (address P+84)
   0x80 jalr a5
```

Every path from entry to a listed site, or to the call into an mt_ body, executes `lw a5,76(P)` (lock
absent) or `lw a5,84(P)` (at L) first, where P is the value of `g_osi_funcs_p` read at entry or at L.

## Lemma

For every call of the public wrapper, whenever entered (before, during or after esp_wifi_init, after
esp_wifi_deinit), no listed class A site takes its NULL arm and no listed class B site takes its
NULL-slot arm.

Proof. Take the first `lw` of `g_osi_funcs_p` on the path (0x1c), value P0.
1. P0 = 0. The next adapter access on either path is `lw 76(0)` = 0x4c or (at L, reloaded value P1)
   `lw 84(P1)`. If P1 = 0 that is address 0x54. Both are below 0x20000000, so by [P-abort-PMP] the
   execution ends there, before any listed site and before any mt_ call. If P1 ≠ 0, see case 2 with
   P1 in place of P0 (the lock path starts at L).
2. P0 ≠ 0 (or P1 ≠ 0). By W1 the pointer is never stored again, so every later load of
   `g_osi_funcs_p` in this call and in its callees returns the same non-NULL value: each class A
   test is false. That value is the registered adapter, the default one (domain), whose +332 slot
   is the non-NULL `esp_log_write_wrapper` and is never written: each class B test is false.

g_espnow_lock non-NULL with P = 0 cannot occur (its only stores are +76 results, made after a P ≠ 0
load), but the proof does not need that: the path through L dereferences P1 itself.

The lemma needs neither "after esp_wifi_init returned" nor any ordering with esp_wifi_init on another
task: a concurrent registration between 0x1c and the guard only turns case 1 into a trap at 0x4c
(the value already loaded is 0) or leaves case 2 unchanged.

## What the oracle checks

- esp_now_add_peer and esp_now_unregister_send_cb now carry a pre-init case each (both NULL:
  `g_osi_funcs_p`, `g_espnow_lock`), graded as a fault outcome (`verify.FAULT_TARGETS`): retail and
  candidate both stop on a load at 0x4c. Control: with the FAULT_TARGETS entry removed the same body
  fails with `UC_ERR_READ_UNMAPPED` (run 2026-12-22), so the case does reach that load.
- The mt_ bodies are not reachable pre-init (the wrappers trap first), so they get no such case.

## Debt

None found: every adapter offset involved (76, 84) is below 0x20000000, and no path reaches a site
or an mt_ call without one of the two loads.
