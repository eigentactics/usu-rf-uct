<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Independent review 38: KISS_Deal_with_ht20 0x79a (AirKiss lock flag)

Archive `libsmartconfig.a` sha256 `ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf`,
member `sc_airkiss.o`. Reviewer worked from members extracted with `ar x` and disassembled with
`riscv32-esp-elf-objdump -dr --no-show-raw-insn` (whole member and `--disassemble=NAME`). Verdicts
were written to `reviewer/verdicts-before-proofs.txt` before the proof was read.

## Verdict

**APPROVED**: 0x79a `bne a5,s7,7b8` is never taken in domain. Two amendments to the proof are
required (see Disagreements). They close gaps in the argument; they do not change the result.

## The "which object" question

The only edge into 0x79a (`.L462`) is 0x666 `bnez a5,79a`, with a5 = `lbu 24(s0)` from 0x662,
which nothing redefines in between. s7 = 1 (0x5dc) and is never rewritten. So 0x79a runs only when
g[24] != 0, and the branch is taken only when g[24] is not 0 or 1. The site needs a value-domain
invariant, not proof of which object g is:

| Object | +24 writers | Values | Reaches 0x79a? |
|---|---|---|---|
| `*pAkTrans` | calloc in `KISS_Init_Glob_Trans`; `KISS_Find_channel_end` 0xb8 | 0, 1 | only holding 1 |
| `*pAkDiret` | calloc in `KISS_Init_Glob_Diret`; `KISS_Find_channel_direct` 0x184 | 0, 0 | never (0x666 falls through) |

So a pAkDiret object that only ever holds 0 never reaches 0x79a at all. A pAkTrans object reaches
it holding 1.

## Independent findings

- **How g is chosen.** `KISS_Deal_with` (the only reference to the local `KISS_Deal_with_ht20`)
  requires rssi >= -84 and type == 2. It loads `*pAkTrans` (`.LANCHOR1`) when
  `memcmp(frame+52, AK_Group_bssid, 6) == 0`, otherwise `*pAkDiret` (`.LANCHOR2`). The load is fresh
  on every call. When g is NULL, ht20 tail-calls `KISS_Find_channel` before reading g.
- **Anchors**, from readelf section indices: `.LANCHOR0` = pAKGuideGlob, `.LANCHOR1` = pAkTrans,
  `.LANCHOR2` = pAkDiret, `.LANCHOR3` = AK_Group_bssid and `.LANCHOR4` = KissRes_ht20_timer.
  `sc_sniffer.o` uses the names. Its only references are reads in `smartconfig_get_status`, and
  `sc_sniffer.o` .LANCHOR1 is SnifGlob. No other pinned C3 archive references these symbols
  (checked with `nm` on every esp32c3 `.a`). The bundled `anchorrefs.py` gives the same reference set.
- **Path to 0x79a.** The path needs state g[0] == 2 (.L435) and the RSSI/seq/crc8 gates. It then
  walks the AP list (.L457) for an AP whose `strlen(ssid)` equals the length nibble and whose crc8
  matches. After the optional copy of the SSID into g+35 it reaches .L461 (0x662), then 0x666.
- **Writers of +24.** `reviewer/objscan.py` is a forward dataflow over each function's CFG. It
  resolves anchors, names and section symbols, follows every address and pointer register through
  `mv`/`addi`/`add` and joins, and treats calls as clobbering caller-saved registers. It reports
  every store and every call argument derived from the pointers, and was run on both members. It
  was also seeded with a1 = g for `KISS_Deal_with_ht20` and `KISS_Get_sequ_data`. Byte +24 is
  written into these objects only at end 0xb8 (1) and direct 0x184 (0). No word or halfword store
  overlaps it (the `sh` at 22(pAkDiret) covers bytes 22..23). Trans 0x19c and 0x2fa write
  pAKGuideGlob+24, a separate 34-byte calloc.
- **Bulk and computed writes stay inside the object, above +24.**
  - `memcpy` at g+5 and g+11 (6 bytes each).
  - SSID `memset`/`memcpy` at g+35, length <= 32. `sc_add_bss` copies exactly 32 bytes into a
    92-byte calloc'd node at +51, so +83 stays NUL. Nothing writes g+67, so `strlen(g+35)` <= 32.
  - `memset(g+70, 8)`.
  - The ht20 0xc4 `memcpy` writes to g+91+g[78] with length <= 32. g[78] <= 64 is enforced at
    0x54e before state 3 or 4 can be entered, so the copy ends at <= g+186.
  - `KISS_Get_sequ_data` writes g+188 and g+200 (10 bytes each).
  - `KISS_Get_sequ_data` byte stores at g+90+4i..g+93+4i, with i = g[190] & 127. The gate at 0x110
    bounds i <= 25, using g[18] <= 25 and g[88] in {0,1}. The 16-bit `sra` bit test then bounds
    i <= 15, so these stores end at <= g+153.
  - pAKGuideGlob table stores (direct +2*cnt, trans +8+2*cnt) have cnt in {0,1}, because every
    path that does not fault resets the count. They stay inside its 34 bytes.
  - No write runs off an object into a neighbouring object's +24.
- **Free and realloc.** Only `KISS_Free_Glob_Trans` and `KISS_Free_Glob_Diret` free the objects
  (both are called from `esp_smartconfig_stop_local`), and each nulls the global. Reallocation
  happens only in `Init_Glob_*` (calloc, so +24 = 0). A new pAkTrans object gets +24 = 1 at 0xb8
  before its state becomes 1 (0xee). State 2 is reachable only from state 1. A free and re-calloc
  between the write and 0x79a can therefore only produce 0 or 1.
- **Allocation failure.** A NULL from calloc leads to an async `sc_smartconfig_restart`. The stores
  at 0xb8 and 0x184 then write to address 24 and fault. This is the FAULT_TARGET outcome and
  writes no live object.
- **Concurrency.** start, stop, restart and the channel timer all reach the code through
  `esp_wifi_ipc_internal`, which goes to `ieee80211_ioctl`. That function checks
  `current_task_is_wifi_task` and runs the request in the Wi-Fi task. `sc_PackCallback` is the
  promiscuous rx callback, called from `ppTask` (`ppTask` -> `ppProcessRxPktHdr` -> `pTxRx+944`,
  where `ppRegisterPromisRxCallback` stores it). Everything runs in the same task, so no free can
  interleave with an ht20 call that is already running, and ht20 calls nothing that frees g.
  Residual assumption: the wifi task handle in `ieee80211_ioctl` is the `ppTask` created by
  `ic_create_wifi_task`. This is the standard ESP-IDF architecture; I did not trace the handle
  store byte by byte.

## Controls

- **C1 (planted anchor-only store), `reviewer/control/planted.S`.** A copy of
  `KISS_Free_guide_glob` with `lui/addi .LANCHOR1` added, then `lw s1,0(a4)`, `mv a3,s1`,
  `addi a3,a3,8` and `sb zero,16(a3)`: an indirect store to +24, routed through three registers.
  `objscan.py` reports `STORE ... pAkTrans [24,24] src=zero` (`control/scan-planted.txt`). A grep
  of the relocations for the name `pAkTrans` finds nothing, so a reference scan by name alone
  would miss it.
- **C2 (real writers).** The same scan on retail finds exactly `Find_channel_end` 0xb8 (pAkTrans)
  and `Find_channel_direct` 0x184 (pAkDiret), plus the `Find_channel_trans` +24 stores into
  pAKGuideGlob (`reviewer/scan-airkiss.txt`, `scan-g-params.txt`, `scan-sniffer.txt`).

## Comparison with the proof (read afterwards)

The proof reaches the same conclusion by the same per-object argument, and its §1–§4 match my
independent findings. Disagreements:

1. **Concurrency is not addressed (required amendment).** The domain puts concurrency in scope.
   The proof's calloc and Free rows cover sequential free and re-calloc implicitly. They do not
   rule out a free, plus reuse of the chunk by another allocator, while an ht20 call holds g in
   s0. That would let arbitrary bytes into +24. The proof should add the same-task argument above.
2. **Overflow into a neighbouring object is assumed away (required amendment).** §5 states that
   "a write that reaches g only by running past the end of another object is not a writer here;
   that would be a defect of its own." Under the review rules, any such write would be an
   in-domain writer, so it must be excluded by proof, not assumption. For `KISS_Get_sequ_data`
   (§3) the proof shows only that k is "never negative", which is a lower bound. The proof should
   add the upper bounds above: i <= 15 so the stores end at <= g+153, the 0xc4 copy ends at
   <= g+186 within 216 bytes, and cnt is in {0,1} for the pAKGuideGlob table.
3. Nit: the proof gives the `memset(g+70,0,8)` call as 0x41a. That is `li a2,8`; the tail call is
   at 0x420, with a0 set at 0x3fc.
4. Not verified: `tools/pinned_cfg.py ... 79a:fall` (§4) is not in the evidence bundle. My own
   check confirms that 0x7b8 is also reached from 0x678 and 0x7ac.

## Memory safety

I found no peer-reachable memory-safety issue on these paths. The only out-of-object stores are
the NULL+24 stores after a calloc failure, which are already FAULT_TARGET cases.
