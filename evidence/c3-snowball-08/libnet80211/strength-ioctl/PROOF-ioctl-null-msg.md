<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-ioctl-null-msg: ieee80211_ioctl_process +0xc

Author: claude/n80-s-ioctl3 (libnet80211 fan-out, strength-ioctl), 2026-12-20. Reviewed:
infeasible review 58, CONFIRMED. The census additions it asked for are applied here: signal 8,
the direct-caller count, the xphyQueue assumption, and the backstop reliance.

The census here reproduces a coordinator-run verification of signal-6 dispatch (2026-12-20). Its
scripts are copied unchanged into [`sig6/`](sig6/).

Archives: libnet80211.a `ce1d11b7…91290`, libpp.a `cc2a0cf5…6b8c4b16333`, and the C3 ROM ELFs
rev0, rev3 and rev101 (esp-rom-elfs 20260528). Retail bindings come from the retail diagnostic ELF
(`nm`). There, `ppTask`, `g_config_func` and `xphyQueue` are absolute (ROM), and `pp_post`,
`pp_register_config_cb` and `ieee80211_ioctl_process` are flash bodies.

## The site

```
0a: mv   s0,a0
0c: bnez a0,52      # the site; its fall-through arm needs a0 == NULL
```

## Who calls ieee80211_ioctl_process, and with what

1. **Directly:** ieee80211_ioctl +0x1d0 (`1ce: mv a0,s0`). s0 is ieee80211_ioctl's own argument,
   which it tested non-NULL at `a: beqz a0,28`. This is the only R_RISCV_CALL in the pinned C3
   archives.
2. **Through `g_config_func`.**
   - The function's address is materialised only in ieee80211_ioctl_init. That passes it to
     ic_register_config_cb, whose only caller is ieee80211_ioctl_init; ic_register_config_cb calls
     pp_register_config_cb, whose only caller it is. pp_register_config_cb is the only writer of
     `g_config_func`: the only `R_RISCV_LO12_S g_config_func` relocation. The ROM never stores to
     0x3fcdf8d4. rev0 forms the address in s10 (`lui 0x3fce0; addi -1836`) and only loads through
     it; rev3 and rev101 only load `-1836(…)`.
   - The only reader that calls through it is ROM ppTask. Its dispatch table (`sig6/jt.py`; tables
     at 0x3ff1b594, 0x3ff1b5a8 and 0x3ff1b84c) sends signal 6 to `g_config_func` with the queued
     parameter as a0.

So the fall-through arm needs a signal-6 message whose parameter is NULL.

## Who can queue a signal-6 message

**The queue.** ppTask receives from `xphyQueue` (0x3fcdf918). In flash, `xphyQueue` is referenced
by:
- pp_create_task, which creates it;
- ppMessageInQ, which only counts messages (osi+120);
- ppTask;
- pp_post, the only sender.

In ROM, only ppTask and ROM's own pp_post copy reference 0x3fcdf918. That pp_post copy is
unreachable:
- it is reached only through the stub `__call_pp_post` (0x40001738: `j <pp_post>`);
- nothing jumps to that stub;
- no allocated PROGBITS section in any of the three ROMs contains either address
  (`sig6/romword.py`).

**Flash pp_post callers** (relocation census of every pinned C3 archive):
- Constant signals 5, 7, 8, 13–17, 22–27 and 29.
  - Signal 7 comes from ieee80211_timer_process, through its 25 direct R_RISCV_CALL callers, all of
    which pass `li a0,7`.
  - Signal 8 comes from the same function, reached through the registered timer post callback:
    ieee80211_ioctl_init → ic_register_timer_post_cb → pp_timer_register_post_cb, and
    pp_timer_process calls it with `a0 = 8`.
  - In both cases the parameter is a fresh allocation that it tests non-NULL.
- **6 only at ieee80211_ioctl +0x150**, with `a1 = s0`, the message tested non-NULL at +0xa.
- ic_pp_post has no caller.
- Computed signals `(w4 >> 4) & 15`, where `desc = *(eb+44)` is the TX control block and w4 its
  word at +4, in ppTxPkt, ppRegressAmpdu and ppMapWaitTxq.
- lmacTxFrame posts its own queue argument. Its callers pass the w4 nibble or a queue index 0..4:
  - ppProcessTxQ, from ppTask signals 0..4, lmacTxDone (nibble) and ppResortTxAMPDU (AC(tid) ∈ 0..4);
  - ppReSendBar: the BAR descriptor nibble that ppPrepareBarFrame(q) writes, q = 0..3 from pp_attach;
  - lmacRetryTxFrame: instance+4, written only by lmacInitAc with 0..4.

**ROM pp_post callers via `pp_wdev_funcs+4`** (`sig6/romslots2.py`, re-run here; 333, 326 and 319
`pp_wdev_funcs` loads in rev0, rev3 and rev101):
- lmacTxDone (16), lmacRxDone (17), and lmacProcessRxSucData, lmacPostTxComplete,
  lmacProcessAllTxTimeout and lmacProcessCollisions (22–25);
- wDev_ProcessFiq (14, 22–26, 29);
- ppTxPkt and ppMapWaitTxq (the w4 nibble).

The other slots of interest: +128 lmacTxFrame is called only from ppProcessTxQ; +176 ppProcessTxQ
from lmacTxDone, ppResortTxAMPDU and ppTask; +284 ppReSendBar, +288 ppRegressAmpdu and +292
lmacRetryTxFrame from lmacEndFrameExchangeSequence or ppResortTxAMPDU, as above.

**Writers of w4 bits [7:4].** `sig6/taint.py` flags every sb/sh/sw at offset 4 whose base comes from
`lw r,44(x)`. It was run over libpp, libnet80211, libmesh, libespnow, libcore, libsmartconfig,
libwapi, libcoexist and the three ROMs; the output is identical to the verifier's run. The
verifier's per-hit review, which this proof relies on, found these writers:
- ieee80211_set_tx_desc, bound to ROM; the flash, rev0, rev3 and rev101 bodies are equivalent.
  It writes `ac << 4 | (tid & 15)` with ac ∈ {0, 1, 2, 3}.
- Constant 7 (nibble 0): ppMapTxQueue, ieee80211_output_raw_process,
  public_send_action_ftm_req/resp and ieee80211_construct_action_vendor_spec.
- ppPrepareBarFrame: q ∈ 0..3.
- Writers that preserve the nibble (ppTxFragmentProc, ppReSendBar, ppAssembleAMPDU,
  ppAMPDU2Normal) or change only the low nibble (ppFillAMPDUBar, ieee80211_amsdu_send_check,
  esf_buf_alloc).
- Every other hit is a list or frame-byte store, not a descriptor write.

So the nibble is always in 0..4, and no computed post is signal 6.

## Conclusion

Every signal-6 message carries the non-NULL message that ieee80211_ioctl tested, and the direct
call passes the same value. So `bnez a0` at +0xc always branches, and the fall-through arm is
infeasible.

**Assumed out of domain:** an application that declares the ROM-exported `xphyQueue` as `extern`
and sends to it directly. That writes Wi-Fi-internal state, which is out of domain as memory
corruption.

## Residuals (stated by the verifier; kept)

- The w4 writer census keys on a base loaded by `lw r,44(x)`. A descriptor reached another way
  (memcpy into it, pointer arithmetic, MAC DMA write-back) would not be flagged. ppTxPkt's
  per-frame check of the nibble against AC(tid), made before a frame enters a hardware or wait
  queue, bounds the nibble the later posters read. On a mismatch the check logs and hangs (`j .`).
  This residual therefore relies on that assert-hang, a defined terminal outcome under the
  2026-12-18 assert/hang ruling, not a fault. Between that check and the posts, the only callee
  that writes w4 is ppMapTxQueue, which writes 7.
- `REV_MAX_FULL` 199 admits silicon for which no ROM ELF exists. The census covers the three
  shipped ROMs.
