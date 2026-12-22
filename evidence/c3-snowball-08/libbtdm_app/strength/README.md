<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libbtdm_app strength: census of the one-way sites of the partial bodies (bt-strength)

Lane: bt-strength (Claude fan-out), 2026-12-21, from main `100692af`.

**Scope.** Every `libbtdm_app.a` ledger entry with `evidence_strength: partial`, under both archive
spellings (`libbtdm_app.a` and `components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a`,
same `archive_sha256` 2c503e2f…). That is 273 entries; 37 are held (private; see coordinator) and are
left out, so the census covers **236 bodies** (121 candidate, 115 whole; 134 ROM-bound, 96 flash,
6 `runs_from: stub`) and their **581 exemption-table sites**.

**Result.** No ledger change. No body moves to `strong` in this pass, and no proof is ready for
review. The census, its tools, and the writer census of the one global that guards 30 of the sites
are recorded, together with the blockers each class needs lifted. Two questions need a ruling (end of
this file).

## How the census was made

- **Sources:**
  - the ledger `branch_coverage`;
  - `oracle/rv32/verify.py`'s `assert_hangs` table: every one of the 236 bodies has an entry, and
    its line comment is copied into the census input;
  - `tools/infeasible_sites.json`, which has no libbtdm_app entries.
- **Regrade.** `tools/regress.py --keys KEYS --case-edges DIR --receipts DIR` ran on the 236 keys in a
  fresh clone of `100692af` on a build host. It used the generated `calleeargs_*`/`rom-survey` tables and
  the development `btdm_cases` pools (the pools are not published; `oracle/README.md`). All 236 pass
  (`regrade-before.json`). Three bodies regrade higher than the ledger records:
  `r_sch_prog_rx_isr` and `r_sch_prog_tx_isr` (3/4 → 4/4) and `r_sch_prog_end_isr_handler`
  (6/7 → 7/7).
- **Site facts (`tools/facts.py`).** For each exemption site, the tool records:
  - the arm or arms that no regrade case took, from the receipts' `conditional_branch_edges`;
  - a backward def-use summary of each tested register: argument, stack slot, global (with any
    function-table slot resolved to the function it holds), callee return, or heap.

  It also records the body's in-edges from `btreach.py` (the desk-1 graph). Its output holds
  instruction text, so it stays under `local/`.
- **Classes (`tools/census.py` → `census.json`).** The rules are applied in this order:
  1. held;
  2. a terminal disposition;
  3. a stale exemption;
  4. the log-level global;
  5. never executed;
  6. caller-dependent;
  7. callee return;
  8. other global;
  9. heap.

  `census.json` holds no instruction text. A held caller is written `(held)`.
  The classes after 3 are **automated triage**: each says what a site needs. None says the site
  has been decided.

Regenerate (the held list and the facts file are local):

    . $IDF_PATH/export.sh
    python3 -B evidence/c3-snowball-08/libbtdm_app/btreach.py evidence/c3-snowball-08/libbtdm_app/bt-roots.json local/bt/reach.json
    # KEYS: the partial libbtdm_app keys minus the held list; EXEMPT: their assert_hangs lines; AR: `ar x` of the pinned archive
    python3 -B tools/regress.py --keys KEYS --case-edges local/bt/edges --receipts local/bt/rc --report local/bt/report.json
    python3 -B evidence/c3-snowball-08/libbtdm_app/strength/tools/facts.py KEYS EXEMPT local/bt/rc local/bt/reach.json AR local/bt/facts.json
    python3 -B evidence/c3-snowball-08/libbtdm_app/strength/tools/census.py local/bt/facts.json HELD \
        evidence/c3-snowball-08/libbtdm_app/desk-1.json SLOTS evidence/c3-snowball-08/libbtdm_app/strength/census.json

(SLOTS maps `r_{plf,ip,modules}_funcs_p+OFFSET` to the function name. It is read from the R_RISCV_32
relocations of the archive's `r_*_funcs_ro` tables.)

## Census

| Class | Sites | What it needs |
|---|---:|---|
| `never-executed` | 127 | Neither arm is reached: the fixture never gets to the site. Cases first, then reclassify. |
| `debt-heap` | 115 | The value comes from a heap object field or a computed value: a points-to lemma. |
| `debt-rom-callers` | 100 | The value depends on the caller, and the body is entered through mask ROM, an `r_*_funcs_ro` table, or a flash installer (`ble_*_funcs_reset`, handler tables) that puts it in a table ROM reads. A ROM slot-reader census of the BT tables (CFG-based; romslots2-style windows undercount) is needed before any guarded-argument proof. |
| `debt-global` | 93 | 29 sites test `g_bt_plf_log_level` (below; a 30th is in a stub body). 64 test another global, mostly the `r_*_funcs_p` tables, `btdm_env_p`, `bt_rf_coex_hooks_p` and `p_llm_env`: an anchor- and addend-aware writer census each. |
| `case-candidate` | 89 | A callee return (rule 1, 2026-12-18) or an HCI command parameter (VHCI is in domain under the BT ruling). A case needs the callee check or the HCI encoding. |
| `no-in-domain-caller` | 30 | A desk-1 disposition (`no-c3-caller` or `disabled-by-esp-idf`), or `runs_from: stub` (the name is bound to 0 by default). Strength work is not pursued. |
| `two-way-on-regrade` | 19 | Both arms are reached on today's regrade, so the exemption entry is stale (ruling 1). |
| `proof-candidate` | 7 | Direct flash callers only, and the value is an argument. No proof was written; see below. |
| `held` | 1 | A dispatching caller is held (private); see coordinator. |
| **Total** | **581** | |

By body, the largest groups are single-class:
- 32 bodies are all `debt-rom-callers`;
- 30 are all `debt-global`;
- 30 are all `case-candidate`;
- 24 are all `debt-heap`;
- 15 are all `no-in-domain-caller`;
- 8 are all `two-way-on-regrade`.

The mixed groups are listed in `census.json` (`bodies_by_class_set`).

### The 8 fully two-way bodies (stale exemptions)

These are `r_lld_adv_ext_pkt_prepare`, `r_lld_per_adv_evt_start_cbk`, `r_lld_per_adv_ext_pkt_prepare`,
`r_sch_prog_end_isr_handler`, `r_sch_prog_rx_isr`, `r_sch_prog_tx_isr`, `llm_scan_check_mesh_adv_data`
and `r_hci_pack_bytes`. `f_nvds_put` is also fully two-way, but it is `runs_from: stub`, so it is
classed terminal.

Narrowing their `assert_hangs` entries would make `tools/ledger_sync.py` mark all 9 `strong`; the dry
run shows `evidence=strong 9`. That was **not** done. Each newly counted arm is reached only by
searched or hand-written cases, and the 2026-12-18 domain audit requires every counted arm to be
reached by an in-domain case.

The case-edges show the problem runs both ways. In `r_sch_prog_rx_isr` 0x8e, the arm that the hand
ring states add (a non-NULL frame callback) is in domain: `_sch_prog.py` derives the states from
`r_sch_prog_push`. The arm the generic zeroed cases take (a pending entry whose callback is NULL),
however, may not be in domain. So a domain check could leave a site one-way in the other direction.
See ruling 1.

### `g_bt_plf_log_level` (30 sites in 9 bodies, 29 classed here; `writers-g_bt_plf_log_level.json`)

Every flash and ROM log guard tests this ROM-bound word (0x3fcdf9f4, `.data.interface.bluetooth`;
the ROM image holds 1 there in rev0, rev3 and rev101). `rw_em_show`'s 20 one-way sites are all
re-reads after `ets_printf`: the missing arm needs the level to fall from above 2 to 2 or below
between two reads. A clean proof would make that body strong. The writer census found:

- **Flash** (`tools/flashrefs.py`). Over all 17 pinned C3 archives, every relocation whose S+A can
  land on the word was checked, with addends against ROM-bound names. There are 386 references: 242
  loads and 140 HI20 parts, plus 4 stores.
  - `bt_plf_set_log_level` (both archives) stores its argument. It has no reference at all and is
    no-c3-caller (desk 1).
  - `r_rwble_isr_hw_fixed` (`rwble.o .iram1.2` +0x50, and the flash-only archive) stores the
    constant **3** on an unexpected interrupt status.

  ESP-IDF names the word only in `esp32c3.rom.ld`. No header declares it, so the app cannot name it.
- **ROM** (`tools/romcfg.py`: CFG dataflow, comment-free, rev0/rev3/rev101). Results:
  - The only store to the word is rev101's own `r_rwble_isr_hw_fixed` copy at 0x40031592, which also
    stores 3. That copy is the positive control: the tool finds it, and rev0/rev3 have none.
  - &`sdk_cfg_priv_opts` (0x3fcdf96c, the object just before the word) **escapes**.
    `r_sdk_config_get_priv_opts` returns it, and per revision 8 to 13 call or return sites carry a
    region address in an argument register, and 3 to 5 stores write one to memory (`escapes`).
  - About 220 to 490 memory accesses per revision go through registers holding more than 64
    constants (`topbase_accesses`).

So the re-read sites are not closed. Every store found writes 3 or is unreachable, but a write at
+0x88 through the escaped `sdk_cfg_priv_opts` pointer (a 0x48-byte object) is excluded only by an
object-bounds or points-to lemma. That lemma has not been granted. The first-read guards
(`rw_pre_main` 0x90, `r_rwble_isr_hack` 0x174/0x1f8, and so on) also need the level-3 writer's
reachability decided: both 1 and 3 may be in-domain values.

### Proof candidates (7; none written)

- `btdm_osi_funcs_register` 0x72 (the `_version` check). bt.c copies `osi_funcs_ro` into a fresh
  `malloc` block, stores it in the global `osi_funcs_p`, and passes it.

  Two concurrent `esp_bt_controller_init` calls both pass the IDLE status check. Then the caller
  may reload `osi_funcs_p` after the other task overwrote it, before that task's copy is complete,
  so an uninitialised `_version` is not excluded without the compiled bt.c.

  The magic site 0x42 and the NULL site 0xa count as two-way only through cases bt.c cannot pass.
- `bt_controller_txpwr_level_2_index` 0x38, `btdm_controller_task` 0x98, `btdm_hli_funcs_register`
  0x72, `f_ll_phy_req_handler` 0x3e, `f_lld_phy_upd_cfm_handler` 0x4e and
  `llm_is_non_con_legacy_act_ongoing_check` 0x60 were not attempted.

### Notes for the coordinator

- `btdm_controller_init` 0x28e is the `btdm_env` allocation (osi +116) failing. Allocation failure
  is in domain (2026-12-18). The fixture already records, in tracked text, that retail then loads
  through NULL (`btdm_app_fixtures/btdm_controller_init.py`), so this is not a new finding. No
  fault-outcome case was added (ruling 2).
- Callee-return candidates that end in an assert (`r_btdm_task_post_from_isr_impl` 0x4e queue
  full, `r_intc_init` 0x5c/0xa4 interrupt allocation failure) would need hang-outcome grading
  (`HANG_TARGETS`). None was added.

## Rulings requested

1. **Stale exemptions.** May the 8 fully two-way bodies (and the 11 other stale sites) be promoted
   after a domain check of only the newly counted arms? Or must every counted arm be domain-checked,
   as the 2026-12-18 audit requires? The 1,138 existing strong libbtdm_app entries (both spellings) were
   never audited this way.
2. **`btdm_controller_init` 0x28e.** Should it get a graded fault-outcome case (allocation failure
   in domain, retail NULL load)? Or should it stay out, under the "stop that line" rule for retail
   faults?
