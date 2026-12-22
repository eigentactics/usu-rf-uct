<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ieee80211_ioctl_process 0x5c and 0xee: checks ieee80211_ioctl makes before posting (for review)

Author: claude/a1222-n80, 2026-12-22. Archive: pinned C3 `libnet80211.a` (`ce1d11b7…1290`), member
`ieee80211_ioctl.o`.

## Sites

| Site | Test | Arm claimed infeasible | Labelled case |
|---|---|---|---|
| 0x5c | `bltu 116,op` (op = byte msg+0) | taken (op > 116) | 0 |
| 0xee | `beqz a0` with a0 = msg+16 (semaphore), reached when flags & 3 == 3 | taken (NULL) | 4 |
| 0x62 | `beqz a4` with a4 = msg+4 (handler) | taken (NULL) | 1. **Not claimed:** debt, see the end |

## Where messages come from

PROOF-ioctl-null-msg.md (strength-ioctl, approved) shows that ieee80211_ioctl_process receives only
messages that `ieee80211_ioctl` accepted: it posts them, or calls the process function directly on
the Wi-Fi task. The message-lifetime UB window (2026-12-20 ruling) excludes a request block freed
early.

## 0x5c: op > 116

`ieee80211_ioctl` loads op at +0xc and tests `bgeu 116,op` at +0x16. For op > 116 it frees the message
(osi+176, +0x1a..+0x26) and returns 258 (+0x28) before any post or direct call. Between that check
and ieee80211_ioctl_process's load of op (+0x52), the writers of the message are:
- ieee80211_ioctl itself, at +1 (flags) and +16 (semaphore) only;
- the posting path.

So op ≤ 116 at 0x5c and its taken arm is infeasible.

## 0xee: flags & 3 == 3 with a NULL semaphore

`ieee80211_ioctl` computes msg+1 (flags) at +0x2e..+0x66. At +0x6a..+0x72, flags & 3 == 3 leads to
creating a semaphore (osi+68, +0x7a..+0x80), which it stores at msg+16 (+0x82). If that is NULL
(+0x84 falls through), it frees the message, logs and returns 257 (+0x86..+0xa8) without posting.
A message reaching ieee80211_ioctl_process with flags & 3 == 3 therefore carries a non-NULL msg+16.

ieee80211_ioctl_process reads msg+16 at +0xec, after the handler call at +0xa6. So the handler
must not write msg+16..+19. A linear dataflow scan of the 106 functions whose address the 120
ieee80211_ioctl callers form (HI20/LO12 of a function symbol) tracks the entry a0 (the message)
through moves and `addi`, keeping callee-saved copies across calls. It finds no store overlapping
+16..+19.
- Positive controls on the same scanner: ieee80211_ioctl_process's own `sw s1,12(s0)` at +0x2c
  (range +12) and ieee80211_ioctl's `sw a0,16(s0)` at +0x82 (range +16) are both found.
- Limitation for the reviewer: a handler that passes the message to a callee which writes +16 would
  not be seen by this scan. A census of handler callees receiving a0 is not done.

So 0xee's taken arm is infeasible, given that limitation.

## 0x62 (not claimed)

A NULL handler at msg+4 would need one of the 123 `ieee80211_ioctl` call sites to post a message
without a function address at +4. That means 118 functions in libnet80211 and 2 in libespnow
(esp_now_remain_on_channel, esp_now_switch_channel_tx).

A first, per-function scan of the 118 libnet80211 callers finds that every one contains a store
`sw rX,4(rY)` with rX formed by a HI20/LO12 pair naming a defined libnet80211 function. That is
supporting evidence, not a proof:
- the scan is not path-sensitive;
- it does not tie rY to the message passed at each call;
- it does not cover the two libespnow callers.

So case 1 stays labelled fail-closed, and 0x62 stays one-way analysis debt until a per-call census is
done.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-objdump -dr --disassemble=ieee80211_ioctl --disassemble=ieee80211_ioctl_process $A
riscv32-esp-elf-objdump -r $A | grep -cE 'R_RISCV_CALL +ieee80211_ioctl$'     # 123
```
