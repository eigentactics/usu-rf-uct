<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 30: libsmartconfig.a infeasibility claims (5 sites)

Reviewer: independent subagent, 2026-12-19. Archive `libsmartconfig.a` sha256
`ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf` (verified). Members extracted
by me into `reviewer/ext/`; disassembly `objdump -dr --no-show-raw-insn --disassemble=NAME`
(`reviewer/src.dis`, `reviewer/tdw.dis`) and whole-member `-dr` (`reviewer/*.o.dis`).
Verdicts were written to `reviewer/verdicts-before-proofs.txt` before `proofs/` was opened.

## Verdicts

| Member / body | Site | Unreachable outcome | Verdict | Basis |
|---|---|---|---|---|
| sc_esptouch_v2.o sc_recv_completed | 0x3ae | fall-through | APPROVE | B′ |
| sc_esptouch.o TOUCH_Deal_with | 0x135e | fall-through | APPROVE | A |
| sc_esptouch.o TOUCH_Deal_with | 0x3a0 | taken | APPROVE | dataflow |
| sc_esptouch.o TOUCH_Deal_with | 0x4d6 | taken | APPROVE | dataflow |
| sc_esptouch.o TOUCH_Deal_with | 0xe10 | taken | APPROVE | dataflow |

## Method

`reviewer/tools/rvmini.py`: parses objdump text (instructions, relocations, labels); `entries()`
lists every branch/jump from outside a region into it plus the fall-through into its first
instruction; `Machine` is a small RV32 interpreter over the parsed text with calls dispatched to
Python stubs by `R_RISCV_CALL` symbol (strlen/memcpy/memset real semantics, esp_crc8 = ROM
CRC-8/MAXIM). Each claim has a driver (`claim1.py` .. `claim4.py`, `claim3c.py`) that checks the
region entries, brute-forces the input domain over the slice from the definitions to the site,
and reruns on mutated copies. I did not use rd.py; reaching definitions were done by hand on the
listings and cross-checked by the simulator. Outputs: `reviewer/claim*.out`.

## Site notes

### sc_recv_completed 0x3ae (fall-through)
- Entries into [0x3ac,0x3b2): only 0x228 (`bltu s6,a4`); 0x3aa is `j 5c`, so no fall-through; the
  whole-member relocation table has one `.L115` reference (0x228).
- a5 = `lw 1480(g_wifi_nvs)` at 0x220 (32-bit word); a4 = a5−1; s6 = 1 (0x21e). Taken iff
  w ∉ {1,2}. With B′, w = 0 at 0x3ae, `bne 0,3` taken. No redefinition of a5 between.
- Sim: w∈{0,1} → never falls through. Controls: premise dropped (w=3) → flagged; mutate
  0x3ac `li a4,0` → flagged.

### TOUCH_Deal_with 0x135e (fall-through)
- a0 is the immediate return of the call at 0x1354; no label between 0x1350 and 0x1362; only
  definition of chm_get_band_from_chan is libnet80211 wl_chm.o. With A, `bne 1,2` taken.
- Controls: band∈{0..3} → flagged; mutate 0x135c `li a5,1` → flagged; entry-finder control
  (retarget 0x1378 to 0x135c, skipping the call) → reported as a new entry.

### TOUCH_Deal_with 0x3a0 / 0x4d6 (taken)
- 0x28e total=lbu 120(s0), 0x2a6 pwd=lbu 119(s0); no call/store between 0x28e and 0x33a.
  0x2ba: total−pwd ≤ 41; 0x2c0: pwd < total−9 (signed, both zero-extended bytes) → s6 =
  zext.b(total−9−pwd) ∈ 1..32. Sim over all 65,536 (total,pwd) pairs × 5 g_pwd_max_len values:
  exactly {1..32} reach 0x33a.
- The region [0x33a,0x3f8) ∪ [0x4bc,0x5f8) is entered only via 0x2c0→0x33a (0x58e→0x3f4 and
  0x3f6→0x4bc are internal); 0x338 is `j`. Only s6 definition inside is 0x340. Calls inside
  (strlen, memcpy, memset, esp_crc8, esp_wifi_set_channel, osi log hooks) are ABI-conforming;
  esp_crc8 is a ROM leaf using only a-registers.
- 0x38a: s0 = s3+51, strlen(s0), then `lbu 51(s3)`; 0x4bc: s8 = s0+51, strlen(s8), then
  `lbu 51(s0)`. Same address, no instruction between the strlen return and the reload stores
  memory. strlen == s6 ≥ 1 ⇒ byte ≠ 0.
- Termination / other buffer: strlen and the reload use the same pointer, so termination does not
  matter for the claim. Nodes come from sc_add_bss: `_wifi_calloc(92,1)` (osi +368 on C3 after the
  ESP32-only #if), 32-byte memcpy to +51..+82, +83 never written, so ssid is NUL-terminated within
  the node anyway.
- Concurrency (beyond the proof): list nodes are written only by sc_add_bss before being linked
  (sc_wifi_scan_done, scan-done callback) and freed only by sc_free_sniffer_glob, called only from
  esp_smartconfig_stop_local, which runs through esp_wifi_ipc_internal on the Wi-Fi task.
  TOUCH_Deal_with's only caller is sc_PackCallback, the promiscuous RX callback (Wi-Fi task).
  pAPListHead is referenced only inside libsmartconfig. So no concurrent writer or free can
  interleave between strlen and the reload; I found no UAF or OOB path to these sites.
- Controls: drop the 0x2c0 bound → s6 can be 0 → 0x3a0 flagged (0x4d6 correctly stays unreached:
  its loop needs a counted node, impossible with s6=0); strlen stub that clears ssid[0] after
  returning (a store between strlen and the reload) → 0x3a0 flagged; off-by-one reload
  `lbu 52(s3)` at 0x39c → 0x3a0 flagged; `lbu 52(s0)` at 0x4d2 → 0x4d6 flagged.

### TOUCH_Deal_with 0xe10 (taken)
- Entries into [0xd9c,0xe14): only 0xd90→0xd9c (0xd98 is `j`); the only entry into .L416 is 0xdc6,
  plus the 0xdd2 fall-through, both after 0xdbc.
- 0xda4..0xdbc: a4 = (a5−256)&0xffff ≤ 104 else reject. a5 is not redefined until after 0xdda.
  Stronger than the proof: this holds for any 32-bit a5, not only lhu values: (a5 mod 65536) ∈
  [256,360] ⇒ a5 mod 256 ∈ [0,104], and `sb` keeps only that byte. `lbu` at 0xe08 zero-extends,
  so the unsigned `bltu 104,b` is never taken.
- Writes to 41(sp) in the whole function: 0x18e and 0xdda only. The only call between, esp_crc8
  (ROM 0x40000640 → body, checked in rev0/rev3/rev101 ROM ELFs), has no stores.
- Sim: all 65,536 16-bit a5 × flag121∈{0,1}, plus 8,800 32-bit a5 with low half 200..419, crc
  result chosen to pass: 0xe10 never taken, sp+41 ∈ 0..104. Controls: drop 0xdbc → flagged;
  esp_crc8 stub storing 0xff to p[1] → flagged; bound constant 104→200 → flagged.

## Comparison with the proofs (read after verdicts)

`proofs/evidence/c3-snowball-07/smartconfig/proofs/PROOF-band-mode-2.md` and
`PROOF-TOUCH_Deal_with-bounds.md` agree with my verdicts and with the paths, definitions and
bounds I found. No disagreement on any site. Notes:
1. PROOF-band-mode-2.md "Not claimed" section still says 0x3a0, 0x4d6 and 0xe10 are reachable and
   need cases. That contradicts the second proof and should be updated or removed.
2. The bounds proof argues 0x3a0/0x4d6 from strlen semantics only; it does not address a
   concurrent write between strlen and the reload. The concurrency domain needs that; the
   serialization argument above closes it. Recommend adding it.
3. 0xe10: the proof relies on a5 being the lhu value; the result holds for any a5 (see above).
4. The 0x33a block's entry list should say "region entered only from 0x2c0" rather than "single
   entry": 0x3f4 inside it is also targeted, from 0x58e, which is itself inside the region.
