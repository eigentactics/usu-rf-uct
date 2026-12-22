<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libbtdm_app pointer-argument screen (bt-ptrscreen, 2026-12-22)

The BT counterpart of the libphy pointer-field screen (`../../phy-ptrscreen/`). It closes the "argument memory"
debt of `../screen-2/SCREEN-2.md`, as far as a census can, and answers audit A-1222-full's ruling that screens
check fields reached through pointer arguments. Base: `claude/bt-screen2` (be9fcff7).

**Result in one line.** Of 581 address registers in the 475 non-held graded bodies that take one, 155 need no
field screen (out-parameter, stub-only or unused), 433 have callers whose objects cannot be censused, and 37 have
every call site passing a known object. Two of those have bytes every caller fixes:
`r_lld_test_start` a0+0 ∈ {0, 1} and `r_sch_prog_push` a0+21 = 0. Those two rows are screened. The escape
refinement of ROM-bound `*_env` objects refines none of its 10 candidates, because each one is written
through its escaped pointer. The libbtdm_app regrade labels 15 cases in those two bodies. `r_lld_test_start` drops from 17/21 to 15/21 two-way sites (it stays partial). Nothing else changes.

## Step 1: what each body does with its address arguments (`btptr.py uses`)

An address register is one that some call site passes an address in (screen (ii)'s `"addr"`, see
`btdm_caller_args.json`) or that the body loads or stores through. `btptr.py` follows each incoming register
a0..a7 forward through the function's control-flow graph:
- copies through `mv` and `addi`;
- `add`/`sub` with a constant (anything else marks an unknown offset);
- stack spills and reloads, including across calls (a word slot keeps its tags).

It records loads and stores through the register (offset and width), passes to a callee (a0..a7 at a call or tail
call), returns, stores of the pointer to non-stack memory (escape), and spills the model cannot follow (lost).
A-MASK applies: a value masked to 16 bits or fewer is a scalar.

The classes, as the 2026-12-22 rulings set them:

| Class | Rule | Registers |
|---|---|---:|
| free (out-parameter only) | stored through, never loaded through or passed on (phy-argscreen ruling) | 27 |
| free (stub-only) | never loaded through, only passed to callees, which the fixture stubs (phy-ptrscreen ruling) | 49 |
| free (stores and passes to stubs only) | both of the above, no load (coordinator ruling 2026-12-22, bt-ptrscreen (1)) | 32 |
| free (no load, store or pass) | only returned | 7 |
| unused | a site passes an address the body never reads | 39 |
| needs field census | loaded through, escaped, or lost (fails closed) | 470 |

(Non-held graded bodies; `census.json` `summary`. 93 held bodies with address arguments are counted only.)

Of the 470 registers that need a census:
- 200 belong to bodies whose callers are unknown: screen (ii) leaves them unconstrained. These are HCI and LLCP
  handler tables, addresses taken outside the funcs tables, ESP-IDF-named bodies, and bodies with no call site.
  HCI command parameters are host bytes through `esp_vhci_host_send_packet`, so any value is in domain
  (BT domain ruling 2026-12-21).
- 233 have a call site that passes something other than a known address: a pass-through of the caller's own
  argument, or a loaded or returned pointer (for example a ke message, an LLCP PDU or an rx descriptor).
  Those objects are not censused here.
- 37 have every call site passing a known object. These go to step 2.

## Step 2: the objects behind the 37 (`btptr.py frames`, `btptr_build.py`)

| Object at every site | Registers |
|---|---:|
| a caller stack object | 23 |
| a ROM-bound DRAM object (`ke_env`, `sch_arb_env`, `h4tl_env`, ...) | 10 |
| a mix with an object that is neither (flash-local `.bss`, a constant table, a function address) | 4 |

**Caller stack objects.** The same engine runs on each caller (flash `libbtdm_app.a`, ROM rev3 and rev101) in
caller mode. It models the frame byte by byte: a constant byte, a byte of a stored word with its tags, or unknown.
It never guesses:
- **Calls.** Any call forgets the whole frame. A callee may write the object it receives and anything above
  it, and its incoming stack-argument words. The census does not bound how many of those a callee reads (14
  flash functions touch their incoming stack area), so a byte is exact only if every path stores it after the
  last call before the analysed one.
- **Stores.**
  - A store through an unknown-offset stack address forgets the frame.
  - So does a store through any non-stack base once a stack address has escaped.
  - A sub-word store of a non-constant makes its bytes unknown.
- **Joins.** A join keeps a byte only where both paths know it. Its value set is the union.
- **Uninitialised slots.** A slot never written is unknown, i.e. unconstrained fill (ruling 2026-12-22).

A byte is screened only if it is exact at every call site, and the body loads it at an exact offset. Its set is
the union over sites. Of the 23 stack registers, two keep such bytes:

| Body | Register | Sites | Byte | Values |
|---|---|---:|---:|---|
| `r_lld_test_start` | a0 | 4 (the LE receiver/transmitter test command handlers) | +0 | {0, 1} (receive, transmit) |
| `r_sch_prog_push` | a0 | 24 (the `*_evt_start_cbk` callers, flash and ROM rev3/rev101) | +21 | {0} |

Spot check (disassembly, not committed): `r_lld_test_evt_start_cbk` stores `zero` at the object's +21 with no
call before its `r_sch_prog_push` slot call, and `f_hci_le_rx_test_cmd_handler` stores `zero` at +0 directly
before its call.

A third candidate is not screened: `r_llc_llcp_send_eco` a1+0, the LLCP opcode, which every one of its 72 sites
sets to that PDU's constant (0..24). The "any call forgets" rule drops it, because some PDU builders call
something between the opcode store and the send. Without a bound on callees' stack-argument reads, it stays
debt.

**ROM-bound DRAM objects.** These are screen (iii)'s objects. Their fields come from screen (iii)'s writer census
(`../screen-2/btscreen2_build.global_writers`, now over the extra fields these bodies load through their
argument), with the escape refinement below. All 10 registers' fields stay unconstrained:
- the co_list heads (`r_co_list_*`), the kernel queues (`r_ke_queue_*`) and `ke_msg_find_by_id`'s `ke_env` field
  hold heap pointers;
- `r_h4tl_rx_*_hdr_extract` read the H4 receive header that the transport's read callback fills;
- `r_rwip_lpcycles_2_hus` a1 is a remainder accumulator, written through the pointer.

**Other objects.** `ble_cmd_handler_register` a1 gets a handler function's address. `r_ke_task_create` a1 gets a
task descriptor, which is sometimes a flash-local or constant table. Both bodies only store the pointer
(escape), so nothing is loaded.

## Escape refinement of ROM-bound objects (screen (iii))

Screen (iii) leaves a field unconstrained once its object's address escapes. 171 fields are unconstrained for
that reason. For each of them, the census was re-run with escape poison off (every other rule kept):
- 60 fields, in 10 objects, would be exact without the escapes;
- the rest have a non-constant or misaligned direct store, or an indexed store, so refinement cannot help.

An escape is harmless only if it is an address pass to a callee, and every copy of the callee that can run there
(the flash body, and the ROM rev3/rev101 copy where a C3 ROM script binds the name; slot calls resolved through
the funcs-table slot map, as in bt-slots) does none of these with that register (`btptr.py` body mode, flash and
ROM):
- stores through it;
- passes it on;
- stores it to memory;
- loses it on the stack;
- returns it.

An address that is stored, returned or sits in a ROM or flash data word is not refined. Neither is a pass into an
opaque, indexed or unresolved call.

**Result: 0 of 10 objects refined** (`census.json` `refinement`, with each blocker):
- `sch_arb_env`, `sch_alarm_env`, `sch_plan_env`, `ecc_env` and `aes_env` are passed to `r_co_list_*`, which
  store through them;
- `rwip_env` is passed to `r_rwip_lpcycles_2_hus`, which stores through it, and to an opaque call;
- `rwip_rf` is passed to an opaque call;
- `g_rw_controller_task_handle` is passed to the OS adapter's task-create slot;
- `sdk_cfg_priv_opts` is returned and sits in a ROM data word;
- `hci_cmd_desc_tab_vs_esp` is stored.

The tool is one level: a callee that passes the pointer on counts as harmful. bt-slots' `btrw.py` transitive
summaries would only help where every blocker is a pass-on. Here each object has a direct store-through or an
opaque call, so no condition becomes decidable that way either. Screen (iii)'s table is unchanged.

## Step 3: the screen

- **Table.** `oracle/rv32/btdm_ptr_fields.json` is written by `btptr_build.py publish`. It has the two rows
  above. Held bodies are not listed; none of them has an exact byte.
- **Conditions** (`targets.btdm_ptr_rows`, `targets.cases`). Every case of a screened body carries a
  label_realize `ptrfield` condition per screened register, with the case's pointer as base, and so does every
  twin. The realization is libphy's: on the retail run only, a load by the body of an out-of-set byte that still
  holds its entry value, whose value the body uses.
- **Twins.** A case whose own arena bytes are out of set gets one in-domain twin, deduplicated, with those bytes
  set to the smallest in-set value. Twins come after every other case, so case digests and domain_overrides
  indices do not move.
- **Verifier.** `verify.py` adds arena and stack read and write hooks (`_cond_read_abs`/`_cond_write_abs`) to
  the BT realizer for bodies with a row. Receipts of every libbtdm_app body hash `btdm_ptr_fields.json`.
- **Supporting edits.**
  - `btscreen2_build.global_writers` gains `escapes=False` and `extra_need`, which are used only by the
    refinement. Its default output is unchanged.
  - `../screen-2/compare.py` counts pointer-field labels as their own kind.

## Controls

| Control | Where | Result |
|---|---|---|
| Synthetic engine controls (21) | `btptr.py selftest` (tier 1 via `tools/test_bt_ptr_fields.py`) | body mode: load, spill across a call, sub-word overwrite (control), lost spill, out-parameter / stub-only / both / escape, indexed load, A-MASK; caller mode: stored constant, a callee given the object (control), a lower stack address, an intervening call forgets / a store after the last call is kept, escaped frame, two-path join {1, 2}, an unwritten path (control), non-constant store, indexed stack store |
| Table | `tools/test_bt_ptr_fields.py` | the tracked table is what publish derives from `census.json`; no row on a free register; a free register's exact bytes are dropped (control); classification rules |
| Realization | same | r_llc_llcp_send_eco's shape: out-of-set opcode loaded and used is realized; in set, stored first, unused: not; widened set admits it (control) |
| Screen (unicorn, or uv) | same | an out-of-set `r_lld_test_start` case carries the condition and gets one twin with byte 0 = 0 (other bytes kept); an in-set case gets none; with the row removed nothing is attached (control) |
| Retail spot checks | build host, disassembly | the two rows' stores and the absence of an intervening call (above) |
| In the regrade | `regrade.json` | 15 cases labelled `… a0+N = 0x.. read` in the two screened bodies (none elsewhere); 1,513 other bodies unchanged in outcome and branch coverage; the same 35 failures before and after |

## Regrade (`regrade.json`)

**Method.** `tools/regress.py --archive libbtdm_app.a`, all 1,515 bodies, on a build host:
- nice, `ulimit -v` 40 GB, `oom_score_adj` 1000;
- `git archive` trees of be9fcff7 (claude/bt-screen2, before) and ba822e94 (after);
- the same regenerated `btdm_cases` pools as screen-2.

`../screen-2/compare.py` (now with a `ptr` label kind) gives the table.

**Results.**
- Before: 1,480 pass, 35 fail. After: the same 1,480 and 35. The failures are the same bodies, all
  infrastructure failures already recorded.
- Only two bodies change:

| Key | Before | After | New labels |
|---|---|---|---:|
| `r_lld_test_start` | 41 cases, 17/21 partial | 49 cases (2 labelled, 8 twins), 15/21 partial | 2 (a0+0 = 0x2) |
| `r_sch_prog_push` | 18 cases, 7/10 partial | 31 cases (13 labelled, 13 twins), 7/10 partial | 13 (a0+21 = 0x1..) |

For `r_lld_test_start`, the cases with a first byte of 2 were the only witnesses of one arm each at sites 0x342 and
0x69e. Every real caller stores 0 or 1 there. The twins hold 0 and so cannot reach those arms, and the arms have
no in-domain witness. They now count as one-way: no real caller of the default build can reach them through this
field.

**Ruling (1) applied (2026-12-22).** The coordinator ruled that store-only plus stub-pass with no load is free.
The census already classified the 32 registers that way and never screened them, so no table row, case or
grade changes, and nothing is regraded.

**Proof (approved).** `PROOF-r_lld_test_start-0x342-0x69e.md` argues, from the census, that the two newly
one-way sites are infeasible in domain (ruling (4)). Review 79 (`REVIEW-79.md`) approved both, and they are in
`tools/infeasible_sites.json`. `ledger_sync` changes nothing: with 15 sites two-way and 2 proven, 17 of 21 are
settled, so the entry stays partial.

**Ledger.** `tools/ledger_sync.py --without-evidence --apply` on the report restricted to the two changed keys
changes one entry: `r_lld_test_start` `branch_coverage` 17/21 → 15/21 (partial, unchanged), with a dated note
naming this audit. No strength or coverage changes, and no merge exception is needed.

**Held bodies.** None has an exact row, so the screen attaches nothing to them. All 174 held keys grade identically
before and after (`held_changed` 0), and no held strength hold is added.

## Debt left

- **Unknown callers.** 200 registers in bodies that screen (ii) leaves unconstrained.
- **Non-address sites.** 233 registers have a call site that passes a pass-through, loaded or returned pointer.
  The ke message, LLCP PDU and rx-descriptor objects that ROM builds are heap points-to debt.
- **Intervening calls.** The "any call forgets the frame" rule is conservative. A callee stack-argument bound
  (an arity census of the callees at these sites) would recover `r_llc_llcp_send_eco` a1+0, and probably more.
- **Unknown-offset loads.** Loads at an unknown offset into a censused object only check the bytes that have a
  row.
- **Analysis budget.** One ROM rev101 function exceeded the per-function step budget. It fails closed (every
  register counted as lost), and matters only to the refinement.
- **Escape refinement** is one level: pass-ons are harmful. The ten candidates are blocked by direct writers, so
  this does not change the result here.

## Reproduce

```sh
source ~/esp/esp-idf/export.sh
D=evidence/c3-snowball-08/libbtdm_app/ptrscreen; A=$IDF_PATH/components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a
R=~/.espressif/tools/esp-rom-elfs/20260528   # rev3 19ac22e0…, rev101 9495e145…
python3 -B $D/btptr.py selftest
nice python3 -I $D/btptr.py uses $A RUN/uses.json                                         # ~1 min
for r in 3 101; do nice python3 -I $D/btptr.py uses-rom $R/esp32c3_rev${r}_rom.elf RUN/uses-rom-rev$r.json; done   # ~5 min
# FULL: screen-2's btdm_caller_args_full.json (names held bodies: local/embargo); GRADED: the graded libbtdm_app keys
python3 -B $D/btptr_build.py sites FULL GRADED RUN/uses.json RUN/sites.json
nice python3 -I $D/btptr.py frames $A $R/esp32c3_rev3_rom.elf $R/esp32c3_rev101_rom.elf RUN/sites.json RUN/frames.json
python3 -B $D/btptr_build.py build RUN SCREEN2_RUN FULL GRADED local/embargo/ptr-full.json   # SCREEN2_RUN: btscreen2.py scans
BTSLOTS_HELD=<held list> BTSCREEN2_HELD_KEYS=<held keys> python3 -B $D/btptr_build.py publish local/embargo/ptr-full.json oracle/rv32 $D
python3 -B tools/test_bt_ptr_fields.py
```

The run files (`RUN/`) name held functions, so they stay on the build host.

## Files

| File | What |
|---|---|
| `btptr.py`, `btptr_selftest.py` | the engine (body mode, caller mode, ROM uses) and its synthetic controls |
| `btptr_build.py` | classification, object census, escape refinement, publish |
| `PROOF-r_lld_test_start-0x342-0x69e.md`, `REVIEW-79.md` | infeasibility proof for the two sites, and its review |
| `census.json` | per non-held body: each address register's class, body loads, census verdict, objects, exact bytes; refinement records; summary |
| `regrade.json` | before/after of the libbtdm_app regrade |
| `oracle/rv32/btdm_ptr_fields.json` | screen table |
| `oracle/rv32/targets.py`, `verify.py` | conditions, twins, realization hooks |
| `tools/test_bt_ptr_fields.py` | controls |
