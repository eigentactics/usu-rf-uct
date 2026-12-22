<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 79: r_lld_test_start 0x342 and 0x69e (claude/bt-ptrscreen c30723c5)

- **Reviewer:** independent Claude reviewer (coordinator-run), infeasible-review-79, 2026-12-22. Read-only on the
  repo; it worked in its own scratch directory.
- **Under review:** `PROOF-r_lld_test_start-0x342-0x69e.md`.
- **Here:** a summary of the reviewer's verdict. Retail instructions are paraphrased, not quoted.

## Verdict

| Site | Verdict |
|---|---|
| `r_lld_test_start` 0x342 (taken arm to 0x682) | **APPROVE** |
| `r_lld_test_start` 0x69e (taken arm to 0x750) | **APPROVE** |

Scope: the default BT domain (default sdkconfig plus CONFIG_BT_ENABLED, so DTM enabled and
CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=n). The windows are the ones the proof names: non-escaped stack objects, and
callee-saved s1 preserved by callees.

Inputs:
- `libbtdm_app.a` `2c503e2f…` (ESP-IDF v6.1.1);
- ROM ELFs esp-rom-elfs 20260528, rev3 `19ac22e0…` and rev101 `9495e145…`;
- binutils esp-15.2.0_20251204.

## 1. Caller set (re-derived independently)

**Flash relocations.** The reviewer scanned the relocations of all 102 members, resolving symbols to their
sections so that section and `.L` anchors with addends are covered.
- One relocation outside the body itself names it: a data word in `r_ip_funcs_ro` (funcs slot 134, byte 0x218).
- The body has no alias.
- `r_ip_funcs_ro` is referenced once, by the copy into `*r_ip_funcs_p` in `btdm_controller_init`.

**Flash slot readers.**
- All 1,898 loads of `r_ip_funcs_p` were traced forward. Four read offset 0x218, and each is followed by an
  indirect call: in `f_hci_le_rx_test_cmd_handler`, `f_hci_le_tx_test_cmd_handler`,
  `f_hci_le_enh_rx_test_cmd_handler` and `f_hci_le_enh_tx_test_cmd_handler`.
- Every base-plus-register form adds a 0x1000-scaled constant, so its offset is ≥ 0x800.
- The six cases the reviewer's heuristic left open were checked by hand. None reaches 0x218.
- No installer writes the slot, and nothing copies it elsewhere.

**ROM rev3 and rev101.**
- No direct jump or call targets the body or its trampoline.
- No ROM word, at 2-byte stride over every section with contents, equals either address.
- No upper-immediate formation produces either address.
- Of the 488 (rev3) and 539 (rev101) `r_ip_funcs_p` loads, none reads offset 0x218.

**Linker scripts and sources.**
- `esp32c3.rom.bt_funcs.ld` binds the name to the ROM trampoline. So in the retail default image the ROM copy
  runs, with the same slot callers (12-18 override ruling).
- No eco script binds the four handlers to ROM.
- The DTM-disable script, which removes the handlers, is not linked by default.
- `libbtdm_app_flash.a` is used only under RUN_IN_FLASH_ONLY=y, which is out of domain.
- No ESP-IDF source names the body.

**Result:** exactly the four DTM handlers. This agrees with premise P1.

## 2. What each caller stores (re-derived)

Each handler passes a0 = its sp + 8 (entry −24).
- The receive handlers store the constant 0 to byte +0; the transmit handlers store the constant 1.
- In every handler the store comes after the handler's last earlier call (the RF test-mode entry).
- The code from the store to the slot call is straight-line: no join and no call. The only other stores in
  between are sp-relative to bytes +1..+4.
- The handler forms no other stack address before the call, so nothing has escaped.
- The value is chosen by which command it is. The HCI parameters go only to bytes +1..+4, after the handlers'
  range checks, so the any-host-byte HCI ruling does not reach byte +0.

## 3. The body before the sites

- The body copies a0 into s1 at 0x3a. s1 is written again only at 0x662 (the epilogue restore, leading only to
  the return) and at 0x6ac (after 0x69e).
- s1 is never passed to a callee or stored; it is only the base of byte loads at +0..+4.
- The body's own frame writes end well below the caller's object.
- Its other stores go through its allocated block, callee-returned pointers or MMIO constants.

This agrees with P3 and P4. P4's original wording omitted the epilogue restore at 0x662; that is harmless, and
the proof now names it.

## 4. The branch shapes

**0x342.**
- Byte +0 is loaded at 0xa8 and left unchanged up to the zero test at 0xb8. Only that test names 0x340; the
  instruction before 0x340 is an unconditional jump, and no jump-table target is 0x340.
- 0x342 compares the byte with 1 and takes the branch when they differ. So the taken arm needs a byte outside
  {0, 1}.

**0x69e.**
- Byte +0 is reloaded at 0x328, and 0x32e branches to 0x69e when it differs from 1. Only that branch names 0x69e;
  the instruction before it is an unconditional jump.
- 0x69e takes its branch when the byte is non-zero. So the taken arm needs a byte outside {0, 1}.
- No path after 0x6ac re-enters code before 0x32e.

## 5. Mutation control

- **The mutant:** the receive handler's store of 0 was changed to a store of the register holding the HCI
  receive-channel byte (0..39). Byte +0 could then be 2.
- **The reviewer's checker:** passes on the original archive and fails on the mutant (non-constant byte +0).
- **The proof's own tool** (`btptr.py frames` on the four sites): the mutant's receive handler loses the exact
  byte at entry −24, so the row would not be screened. The other three handlers are unchanged.

## Notes (not blocking)

- Under the override ruling the flash body is the ledger unit. In the retail default image the slot holds the ROM
  trampoline. The caller argument is the same either way, and the proof's offsets are the flash body's. The proof
  now notes this.
- The claim depends on DTM being enabled by default. Disabling DTM removes the callers, which only shrinks the
  set.
