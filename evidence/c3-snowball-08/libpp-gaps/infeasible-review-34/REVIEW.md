<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Infeasible review 34: libpp gaps (c3-snowball-08)

Reviewer: independent (Claude subagent), 2026-12-19. Target `libpp.a` sha256
`cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333` (ESP-IDF v6.1.1, esp32c3).

Procedure followed: I read only the file names and site tables of the five proofs, then extracted
every esp32c3 archive myself (`reviewer/{pp,net,mesh,other/*}`), disassembled with
`riscv32-esp-elf-objdump -dr --no-show-raw-insn` (whole member or `--disassemble=NAME`), and wrote
`reviewer/verdicts-before-proofs.txt` before opening the proof arguments.

**Result: 12 of 12 sites approved, 0 rejected.** Three proofs contain factual errors or a weaker
basis than needed. These do not change any verdict and are listed under Disagreements.

## Tools (all under `reviewer/tools/`)

| Tool | What it does |
|---|---|
| `slots.py` | Tracks the advancing base register in `wdev_funcs_init` (a5 = calloc result, a4 = a5+128/+256/…), so each `pp_wdev_funcs` slot gets an absolute offset. |
| `writers.py` | Anchor-aware writer scan. For each object it maps the named symbol, every `.LANCHORn` and the section symbol in the target's section to offsets from the target. It then tracks lui/addi/mv provenance and reports stores that cover the byte (STORE), indexed stores, and address escapes. Relocations are keyed by (section, address). The LO12 addend is the full offset: objdump repeats the addend as the displayed immediate. |
| `romslots.py`, `romslots2.py` | Find ROM readers of a `pp_wdev_funcs` slot. `romslots` uses a forward window after `lw r,-1704(base)`. `romslots2` is flow-insensitive: it lists every non-sp `lw x,OFF(...)` in any function that loads `pp_wdev_funcs`. |
| `romptr.py` | Finds ROM accesses at an offset through a ROM data pointer (`lmacConfMib_ptr` -1692, `g_esp_mesh_quick_funcs_ptr` -1808). |
| `constset.py` | Reaching-constant value sets over a function CFG, refined by `beqz`/`bnez`/`beq`/`bne` against constants. It reports the set at `ret` (a0) and at matching stores. |

## Controls

1. **Known positive (required).** `writers.py g_mesh_is_started 0` on libnet80211 finds both
   `.LANCHOR4` stores: `ieee80211_mesh_quick_init+0x164` (`sb a4,0(a5)`) and
   `ieee80211_mesh_quick_deinit+0x80` (`sb zero,0(a5)`). A name-only relocation grep of
   `ieee80211_mesh_quick.o` for `g_mesh_is_started` returns **0** hits.
2. **Mutant A: a forbidden value stored only through the anchor** (`reviewer/mutants/mutA_anchor_store.S`).
   It stores 1 to lmacConfMib+46 in two forms: `addi .LANCHOR0` then `sb 46(r)`, and
   `sb %lo(.LANCHOR0+46)(r)`. Both are flagged STORE offset=46. The name-only grep finds 0. The second
   form initially slipped past my scanner, which added the displayed immediate to the relocation
   addend. I fixed that and reran every writer scan; the results did not change.
3. **Mutant B: a callee returning an extra value** (`mutB_cb_extra.S`). This is a copy of
   `esp_mesh_pm_tx_data_process` with one more arm that stores 2. `constset.py` reports
   {0,1,2} at the store. The retail body gives {0,1}.
4. **Mutant C: a caller passing kick = 0** (`mutC_kick0.S`). It is `li a1,0; tail ppTxPkt`. The
   call-site enumeration (relocations to `ppTxPkt`, then the a1 definition) shows a1 = 0 there.
5. **Slot-offset cross-checks.** The independent `slots.py` derivation agrees with how ROM code uses
   each slot. +228 = `lmacIsLongFrame`; ROM `lmacTxFrame` calls it with eb and tests the result.
   +196 = `ppCalTxAMPDULength`. +432 = `ppRxFragmentProc`; ROM `ppRxPkt` uses its return as the next
   eb. No slot is stored twice. Only `wdev.o` references `pp_wdev_funcs` in any archive.
6. **OSI layout cross-checks.** The `#if`-aware count for C3 gives size 480, with `_magic` at 476. This
   matches `wifi_osi_funcs_register`, which checks `lw 476(a0)` against 0xDEADBEAF. +352 =
   `_calloc_internal` matches `calloc(1,784)` in `wdev_funcs_init`. +176 = `_free` matches
   `wdev_funcs_deinit`, and +264 = `_esp_timer_get_time` matches the a0/a1 pair use in pm.o.

**Self-disclosed miss.** My first ROM slot scan (`romslots.py`, forward window) missed the
slot-172 reader in ROM `ieee80211_output_pending_eb` on rev0 and rev3: the pp_wdev_funcs load sits
after the `lw 172` in address order, on a loop back-edge. The flow-insensitive `romslots2.py` and a
coarse `lw x,172(` grep both list it. I checked it by hand: a1 = 1 is set at +0x38 on every path into
the call. The verdict is unchanged, but window-based slot scans should not be trusted alone.

## Per-site verdicts

### lmacSetTxFrame (lmac.o `.wifiextrairam.4`)

- **0xc fall-through (a1 != 0): APPROVED.** There are two callers.
  - The direct call at lmac.o +0x268 sets `li a1,0` at +0x264.
  - Slot +232 is derived independently: `addi a4,a5,128` at 0x1da, then `sw 104(a4)` at 0x2e2. Its
    only ROM reader is `lmacTxFrame` in rev0, rev3 and rev101, and each sets `li a1,0`.
  - No archive has a section-symbol reference to `.wifiextrairam.4`. ROM `lmacSetTxFrame` is
    commented out in rom.ld.
- **0x76 fall-through (+46 != 0), and 0x80, 0x8c, 0x1b6: APPROVED.**
  - `.LANCHOR0` is `.data.lmacConfMib`+0, and the initial byte at +46 is 0.
  - The anchor-aware scan of every esp32c3 archive finds exactly one store covering +46:
    `esp_wifi_set_11b_tx_plcp`+0xc. `grep -rI` over the whole ESP-IDF tree finds no declaration,
    use or documentation, and no archive or ROM references the symbol. It is not public API.
  - ROM only reads +46 through `lmacConfMib_ptr`, in its own `lmacSetTxFrame`.
  - The remaining escapes are harmless: a memcpy source in `esp_wifi_internal_get_mib`, and stale
    a4/a5 at calls whose callees do not read those registers.
  - Reachability: 0x1ac is targeted only from 0x80.
- **0x130 taken: APPROVED.** This is intraprocedural.
  - a7 = 0x400000 is set at 0x2e and never rewritten.
  - The only path into 0x130 runs through 0x3e with bit 22 of a5 clear, and a5 is unchanged along
    that path.
  - So `a5 & 0x480000` can never equal a7.

### ppTxPkt (pp.o)

- **0x130 (kick == 0): APPROVED.** All 5 flash call sites set `li a1,1`: `ic_tx_pkt` and 4 sites in
  ieee80211_output.o. Slot +172 has these ROM readers, all with a1 = 1:
  - `ieee80211_output_process`, rev0/3/101 (unbound);
  - `ieee80211_output_pending_eb`, rev0/3/101 (bound at 0x40001864, so live). On rev0 and rev3,
    a1 = 1 is set after the `net80211_funcs` call and before the back-edge.
- **0x16c taken, 0x1b0 both arms: APPROVED.** The return-value chain:
  - `ppMapTxQueue` (flash; the ROM copy is not linked) returns {0, 1, `pm_on_data_tx`}.
  - `pm_on_data_tx` tail-calls `pm_tx_data_process`, which returns {0} or the byte at 15(sp).
  - Stores to 15(sp) inside that function are {0, 1}. The refined `constset` shows s2 = 1 and
    s4 = 1 on their store paths.
  - The only escape of &15(sp) is the call through `esp_mesh_quick_funcs`+0x80. Its only writers
    (anchor-aware) are `esp_mesh_quick_funcs_init`+0x168, which stores `esp_mesh_pm_tx_data_process`,
    and the `_deinit` memset to 0. No ROM store goes through `g_esp_mesh_quick_funcs_ptr`.
  - `esp_mesh_pm_tx_data_process` stores {0, 1}.

### ppCalTxAMPDULength 0x46 taken (eb+36 == NULL): APPROVED

- The only live caller is flash `ppProcessTxQ`+0xae, reached only through the `bnez a0` at +0x48
  with a0 = `lw 36(s0)`.
- The slot +196 reader is ROM `ppProcessTxQ`, which is dead code:
  - `__call_ppProcessTxQ` (0x400016e4) is commented out in rom.ld;
  - no ROM `jal` or data word points at either address;
  - the application's `ppProcessTxQ` is the flash copy, in slot +176.
- Concurrency residual: I found no pp/net80211 store to offset 36 of an eb that is already queued.
  Stores at +36 are pre-queue TX-descriptor setup, the RX path, or other structures. I did not prove
  this for every structure type. A race that clears eb+36 between ppProcessTxQ+0x40 and the callee's
  +0x34 is the only remaining theoretical route, and no writer for it was found.

### ppRxFragmentProc 0x66 fall-through (eb == NULL): APPROVED

- The only live caller is flash `ppRxPkt`+0x8c.
- s0 comes from `ppDequeueRxq_Locked` and is tested by `bnez` at +0x3c. There is a single edge into
  `.L513`, and s0 is not rewritten on the way.
- The slot +432 reader is ROM `ppRxPkt`, which is unbound and structurally guarded as well.

### hal_crypto_set_key_entry 0x5a fall-through (misaligned s0): APPROVED

- s0 has two possible values:
  - the key pointer, already tested `(a1 & 3) == 0`;
  - the non-NULL result of osi slot 360 = `_wifi_malloc`.
- The allocation chain:
  - `wifi_malloc` → `malloc` → `heap_caps_malloc_default` → multi_heap → TLSF (the IDF copy; C3 has
    no ROM TLSF);
  - TLSF uses `ALIGN_SIZE` = 4, and `tlsf_add_pool` rejects unaligned pools;
  - poisoning is disabled by default, and its 8-byte head would keep 4-byte alignment anyway.
- A NULL result goes to 0x72 and then 0x94, so it never reaches 0x5a.

## Disagreements with the proofs (corrections requested; verdicts unchanged)

1. **PROOF-ppCalTxAMPDULength, ROM statement is wrong for rev0 and rev3.** The proof says each ROM
   copy reaches the slot-196 load only after a non-NULL test of `lw a0,36(s0)`, citing "+0xb6 bnez".
   - In rev0 and rev3, the `bltz` at +0x6c (bit 18 set) goes straight to the slot-20 call
     (`trc_isTxAmpduOperational`) with a0 = eb+36 untested.
   - The `bnez` at +0xb6 tests the *return value* of slot 24 (`trc_tid_isTxAmpduOperational`), not
     eb+36.
   - Only rev101 tests eb+36 (`bnez a0` at +0x5c).
   - The site still holds because ROM `ppProcessTxQ` is unreachable. The proof should rest on that
     fact instead.
2. **PROOF-lmacSetTxFrame P3, minor facts.**
   - "+46 starts at 0 (`.bss`)": lmacConfMib is in `.data.lmacConfMib` (PROGBITS). The byte is 0 in
     the section contents.
   - "lmacInit fills +0..+16": it writes up to +39 (`sh` +24/+28, `sw` +20/+36). It does not touch
     +44..+47.
   - The Reproduce recipe greps relocations by name only. It would not show the `.LANCHOR0` store,
     so it cannot reproduce the writer list it claims. Add an anchor-aware step.
3. **PROOF-hal_crypto_set_key_entry, custom osi table.** The proof dismisses a replaced
   `osi_funcs` table by an implied C contract that the allocator returns suitably aligned storage.
   Under the domain rule ("only explicitly documented preconditions exclude arguments"), that is
   weak.
   - The better basis: `wifi_osi_funcs_t` is an opaque forward declaration in the public
     `esp_wifi.h`. Its definition lives only in `esp_private/wifi_os_adapter.h`, which is not public
     API.
   - So the only public value for `wifi_init_config_t.osi_funcs` is `&g_wifi_osi_funcs`, the value
     `WIFI_INIT_CONFIG_DEFAULT` gives.
   - Note that `esp_wifi_init`'s documentation does invite overwriting default fields, so the
     opacity argument should be stated explicitly.
4. **PROOF-ppTxPkt**: no disagreement. My first scan missed the rev0/rev3 `ieee80211_output_pending_eb`
   reader, as disclosed above. The proof lists it correctly.
5. **PROOF-ppRxFragmentProc-0x66**: no disagreement.

## Peer-reachable memory safety

None found on these paths. The NULL trc call path in ROM `ppProcessTxQ` (rev0/rev3) is dead code.

## Reproduce

    source ~/esp/esp-idf/export.sh
    cd ~/scratch/infeasible-review-34/reviewer
    python3 -I tools/slots.py wdev_funcs_init.dis | grep -E 'slot\+(172|176|196|212|228|232|432) '
    python3 -I tools/writers.py g_mesh_is_started 0 net/*.o mesh/*.o pp/*.o          # control
    python3 -I tools/writers.py lmacConfMib 46 mutants/mutA_anchor_store.o           # mutant A
    python3 -I tools/writers.py lmacConfMib 46 pp/*.o net/*.o mesh/*.o other/*/*.o
    python3 -I tools/writers.py esp_mesh_quick_funcs 128 pp/*.o net/*.o mesh/*.o
    for o in 232 172 196 432; do for r in rev0 rev3 rev101; do python3 -I tools/romslots2.py rom_$r.dis $o; done; done
    for r in rev0 rev3 rev101; do python3 -I tools/romptr.py rom_$r.dis -1692 46; python3 -I tools/romptr.py rom_$r.dis -1808 128; done
    python3 -I tools/constset.py mutants/mutB_cb_extra.o esp_mesh_pm_tx_data_process 'sb\t\w+,0\(s0\)'   # mutant B
    python3 -I tools/constset.py mesh/mesh_sleep.o esp_mesh_pm_tx_data_process 'sb\t\w+,0\(s0\)'
    python3 -I tools/constset.py pp/pm.o pm_tx_data_process 'sb\t\w+,15\(sp\)'
    python3 -I tools/constset.py pp/pp.o ppMapTxQueue
