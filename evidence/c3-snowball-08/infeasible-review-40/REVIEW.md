<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Independent review 40: libmesh logging-guard sites (logguards-2)

Reviewer: Claude subagent (reviewer-40), 2026-12-19. Archive: `libmesh.a` sha256 `5158635a…2c70`,
checked against `analysis/c3-radio-archives.sha256` together with the other 16 pinned archives (all OK).
The sealed `out/` directory was not read. Per-site verdicts were written to
`verdicts-before-proofs.txt` before `PROOF-logguards-2.md` was opened.

## Result

| | count |
|---|---|
| sites listed | 146 |
| APPROVE class A | 68 |
| APPROVE class B | 68 |
| REJECT | 10 |

`approved-sites.txt` lists each approved site with its class, tested register and full provenance chain.
`rejected-sites.txt` gives the reason for each rejection.

### Rejected sites

| function | offset | reason |
|---|---|---|
| esp_mesh_ie_update_rssi | 0x78 | not a NULL test: `beq a4,a5` with a5 = -120 (RSSI compare) |
| esp_mesh_send | 0x2c6 | `beqz s5`: s5 = a4 at entry (`mv s5,a4` @0x9a), the caller's `opt_count` argument |
| esp_mesh_send_block_start | 0x104 | not a NULL test: `bne a3,a4`, a4 = 0x400d (error-code compare) |
| mesh_nwk_check_conflict_roots | 0x132 | not a NULL test: `bne a4,a5` compares two stack bytes |
| mesh_nwk_duty_process_remaining | 0x102 | not a NULL test: `bgtz a1` on the `__moddi3` result |
| mesh_nwk_process_yield_roots_monitor | 0x194 | `beqz a0` tests the result of `memcmp` (call @0x18c) |
| mesh_recv | 0x194 | `bnez a5` tests a flag bit: a5 = (lw 40(a0)) & 4 |
| mesh_recv | 0x24a | not a NULL test: `bltu a5,a2` length compare |
| mesh_send_process_topo | 0x4a | `beqz a5` tests `g_mesh_topology` (lw @0x44), not a log pointer |
| mesh_update_route_table | 0x2b4 | not a NULL test: `bgeu s3,a5` is the `g_log_level > 2` guard |

The six sites with an empty `test` field in the blind JSON are six of these ten. For the other 140
sites the `test` string matches the instruction at the given offset.

## Method

1. **Two independent site classifiers.**
   - Bundled `rd.py` (review 05): reaching definitions over def-use chains. Its `tmatch` line
     crashes on empty `test` strings, so the run used a copy with that unused line neutralised
     (`tools/rd.py`).
   - Reviewer-written `tools/osiflow.py`: abstract value flow, not def-use chains. It tracks the
     tokens `HI(sym)`, `P(sym,k)` (an address of the symbol), `A+k` and `B` (a word loaded from
     `A+332`). It resolves anchor and section-symbol aliases from `readelf -s` and ignores the
     encoded immediate when a LO12 relocation is present. Indirect jumps go only to jump-table
     labels (R_RISCV_32 against `.L` labels), so a `jr` with no jump table is a tail call. Every
     non-`.L` symbol is an entry point.

   The two tools agree on all 146 sites: 68 A, 68 B, 6 not zero tests, and 4 with other values.
   `tools/chain.py` prints each approved site's full definition chain. Every chain has exactly one
   reaching definition per step:
   - class A: `lw rX,0(base)` with `R_RISCV_LO12_I g_osi_funcs_p`, where base comes from a `lui`
     with `R_RISCV_HI20 g_osi_funcs_p`;
   - class B: `lw rY,332(rX)`, where rX is such an A load.

   In every case the A or B load sits at most 10 bytes before the test, with no call in between.

   Checked by hand with `objdump -dr --disassemble=`: all 10 rejects, and these approved sites:
   - esp_mesh_send 0x4d0 and 0x5bc/0x5c4, including every definition of s2 in the body;
   - xon_task_main 0x164/0x16c;
   - mesh_find_root_competitor 0x38/0x3e;
   - esp_mesh_remove_nonassociated_children 0x34/0x3a/0xa0;
   - esp_mesh_delivery_toDS 0x1da;
   - mesh_tx_task_main 0x270/0x9e2/0x9ec;
   - mesh_xon_task_main 0x23e/0x246;
   - mesh_ps_control_timeout_process 0x1c8/0x1ce, where my first tool draft wrongly treated
     `jr a5` as a jump-table jump; it is an indirect tail call into `_log_write`.

   No class B register is carried a long way: every tested B register is the immediate result of
   the `+332` load.
2. **Writers of `g_osi_funcs_p`.**
   - Every relocation against it in all 17 pinned archives, by name; the ROM script defines it, so
     no archive can hold an alias. There are 1388 `HI20` on `lui`, 2770 `LO12_I` on `lw`, and one
     `LO12_S` on `sw`. No `addi`/LO12 address is formed and no data relocation exists, so the
     address never escapes. The one store is `wifi_osi_funcs_register` +0x60 (`libnet80211.a`
     `ieee80211_api.o`). It stores only when `g_osi_funcs_p == 0`, the argument is non-NULL,
     `_version == 9` and `_magic == 0xdeadbeaf` (word at +476), so the pointer is written once,
     non-NULL, and never cleared. Its only caller is `esp_wifi_init_internal`.
   - ROM: the esp-rom-elfs C3 rev0, rev3 and rev101 images. Grep for `-1708(` and `addi …,-1708`,
     plus a constant-propagation scan of every load and store address (`tools/romconst.py`): 72, 73
     and 81 loads of 0x3fcdf954, and no stores or address formation. The only raw word 0x3fcdf954 in
     each ELF lies in `.symtab`.
   - ESP-IDF source outside `.a` files: only the ROM `.ld` scripts mention `g_osi_funcs_p`.
3. **Writers of slot +332.** `osiflow.py writers` ran over every store in every code section of all
   17 archives.
   - No store goes through `A+k` with k+offset in [329,336). No `A`/`P` value is ever stored to
     memory.
   - All 20 stores with a literal offset of 332 have unrelated bases:
     - 15 are stack frames (`sp`);
     - `phy_get_romfunc_addr` +0xf6 stores into the phy ROM function table;
     - `ieee80211_ht_attach` (three stores) and `ieee80211_ht_deattach` (one) store into the ic/HT struct.
   - No call passes `A` in a0. Calls where a3, a4 or a5 still hold `A` are leftover temporaries,
     such as memcpy, memset, mesh_free or log callbacks, and none of those callees has a store
     through an `A` base.
   - `_log_write` is at offset 332. This was compiled against the v6.1.1 header with
     `CONFIG_IDF_TARGET_ESP32C3`; `_magic` is at 476 and `_log_writev` at 336, consistent with the
     register function.
4. **ESP-IDF source.**
   - `esp32c3/esp_adapter.c:581` defines `g_wifi_osi_funcs` (not const). Line 665 sets
     `._log_write = esp_log_write_wrapper` with no preprocessor guard, and the wrapper is a static
     function.
   - No component assigns a field of it. `nan_app.c` only reads it. `esp_wpa_main.c` holds a
     `const` pointer to it.
   - `WIFI_INIT_CONFIG_DEFAULT` sets `.osi_funcs = &g_wifi_osi_funcs`.
5. **Pre-init reachability.**
   - Only `esp_mesh_send` among the 33 bodies is a public API, and no listed body is referenced
     from ESP-IDF source or any other archive.
   - Every listed `esp_mesh_send` site lies after the mesh-inited check (`bnez a5` @0x24). Its
     pre-init log guard at 0x42/0x48 is not in the list.
   - `esp_mesh_init` fails unless `esp_wifi_get_mode` succeeds, which needs `esp_wifi_init`.

## Controls

- **Planted anchor-only store** (`controls/plant_anchor.S`). A member defines `g_osi_funcs_p` at
  `.LANCHOR0+8`. It reaches the pointer as `lui/addi %lo(.LANCHOR0)` followed by `lw a5,8(a4)`,
  then stores `sw zero,32(a5)` after `addi a5,a5,300`. The store has no symbol name and no
  literal 332.
  - `osiflow.py writers` flags it: `STORE-SLOT(A+300+32)`.
  - A literal-332 grep and a by-name `LO12_S` scan both miss it.
  - Bundled `anchorrefs.py` lists only the `HI20` line as `addr`. It drops the `LO12_I` on
    `addi %lo(.LANCHOR0)`, because its alias filter needs alias plus addend inside the object.
    So that LO12 line is missing even from the hand follow-up list.
  - A second plant, `plant_extern.S`, uses the extern symbol with `addi a4,a5,256` and
    `sw a3,76(a4)`. It is also flagged.
  - Through the anchor, `osiflow.py sites` classifies `ctl_anchor_test` as A and B. `rd.py` would
    not, because it is name-only. That makes no difference here, since no pinned archive defines
    `g_osi_funcs_p`.
- **Mutated approved site** (`controls/mut/`): esp_mesh_send 0x5c4 (B) and 0x5bc (A), binary-patched
  in a copy of `mesh.o`:

  | mutation | osiflow | rd.py |
  |---|---|---|
  | original | B (and A) | B (and A) |
  | M1 `lw s0,336(a5)` (other slot) | OTHER | OTHER |
  | M2 `lw s0,332(a4)` (other base) | OTHER | OTHER |
  | M3 `lw s1,332(a5)` (tested s0 now from another def) | OTHER | OTHER |
  | M4 `lw a5,0(s3)` at 0x5b8 (A load from other base) | OTHER (A and B) | OTHER (A and B) |

## Comparison with PROOF-logguards-2.md

The proof publishes no per-site claim list; that is in the sealed `out/rd-classes.tsv`. It says that
not every listed site is claimed and that the claimed classes come from `rd.py`. My 136 approvals
match `rd.py`'s A/B output exactly and my 10 rejections match its NOTZEROTEST/OTHER output. If the
claimed set is `rd.py`'s A/B set, I agree with every site. If the author claims any of the 10
rejected sites, I disagree on those.

Points where the proof's argument is weaker than its conclusion. I independently support the
conclusion in each case.

1. "Every other reference is an address computation or a load". `anchorrefs.py` itself says each
   `addr` (HI20) line must be followed. The proof does not say the 1388 `lui` lines were followed. I
   closed this by showing that every `LO12` partner is an `lw`, apart from the one `sw`, and that no
   `addi`/LO12 or data relocation exists.
2. Writers of +332 in the archives: the proof argues only from the ESP-IDF source ("the retail
   archives reach the table only through `g_osi_funcs_p`") and shows no store scan through the
   loaded pointer. My value-flow scan over all 17 archives finds no store through `A+k` at 332 and
   no escape of `A` to memory.
3. ROM writers: the proof relies on the ROM script defining the symbol and does not examine ROM
   code. I scanned the C3 rev0, rev3 and rev101 ROM ELFs: loads only.
4. Unstated assumption: both tools assume that callees preserve s0–s11 (psABI). For 90 of the 136
   approved sites, the `%hi(g_osi_funcs_p)` base sits in a callee-saved register across calls,
   including indirect calls through the OSI table into ESP-IDF code. With `RD_NO_PSABI=1`, only 46
   sites stay A/B. This is standard compiled-code ABI compliance, but the proof should state it.
5. `anchorrefs.py` limitation, irrelevant here but relevant to future reviews: as shown by the
   control, it drops a `LO12` against an alias when the symbol is reached by a later memory offset
   rather than by the relocation addend.
6. Domain: the proof's sentence ("every esp_wifi_init() since the last chip reset passed the
   default, unmodified adapter …; call entered after that return") correctly excludes:
   - a custom `wifi_init_config_t.osi_funcs`, which is a public-API field, though its type is
     opaque outside `esp_private`;
   - pre-init calls.

   The one-shot, never-cleared registration I found supports this sentence.

No peer-reachable memory-safety issue was found during this review.

## Files

- `verdicts-before-proofs.txt`, `approved-sites.txt`, `rejected-sites.txt`
- `rd-out.tsv`, `rd-out-nopsabi.tsv` (bundled `rd.py`), `my-out.tsv` (`osiflow.py`), `chains.txt`
- `writers.txt` (store and escape scan, 17 archives), `anchor-osi.txt` and `anchor-osi.json` (bundled
  `anchorrefs.py`)
- `tools/osiflow.py`, `tools/chain.py`, `tools/romconst.py`, `tools/win.py`, `tools/rd.py`
  (patched copy)
- `controls/plant_anchor.S`, `controls/plant_extern.S`, `controls/mut/*`
- `off/o.c` (offsetof check)
