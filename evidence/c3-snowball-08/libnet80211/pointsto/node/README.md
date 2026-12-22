<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Node (ni) points-to lemma: status (n80-pt-node, 2026-12-21)

**Result: the lemma is not established. No site closes, and no PROOF file is written.** Every
node-field debt site below stays analysis debt. This directory holds the tool work that a later
attempt needs, and the measurements that show what still blocks it.

Archives: `libnet80211.a` sha256 `ce1d11b7…6791290`, plus `libpp.a` (the pinned C3 set). ROM ELFs:
esp-rom-elfs 20260528 `esp32c3_rev3_rom.elf` and `esp32c3_rev101_rom.elf`. A default sdkconfig has
`ESP32C3_REV_MIN_3`, so `esp32c3.rom.ld` and `esp32c3.rom.eco3.ld` bind names, and the image also
runs on rev101 silicon.

## Lemma sought

For each field F in {node+0 (`ni_vap`), node+50 (phy mode), node+171 (channel), node+308 (key
slot)}: every store that can write F of a live node object (a `_wifi_zalloc(1008)` from
`wifi_create_sta`, `wifi_create_softap` or `cnx_node_alloc`) is one of a listed set, counting
interior pointers, block copies, ROM code and other archives.

## What the analysis gives today

`ptsto.py` (field-sensitive, interior-pointer aware) was run with the stage 2 tool over
libnet80211 + libpp (run D below, flash only; 19 passes to the fixpoint).

- **Writers at a known node offset** are exactly the expected ones:
  - node+0: `cnx_node_alloc`+0x11a, `wifi_create_sta`+0xbe and `wifi_create_softap`+0xb2;
  - node+308: `cnx_node_alloc`+0xb8;
  - block writes: the MAC `memcpy` at node+4 in `wifi_create_sta`+0xa6 and `wifi_create_softap`+0xa4.
- **Positive control.** `cnx_bss_init`+0x50 (`sw s1,0(s0)`, the first `ni_vap` store; see
  ~/scratch/node-vap-verify/RESULT.md) is reported. It appears at an *unknown* offset, because
  `cnx_bss_init` is a global function: its parameters are X | ESC.
- **Blocker.** ESC, the set of tracked objects that reached memory the model does not track,
  holds `node` and `vap` from pass 1. After that, every load the model cannot attribute may return
  a node at an unknown offset, so every store through such a pointer is a candidate writer of every
  node field. Run D reports **6,580** unknown-offset write sites for node+0..3 (6,582 for +50 and
  +171, 6,583 for +308), 4,898 WILD entries, and node escapes under 133 reasons. A "no other
  writer" claim cannot be read off that.

The escapes are of two kinds:

1. **Model imprecision, fixed in stages 2–3 (below).** One example: a failed allocation's NULL was
   modelled as X, so the first store of a fresh node into its vap
   (`wifi_create_softap`+0x6c/+0xb2) went "through X" and escaped both objects. Other examples:
   libgcc and libc helpers receiving stale argument registers, and `_free`.
2. **Real escapes the model cannot follow yet.** These include:
   - stores into untracked heap objects: eb, TX descriptors and queue messages (the eb lane's types);
   - OS-adapter queue, semaphore and timer slots;
   - every named external (all eight argument registers escape, because externals have no arity
     table);
   - ESP-IDF and supplicant callbacks.

   Getting ESC to exclude `node` would need tracked eb/descriptor types (claude/n80-pt-eb), external
   arities, and a model of the OS-adapter queue as a channel back to ppTask.

Stage 3 (the NULL atom plus non-escaping externals) does not remove the blocker. Its
flash-only run (19 passes) still has ESC = {node, vap}, with 6,415 unknown-offset node+0 writers,
4,893 WILD entries and node escapes under 119 reasons:
- 65 named externals;
- 49 OS-adapter slots;
- the rest are store-through-untracked, stack and copy escapes.

Its known-offset node+0 writers and its positive control are the same as run D's.

The ROM runs (stage 3, flash + ROM, 15 passes each) give the same picture:
- E (rev3): 8,616 node+0 writers, 8,608 of them at an unknown offset, 1,433 in ROM.
- F (rev101): 8,622 writers, 8,614 at an unknown offset, 1,440 in ROM.
- Both have the same five known-offset writers and ESC = {node, vap}.

## Interior-pointer control (injected)

`inj.S` gets a node from the retail `cnx_node_search`. It stores node+50 in a global and passes
node+171 as a parameter. The expected result is WRITE lines for node+0 in `inj_glob_w` (through
`-50`) and in `inj_param_w` (through `-171`). The real-archive run with `inj.o` (run G) had not
converged at handover.

Run G (stage 3 tool, ROM rev3, with `inj.o`; 15 passes) gave this:
- Both positives are reported: `inj_glob_w`+0x8 and `inj_param_w`+0x0.
- They come back at an unknown offset, because ESC holds node.
- So the negative `inj_neg` (node+8) is reported too.

The control therefore shows completeness (interior pointers through a global and through a parameter
are not lost). It does not show precision.

The interior-pointer controls in `../controls` (set A: `p_interior`) and here (set C) pass.

## Tool changes (for merge-back into claude/n80-pointsto)

| Stage | Commit subject | Change | Effect on output |
|---|---|---|---|
| 1 | one-pass memoised join, `--trace-args` | `join` collapses widened groups in one pass and is memoised; `do_call` strips the caller stack once per call site; new `--trace-args FN` prints TRACE lines | none (byte-identical on controls and a 5-member subset); libnet80211+libpp: 3 passes in ~3 min vs >10 min for 1 |
| 2 | smear soundness fix, ROM front end, node controls | **Soundness fix**: atoms stored at an unknown offset of an object, or block-copied into it (SMEAR), are seen by every later load from it. Before, a known-offset load from a word that no direct store named returned X, so `g_arr[i] = node; g_arr[2]->f = 0` was missed (`controls/c.S`: the 18e17d2d tool misses `s_get` and `c_get`). `memcpy` with a constant length from a known offset copies only the overlapping words. `--rom ELF --rom-live-ld LD`: see `romview.py` | adds writers (sound); fewer escapes from MAC-sized copies |
| 3 | allocation NULL atom, non-escaping externals | An allocation returns `('N',)` for NULL. `beqz`/`bnez` drop it on the non-NULL edge, stores through it are ignored, and it survives a store/load. `NOESC` (memcmp, strlen, libgcc arithmetic), `CHARW` (strcpy family: block writes) and the `_free` OS slot keep nothing | fewer escapes |

`romview.py` loads the C3 ROM's pp + net80211 code, from `GetAccess` to before
`esp_coex_rom_version_get`. That is 226 bodies on rev3 and 197 on rev101.
- It synthesises the relocations ptsto reads:
  - `lui` becomes a global atom at its absolute address in one object `@abs`. Flash
    relocations of ROM-script data names map to the same addresses.
  - `jal`/`j` name the ROM callee. `__call_*` stubs are followed to their targets.
  - Other ROM code becomes `romext:` externals.
- ROM-bound names (134, uncommented in rom.ld + eco3.ld) bind flash references to the ROM bodies,
  and their flash copies are dropped. This matters: the ROM copies differ from the flash copies
  (for example, ROM `ieee80211_search_node` has four more `sw …,0(…)` stores, and ROM
  `ieee80211_encap_esfbuf` has 83 stores against 39).
- Self-checks print the out-of-function branch count (0 on both revisions) and the address-taken
  ROM bodies (0: no ROM wifi body's address is formed in ROM code or stored in ROM data).

Reviewer note on the tool: the ROM front end is new and has had only the checks above. The flash
copy of a ROM-bound body is still analysed when the run omits `--rom`, as in run D. That run is
therefore not a ROM-sound census.

## Per-site results

Every site stays as recorded. None is closable without ESC ∌ node.

| List | Sites | Field | Result |
|---|---|---|---|
| strength-out clause 2 (`ni->vap == NULL`) | getcapinfo 0x4, setup_phy_mode 0x12, alloc_proberesp 0x2c, assoc_req_construct 0x2c, assoc_resp_construct 0x18, beacon_alloc 0x2a, encap_esfbuf 0x3e, mgmt_output 0x1a, send_deauth_no_bss 0x4a, send_mgmt 0x12, send_proberesp 0xe, send_setup 0x46 | node+0 | debt: writer set not closed (ESC). Even with a closed writer set, each site also needs the ni provenance (every `ni` is a node from the three allocators: `--trace-args` output) and the window argument for the zero `ni_vap` between allocation and the first store (`cnx_node_alloc`/`cnx_bss_init` as RESULT.md; also `wifi_create_sta` 0x6a→0xbe and `wifi_create_softap` 0x6a→0xb2, where the node is published in vap+232/+236 while vap is already in g_ic+16/+20) |
| strength-ht offset-0 back-pointer | setup_htrates 0x16, add_htcap_body 0x10, add_htinfo_body 0x12, ht_updateparams 0x22 | node+0 (assumed; confirm per body) | debt, as above |
| strength-ht | ampdu_dispatch 0x6 | — | not attempted (BA reorder path, next to the F-08 area) |
| strength-ht | setup_htrates 0xbc (node rate count) | rate count | debt: a concurrent-writer claim; it needs the same writer census |
| strength-ht | update_channel 0xf4 | node+171 | debt: the known-offset census finds no `sb …,171(node)` store in libnet80211/libpp (all writers are at unknown offset); not closable while ESC ∋ node |
| strength-ioctl | wifi_get_sta_list_process 0x11c→0xdc, 0xd8→0xdc | node+50 | debt: the known writers (setup_phy_mode, set_max_rate) reach node+50 only at unknown offset in the model |
| strength-cnx | cnx_sta_associated 0x17c | node+308 (key slot) | held (private); see coordinator. The writer `cnx_node_alloc`+0xb8 is the only known-offset one |
| skipped as instructed | sta_recv_assoc node+228/+232 and other held (private) sites; see coordinator | — | held |

## Reproduce

```sh
# toolchain on PATH (riscv32-esp-elf binutils); members of libnet80211.a in net/, libpp.a in pp/
python3 ../osi_arity.py $IDF_PATH > osi_arity.json
LD=$IDF_PATH/components/esp_rom/esp32c3/ld
F="--field node:0:4 --field node:50:1 --field node:171:1 --field node:308:1 --field node:0:1008"
P="python3 ../ptsto.py --osi-arity osi_arity.json --alloc node=372:1008 --alloc vap=372:580 \
   --rom-ld $LD/esp32c3.rom.ld --rom-ld $LD/esp32c3.rom.eco3.ld $F"
$P net/*.o pp/*.o > D.txt                                   # run D (flash only)
R="--rom-live-ld $LD/esp32c3.rom.ld --rom-live-ld $LD/esp32c3.rom.eco3.ld"
$P $R --rom esp32c3_rev3_rom.elf   net/*.o pp/*.o > E.txt    # run E (ROM rev3)
$P $R --rom esp32c3_rev101_rom.elf net/*.o pp/*.o > F.txt    # run F (ROM rev101)
riscv32-esp-elf-as -march=rv32imc -mno-relax -o inj.o inj.S
$P $R --rom esp32c3_rev3_rom.elf   net/*.o pp/*.o inj.o > G.txt   # injected control
bash controls/run.sh; bash ../controls/run.sh
```

Run D's counts come from the stage 2 tool (e603dfb1). The run outputs are not committed: they quote retail
instruction text.
