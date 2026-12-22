<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libphy domain screen (ii): arguments default-build callers pass (2026-12-22)

Audit A-1222 left this as debt (`../audit-a1222/libphy/README.md`, "Debt found, not applied"). 47 libphy
bodies get only constants from their default-build callers, but the fixture cases passed other values,
and no screen labelled them. This change builds the libphy counterpart of libmesh's screen (ii),
labels the out-of-domain cases, twins them at the callers' values, regrades libphy and lowers the
ledger.

## The census (`tools/phy_caller_args.py` → `oracle/rv32/phy_caller_args.json`)

For every graded libphy body (293), the tool collects every default-build direct call or tail call,
with the argument values each one passes. It also records:
- `live`: the argument registers the body may read;
- `unconstrained`: why every argument is admitted (`public`, `idf_source`, `address_taken` or
  `no_default_caller`, as in `tools/mesh_caller_args.py`).

Changes from the libmesh model:

- **Anchor- and addend-aware.**
  - Every relocation is resolved through its member's symbol table to (section, offset), then to the
    function there. A call or an address that goes through a section symbol, a local label or
    SYMBOL+ADDEND is credited to the function it lands in.
  - An undefined SYMBOL+ADDEND is resolved in the member that defines SYMBOL. This was added after
    review 73: its mutant M3, a data word `rx_agc_reg_opt+0x9a` landing on `rx_11b_opt`, was missed
    at 95e3ce2c. M3 is now a control.
  - Aliases share one body: several names at one first byte (e.g. libpp `lmacDebugTxDrop` /
    `dbg_cnt_lmac_drop`).
  - Call-site offsets are function-relative, counted from the caller's first byte to the call
    instruction. Before review 73 they were section-relative for functions inside a shared `.iram1`.
  - A direct transfer without a relocation that leaves its function is an error.
  - On the pinned archives, every call names its callee and no address goes through an anchor
    (`anchor_resolution`: all 0).
- **Every executable section.** `.iram1` and the other IRAM sections count, not only `.text`. Audit
  A-1222's scan missed the bodies inside `phy_init.o`'s shared `.iram1`.
- **Relational constants.** The state is a set of register files, one per path, merged only past 32.
  Values that one path sets together stay together. For example, `tx_pwctrl_init_cal` calls
  `rfcal_pwrctrl` with (a0, a3) = (128, 40) or, through an unconstrained path, unknown. It never
  produces the cross product the per-register analysis gave (32/128 × 6/40).
- **Pass-through propagation.** A register that holds the caller's own incoming argument unchanged
  takes, per site, the values the caller's own sites pass. This holds only when the caller is itself
  constrained; otherwise the register is unknown. A cycle is unknown.
- **Archives.** Default build:
  - esp_wifi (all 7 archives);
  - libphy and libbtbb;
  - libcoexist (audit A-1222 left it out);
  - libbtdm_app (BT domain, ruling 2026-12-21).

  Listed apart, never widening a set:
  - `librftest.a` and `libbttestmode.a` (CONFIG_ESP_PHY_ENABLE_CERT_TEST, default n);
  - `libbtdm_app_flash.a` (disabled-by-esp-idf, 2026-12-22).
- **ROM** (rev0, rev3 and rev101 alike).
  - ROM code reaches a flash or IRAM body only through a stored pointer. Storing one needs a relocation
    that resolves to the body, or ESP-IDF source naming it; either makes the body unconstrained here.
  - `rom_ld` lists the ESP32-C3 ROM linker scripts that assign a body's name. 54 bodies have one:
    28 in `esp32c3.rom.eco3.ld`, 37 in `esp32c3.rom.eco7.ld`.
  - These are plain assignments, not `PROVIDE`s (review 73). When a script is linked, the assignment
    overrides the libphy definition.
  - eco7 is linked only with REV_MIN >= 101, which is not the default.
  - eco3 is linked by default, so its 28 bodies are ROM-bound in a stock image.
  - **Caller domain for the 28 (coordinator ruling 2026-12-22, applying the 12-18 override-image
    ruling).** The caller domain is the C3_ROM_OVERRIDE image's callers (`rom_bound` in the table,
    `rom_bound()` in the tool):
    - All 28 are in `tools/rom-override/bodies.json`, so the override image's direct calls resolve to
      our C. Those calls are exactly the census sites: the census reads relocations, not the link's
      binding.
    - ROM code reaches the C only through a table slot. No libphy body has an override `table_init`.
      `g_phyFuns` slots stay ROM in the override image (`rom_override.py` docstring), and a slot the
      image itself stores is already `address_taken`.
    - `chip726_phyrom_version_num` is `ROM_ONLY`: it stays on ROM even in the override image, so no
      caller reaches its C. It is now unconstrained as `rom_only`. It reads no argument, so it had no
      screen.
    - **Re-derivation result.** No screen row changes. The regrade at 578010e5 is identical (293 pass; outcomes, cases and branches equal; receipts re-recorded there), and
      `ledger_sync` has nothing to apply.
    - **For the coordinator.** `chip726_phyrom_version_num` keeps its ledger entry (whole from a
      pre-ROM_ONLY override run, `runs_from: rom`, no branch sites). Whether rule R3 (no-c3-caller)
      applies to it is a disposition question, not changed here.
- **PHY NVS data.** A value loaded from calibration data (or any load) is unknown at the site, so the
  register admits anything (PHY-namespace ruling, 2026-12-18).
- **Liveness.** Conservative backward liveness over the retail code: a callee outside the archives (the
  ROM, a `g_phyFuns` slot) reads a0..a7, and a return reads a0. It is iterated over every function of
  the default-build archives (`oracle/rv32/mesh_live_args.py`'s dataflow). This is wider than catalog
  arity, so it fails closed.

**Result:**

| | Bodies |
|---|---:|
| Unconstrained | 123 |
| Constant-only in some register | 61 |
| Screened (a tuple set over live registers that is not trivially open) | 69 |

## The screen (`targets._phy_stub_domain`)

A case is in domain only if some in-domain tuple admits it: each register the tuple fixes holds that
constant or, for `addr`, points into the case memory, the image or the stack.
- **Fixture fill.** A register the case does not set holds the fixture's fill, which matches no constant
  (fail closed).
- **Labels.** A case that no tuple admits is labelled, and the label names the registers.
- **Twins.** The case is run again at every tuple: the differing registers are set, the case is extended
  to cover them, and registers outside the tuple are 0. An `addr` register points into the caller's frame
  above the callee's initial sp (`PHY_TWIN_FRAME`): real callers mostly pass stack slots.
- **With the other screens.** The screen composes with the stub-result screens and `ARG_DOMAIN`: a twin
  fixes them all.
- **Labelled-case census.** `labels.json` (from `labels.py`) gives, per screened body, the number of
  labelled cases, the cases added, and sha256 over the labelled cases' `case_digest`s, so a reader with
  the same pools can check the exact set. In total, 2,488 cases are labelled in 57 bodies, and 4,605
  twins are added. 12 screened bodies' cases were already in domain.

## Controls (`tools/test_phy_arg_domain.py`; census and table checks in tier 1, the screen under uv)

- A mutated caller passing a new constant widens the set.
  - A CERT_TEST-archive caller does not.
  - Paths keep their registers together (no cross product).
  - A pass-through takes the caller's callers' values, and is unknown under an unconstrained caller.
  - A section symbol plus an addend resolves to the function it lands in. A jump-table entry into a
    function's interior is not an entry.
- The table's screen rows follow from its sites and live sets. Anchor resolution is complete.
- A case outside the set is labelled, naming the register, and its twin at the callers' values is not.
  - An in-domain case is not labelled.
  - A register left to the fill is labelled.
  - An `addr` register's twin is a frame slot.
  - Every one of a body's tuples gets a twin.
  - **Negative controls:** with the body's row removed, the out-of-set case goes through unlabelled.
    With a mutated table row admitting the case's constant, it goes through.
- With ESP-IDF (tier 2): the tracked table equals the tool's output.

## Regrade (`regrade.json`, `lowering.json`)

**Method.**
- **Host.** `tools/regress.py --keys <the 293 libphy keys> --case-edges` on a build host (nice 15,
  `ulimit -v` 12 GB).
- **Trees.** `git archive` trees of `claude/a1222-fix` 206224bb (before) and this branch 4a9eb70f
  (after).
- **Inputs.** The libphy pools and generated tables audit A-1222 used.

**Results.**
- **Every body passes.** All 293 bodies pass in both trees.
- **Case lists.** 57 bodies' case lists changed.
- **Ledger.** 19 entries went from strong to partial, and 5 of them returned to strong after review 73
  (marked "proof" below). No coverage changes.
  `tools/grade_reproduce.py --date 2026-12-22` re-records all 293 receipts. They were recorded at 4a9eb70f and recorded again at ad1477ac, after review 73 changed the table's bytes (`rom_ld`, function-relative offsets). The second regrade gave identical outcomes, cases and branches for all 293 bodies; the receipts now
  hash `phy_stub_returns.py`, `phy_stub_callers.json` and `phy_caller_args.json`. `tools/ledger_sync.py`
  then shows nothing further to apply.

| key | before | after | newly one-way sites |
|---|---|---|---|
| freq_get_i2c_data | 2/2 strong | 1/2 partial | 0xec |
| freq_i2c_write_set | 19/19 strong | 16/19 partial | 0xd4, 0x152, 0x300 |
| gen_rx_gain_table | 9/9 strong | 7/9 partial | 0xd8, 0x10c |
| get_power_atten | 9/9 strong | 8/9 partial | 0x98 |
| get_rfcal_rxiq_data | 9/9 strong | 8/9 partial | 0x4a |
| pbus_rx_dco_cal | 25/25 strong | 21/25 partial | 0x140, 0x2f2, 0x314, 0x330 |
| phy_freq_correct | 3/3 strong | 2/3 partial | 0x0 (proof) |
| phy_rfcal_data_sub | 3/3 strong | 2/3 partial | 0x2c |
| ram2_rfpll_cap_correct | 16/16 strong | 12/16 partial | 0x8e, 0xc6, 0xd4, 0x108 |
| rfcal_pwrctrl | 22/22 strong | 18/22 partial | 0x82, 0x9e, 0x12c, 0x1ee |
| rfcal_txcap | 11/11 strong | 9/11 partial | 0xa2, 0xf0 |
| rom2_tsens_read_init1 | 1/1 strong | 0/1 partial | 0x4 (proof) |
| rom2_ulp_ext_code_set | 1/1 strong | 0/1 partial | 0xe (proof) |
| rx_11b_opt | 1/1 strong | 0/1 partial | 0xa (proof) |
| rxiq_get_mis | 2/2 strong | 1/2 partial | 0xfe |
| set_rx_gain_cal_dc | 16/16 strong | 14/16 partial | 0x110, 0x15e |
| set_rx_gain_cal_iq | 13/14 strong (0x23e reviewed) | 9/14 partial | 0x50, 0x1b6, 0x264, 0x2a4 |
| stop_tx_tone | 3/3 strong | 0/3 partial | 0x2, 0x8, 0x14 (proof) |
| txdc_cal_init | 3/3 strong | 2/3 partial | 0x76 |

**Notes on the table.**
- **Twins kept the other screened bodies.** The 38 other bodies whose case lists changed keep their
  counts: the twins at the callers' values witness every arm the labelled cases had.
  `pbus_rx_dco_cal_1step_new`, `set_rx_gain_table`, `wr_rx_gain_mem`, `rfcal_txiq` and
  `phy_rfcal_data_check_value` are among them.
- **`set_rx_gain_cal_iq`.** It loses four sites. Its 0x23e infeasibility proof still stands, but strength
  now needs the four new sites too, so `ledger_sync` drops its `infeasible_sites` list as it does for
  any partial entry.
- **The other bodies.** Each one-way site is a branch whose outcome depends on an argument that every
  default-build caller fixes, or on a value derived from it. Proofs are written only for the entry
  branches (below); the rest are open (debt).

## Proof (approved, review 73)

- `PROOF-entry-branches.md`: 7 sites in 5 bodies branch on the incoming a0, which every in-domain entry
  sets to one constant: `stop_tx_tone` 0x2/0x8/0x14, `rx_11b_opt` 0xa, `phy_freq_correct` 0x0,
  `rom2_tsens_read_init1` 0x4 and `rom2_ulp_ext_code_set` 0xe.
- Review 73 (`REVIEW-73.md`) approved all seven for the default domain: CERT_TEST off, REV_MIN 3.
  - Its text corrections are folded in: plain ROM assignments rather than `PROVIDE`, function-relative
    offsets, the `rfcal_txcap` tail call, the scope of the addend claim, and the explicit domain.
  - Its tool finding (M3) is fixed.
- The sites are in `tools/infeasible_sites.json`, and `ledger_sync` returns the five bodies to strong.
- Net result of this branch: 14 libphy entries go from strong to partial.

## Debt

- **Pointer arguments.**
  - **Census.** `ptr_fields.json` (`ptr_fields.py`) lists, for each `addr` register of a screened body,
    the objects callers pass (`stack`, or a `phy_param` field, `.LANCHOR1`, `chip7_phy_init_ctrl`)
    and how the body uses the pointer (loads, stores, passes on). Copies through stack spills are not
    followed. In all, 35 bodies take an address argument, and 26 load through one or pass one on.
  - **The gap.** The fields behind those pointers are not screened. The screen admits any address with
    any contents.
  - **Why it is not built here.** Many objects are `phy_param` fields, whose values come from PHY init
    data and NVS calibration data (unconstrained by the PHY-namespace ruling) and from libphy's own
    writers. A field screen needs a writer census of `phy_param` (the libphy counterpart of libmesh
    screen (iii)).
  - **Out-parameters (ruling 2026-12-22).** An argument that is only an out-parameter needs no field
    screen. `ptr_fields.json` marks each address register's `field_screen`: 10 of 76 are free (the
    body only stores through them), in `get_iq_value`, `get_sar_sig_ref`, `rfcal_rxiq`,
    `rom2_get_tx_gain_value1`, `rxdc_est_min_new` and `rxiq_get_mis`.
  - **Still needing a field screen.** The other 66 registers, in 29 bodies, point at:
    - 27 distinct `phy_param` fields;
    - caller stack slots;
    - `.LANCHOR1` (phy_init.o's data anchor, not yet resolved to its symbol);
    - `chip7_phy_init_ctrl`.

    The `phy_param` writer census is not started: it needs libphy writers plus the ROM writers through
    `phy_param_rom` (as in `desk/romparam.py`) and the init and calibration loaders.
  - **Closed by `../phy-ptrscreen/` (2026-12-22).** The writer census with values, the callers' frame
    stores and the screen (`oracle/rv32/phy_ptr_fields.json`, label_realize `ptrfield` conditions) are
    built there. Every phy_param and chip7_phy_init_ctrl field read through a pointer is unconstrained;
    `wr_rf_freq_mem` a1 +8..+11 (always 0) is the one screened row.
- **Liveness.** Liveness is conservative but not path-sensitive. A register that only flows into a
  `g_phyFuns` or ROM call counts as read, so its fill labels cases whose arms do not depend on it, and
  twins at the callers' values recover those arms. The libmesh path-sensitive realization
  (`label_realize.py`) is not ported to wave43/44.
- **Proofs.** The 14 bodies still partial need proofs for their one-way sites.
- **ARG_DOMAIN.** It stays the only screen for argument ranges that come from a clamp
  (`set_rx_sense`). The census marks such registers unknown.

## Files

| File | What |
|---|---|
| `tools/phy_caller_args.py` | the census (ESP-IDF needed) |
| `oracle/rv32/phy_caller_args.json` | its output, tracked (the screen reads it; receipts hash it) |
| `oracle/rv32/targets.py` | screen (ii) in `_phy_stub_domain`; `phy_arg_screen`; `PHY_TWIN_FRAME` |
| `oracle/rv32/verify.py` | wave43/wave44 receipts hash the three domain-screen tables |
| `tools/test_phy_arg_domain.py`, `tools/_needs.py` | controls; tier-2 regeneration entry |
| `labels.py`, `labels.json` | labelled-case census with digests |
| `ptr_fields.py`, `ptr_fields.json` | pointer-argument debt census |
| `regrade.json`, `lowering.json` | before/after per body; ledger changes |
| `PROOF-entry-branches.md`, `REVIEW-73.md` | proof and its approval |
