<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-scan-msg-arg: wifi_scan_start_process +0x8a

Author: claude/n80-s-ioctl (libnet80211 fan-out, strength-ioctl), 2026-12-20. Reviewed: infeasible
review 51 (APPROVE-WITH-CHANGES, text only); changes applied in claude/n80-s-ioctl2.

Archive: libnet80211.a, sha256 `ce1d11b7…91290`. The basis is the non-NULL argument rules
(review 07 chain rule; review 16 "guarded value + constant").

## The site

```
26: lbu   a4,8(a0)       # a0 = this body's argument
5a: li    s2,0
5c: bnez  a4,62
5e: addi  s2,a0,20       # s2 = a0 + 20 when a4 == 0
62: ...
86: bnez  a4,96          # a4 != 0 -> skip 0x88..0x92
88: li    s3,0
8a: beqz  s2,96          # the site: taken would need a0 + 20 == 0
8e: lw    s3,12(s2)
```

`reachdef.py` (this directory): the only definition of a4 reaching 0x5c and 0x86 is `26: lbu a4,8(a0)`.
s2's definitions reaching 0x8a are `5a: li s2,0` and `5e: addi s2,a0,20`. The a0 at 0x5e is the
function-entry a0, since no call precedes it. Predecessors are 0x8a ← [0x88] ← [0x86] ← [0x84].

So at 0x8a, a4 == 0, because 0x86 fell through, and the same a4 at 0x5c also fell through to
0x5e. Therefore s2 = a0 + 20. The taken arm needs a0 = 0xFFFFFFEC.

## a0 is an ioctl message allocated by a public scan API

- The address of wifi_scan_start_process is materialised only in esp_wifi_scan_start (+0xec/+0xf0
  and +0x176/+0x17a) and esp_wifi_promiscuous_scan_start (+0x48/+0x4c and +0x8c/+0x90). This is the
  relocation census of every pinned C3 archive (`riscv32-esp-elf-objdump -r` over
  `components/*/lib/esp32c3/*.a` and the BT controller archives): no other R_RISCV_* references it.
  Mask ROM predates and cannot name this flash symbol. Each site stores the address to +4 of a
  message just returned by the OS-adapter allocator (osi+372) and tested non-NULL:
  - `de: bnez a0` / `16e: beqz a0,e0` in esp_wifi_scan_start;
  - `30: bnez a0` / `84: beqz a0,32` in esp_wifi_promiscuous_scan_start.

  The message is then passed to ieee80211_ioctl.
- ieee80211_ioctl tests the pointer (`a: beqz a0,28`) and hands it on in one of two ways: to
  pp_post(6, msg) (+0x14e: `mv a1,s0; li a0,6`), or directly to ieee80211_ioctl_process (+0x1d0).
  ieee80211_ioctl_process is the registered config callback (ieee80211_ioctl_init → ic_register_config_cb).
- ieee80211_ioctl_process calls the handler as `a2: lw a5,4(s0); a4: mv a0,s0; a6: jalr a5`, where s0
  is its argument. Its NULL arm (+0xc) never reaches the call: it logs and continues at `.L8` (0x28), which does not call
  the handler.
  So whenever wifi_scan_start_process runs, a0 is the message pointer that its allocator tested
  non-NULL and that ieee80211_ioctl_process tested non-NULL again.
- **Object bounds.** The message is a live allocation of 68 or 24 bytes (esp_wifi_scan_start
  allocates 68 or 24; esp_wifi_promiscuous_scan_start the same). a0 is that allocation's non-NULL
  address, so a0 + 20 lies inside the object or at its end, and cannot be 0. That the body
  dereferences a0 is supporting context only, under the faults-first ruling; the basis is the
  allocator's non-NULL, in-bounds object.

Message contents play no part: s2's value depends only on the pointer. The argument therefore holds
even if another party were to change the message's bytes.

## Signal-6 dispatcher census (also used by PROOF-strnlen-bound and PROOF-msg-reread)

ieee80211_ioctl_process is also `g_config_func`. ROM ppTask (bound `ppTask = 0x40001720`, absolute
in the retail ELF) calls it for signal 6 with the queued parameter. So the step "a handler's a0 is
always an ioctl message" needs every way a signal-6 parameter can be produced. This census was
done by infeasible review 51 (`slot2.py`, `rd51.py`) and re-run here:

- **The callback.** `g_config_func` is written only by pp_register_config_cb, which is called only
  from ic_register_config_cb, which is called only from ieee80211_ioctl_init with
  `ieee80211_ioctl_process`. In the rev0, rev3 and rev101 ROMs it is only read, in ppTask.
- **Flash pp_post callers.** These post constant signals 5, 8, 13–17, 22–27 and 29. pp.o (three
  sites) and lmacTxFrame post a computed signal `(x>>4)&15`, and always with parameter 0.
  ieee80211_ioctl posts signal 6 with its non-NULL message (+0x14e). ic_pp_post has no caller.
- **ROM.** The ROM pp_post and `__call_pp_post` have no ROM referrers. ROM code reaches pp_post only
  through `pp_wdev_funcs+4`, which wdev_funcs_init sets. In each of the three ROMs, the only `+4`
  slot calls are:
  - ppMapWaitTxq, with parameter 0 on every path;
  - lmacProcessRxSucData, lmacPostTxComplete, lmacProcessAllTxTimeout and lmacProcessCollisions,
    with signals 22–25 and parameter 0.

  `slot2.py` finds 5 hits in each ROM.

So every signal-6 dispatch carries either NULL or an ieee80211_ioctl message. With NULL,
ieee80211_ioctl_process takes its +0xc arm and never calls a handler. So whenever a message handler
runs, its a0 is a message that one of the public wrappers allocated.

## Conclusion

s2 = a0 + 20 ≠ 0 at 0x8a, so `beqz s2` is never taken, and the taken arm (to 0x96) is infeasible.
The fall-through (0x8e) is what every case reaches.

Reviewer checks:
1. The relocation census of `wifi_scan_start_process`.
2. That ieee80211_ioctl_process is the only reader of a message's +4 that calls through it. The
   pattern scan for `lw rX,4(rY)` then `jalr rX` in libnet80211 finds ieee80211_ioctl_process +0xa6.
   The other hits load OS-adapter table slots (`g_osi_funcs_p`, osi+4) or a timer entry
   (ieee80211_timer_do_process); none of these can hold this address, given check 1.
3. The signal-6 dispatcher census above.
