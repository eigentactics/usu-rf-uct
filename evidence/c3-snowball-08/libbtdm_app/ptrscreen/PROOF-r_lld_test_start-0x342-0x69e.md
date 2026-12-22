<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: `r_lld_test_start` 0x342 and 0x69e are one-way in domain (bt-ptrscreen, 2026-12-22; for review)

**Claim.** In the default-build domain, these two sites are each reached only one way:
- the branch at 0x342 (taken arm, to 0x682) is never taken;
- the branch at 0x69e (taken arm, to 0x750) is never taken.

Both taken arms need the first byte of the object that a0 points to at entry to be neither 0 nor 1. Every
in-domain caller stores 0 or 1 there, and nothing changes that byte before the body reads it.

The coordinator asked for this proof on 2026-12-22 (bt-ptrscreen ruling 4). It rests on the census in
`README.md` and `census.json`. The retail instructions are paraphrased here and not quoted; offsets are within
`libbtdm_app.a` `.text.r_lld_test_start` (archive `2c503e2f…`).

## Premises

- **P1. The callers.** The body's in-domain call sites are four funcs-slot calls in flash `libbtdm_app.a`:
  `f_hci_le_rx_test_cmd_handler`, `f_hci_le_tx_test_cmd_handler`, `f_hci_le_enh_rx_test_cmd_handler` and
  `f_hci_le_enh_tx_test_cmd_handler`.
  - Source: screen (ii)'s caller census (`../screen-2/btscreen2.py`, reviewed with bt-screen2). It covers flash
    `R_RISCV_CALL`, ROM rev3/rev101 `jal` and every call of the funcs slot the body occupies.
  - The census finds no ROM site and no other flash site. The body is not ESP-IDF-named, has no address taken
    outside the funcs table, and has no slot hazard.
  - The body is ROM-bound (`runs_from: rom`). Under the 12-18 override-image ruling, its callers are the
    override image's: the same slot calls, plus ROM slot readers, of which the census lists none.
- **P2. What the callers store.** At each of the four calls, a0 is the address of a byte in the caller's own
  frame (frame offset −24). Every path stores a constant there after the caller's last earlier call: 0 in the two
  receive handlers and 1 in the two transmit handlers.
  - Source: `btptr.py` caller mode (`census.json`: `r_lld_test_start` a0, exact `{"0": [0, 1]}`, 4
    caller stack objects).
  - In that mode, any call forgets the whole frame, so an earlier callee cannot be the writer.
  - At these four sites the frame's address has not escaped before the call: `esc` is false, meaning the
    caller has stored no stack address to memory.
  - Spot check: `f_hci_le_rx_test_cmd_handler` stores zero to that byte immediately before forming a0 and
    calling through the slot.
- **P3. No other writer during the call.**
  - The caller's frame address does not escape (P2), so no other task, ISR or callee can name the object. An
    app cannot hold a pointer into another task's stack (W-OUTPARAM-ALIAS, covered by the review-76 @param
    ruling).
  - `btptr.py` body mode on `r_lld_test_start` gives, for a0: loads at +0..+4 only, no stores, no passes, no
    escapes, nothing lost, not returned, and no unreached code.
  - So the body never writes through the pointer and never hands it to a callee. The byte at +0 keeps its entry
    value for the whole run.
- **P4. The register holding the pointer.**
  - The body copies a0 into s1 once, before its first call, and writes s1 nowhere else before both sites.
    - The only other writes to s1 are the epilogue restore at 0x662, which leads only to the return, and a write
      after 0x69e on the shared path at 0x6ac.
    - (Review 79 corrected the original wording, which named only 0x6ac.)
  - s1 is callee-saved (RV32 ABI). The fixture's callees and the real ROM/OS callees respect that.

## Argument

**Site 0x342.**
- The body loads byte +0 through s1 into a5 at 0xa8. It does not change a5 before the zero test at 0xb8, which
  branches to 0x340 only when the byte is non-zero.
- 0x340 has no other predecessor: the only branch naming that label is the one at 0xb8, and the instruction
  before it is an unconditional jump.
- At 0x340 the body loads the constant 1 into another register. At 0x342 it compares a5 with it and branches to
  0x682 when they differ.
- So the taken arm needs the byte ∉ {0, 1}. By P1–P3 the byte is 0 or 1, so the arm is infeasible. The
  fall-through (byte = 1) is reached by the transmit handlers.

**Site 0x69e.**
- At 0x328 the body loads byte +0 through s1 again, into s5. At 0x32e it compares s5 with 1 and branches to 0x69e
  when they differ.
- 0x69e has no other predecessor: only the branch at 0x32e names it, and the instruction before 0x69e is an
  unconditional jump.
- At 0x69e, s5 is tested against zero, and the taken arm (to 0x750) needs it non-zero.
- So the taken arm needs the byte ∉ {0, 1}, which is infeasible by P1–P3. The fall-through (byte = 0) is reached
  by the receive handlers.

## Graded evidence

- The regrade (`regrade.json`) labels the cases with byte +0 = 2 beyond domain. They were the only witnesses of
  these arms.
- The in-domain twins with byte +0 = 0 reach only the fall-throughs. That is why `branch_coverage` went from 17/21
  to 15/21 with these two sites one-way.

## Windows and assumptions

- **Default domain** (BT ruling 2026-12-21). HCI test commands reach the handlers through
  `esp_vhci_host_send_packet`. The handler sets the type byte from which command it is, not from a host
  parameter, so host bytes cannot change it.
- **No dependence on task priorities or timing.** The object lives in the calling handler's own frame.
- **Not covered.** A fifth caller that the screen (ii) census missed would break P1. The census was reviewed
  with bt-screen2.

## The ROM copy (review 79 note)

In the retail default image, `esp32c3.rom.bt_funcs.ld` binds `r_lld_test_start` to the ROM trampoline. The funcs
slot therefore enters the mask-ROM copy, not the flash body.
- Under the 12-18 override ruling the flash body is the ledger unit, and its callers are the same four slot
  calls.
- The caller argument, and so byte +0, is the same either way.
- The offsets in this proof are the flash body's.

## Review

Approved by review 79 (`REVIEW-79.md`, 2026-12-22): both sites. They are listed in `tools/infeasible_sites.json`.

## If approved (as written before review)

Add `r_lld_test_start` 0x342 and 0x69e to `tools/infeasible_sites.json`, citing this file and the review. The
entry would then have 17 of 21 sites settled, so it still stays partial.
