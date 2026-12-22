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
always an ioctl message" needs every way a signal-6 message can be produced.

The full census is in [PROOF-ioctl-null-msg.md](PROOF-ioctl-null-msg.md), with tools in `sig6/`.
It covers:
- the writers and readers of `g_config_func`;
- the senders on `xphyQueue`;
- every flash pp_post caller;
- the ROM `pp_wdev_funcs+4` slot callers from `sig6/romslots2.py`: 333, 326 and 319 slot loads in
  rev0, rev3 and rev101;
- the writers of the TX-descriptor nibble that the computed-signal posters read.

Infeasible review 51 counted the ROM slot callers with `slot2.py`. That tool sees only loads that
carry objdump's symbol comment, about 100 per ROM, so its count is superseded by `romslots2.py`.
The callers it missed post constant signals or the nibble, so the conclusion is unchanged.

Result: the only signal-6 poster is ieee80211_ioctl (+0x150), with the message it tested non-NULL
(+0xa), and every computed signal is in 0..4. So whenever ppTask dispatches signal 6,
ieee80211_ioctl_process receives a message that one of the public wrappers allocated, and it
passes that message to the handler (`a2..a6`).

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
