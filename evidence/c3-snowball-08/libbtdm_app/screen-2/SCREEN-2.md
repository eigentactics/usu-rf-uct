<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# BT domain screens (ii) caller arguments and (iii) global writers (bt-screen2, 2026-12-22)

The coordinator's ruling of 2026-12-21 ("BT hook/value audit" (1)) asks for the libmesh three-screen model
(`targets._w5x_stub_domain`) for libbtdm_app. Screen (i), stub results, landed in bt-audit-2/3
(`../hook-audit/SCREEN-1.md`). This adds the other two and applies all three to every libbtdm_app case
(generic, searched, hand-written and world cases).

Base: `claude/bt-audit-3` (8da11a80) with `claude/bt-slots` (9de5ad5a) merged in for its engine.

## Censuses (`btscreen2.py`, `btscreen2_build.py`)

Both reuse bt-slots' dataflow engine (`../slots/btslots.py`) in its RWMODE, plus a new GWMODE that is off
by default (bt-slots' own census and its 17 selftest controls are unchanged):
- offset-exact address tags: `FO(sym, addend)` for a flash symbol address plus a known offset (the LO12
  relocation's addend is kept), `GPO(g, k)` for a pointer loaded from global g plus k; `FI`/`GPI` when an
  unknown index is added. Past 8 offsets per base they widen to the indexed form, so loops terminate;
- DRAM address constants are never folded into "anything" (past 24 constants they become the indexed
  `G` form), so a global's address stays visible to the escape scan;
- a hook on every non-stack load and store records the resolved target, width and stored constants.

Scans: ROM rev0, rev3 and rev101 (esp-rom-elfs 20260528; rev3 `19ac22e0…`) and `libbtdm_app.a`
(`2c503e2f…`), on a build host, about 1 minute each.

### (ii) Caller arguments → `oracle/rv32/btdm_caller_args.json`

For each body the archive defines, its call sites are:
- flash `R_RISCV_CALL` callers. Of the 17 pinned archives, only `libbtdm_app.a` has relocations naming
  these bodies; the build checks this (`other_archive_refs`), and none is found;
- ROM `jal`/`j` to its bound address or its `__call_` trampoline, in rev3 and rev101 (the default
  minimum revision is 3; rev0 sites are counted separately). The trampolines are not themselves sites:
  they pass their callers' registers on;
- every call of a funcs slot the body occupies (`r_*_funcs_ro` words and installer stores), and indexed
  calls of that table.

Each site lists, for a0..a7, the constants the engine proves. "addr" marks a stack, DRAM, ROM or flash
symbol address, which the fixture relocates. null marks anything else.

A body is **unconstrained** (no condition) when any of these holds:
- it is named in ESP-IDF's sources;
- its address is taken anywhere other than a funcs table or a slot installer (handler tables,
  callbacks, ROM data words, addresses formed in ROM code);
- a slot it occupies is read without being called, or written by ROM;
- it has no call site.

A site that passes no constant at all admits every case.

Of the 1,341 non-held graded bodies:

| | Bodies |
|---|---:|
| constrained | 243 |
| a site passes no constant (admits every case) | 598 |
| unconstrained | 500 |

Reasons for the 500 (a body can have several): no call site 468, address taken in flash outside the
slots 298, slot hazard 250, ROM address taken 221, named in ESP-IDF 50.

HCI command handlers are entered through handler tables, so they are unconstrained here. Their
parameters come from the host through `esp_vhci_host_send_packet`, which accepts any bytes, so any
parameter value is in domain (BT domain ruling 2026-12-21).

### (iii) Global writers → `oracle/rv32/btdm_global_writers.json`

The objects are ROM-bound DRAM objects: the names the C3 ROM linker scripts bind to DRAM, extended to
the next start and refined by the ROM's own data symbols. The eco7 scripts bind no data, so the
addresses are the same in every revision.

For each field a flash body loads directly (by relocation, addend-aware), the value set is:
- the constants of every store covering the field, in ROM rev3, ROM rev101 and `libbtdm_app.a`;
- plus its initial value.

The field is **unconstrained** if any of these holds:
- a store covering it writes a non-constant, or has a different offset or width;
- the object is written at an unknown offset;
- the object's address escapes: it is an argument register at any call, a stored value, a returned
  value, a ROM data word, or a flash `R_RISCV_32` word.

Pointee objects (`*p_llm_env`, `*btdm_env_p`, ...) are heap blocks; they are not screened (points-to
debt), and neither are flash-local `.bss` objects.

**Premise A-BTIFINIT.** The initial value of a field is its ROM ELF section bytes. The coordinator
accepted this on 2026-12-22 only with a mechanical check. `btifinit.py check --controls` is that check;
it passes for rev3 and rev101, and rev0 is reported. It covers two copies.

- **The interface regions.** `.data.interface.bluetooth` and `.bss.interface.bluetooth` hold every object
  screen (iii) constrains. Correcting the earlier wording: `btdm_controller_rom_data_init` does not touch
  them. The mask ROM's reset code `_init` sets them on every chip reset, before the 2nd-stage bootloader
  and so before any BT task, ISR or table reader.
  - R1: the reset vector is `j _init`.
  - R2: `_init` copies `_rom_store_table` in 16-byte (dst, end, src) entries, then zeroes
    `_bss_table_start`..`_bss_table_end` in 12-byte entries, then jumps to `main`.
  - R3: the store table has exactly one entry for `.data.interface.bluetooth`, its source slice of the
    load image is disjoint from the others, and the clear table covers `.bss.interface.bluetooth`.
  - R4: nothing writes the regions before the controller. The bootloader's usable DRAM, the
    application's static DRAM and the reset stack all end below them, and the heap reserves from
    `_dram0_rtos_reserved_start`, which also lies below them.
- **The controller regions.** `.data_btdm` and `.bss_btdm` are set by `btdm_controller_rom_data_init`.
  - C1: its ROM body memsets `.bss_btdm` exactly and memcpys `.data_btdm` from its own load-image slice.
  - C2: `esp_bt_controller_init` (bt.c) checks status IDLE, then calls `btdm_controller_mem_init()`,
    whose whole body is that call. That comes before `btdm_osi_funcs_register()`, the only route by
    which the controller gets its task-create and interrupt-allocation functions, and before
    `btdm_controller_init()`, which installs the funcs tables. No other ESP-IDF source names the
    function. `esp_bt_controller_mem_release` is documented as irreversible.
- **What remains a premise.** The ROM ELF stores the load image only as the sections' contents, so the
  copied bytes are taken to be those contents. This is the same premise every use of the ROM ELF
  rests on.
- **Controls.** Each of these mutations makes the check fail, each for its own reason: a shifted
  store-table entry, an overlapping `.data_btdm` source, a missing clear-table entry, `mem_init` moved
  after `btdm_controller_init`, a bootloader DRAM end raised over the regions, a retargeted reset
  vector, and a wrong memset range. `tools/test_bt_screen2.py` runs the check and its controls in
  tier 2, and skips them without ESP-IDF.

Result: 61 objects and 217 loaded fields. 5 fields are constrained:
- `btdm_pwr_state+0` {0..4};
- `llm_le_adv_flow_env+2` {0, 1};
- `esp_vendor_cmd+4` and `esp_handler+4` {0, 3, 4, 7};
- one write-free field {0}.

212 fields are unconstrained:
- 171 because the object's address escapes (typically `r_xxx_init(&xxx_env)`);
- 33 because a store writes a non-constant;
- 8 because a store has a different offset or width.

## Conditions and twins (`oracle/rv32/targets.py`)

`btdm_screen2(name)` turns the tables into label_realize conditions. They are attached with screen (i)'s,
after the domain-override check, so case digests do not change.
- **arg**: per case, when no site matches its arguments. A site matches when every register is null
  there or holds one of the site's values; "addr" admits the arena, image and stack ranges. The
  condition is realized only if, for every site, the body uses one of the registers that differ. Uses
  are counted conservatively, as for libmesh: a fixture callee with no live record counts as reading
  a0..a7.
- **global**: per screened field, at the object's arena offset in the family LAYOUT. verify.py now also
  hooks reads of the big-BSS block (arena + 0x10000), where most ROM-bound objects live in the fixture.

Twins (the libmesh rule) are appended after every other case and carry every condition:
- **Argument twins.** A case that no site matches gets a twin with the closest site's arguments. A
  register that only takes an address cannot be twinned. At most 32 twins per body, deduplicated.
- **Global twins.** A screened field whose case value is out of set gets twins that hold the j-th
  value of the set (j < 3), on the first 4 base cases.

verify.py hashes both tables into `oracle_files`. Held bodies are not in the tracked tables. They were
screened privately, with the full tables, through `BTDM_SCREEN2_DIR`.

## Controls

| Control | Where | Result |
|---|---|---|
| Planted argument: an extra case with a0 = 5 for `r_lld_init_start_hook` (sites pass a0 ∈ {0, 1}), and its twin with a0 = 1 | retail grade, scratch clone | the a0 = 5 case is labelled "arguments a0 = 0x5: no real call site passes them, and the body uses them"; the a0 = 1 case is not |
| Planted global: extra cases holding `btdm_pwr_state` = 7 and = 2 for `btdm_power_state_active_impl` | retail grade, scratch clone | the 7 case is labelled "global btdm_pwr_state+0 = 0x7 read"; the 2 case is not |
| Planted site table: `r_rwip_eif_get` sites changed to a0 = 7 | retail grade, `BTDM_SCREEN2_DIR` | every case with a0 ∈ {0..3} is labelled (12) |
| Mutated writer: an injected ROM function storing 9 into `btdm_pwr_state` (`BTSLOTS_INJECT`) | census | value set {0..4} → {0..4, 9} |
| Escape: an injected ROM call passing `&btdm_pwr_state` in a0 | census | field becomes unconstrained |
| Added caller: an injected ROM `jal r_assert_warn` with a0 = 77 | census | a new site with a0 = [77] |
| Synthetic | `tools/test_bt_screen2.py` (tier 1) | 9 tests: matching, planted argument, "addr" admission, twin choice, constant writer set, mutated writer, escape, planted global value, tag classes |

## Regrade (all 1,515 libbtdm_app bodies, on a build host; `screen-2.json`)

- **Before.** bt-audit-3 regraded at 8da11a80 on the same build host: 1,494 passed, 21 failed.
- **After.** 1,480 passed, 35 failed.

Of the 1,341 non-held bodies:
- 117 realize new argument labels (1,240 cases);
- 9 realize new global labels (95 cases);
- 14 realize new screen (i) labels (111 cases), on twins whose stub results are out of set.

`ledger_sync --without-evidence` was applied to the 70 non-held entries whose grade changed. The 5
`unreproduced` ones are left alone. The other 65:
- 30 go strong → partial;
- 23 partial entries lose sites;
- 12 become `unverified`, prior coverage kept. 10 have no in-domain case left that grades them: every
  case is labelled, or the twins cannot kill the negative control. For `r_platform_reset`, the only
  in-domain argument (a0 = 0xf2f2f2f2) faults in the fixture. For `rw_schedule`, the in-domain
  `btdm_pwr_state` twins do not return within the instruction bound. Both are recorded as fixture
  limits.

There are no promotions: screens (ii) and (iii) leave argument memory, heap fields and escaped objects
unconstrained, so the screen is still incomplete (12-21 BT strength ruling).

libbtdm_app now has 962 strong entries, down from 1,000; 9 of the 962 carry a held strength hold. It
has 417 partial and 32 unverified.

**Held bodies** (privately, with the full tables): 25 realize argument labels. 14 that had no hold get
strength_hold "pending domain check (held)"; one is `revoked` and is left alone. No tracked labels are
written for them, and the list is in `local/embargo`.

**Merge exceptions.** The 65 lowered keys are in `lowered-keys.txt`. The 14 new held holds are counted
only.

## Not done / debt

- **Argument memory.** Fields reached through pointer arguments are not checked (A-1222-full asks for
  this). HCI parameter memory is in domain, but the ke message and LLCP PDU parameters built by ROM are
  not censused.
  **Followed up in `../ptrscreen/` (bt-ptrscreen, 2026-12-22):** the address-argument census and pointer-field
  screen (two rows screened; the escape refinement refines none of its 10 candidate objects).
- **Escapes.** An escaping object is not refined through the callee's transitive write summary (bt-slots
  `btrw.py` has one); that would constrain some `*_env` fields. (`../ptrscreen/` tries a one-level refinement:
  each of the 10 candidate objects has a direct writer through its escaped pointer, so none is refined.)
- **Liveness.** The use test for argument registers is conservative: any fixture callee is taken to read
  a0..a7. Some labels are therefore on registers the body only passes on. An over-approximate live-in
  table for the BT fixture callees would remove them.
- **Coverage.** 598 bodies have a site that passes no constant, and 500 are unconstrained (above).
- **Table-pointer escapes** (bt-slots README). A slot value read through an escaped table pointer and
  called later would be a missing site. A missing site only over-labels.

## Reproduce

```sh
. $IDF_PATH/export.sh
cd evidence/c3-snowball-08/libbtdm_app/screen-2
python3 -B btscreen2.py selftest
python3 -B btifinit.py check --controls      # premise A-BTIFINIT and its negative controls
for r in 0 3 101; do nice python3 -I btscreen2.py scan-rom $ROMDIR/esp32c3_rev${r}_rom.elf RUN/rom-rev$r.json; done
nice python3 -I btscreen2.py scan-flash RUN/flash.json $IDF_PATH/components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a
python3 -B btscreen2.py build RUN FULL          # FULL names held bodies: keep it in local/embargo
BTSLOTS_HELD=<held list> BTSCREEN2_HELD_KEYS=<held keys> python3 -B btscreen2.py publish FULL ../../../../oracle/rv32
# controls: BTSLOTS_INJECT=<one of the injected listings above> on the rev3 scan, then build
python3 -B tools/test_bt_screen2.py
python3 -B tools/regress.py --archive libbtdm_app.a --report R.json --receipts RC
python3 -B compare.py BEFORE.json BEFORE_RC R.json RC screen-2.json --held <held keys>
```

Scan SHA-256 (on the build host; not committed, since they name held functions): rom-rev0 `5ff61bb3…`,
rom-rev3 `408c4bdf…`, rom-rev101 `6075aead…`, flash `fcfc0d74…`.

## Before/after (65 applied entries)

| Body | Before | After | New labels (arg / global) |
|---|---|---|---:|
| `ble_cmd_handler_register` | 2/2 strong (whole) | 1/2 partial (whole) | 13 / 0 |
| `ble_txpwr_set_inter` | 9/10 partial (whole) | 3/10 partial (whole) | 14 / 0 |
| `btdm_rw_run` | 7/9 partial (whole) | 6/9 partial (whole) | 0 / 13 |
| `lld_peer_rpa_to_id` | 6/7 partial (candidate) | 4/7 partial (candidate) | 2 / 0 |
| `lld_priv_rpa_res` | 15/26 partial (candidate) | 14/26 partial (candidate) | 1 / 0 |
| `lld_wl_rpa_res` | 5/7 partial (candidate) | 3/7 partial (candidate) | 2 / 0 |
| `llm_adv_reports_list_remove` | 3/7 partial (candidate) | 0/7 partial (candidate) | 2 / 0 |
| `llm_util_check_mesh_adv_report_list` | 9/9 strong (candidate) | 0/9 partial (candidate) | 11 / 0 |
| `r_assert_warn` | None strong (candidate) | None None (unverified) | 0 / 0 |
| `r_bt_rf_coex_cfg_set` | 1/1 strong (whole) | 0/1 partial (whole) | 1 / 0 |
| `r_bt_rf_coex_pti_table_get` | 2/2 strong (whole) | 2/2 None (unverified) | 0 / 0 |
| `r_bt_rtp_apply_rule_cs_idx` | 4/4 strong (whole) | 3/4 partial (whole) | 1 / 0 |
| `r_btdm_task_post_from_isr_impl` | 2/4 partial (whole) | 1/4 partial (whole) | 12 / 0 |
| `r_btdm_task_post_hack` | 0/1 partial (whole) | 0/1 None (unverified) | 0 / 0 |
| `r_co_list_extract_after` | 2/6 partial (candidate) | 1/6 partial (candidate) | 1 / 0 |
| `r_co_util_pack` | 27/29 partial (whole) | 22/29 partial (whole) | 14 / 0 |
| `r_co_util_unpack` | 31/32 partial (whole) | 20/32 partial (whole) | 24 / 0 |
| `r_esp_vendor_hci_command_handler` | 3/4 partial (candidate) | 1/4 partial (candidate) | 0 / 2 |
| `r_hci_evt_mask_set` | 5/5 strong (whole) | 3/5 partial (whole) | 13 / 0 |
| `r_hci_look_for_cmd_desc` | 8/9 partial (whole) | 6/9 partial (whole) | 0 / 2 |
| `r_ke_event_callback_set` | 3/3 strong (whole) | 1/3 partial (whole) | 5 / 0 |
| `r_ke_event_clear` | 2/2 strong (whole) | 0/2 partial (whole) | 6 / 0 |
| `r_ke_event_set` | 2/2 strong (whole) | 0/2 partial (whole) | 6 / 0 |
| `r_ke_malloc` | 14/17 partial (whole) | 9/17 partial (whole) | 20 / 0 |
| `r_ke_task_create` | 2/2 strong (whole) | 1/2 partial (whole) | 12 / 0 |
| `r_ke_task_handler_end` | None strong (whole) | None None (unverified) | 0 / 0 |
| `r_ke_timer_active` | 3/3 strong (candidate) | 1/3 partial (candidate) | 9 / 0 |
| `r_llc_llcp_pdu_handler_end` | None strong (whole) | None None (unverified) | 0 / 0 |
| `r_llc_llcp_state_set` | 13/13 strong (whole) | 8/13 partial (whole) | 7 / 0 |
| `r_llc_proc_collision_check` | 4/4 strong (candidate) | 3/4 partial (candidate) | 16 / 0 |
| `r_llc_proc_err_ind` | 4/4 strong (whole) | 3/4 partial (whole) | 10 / 0 |
| `r_llc_proc_get` | 2/2 strong (whole) | 1/2 partial (whole) | 4 / 0 |
| `r_llc_proc_reg` | 3/3 strong (whole) | 2/3 partial (whole) | 5 / 0 |
| `r_llc_proc_timer_pause_set` | 11/11 strong (whole) | 10/11 partial (whole) | 8 / 0 |
| `r_llc_proc_unreg` | 3/3 strong (whole) | 2/3 partial (whole) | 5 / 0 |
| `r_llc_rem_con_upd_proc_continue_hack` | 14/15 partial (whole) | 12/15 partial (whole) | 15 / 0 |
| `r_llc_rem_encrypt_proc_continue_eco` | 7/8 partial (whole) | 5/8 partial (whole) | 9 / 0 |
| `r_lld_adv_adv_data_set_hack` | 4/4 strong (whole) | 3/4 partial (whole) | 12 / 0 |
| `r_lld_adv_ext_pkt_prepare` | 19/19 partial (candidate) | 17/19 partial (candidate) | 22 / 0 |
| `r_lld_con_activity_offset_compute` | 6/6 strong (whole) | 5/6 partial (whole) | 13 / 0 |
| `r_lld_con_data_flow_set` | 9/9 strong (whole) | 4/9 partial (whole) | 7 / 0 |
| `r_lld_con_evt_sd_evt_time_get` | 5/5 strong (candidate) | 3/5 partial (candidate) | 2 / 0 |
| `r_lld_init_start_hack` | 0/1 partial (candidate) | 0/1 None (unverified) | 0 / 0 |
| `r_lld_per_adv_data_set` | 4/4 strong (candidate) | 2/4 partial (candidate) | 10 / 0 |
| `r_lld_per_adv_ext_pkt_prepare` | 20/20 partial (whole) | 13/20 partial (whole) | 46 / 0 |
| `r_llm_adv_rep_flow_control_check` | 3/4 partial (whole) | 1/4 partial (whole) | 0 / 14 |
| `r_llm_adv_rep_flow_control_update` | 3/3 strong (whole) | 1/3 partial (whole) | 0 / 14 |
| `r_llm_send_adv_lost_event_to_host` | 3/3 strong (candidate) | 1/3 partial (candidate) | 0 / 14 |
| `r_nvds_walk_tag` | 2/2 strong (candidate) | 1/2 partial (candidate) | 14 / 0 |
| `r_platform_reset` | 1/3 partial (candidate) | 1/3 None (unverified) | 0 / 0 |
| `r_rw_crypto_aes_encrypt` | 1/1 strong (whole) | 0/1 partial (whole) | 13 / 0 |
| `r_rw_crypto_aes_result_handler` | 5/6 partial (whole) | 3/6 partial (whole) | 10 / 0 |
| `r_rwip_eif_get` | 1/1 strong (candidate) | 1/1 None (unverified) | 0 / 0 |
| `r_rwip_wlcoex_set` | 1/1 strong (whole) | 0/1 partial (whole) | 9 / 0 |
| `r_sch_arb_remove` | 4/5 partial (whole) | 3/5 partial (whole) | 8 / 0 |
| `r_sch_plan_chk` | None strong (candidate) | None None (unverified) | 0 / 0 |
| `r_sch_plan_offset_req` | 36/44 partial (whole) | 16/44 partial (whole) | 47 / 0 |
| `r_sch_prog_push` | 10/10 strong (whole) | 7/10 partial (whole) | 1 / 0 |
| `r_sch_slice_fg_add` | 1/1 strong (candidate) | 0/1 partial (candidate) | 9 / 0 |
| `r_sch_slice_fg_remove` | 2/3 partial (candidate) | 1/3 partial (candidate) | 13 / 0 |
| `r_sch_slice_per_add` | 1/1 strong (candidate) | 1/1 None (unverified) | 0 / 0 |
| `r_sch_slice_per_remove` | 1/1 strong (whole) | 1/1 None (unverified) | 0 / 0 |
| `rw_crypto_aes_encrypt_sync` | 5/5 strong (candidate) | 2/5 partial (candidate) | 12 / 0 |
| `rw_pre_main` | 3/6 partial (whole) | 0/6 partial (whole) | 46 / 0 |
| `rw_schedule` | 1/5 partial (whole) | 1/5 None (unverified) | 0 / 0 |
