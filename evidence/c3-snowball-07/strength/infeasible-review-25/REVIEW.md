<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 25: `ppEnqueueTxDone` +0x0, `eb` == NULL arm infeasible

Reviewer: independent subagent, 2026-12-18. I worked under `reviewer/` first and wrote
`reviewer/verdicts-before-proofs.txt` before reading
`proofs/evidence/c3-snowball-07/strength/wdevslots/PROOF-ppEnqueueTxDone.md`.

**Verdict: REJECTED as strong.** The conclusion may well be true. I found no in-domain source of a
NULL `eb`. The proof, though, rests on the "callers dereference `eb` first, so NULL would fault"
argument. The ruling for this review says that argument is not acceptable by itself. The proof
never traces `eb` back to where its callers get it.

## What I agree with (checked independently)

| Point | Result | Evidence |
|---|---|---|
| Which body runs | Retail binds ROM `0x400016cc` (`esp32c3.rom.ld:741`). `rom_override.py select()` keeps `ppEnqueueTxDone` because it is not in `ROM_ONLY` or `PENDING*`. The libpp body at +0x0 runs only in the `--retail` override control. The C variant runs `ppEnqueueTxDone.c`. | `rom_override.py`, `bodies.json` |
| Callers that relocate to the body | Exactly three references: `lmac.o .wifi0iram.25`+0x1e (`lmacTxDone`), `pp.o .text.ppDiscardMPDU`+0x10, and `wdev_funcs_init`+0x2c6/0x2ca (slot +224). No section-relative reference to `.wifiextrairam.47`. Same as the proof. | `reviewer/relocs-scan.txt` |
| ROM readers of slot +224 | Only `lmacTxDone`, in rev0, rev3 and rev101. Matches lemma W. | `reviewer/tools/slotscan2.py`, `reviewer/slotscan2-*.txt` |
| ROM `lmacTxDone` is dead in the eco3 image | No ROM `jal` or `j` targets it or `__call_lmacTxDone`. No PROGBITS word holds either address. Slot +132 holds the flash `lmacTxDone`, because `eco3.ld` comments the binding out. | `reviewer/verdicts-before-proofs.txt` |
| `ppDiscardMPDU` | It has no caller at all: no relocation in any archive and no ROM reference. The proof treats it as a live caller, which does no harm. | `reviewer/relocs-l2.txt` |

## Why it fails

1. **The proof uses the faults-first shape.** Proof steps 1–3 and its "Scope" paragraph say that a
   NULL `eb` would fault at `lw a5,44(a0)` in `lmacTxDone`, `ppDiscardMPDU` or rev101 ROM
   `lmacTxDone`. The proof cites the `ieee80211_encap_amsdu` 0xde approval as precedent. The ruling
   for this review excludes exactly this argument. If the cited approval rests on the same basis,
   it may need re-review.
2. **`eb` is never traced to a source.** `lmacTxDone` only forwards its `a0`. Its callers in the
   override image are these:
   - Flash `lmacDiscardMSDU`. On the first iteration `eb` is its `a1`, unchecked. After that it comes
     from `ppDequeueTxQ`, which is checked with `bnez`.
   - ROM `lmacRecycleMPDU`, through slot +132. `lmacRecycleMPDU` is retail-bound, so this is the
     retail path. Its `eb` is its `a1`.
   - Flash `lmacRecycleMPDU`, if the override selects it.

   The proof omits all of these, including the ROM slot +132 and +260 entry points to the flash
   path. Going up one more level, the sources are:
   - **Proven non-NULL:**
     - ROM `ppResortTxAMPDU`, slot +112: `eb` is list walker `s7`, checked with `beqz`/`bnez`.
     - `lmacEndFrameExchangeSequence`+0x268: `eb` is `a1` = frame, after
       `wifi_assert(frame != NULL)` at +0x110. `wifi_assert(0)` logs and then spins in
       `j .`, so it is a real guard.
     - `ppRecycleAmpdu` links, checked with `beqz`.
     - `lmacDiscardMSDU` loop, `ppDequeueTxQ` result checked with `bnez`.
   - **Open.** The txop-queue frame pointer `our_instances[q]+0` is loaded with no NULL check by:
     - `lmacProcessTxSuccess`+0x5c;
     - `lmacProcessTxopQComplete`+0x26, which goes to `lmacRecycleMPDU`;
     - `lmacRetryTxFrame`+0x4, which goes to `lmacDiscardAgedMSDU`;
     - `lmacDiscardFrameExchangeSequence`+0x8, which goes to `lmacDiscardMSDU`;
     - `lmacEndFrameExchangeSequence` on its state-6, `a1`≠0 path, which goes to `lmacDiscardMSDU`
       at +0xd4. Only the `a1`==0 path asserts.

     `lmacTxFrame` takes `eb` from its own caller and needs the same upward trace.

   Closing the open part needs an invariant. Every store of 0 to `+0` (for example `lmacTxFrame`+0x40
   on the off-channel path) must be ordered against the TX-complete, retry and timeout events. The
   MAC ISR posts those events and `ppTask` handles them later. Concurrency is in domain, and the
   proof does not attempt this.
3. **The eco7 remark is outside the image and uses the same shape.** `eco7.ld` is not linked for
   REV_MIN < 101, and the rev101 point is again "dereferences first". It adds no support.

## Control

`reviewer/control/planted.c` is compiled to `planted.o`. Two tools ran on it:
- the reloc scan (`control/control-relocs.txt`);
- the `eb` back-slicer `reviewer/tools/ebslice.py`. It works on straight-line code only (no
  control-flow graph), so it only sorts call sites for triage. I settled every real site by reading
  the disassembly by hand.

| Planted caller | What it does | Slicer result |
|---|---|---|
| `planted_head` | Takes a queue head that may be NULL, dereferences `44(eb)` first, then calls `ppEnqueueTxDone` | `OPEN-INVARIANT` with `deref_first=True`. The proof's criterion would accept it; my method flags it. |
| `planted_alloc` | Passes an unchecked `esf_buf_alloc` return to `lmacTxDone` | `POSSIBLY-NULL` |
| `planted_checked` (negative control) | Checks with `beqz` before the call | `NONNULL-CHECKED` |

The reloc scan lists all three planted calls. On the real archives the same slicer reports the
`lmacProcessTxopQComplete`+0x52 site (`a1 = 0(s0)`) as `OPEN-INVARIANT`, with `deref_first=True`.
That is the same shape as `planted_head`.

## Disagreements with the proof

- The proof accepts "faults first" as its basis; I reject it.
- The proof's caller analysis stops at the immediate callers.
- The proof does not mention that ROM slot readers reach the flash `lmacTxDone` through +132
  (`lmacRecycleMPDU`) and +260 (`lmacDiscardAgedMSDU` to `lmacDiscardMSDU`).
- Minor: `ppDiscardMPDU` is dead, not a live caller.
- There is no disagreement on lemma W, on the reference set, or on ROM `lmacTxDone` being dead.

## What would make it approvable

A provenance argument for `our_instances[q]+0` at each of the open loads. One route is to show that
every `lmacProcessTxSuccess`, `TxopQComplete`, `RetryTxFrame` and `EndFrameExchange` dispatch happens
only while the queue's state byte (+18) is non-zero. That needs the state byte and `+0` to be set
non-NULL together, and cleared together, before any later event for that queue. All of this must hold
under the ISR-to-`ppTask` posting order. The `lmacTxFrame` callers also need tracing (`ppTxPkt` and
`ppProcessTxQ` dequeue results).

## Reproduce

```
source ~/esp/esp-idf/export.sh
cd ~/scratch/infeasible-review-25/reviewer
python3 -I tools/slotscan2.py ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_rev3_rom.elf 132,224,112,260,96
python3 -I tools/ebslice.py ar/lmac.o ppEnqueueTxDone,lmacTxDone,lmacRecycleMPDU,lmacDiscardMSDU,lmacDiscardAgedMSDU
python3 -I tools/ebslice.py control/planted.o ppEnqueueTxDone,lmacTxDone
riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=lmacProcessTxSuccess ar/lmac.o
```
