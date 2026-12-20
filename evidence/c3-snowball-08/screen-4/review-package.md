<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh domain screen (iv) and the changed mismatch rule, for review

A coordinator ruling (2026-12-20) changes how a mismatch on a labelled case counts. The change is only
sound if the labels are right, so the label rules are part of this review.

**The rule change** (`oracle/rv32/domain_label.py` `mismatch_fails`, called by `oracle/rv32/verify.py`):
- **Before:** a labelled (beyond-domain) case ran and was compared like any other, and a mismatch on
  it failed the body.
- **Now:** in the RV32 verifier, a *behaviour* mismatch on a labelled case is recorded in the receipt
  under `beyond_domain_mismatches` (case, reason, diagnostic) and does not fail the body.
- **Unchanged:**
  - an unlabelled mismatch still fails;
  - an infrastructure error (spmem readiness, exit 1) fails on any case;
  - labelled cases' branch outcomes still never count, and they are never the negative control.
- **Not changed:** `verify_ble_mesh.py` keeps the old rule. The opt-in ROM-real pass is outside the
  moved block, so its mismatches still fail.
- **Tests:** `tools/test_image_load.py` `MismatchRule`, with three mutants:
  - labels any non-zero code as a labelled mismatch;
  - ignores the label;
  - fails on a labelled mismatch.

**The label rules a case can carry** (libmesh, wave50/wave51):
1. Screen (i), stub results: a stub result the body reads must be one the real callee can return.
2. Screen (ii), arguments: one real call site could pass the whole argument tuple.
3. Screen (iii), globals: each loaded global field holds a value some in-domain writer stores.

   (i)–(iii) are recorded in the evidence README's screen sections.
4. **Screen (iv), image loads (new):** `oracle/rv32/image_load.py`. While retail runs a case:
   - **Case-supplied values:** the arguments, plus every 32-bit word retail loads from the case arena,
     at any alignment. Taint is by value, so a spilled and reloaded pointer keeps it.
   - **Image ranges:** the linked image's section headers. Executable sections are code; allocated,
     non-writable sections are read-only data. The machine's whole mapped code window also counts as
     code, for bytes no section covers.
   - **Labels:**
     - a data load into code: retail keeps no literals in code, so only made-up input reaches one;
     - a data load into read-only data whose base register holds a case-supplied value, unless that
       value is the start of a sized read-only object containing the load.
   - **Limit:** a case-supplied pointer that reaches read-only data only after arithmetic (base plus a
     computed index) is not traced.
   - **Tests:** `tools/test_image_load.py`, with 8 facts, each with a source mutant it must catch. They
     include the coordinator's negative controls: a planted case-made pointer into `.text` is labelled,
     and a real heap pointer is not.
   - **The cases that prompted it:**
     - `scan_result_print`: an IE pointer of 0x2bb59, outside the old fixed window;
     - `mesh_select_router`: a node pointer 2 bytes off a real node, whose misaligned `next` read
       assembles 0x10000, after which the walk reads code-window bytes past the body's 0x42-byte
       `.text`;
     - `esp_mesh_parse_conflict_assoc_ie` and `_mesh_roots_process_conflict_table`.

     None of them was a C bug.
