<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: 16 libbtdm_app branch sites on constant arguments are one-way in the BT domain

**Status.** Approved by review 87 (independent Claude reviewer, coordinator-run, 2026-12-22;
[REVIEW-87.md](REVIEW-87.md)): all 16 sites. They are in `tools/infeasible_sites.json`. The
non-blocking notes are applied (P1's closure, the claim-table wording).

**Rule.** This is review 84's class F (libphy `PROOF-constant-args.md`, approved 2026-12-22) applied
to libbtdm_app.a: the site tests a register that holds an incoming argument (the argument register
itself, or a register the body copies it into once), every real call site passes that argument as a
constant, and no such constant takes the excluded arm. The caller census here is BT screen (ii)
(`../screen-2/SCREEN-2.md`, `oracle/rv32/btdm_caller_args.json`), where libphy's was
`phy_caller_args.json`; the body-side check is libphy's `site_regs.py` with review 84's fixes (D, I,
K), carried over unchanged in substance, plus a check of the branch's second operand.

**Domain.** The BT domain of 2026-12-21: ESP-IDF v6.1.1 with the default sdkconfig plus
CONFIG_BT_ENABLED=y, every other option at its default (so CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=n and
CONFIG_ESP32C3_REV_MIN 3), HCI packets through `esp_vhci_host_send_packet` in domain. All 13
bodies are ROM-bound by `esp32c3.rom.bt_funcs.ld` (the ledger's `runs_from: rom`). As for
`r_lld_test_start` (review 79), the caller domain is the ROM-override image's: the flash copy is the
ledger unit, and it is entered by the same flash callers, ROM rev3/rev101 callers and funcs-table
slots as the ROM copy (2026-12-18 override ruling). ROM equivalence is separate debt.

Offsets are from each body's first byte in the pinned `libbtdm_app.a` (sha256 `2c503e2f…08e7`,
`sdk/c3-radio-archives.sha256`). The successors are the ones the bt-sweep regrade recorded
([census.json](census.json)). Retail instructions are described, not quoted.

## Claim

| Body | Site | What the site tests | Argument: values at the real call sites | In-domain successor |
|---|---|---|---|---|
| `r_ke_event_callback_set` | 0xe | the event index at most 14 (unsigned) | a0: 1..11, 13, 14 | 0x12 |
| `r_ke_event_callback_set` | 0x4c | its copy of the event index at most 14 (reached from 0x12 when the callback a1 is NULL) | a0 (same) | 0x14 |
| `r_ke_event_clear` | 0xc | the event index at most 14 | a0: 1..11, 13, 14 | 0x2a |
| `r_ke_event_clear` | 0x38 | its copy of the event index at most 14 | a0 (same) | 0x3c |
| `r_ke_event_set` | 0xc | the event index at most 14 | a0: 1..11, 13, 14 | 0x2a |
| `r_ke_event_set` | 0x38 | its copy of the event index at most 14 | a0 (same) | 0x3c |
| `r_llc_proc_err_ind` | 0x2a | the procedure type at most 1 | a1: 0, 1 | 0x46 |
| `r_llc_proc_get` | 0x1c | the procedure type at most 1 | a1: 0, 1 | 0x38 |
| `r_llc_proc_reg` | 0x46 | its copy of the procedure type at most 1 | a1: 0, 1 | 0x66 |
| `r_llc_proc_timer_pause_set` | 0x2e | the procedure type at most 1 | a1: 0, 1 | 0x4a |
| `r_llc_proc_unreg` | 0x42 | its copy of the procedure type at most 1 | a1: 0, 1 | 0x62 |
| `r_lld_con_activity_offset_compute` | 0x54 | its copy of a4 zero | a4: 0 | 0x5c |
| `r_rw_crypto_aes_encrypt` | 0x24 | its copy of a2 non-zero | a2: 1 | 0x46 |
| `r_rw_crypto_aes_result_handler` | 0x36 | its copy of a0 zero | a0: 0 | 0x6e |
| `r_rwip_wlcoex_set` | 0x12 | a0 zero | a0: 1 | 0x14 |
| `r_sch_slice_fg_remove` | 0x24 | a0 against 2 | a0: 2 | 0x28 |

The excluded arms of the event and procedure-type tests are the bodies' range asserts (through the
platform assert slot); the others skip or select work no real caller asks for. What the excluded arms
do does not matter to the proof.

All 16 excluded arms were reached in the regrade only by cases that screen (ii) labels ("arguments
...: no real call site passes them"), so the census classes them `constant-args F (review 84)`.

## Premises

**P1: no other entry.** Every body is `constrained` in screen (ii)'s census (the `unconstrained`
list is empty), which requires all of:
- the name appears in no ESP-IDF source (.c/.h/.S);
- its address is taken nowhere other than a `r_*_funcs_ro` table word or a slot installer store
  (flash relocations of all 17 pinned archives, anchor- and addend-aware; ROM data words; addresses
  formed in ROM code);
- no funcs slot it occupies is read without being called, or written by ROM;
- it has at least one call site.

The call sites are then: flash `R_RISCV_CALL` callers (only `libbtdm_app.a` has relocations naming
these bodies; the census checks the other 16 archives); ROM rev3 and rev101 `jal`/`j` to the bound
address or its trampoline (the trampolines pass their callers' registers on); and every call through
a funcs slot the body occupies, found by bt-slots' CFG dataflow engine (`../slots/btslots.py`, not a
windowed scan). rev0 sites are excluded (CONFIG_ESP32C3_REV_MIN 3). `CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY`
(the `libbtdm_app_flash.a` build) is default n. Screen (ii)'s own controls (planted argument, planted
site table, an injected ROM caller with a new constant) are in `../screen-2/SCREEN-2.md`.

**Closure: no reference elsewhere, and full load attribution** (named after review 87). The census
covers flash `libbtdm_app.a` and ROM rev3/rev101. Code outside it (ESP-IDF, the application, the other
16 archives) could call a body only through a table base or slot value it received. That is excluded
by two checked facts:
- no other archive and no ESP-IDF source references the bodies, `r_ip_funcs_p` or `r_modules_funcs_p`
  (the C3 linker scripts only bind the names); the two pointers are written only by
  `btdm_controller_init` (allocation plus copy of the `_ro` tables) and `btdm_funcs_table_destroy`;
- every load at a target slot offset in BT flash and ROM code, at an exact or a folded offset, is
  attributed: either to a table base (the slot calls counted below) or to some other base (other
  funcs tables, env objects, MMIO, Wi-Fi or flash-driver structures). No table base or slot value is
  stored to memory, no function returns a slot value, and the three functions that return a table
  base are void in bt.c or have their result overwritten by the caller.

| Body | Call sites (screen (ii)) | Distinct argument vectors |
|---|---:|---:|
| `r_ke_event_callback_set` | 27 | 13 |
| `r_ke_event_clear` | 45 | 13 |
| `r_ke_event_set` | 42 | 12 |
| `r_llc_proc_err_ind` | 24 | 8 |
| `r_llc_proc_get` | 89 | 6 |
| `r_llc_proc_reg` | 45 | 5 |
| `r_llc_proc_timer_pause_set` | 19 | 4 |
| `r_llc_proc_unreg` | 43 | 2 |
| `r_lld_con_activity_offset_compute` | 3 | 1 |
| `r_rw_crypto_aes_encrypt` | 7 | 3 |
| `r_rw_crypto_aes_result_handler` | 3 | 1 |
| `r_rwip_wlcoex_set` | 2 | 1 |
| `r_sch_slice_fg_remove` | 3 | 1 |

**P2: the values at the call sites.** At every call site the census proves the tested argument
register a constant (no site leaves it open, and none passes an address). The union per body is the
"values" column above and in [site-regs-bt.out.txt](site-regs-bt.out.txt). For the event bodies,
event 12 is not passed by any site, and 0 is not either; neither matters, since the claim needs only
an upper bound of 14.

This premise rested on screen (ii)'s constant propagation. Review 87 re-derived the caller sets and
the constants independently, with its own full-CFG analysis of every function that loads the two
table pointers in flash and both ROMs: the slot-call counts equal the table above and the values are
identical ([REVIEW-87.md](REVIEW-87.md)).

**P3: callee-saved registers.** Every callee in the windows between entry and a site is compiled
code, so it preserves s0..s11 and sp (RISC-V psABI). The calls that can precede a site are all
indirect calls through the platform (`r_plf_funcs_p`), OS-adapter (`r_osi_funcs_p`, bt.c's table of
ESP-IDF functions) and modules (`r_modules_funcs_p`) slots; no application-registered callback is
among them. Five bodies (`r_llc_proc_err_ind`, `r_llc_proc_get`, `r_llc_proc_timer_pause_set`,
`r_rwip_wlcoex_set`, `r_sch_slice_fg_remove`) make no call before their site at all.

## The body-side check

[site_regs_bt.py](site_regs_bt.py) checks each site on the body's control-flow graph, with the output
in [site-regs-bt.out.txt](site-regs-bt.out.txt) (offsets, registers and values only):
- **D, I** (review 84): the single copy of the argument into the tested register (none when the
  register is the argument register itself) lies on every path from entry to the site; no write of the
  argument register, a call included, lies on a path from entry to the copy; the copy is on no cycle.
- **K** (review 84): no other write of the register reaches the site, on the graph without the
  site's excluded arm (the induction over visits of review 84). Writes are instructions with the
  register as destination and, for an a/t register, every call.
- **C** (new): when the branch compares two registers, every definition of the second one that
  reaches the site is a load-immediate of the listed bound (14, 1 or 2), and its entry value does not
  reach the site.
- **O** (new): for every value in screen (ii)'s set, the branch selects the listed in-domain
  successor. This reads the set from `oracle/rv32/btdm_caller_args.json`, and refuses a body that is
  unconstrained or has a site that leaves the register open.

All 16 pass. Controls in the same run (each must fail, and does):

| Control | What it changes | Caught by |
|---|---|---|
| c1 | `r_ke_event_set` 0xc given the excluded successor | O |
| c2 | a planted call site passing event 15 | O |
| c3 | the bound's load-immediate rewritten to 0 | C |
| c4 | the tested callee-saved register written just before 0x38 | K |
| c5 | the argument register clobbered before its copy | I |
| c6 | a planted call site that leaves the procedure type open | O (refused) |

## Conclusion

By P1 every in-domain entry is one of the listed call sites; by P2 the argument holds one of the
listed constants there; by P3 and the check (D, I, K) the tested register still holds it at every
visit of the site; by C the other operand is the listed bound; and by O each constant selects the
in-domain successor. Each of the 16 sites takes only its listed successor in the BT domain.

After review 87 these bodies have no other unproven one-way site and are `strong` (`ledger_sync`):
`r_ke_event_callback_set`, `r_ke_event_clear`, `r_ke_event_set`, `r_llc_proc_err_ind`,
`r_llc_proc_get`, `r_llc_proc_reg`, `r_llc_proc_timer_pause_set`, `r_llc_proc_unreg`,
`r_lld_con_activity_offset_compute`, `r_rw_crypto_aes_encrypt` and `r_rwip_wlcoex_set` (11).
`r_rw_crypto_aes_result_handler` and `r_sch_slice_fg_remove` keep other one-way sites.

## Not in this proof

Seven other sites the census classes `constant-args F` are left out: four where the tested value is
a shift, mask or offset of the argument (the check covers plain copies only), and three not attempted
here. They are listed in [census.json](census.json) with a note.

## Reproduce

    export PATH=$HOME/.espressif/tools/riscv32-esp-elf/esp-15.2.0_20251204/riscv32-esp-elf/bin:$PATH
    python3 -B evidence/c3-snowball-08/libbtdm_app/sweep/site_regs_bt.py \
        $IDF_PATH/components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a
