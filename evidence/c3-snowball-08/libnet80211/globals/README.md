<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211 analysis debt held in globals (n80-globals, 2026-12-21)

This directory takes four debt items whose state is in a global object, not the heap. Heap fields are
the points-to agent's work. Each item below gives its outcome, and there is one tool with its controls.
Nothing here changes the ledger or tools/infeasible_sites.json. The proofs are submitted for
independent review.

| Item | Site(s) | Global state | Outcome |
|---|---|---|---|
| 1 | wifi_hw_start 0x54; wifi_hw_stop 0x50; wifi_rf_phy_enable 0x1c; wifi_rf_phy_disable 0x18 | g_ic+581 / +582 state masks | Writer census run ([CENSUS-g_ic.md](CENSUS-g_ic.md): direct writer set found, residual escapes listed, not yet triaged). These four sites stay **open debt**: there is a protocol lemma for ids 1..3 without mesh, but id 0 connected power-save ordering and the mesh-gated ids are not closed. |
| 2 | ieee80211_update_channel 0xf4 | g_ic+0x1e4, plus s_wifi_nvs channel/country/band fields | **Conditional proof for review** ([PROOF-update-channel-local.md](PROOF-update-channel-local.md)). Every local input is in 1..14. It still depends on points-to lemmas for `vif+322`, `ni+171` and `ni+684` (the 12-21 points-to lanes report no sound heap lemma yet), and on triage of the g_ic residuals against +484 ([census-nvs.txt](census-nvs.txt), [census-gic.txt](census-gic.txt)). |
| — | 4 sites (names not tracked) | — | held (private); see coordinator |

## The tool: globflow.py

[`globflow.py`](globflow.py) is an interprocedural writer census over:
- `objdump -dr` of the 17 pinned C3 archives ([tools/c3-radio-archives.sha256](../../../../tools/c3-radio-archives.sha256));
- `objdump -d` of the rev0, rev3 and rev101 C3 ROM ELFs (esp-rom-elfs 20260528).

How it works:
- **Comment-free.** It never reads objdump's `# <sym>` comments. Flash addresses come from
  relocations. ROM addresses come from constant propagation of `lui`/`addi`. ROM data symbols come
  from the C3 ROM linker scripts.
- **Anchor- and addend-aware.** A relocation against a local alias (`.LANCHORn`, a section symbol)
  resolves in the referencing member to section plus alias value plus addend. A relocation against
  a global symbol resolves to its defining member's section.
- **Interprocedural.**
  - Direct callees get the caller's pointer arguments, and their returned pointers flow back.
    Flash callees are resolved by symbol; ROM-bound names reach the flash body and every ROM
    revision's body.
  - Stores of tracked addresses into known memory become pointer cells. Loads read them back.
    Data relocations seed cells; `g_ic_ptr` is one example.
  - The stack is modelled per function.
- **Integer ranges.** Constants, byte loads, masks, shifts and compare-and-branch refinement bound
  index registers. This turns most `obj + index` accesses into bounded ranges.
- **Jump tables.** A `jr` that is neither a return nor a relocated tail call takes every label of the
  function as a successor. In ROM it takes every instruction of the function.
- **Termination.** Widening applies after 6 joins at a node. If a function misses its fixpoint
  within 300k steps, it is redone without integer ranges and listed as `COARSE`.

What it reports for a target range:
- `STORE`: an exact-offset store;
- `INDEXED`: a store through a range that overlaps or is unbounded;
- `BULK`: memset, memcpy and similar;
- `ESC_EXT`: a pointer passed to code outside the archives and ROMs;
- `ESC_IND`: a pointer present at a function-pointer call;
- `ESC_MEM`: a pointer stored into untracked (heap) memory.

[`report.py`](report.py) groups the escapes. Each escape group needs an argument. Those arguments are
in the CENSUS-*.md files.

## Controls

All controls run on the same listings. Outputs are in [`controls.txt`](controls.txt).

**Anchor positive.** `g_mesh_is_started:0-0` finds exactly the two known writers, both through
ieee80211_mesh_quick.o `.LANCHOR4`:
- `ieee80211_mesh_quick_init` 0x164;
- `ieee80211_mesh_quick_deinit` 0x80.

This is the 12-19 correction case.

**Anchor negative.** With `--no-anchors` (symbol-name resolution only), the same target finds 0
writers. The s_wifi_nvs+4 store below is also lost.

**The missed store (a failed census control).** `s_wifi_nvs:4-7` finds
`wifi_station_set_config_local_2.constprop.0` +0x40 `sw a0,4(s0)`.
- Here `s0` is the return value of `wifi_nvs_get`, which loads `g_wifi_nvs` through
  ieee80211_nvs.o `.LANCHOR5`.
- The earlier census missed it.

**Interprocedural negative.** With `--no-interproc` (calls not followed), the same store is lost,
because the pointer is a callee's return value.

**g_ic known writers.** `g_ic:581-582` finds all eight direct writers named in
strength-ioctl/DEBT-gic-state-masks.md. It also finds the `wifi_init_process` memset of all 760
bytes of g_ic.

**ROM positive (pending).** The ROM copies of `wifi_rf_phy_enable`/`wifi_rf_phy_disable`
(rev0/3/101) store to g_ic+582 through `g_ic_ptr`. The all-archive plus ROM run must report them.
That run had not finished at handover, so this control is not yet shown.

**Scope of the committed census.** census-gic.txt and census-nvs.txt cover libnet80211.a, with the ROM
linker-script names resolved. Every call leaving the archive appears as an ESC_EXT row. The
17-archive plus ROM-body run below did not finish before handover (more than 20 CPU-minutes on a
build host). It is the next step for closing those ESC_EXT rows.

For the s_wifi_nvs fields, the table-driven NVS loader writes through destination pointers that
`wifi_nvs_cfg_item_init` stores into its item table. The census reports that as the ESC_MEM group
(`wifi_nvs_cfg_item_init` 0xae), and the loader's per-item clamps are argued in
PROOF-update-channel-local.md. Some census-nvs rows are withheld as held (private); the file gives
their count.

## Commands

```sh
# listings (not committed: retail disassembly)
mkdir -p lst
while read h p; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $IDF_PATH/$p > lst/$(echo $p | tr / _).s
done < tools/c3-radio-archives.sha256
for r in rev0 rev3 rev101; do riscv32-esp-elf-objdump -d --no-show-raw-insn \
  ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_${r}_rom.elf > lst/rom_$r.s; done
# census (well over 20 minutes per target group)
G=evidence/c3-snowball-08/libnet80211/globals
python3 -B $G/globflow.py --lst lst --idf $IDF_PATH \
  --archives $(awk -v i=$IDF_PATH '{print i"/"$2}' tools/c3-radio-archives.sha256) \
  --rom-elf ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_rev{0,3,101}_rom.elf \
  --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/*.ld \
  --target g_ic:581-582 --target g_ic:584-584 --target g_ic:484-484 --json gic.json
python3 -B $G/report.py gic.json > census-gic.txt
# controls (libnet80211 only is enough for these)
python3 -B $G/globflow.py --lst lst --archives $IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a \
  [--no-anchors | --no-interproc] --target g_mesh_is_started:0-0 --target s_wifi_nvs:4-7
```

## 2026-12-22: globflow.py fixed; the committed censuses re-run (pp-refresh)

globflow.py did not terminate on libpp, and its escape rows depended on the worklist (hash) order:
an untracked value was dropped when joined with a tracked one, so some `ESC_MEM` rows appeared only
in some orders. Target addresses handed out through the caller's frame were not seen at all. The
fixes, an order-independence check (`order_sweep.py`), and the rows each committed census lacked
(`missed_rows.py`) are in [rerun-20261222/README.md](rerun-20261222/README.md). Cite that re-run
instead of census-gic.txt and census-nvs.txt; their missed rows are listed there.
