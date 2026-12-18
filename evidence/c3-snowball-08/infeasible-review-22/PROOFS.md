<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Two libmesh sites, reviewed in infeasible-review-22: the io-queue argument (c3-snowball-08)

Domain and rules as in reviews 05-16: arguments are judged from the real callers, and a parameter plus
c < 2048 chained through proven values is sound. Offsets are retail offsets into the pinned libmesh.a
(sha256 5158635a...). Short instruction quotes only; regenerate listings with
`riscv32-esp-elf-objdump -dr --disassemble=NAME`.

## The fact sites 1 and 2 rest on: only mesh_set_io_process produces network message type 39

The network task's mbox is `mesh_nwk_mbox` (`.LANCHOR64`, mesh_parent.o). The relocations that name it
are in esp_mesh_nwk_task_init (create), mesh_nwk_task_deinit (free), mesh_nwk_task_main (receive) and
esp_mesh_push_to_nwk_queue (the only sender). Nothing outside libmesh references
esp_mesh_push_to_nwk_queue, in any esp_wifi archive or in ESP-IDF sources.

1. **The push sites** (`proofs/push-sites-msgtype.txt`, as in the review-09 draft). There are 41 call sites.
   Each stores a constant type other than 39, except:
   - mesh_set_io_process stores 39;
   - mesh_wifi_event_cb computes 27..30;
   - esp_mesh_wifi_recv_cb stores 22;
   - esp_mesh_nwk_task_init's mesh_process_parent_organized gives 6, 43 or 36 (`proofs/followup-init-72.txt`);
   - mesh_nwk_task_main +0x2c2 pushes its follow-up buffer at sp+616 (see 2).
2. **The follow-up buffer.** It is initialised to type 48 at +0x13a, meaning "no follow-up", and pushed
   only when the type is not 48.
   - Every direct or helper store to its type word that can reach a push is a constant in
     {6, 8, 17, 26, 31, 32, 33, 34, 36, 43, 48} (`proofs/followup-616.txt` STORES and
     `proofs/push-sites-msgtype.txt`, with the erratum from review 22 at its end).
   - The one register store, +0x30d4 `sw a2,616(sp)`, is always overwritten with 48 at +0x3144
     before control returns to `.L3084`, so it never reaches a push.
   - The draft's open part was the 65 calls that receive the address of another stack object of the
     frame. `proofs/overflow-closure.md` closes every one: no write through any of those addresses can reach
     sp+616.
   - They are libc writes with constant lengths, OS-adapter calls without pointer arguments
     (_log_timestamp, _esp_timer_get_time), the mbox receive of exactly one 184-byte item into
     [432, 616), ESP-IDF/libnet80211 calls that only read their pointer or take none, and libmesh
     helpers with bounded offsets (the 72-byte conflict-roots table indexed below 10; pack_rmv
     offsets 1..6; scan_done offsets 0..1; _mesh_remove_gone offsets 0..1).
   - `_log_write` only reads its arguments: none of the 898 strings in libmesh's string sections has
     a `%n` conversion.
3. So every message of type 39 in the mbox was pushed by mesh_set_io_process.
   - Its message (+0x9c..+0xb4) is {type 39} followed by the 20-byte request struct its caller passed
     (memcpy(sp+12, a0, 20)), then zeros (memset 160).
   - mesh_set_io_process has 13 callers, all direct calls (no other relocation names it). Each passes
     a struct on its own stack whose first word is a constant subtype:
     - esp_mesh_set_id 1;
     - esp_mesh_get_subnet_nodes_num 2;
     - esp_mesh_get_subnet_nodes_list 3;
     - esp_mesh_set_parent 4;
     - esp_mesh_set_ie_crypto_funcs 5;
     - esp_mesh_set_ie_crypto_key 6;
     - esp_mesh_stop_parent_reconnection 7;
     - esp_mesh_set_type 8;
     - esp_mesh_set_router 9;
     - esp_mesh_switch_channel 10;
     - esp_mesh_look_for_network 11;
     - esp_mesh_ps_get_duties 12;
     - esp_mesh_set_self_organized 0.
4. **Delivery.** mesh_nwk_task_main +0x162 receives one item into sp+432 (osi+116 on
   `*(sp+116) = &mesh_nwk_mbox`). +0x16a loads the type, and if it is not 45, `.L3083` dispatches on
   `type - 1` through the 44-entry table.
   - Entry 38 (type 39) is `.L3091`, its only reference; it calls mesh_nwk_io_process(sp+436), the
     message payload.
   - mesh_nwk_io_process has no other caller.

## Site 1: mesh_nwk_io_process +0x6e `bltu a4(12), a5` (the "subtype > 12" arm is infeasible)

a5 = `lw 0(a0)`: the payload's first word, which is the subtype. By 3 and 4 it is one of 0..12, so
the arm that skips the 13-entry table cannot run. (This is the site parked as review 09; the overflow
closure is what was open.)

## Site 2: mesh_set_router +0xa `bnez a0` (the NULL arm is infeasible)

mesh_set_router has two callers.
- **esp_mesh_set_router +0x7e and +0x82.** a0 = s0 = its own argument, set at `.L623` (+0x66), which
  is reached only by `bnez a0` at +0x8. So the argument is non-NULL.
- **mesh_nwk_io_process `.L168` +0x18e** (table entry 9, so subtype 9). a0 = `lw 4(s0)`, the
  payload's second word.
  - By 3 the only producer of subtype 9 is esp_mesh_set_router +0xa0..+0xa6
    (`li a5,9; sw a5,12(sp); sw s0,16(sp)`). That is the same s0, reached only through +0x9e from
    `.L623`, with s0 unchanged (callee-saved across the calls at +0x72, +0x94 and +0x96).
  - The message copies the value unchanged.
- In domain, then, every call passes the application's non-NULL router pointer.

## Aborted waits (FreeRTOS INCLUDE_xTaskAbortDelay, ruling of review 21)

The mbox receive at mesh_nwk_task_main +0x162 waits indefinitely (timeout -1). An application can
abort that wait, so the receive can return failure. The argument does not assume it succeeds:
- Every iteration starts at `.L3355` (+0x100) and resets the buffers before the receive:
  - +0x110 memset(sp+436, 0, 180);
  - +0x11a/+0x126 type word sp+432 = 48;
  - +0x124 memset(sp+620, 0, 180);
  - +0x13a follow-up type sp+616 = 48.
  No branch lies between +0x13a and +0x162.
- +0x164 `li a5,1` and +0x166 `bne a0,a5,.L3082`: on any return other than 1, control goes to
  +0x2ae. The follow-up type is still 48 there (+0x2b6 `beq`), so nothing is pushed, and +0x2c6..+0x2d0
  loops back to +0x100 or leaves the loop.
- The type dispatch (+0x16a..+0x244) runs only after a successful receive. Even a stale buffer would
  hold type 48 and zeros from the same iteration.
- Domain note (coordinator ruling: executions through retail undefined behaviour are outside the
  domain): the domain for both sites excludes the retail UB window after an aborted esp_mesh_stop exit wait (queue deleted while task_main may block on it).

## Not reviewed here

mesh_add_invalid_rc +0xa was withdrawn: "faults before reaching the site" is not an infeasibility
basis (coordinator ruling). It will be argued from the list-count invariant in a later batch.
