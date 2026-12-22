<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libphy pointer-field screen (2026-12-22)

This closes the "pointer arguments" debt of `../phy-argscreen/README.md`. Screen (ii) admitted any
address with any contents for the 66 address registers (29 bodies) that `ptr_fields.json` marks "needs
field screen". This change takes a census of what lies behind those pointers on entry, screens the bytes
the census fixes, and regrades libphy.

**Result in one line.** All phy_param and chip7_phy_init_ctrl fields the bodies read through a pointer
are unconstrained: their writers include the init-data and calibration loaders and other non-constant
stores. Of the caller-frame objects, one is fixed: `wr_rf_freq_mem` a1 +8..+11 is always 0. That row
is screened. 38 of the body's 40 cases are labelled on their retail runs, and 38 in-domain twins keep its
single branch site two-way. No ledger change.

## Step 1: writer census with values (`phyparam_fields.py` → `fields-rev3.json`, `fields-rev101.json`)

The census reuses the reviewed callee-summary analysis (`../libphy/desk/phyparam_summaries.py`; review
64, `PROOF-phyparam-summaries.md`): the same objects (libphy.a + libbtbb.a), the same ROM listing and
linker scripts per revision, and the same premises. It adds one thing: each store row also records the
value it stores.
- **Which writers are covered.** Every store whose address is phy_param + k, through any channel the
  proof enumerates:
  - `.LANCHORn`/addend-resolved `%lo` seeds;
  - registers, stack spills, returns and calls carrying the pointer;
  - the PHY function table;
  - the ROM `phy_param_rom` channel.
  Ranges are exact, a lower bound (P + non-negative index: every byte at or above it, any byte lane),
  or unknown (every byte). `memcpy`/`memset` with P as destination are covered by the tool's hand
  summaries. Copied bytes are unconstrained; a memset fill is used when it is a constant.
- **Values.** A value is exact only when every abstract atom of the stored register is a constant
  (`li`, `zero`, constant `lui`/`addi` chains). A load, arithmetic on a load, a callee result or an
  argument makes it unconstrained. So the PHY init-data loader (`register_chipv7_phy_init_param`) and
  the calibration restore (`rf_cal_data_recovery`'s memcpy) make their fields unconstrained, as the
  PHY-namespace ruling (2026-12-18) requires.
- **Start values.** phy_param uses its `.data` bytes in phy_init.o (no relocations). chip7_phy_init_ctrl
  is `.bss`, so it starts at zero.
- **Escape rows.** Any retain, open, stack, recursion or indirect-jump row would make every byte
  unconstrained. There are none for either object in either revision.
- **Reviewed rows.** The `phyparam_reviewed.json` rows whose bodies or arms are out of domain are left
  out (`chan14_mic_enable`, `phy_11p_set`, `phy_set_rate`, `phy_set_rate_xiaomi`,
  `phy_rfcal_data_sub+0x68`). `txcal_gain_check`'s rows keep their hand range (bytes 14..145), and
  `rfcal_pwrctrl`'s keep theirs (bytes >= 370, PROOF §3).
- **chip7_phy_init_ctrl.** It is tracked by the same analysis with that object as the seed
  (`phyparam_summaries.OBJ`; the default stays phy_param, and the rev3 output is byte-identical). The
  `phy_param_rom` channel is switched off for it.
- **The ROM-bound bodies.** The summaries analyse the RAM body and the ROM body of every name a C3 ROM
  script binds (eco3), so the census covers the ROM-override image's callers and stock ROM alike
  (rulings 2026-12-18 and 2026-12-22).

**Result (rev3 and rev101 identical in every exact set; only writer names differ):**

| object | bytes | exact | unconstrained |
|---|---:|---:|---:|
| phy_param | 844 | 75 (0..13, and scattered bytes in 153..239) | 769 |
| chip7_phy_init_ctrl | 42 | 0 | 42 (`register_chipv7_phy_init_param` stores init data: from 0, 14 and 28) |

All 27 phy_param fields the bodies point at (offsets 226..776) are among the unconstrained bytes.
For example:
- `register_chipv7_phy_init_param` stores init data at 244 and above;
- `rf_cal_data_recovery` memcpys calibration data at 288 and above;
- `rc_cal` stores at 359 and above, and `rfcal_txcap` at 344 and above;
- `correct_rfpll_offset` stores its own result at 226.

The per-byte table, with the writers that make each byte open, is in `fields-rev*.json` ("objects").

## Step 1b: what the bodies read through the pointer (`body_loads`)

The same analysis, run on each body with the register seeded as pointer + 0. It records the body's own
loads through it, including those through stack spills, as offset (exact, `ge N`, or unknown) and width.
25 of the 66 registers have no load at all: the body only passes them to callees, which are fixture stubs.
For these the screen has nothing to check (`FIELDS.md`).

**Census label finding (no screen effect).** `phy_caller_args.json` labels a pointer by its relocation
alone, and drops a later `addi`. The census resolves the address at the call:
- `ram1_phy_wakeup_init`+212 passes phy_param+426 to `rom_bt_tx_dig_gain`, though the label says
  `.LANCHOR1`;
- `bb_init` passes +292 to `txdc_cal_init`;
- `tx_cap_init`'s loop passes 344..377 to `rfcal_txcap`, though the label says only +0x158.

`.LANCHOR1` is phy_init.o's `.data.phy_param`, at phy_param + 0. Screen (ii) uses only "addr", so
nothing there changes.

## Step 2: caller stack slots (`stack_slots`)

For every call site that passes a caller-frame address to a body that loads through it, the analysis
recovers the caller's frame at the call. It uses the summaries' stack-slot model, where word stores keep
their constants, plus three widening rules:
- a byte or halfword store makes the words it overlaps unknown;
- a store through an unknown address makes the whole frame unknown;
- a call that receives a stack address makes every slot at or above that address unknown afterwards.

A byte is exact only if every path stores a constant word there before the call. A slot never written
counts as an uninitialised out-buffer, which is unconstrained fill (ruling 2026-12-22). Pass-through
sites, where the caller forwards its own incoming pointer, are recorded as unconstrained: the
intermediate body's stores and callees are not followed.

Only `wr_rf_freq_mem` a1 comes out exact. Both of its callers, `write_freq_mem_all`+0x66 and
`get_rf_freq_init`+0x180, build a three-word array: {g_phyFuns+164 result, g_phyFuns+164 result, 0},
with `sw zero` at +8. The body reads the three words. Every other stack object is filled by a callee
before the call, is non-constant, or is uninitialised.

## Step 3: the screen

**Table.** `oracle/rv32/phy_ptr_fields.json` is written by `phyparam_fields.py --table`. Its rows are the
(body, register) pairs with at least one exact byte: the union over all objects the call sites pass,
where an offset is fixed only when every object fixes it. A register that the out-parameter ruling frees
is never screened, whatever the census says (`screen_table`).

**Conditions.** A new label_realize condition, kind `ptrfield`, with:
- `base`: the case's pointer value, so arena or stack;
- `span`: the object's extent;
- `offsets`: the in-set byte values per offset.

It is realized on the retail run only when all of these hold:
- the body loads a byte that still holds its entry value;
- that value is out of set;
- the body uses the loaded register (the review 47 R-A/R-B use rule; every callee counts as reading
  a0..a7).

A byte stored to is no longer checked. Neither is the whole object once an address in [base,
base + span) goes to a callee (a call or tail call argument) or is stored to memory: later loads then see
callee output, not the caller's entry value.

**Verifier.** `verify.py` installs the realization for wave43/44 bodies that have a row
(`_install_phy_realize`). It adds read and write hooks over the arena and the stack, and the step hook
over the body. Receipts of every wave43/44 body hash `phy_ptr_fields.json` and `label_realize.py`.

**Bug found and fixed by the regrade.** A case carrying conditions outside the image-load families had
no branch-edge snapshot, so `evaluate` crashed with `UnboundLocalError`. Every libmesh realization family
is an image-load family, so this was latent until now.

**Twins.** `targets._phy_stub_domain`:
- attaches the conditions to every case of a screened body, and to every twin screen (ii) adds;
- gives a case whose own arena bytes are out of set an in-domain twin, with those bytes set to the
  smallest in-set value and the other bytes kept (`domain_twin`).

### Controls (`tools/test_phy_ptr_fields.py`)

- **Census** (assembled objects; needs `riscv32-esp-elf-as`):
  - a writer storing 5 puts 5 in byte 200's set;
  - a mutated second writer storing 9 widens the set to {0, 5, 9};
  - a writer storing a loaded value makes the byte unconstrained, naming the writer.
- **Table** (stdlib):
  - the tracked table equals `screen_table()` of the committed rev3 and rev101 censuses;
  - no row names a free (out-parameter-only) register;
  - a census row for `get_iq_value` a0 (free) with exact bytes is dropped, but would be kept without
    the ruling (control).
- **Realization** (stdlib, `wr_rf_freq_mem`'s `lw a7,8(a1)`; `sw a7,328(a5)`):
  - an out-of-set byte is realized, naming `a1+8`;
  - an in-set byte is not;
  - a byte stored to first is not checked;
  - an object handed to a callee first is not checked;
  - a loaded value the body never uses is not realized;
  - a widened set admits the byte (control).
- **Screen** (unicorn, or `uv` with pinned unicorn):
  - an out-of-set case carries the condition and gets one twin with +8..+11 zeroed;
  - an in-set case carries the condition with no twin;
  - with the row removed, no condition is attached (control);
  - `get_iq_value` (out-parameter only) gets none.
- **In the regrade itself:** 38 cases are labelled `wr_rf_freq_mem a1+8 = 0x.. read`, and none of the
  38 twins realizes a condition.
- **Unchanged tool:** `../libphy/desk/check_summaries.sh` passes. `phyparam_summaries.py` rev3 output is
  identical to the committed `phyparam-summaries-rev3.out.txt`.

## Regrade (`regrade.json`)

**Method.** `tools/regress.py --keys` with the 293 libphy keys and `--case-edges`, on a build host (nice 15,
`ulimit -v` 12 GB, `oom_score_adj` 1000). It ran on `git archive` trees of `eeae8514` (claude/phy-argscreen,
before) and `e084a321` (after), with the same 15 regenerated libphy pools and audit A-1222 generated
tables as phy-argscreen.

**Results.**
- All 293 bodies pass in both trees.
- Only one body changes:

| key | before | after |
|---|---|---|
| wr_rf_freq_mem | 40 cases, 1/1 strong | 78 cases (38 labelled, 38 twins), 1/1 strong |

**Receipts and ledger.**
- `tools/grade_reproduce.py --commit e084a321 --date 2026-12-22 --write` re-records all 293 receipts (at e084a321, the last commit touching oracle files):
  - 293 reproduced, none lowered;
  - the oracle-file hash changes for all 293, because the receipts now hash the table and
    `label_realize.py`;
  - only wr_rf_freq_mem's case count changes.
- `tools/ledger_sync.py --without-evidence` then has nothing to apply: no ledger entry changes.
- **Rebase (2026-12-22).** The branch was rebased onto main e0f9aa37 (which carries audit A-1222's
  fixes) as one commit, 6226f1d2; e084a321 is not in its history. The libphy regrade on the rebased tree is
  identical, the 293 receipts are re-recorded at 6226f1d2, and `ledger_sync` again has nothing to apply.

## Debt left

- **Pass-through stack objects** (e.g. `pbus_rx_dco_cal_1step_new` a3/a4 via `set_rx_gain_cal_dc`,
  `rx_chan_dc_sort` a1, `set_rx_gain_cal_dc` a3, `phy_rfcal_data_check_value` a1). The outer caller's
  frame is not followed through the intermediate body; it is recorded as unconstrained.
- **Fields with no body load.** These are not checked, because in the fixture they reach only stubs.
  Their consequences are the stub results, which screen (i) covers.
- **Unknown-offset loads into a stack object** (e.g. `freq_i2c_write_set`, `gen_rx_gain_table` a0) are
  left unconstrained.

## Files

| File | What |
|---|---|
| `phyparam_fields.py` | census (steps 1, 1b, 2), merged screen rows, `--table` |
| `fields-rev3.json`, `fields-rev101.json` | census output per ROM revision (byte tables as runs, writers, body loads, stack slots, screen rows) |
| `fieldtable.py`, `FIELDS.md` | the per-register table |
| `regrade.json` | before/after for the 293 keys |
| `oracle/rv32/phy_ptr_fields.json` | screen table |
| `oracle/rv32/label_realize.py`, `verify.py`, `targets.py` | `ptrfield` conditions, phy realization, twins |
| `tools/test_phy_ptr_fields.py` | controls |

## Regenerate

```sh
source ~/esp/esp-idf/export.sh
L=$IDF_PATH/components; R=~/.espressif/tools/esp-rom-elfs/20260528; LD=$L/esp_rom/esp32c3/ld
# ROM listings are not committed: riscv32-esp-elf-objdump -d $R/esp32c3_revN_rom.elf > revN.dis
D=evidence/c3-snowball-08/phy-ptrscreen
python3 -I $D/phyparam_fields.py --rev N --rom-dis revN.dis --rom-elf $R/esp32c3_revN_rom.elf \
  --ld $LD/esp32c3.rom.ld --ld $LD/esp32c3.rom.eco3.ld --ld $LD/esp32c3.rom.api.ld --ld $LD/esp32c3.rom.libgcc.ld \
  --json $D/fields-revN.json --table oracle/rv32/phy_ptr_fields.json \
  $L/esp_phy/lib/esp32c3/libphy.a $L/esp_phy/lib/esp32c3/libbtbb.a      # ~35 s per revision
python3 -I $D/fieldtable.py > $D/FIELDS.md
```
