<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: esp_smartconfig_internal_set_encrypt is a dead writer; consequences (sc-sweep, 2026-12-22)

Status: review 77 (2026-12-22) approved §2-§4; §5 needs changes and stays analysis debt (below). Author: sc-sweep (Claude). Basis: coordinator ruling 2026-12-22
(a1222-fix): "a function with no caller anywhere is not an in-domain writer (dead writer); censuses
may exclude it with the reference scan cited".

## 1. The function and what it writes

`libsmartconfig.a` `sc_sniffer.o`, `.text.esp_smartconfig_internal_set_encrypt` (0x32 bytes). It
stores its byte argument to `g_encrypt_enable`, and when that argument is non-zero it also stores
the constants 99, 412 and 474 to the halfwords `g_pwd_max_len`, `g_sync_min` and `g_sync_len_min`.
All four stores go through `%hi/%lo` pairs on local anchors (.LANCHOR16..19), each anchor at offset 0
of the object's own section (`.bss.g_encrypt_enable`, `.data.g_pwd_max_len`, `.data.g_sync_min`,
`.data.g_sync_len_min`), addend 0.

## 2. Reference scan (the dead-writer premise)

`tools/dead_writers.py esp_smartconfig_internal_set_encrypt` (IDF_PATH = ESP-IDF v6.1.1 as pinned in
`sdk/esp-idf.lock`; archives hash-checked by `tools/c3-radio-archives.sha256`):

- **Archives.** Every member of the 17 pinned C3 radio archives (461 members) is read through its
  symbol table. A relocation reaches the function if its symbol is the function's name (defined or
  undefined) or any symbol defined in the function's section (section symbol, local labels,
  aliases). The only such relocations are in the function's own relocation section (its internal
  branch). No CALL, JAL, HI20/LO12, PCREL or data (R_RISCV_32) relocation elsewhere.
- **ESP-IDF.** No file of the ESP-IDF tree names it, apart from the prebuilt archives that define it
  (the scan reads every file except `.git` and ar/ELF binaries, with no suffix or directory filter;
  review 77 also ran an unfiltered `grep -rl` over the whole tree: only the prebuilt `libsmartconfig.a`
  of each target). So there is no IDF caller, no address taken, and no public declaration. A headerless export is not public API (N80 brief, domain), so an app call is out of
  domain.
- **ROM.** No C3 ROM linker script (`components/esp_rom/esp32c3/ld`, any revision) names it.
- **Controls** (`tools/test_dead_writers.py`, tier 2): a call by name and a reference to a local label
  inside the function's section, from another section, are both refused; an IDF header declaring the
  function is refused; `sc_set_key` (called by `esp_smartconfig_start_local`) and
  `esp_smartconfig_get_version` (declared in `esp_smartconfig.h`) are refused; the dead function is
  accepted.

The ledger already records this body as terminal no-c3-caller.

## 3. The four globals

The libsmartconfig census (`tools/mesh_global_writers.py --bodies-archive libsmartconfig.a
--all-archives --data`, anchor- and addend-aware) finds no other writer of the four objects, and none
escapes. Re-run with `--dead-writers oracle/rv32/w49_dead_writers.json` (the run without it reproduces
the tracked census byte for byte), the only rows that change are:

| Field | Before | After |
|---|---|---|
| g_encrypt_enable+0:1 | non_constant (the dead writer) | {0} (.bss) |
| g_pwd_max_len+0:2 | {64, 99} | {64} (linked initial value) |
| g_sync_min+0:2 | {412, 512} | {512} |
| g_sync_len_min+0:2 | {474, 574} | {574} |

Neighbouring objects writing into them would be an out-of-bounds store (retail UB, out of domain).
These are the values in every in-domain execution, including before `esp_wifi_init` (initial data).

## 4. Consequence: four TOUCH_Deal_with sites (proposed infeasible)

`TOUCH_Deal_with` (`sc_esptouch.o`) loads `g_encrypt_enable` in two places and branches on it:

| Site | Tested register | Its only reaching definition | Infeasible arm |
|---|---|---|---|
| 0xbfa (`beqz`) | a6 | +0x7e0, byte load of g_encrypt_enable (base s1, `%lo` paired with `%hi` at +0x7dc) | fall-through 0xbfe |
| 0x9e4 (`beqz`) | a5 | +0x9e0, byte load of `%lo(g_encrypt_enable)` through s1; s1's only reaching definition is +0x7dc (`%hi(g_encrypt_enable)`) | fall-through 0x9e8 |
| 0x1926 (`beqz`) | a6 | +0x151c, byte load of g_encrypt_enable (base s4, `%hi` at +0x1518) | fall-through 0x192a |
| 0x1714 (`beqz`) | a5 | +0x1710, byte load of `%lo(g_encrypt_enable)` through s4; s4's only reaching definition is +0x1518 | fall-through 0x1718 |

- Reaching definitions: `tools/reachdef.py` (this directory) over the whole function's CFG (calls
  clobber caller-saved registers; tail calls end a path; any other indirect jump is refused). Run:
  `objdump -d --no-show-raw-insn --disassemble=TOUCH_Deal_with sc_esptouch.o > tdw.dis`, then
  `reachdef.py tdw.dis a6 bfa`, `s1 9e0`, `a6 1926`, `s4 1710`, `s1 7e0`. Each prints the single
  definition above. 0xbfa and 0x1926 sit in tight byte-copy loops (0x7f0..0xc1a and 0x152c..0x1946)
  with no call and no other write of a6.
- The value loaded is 0 (section 3), so each `beqz` always branches; the fall-through arm (the
  encrypted copy into `.LANCHOR9`, and the encrypted-event path) cannot run in domain.
- The grader agrees: after the census change those four sites are reached one way only; the 23 cases
  that reached the other arm had g_encrypt_enable = 1 (fixture state from the dead writer) and are now
  labelled beyond domain.

## 5. TOUCH_Find_sync_ht40 0x21c (review 77: CHANGES; analysis debt)

`TOUCH_Find_sync_ht40` (`sc_esptouch.o`) computes L = the low 12 bits of the word at +44 of its frame
argument (a0, kept in s4) at +0x54, returns at +0x60 if L > 640, and at +0x6c returns if
L < g_sync_len_min = 574. On the path that later reaches +0x210 it reloads the same word through s4
(callee-saved, not written in between: `reachdef.py tfs40.dis s4 210` gives the entry move at +0x2c)
and at 0x21c branches to +0x252 when that L' > 573. With L' = L this branch is always taken
(574 <= L <= 640), so the fall-through 0x220 (a log line) is infeasible.

Premise: the word at a0+44 (the received frame's length field) is not written between +0x54 and +0x210.
It does have a library writer: `TOUCH_Deal_with` rewrites its low 12 bits (+0x3e..+0x56) before it
tail-calls this body, so the claim is that no writer runs inside the window. The code in that window is the body itself (no store through s4), the OS-adapter timer
disarm/done calls on `channel_timer` (ROM ets_timer), `TOUCH_Init_glob` (allocates the touch glob
only when its pointer is NULL, setting +118 to 0xff; on allocation failure it calls
`sc_smartconfig_restart`, which posts `sc_smartconfig_restart_local`: the internal stop and start), and two log calls (`osi+340` timestamp, `osi+332` log write, which runs an app
`vprintf` hook). The rx frame is a driver buffer the app has no pointer to; the hook writing to it
would be W-LOG-HOOK-WRITE or memory corruption, and the frame is not freed by any Wi-Fi API the hook
could call inline (the buffer belongs to the receive path that called the body). The 12-20 brief note
says a heap-field "no other writer" claim needs a points-to lemma; the reviewer should decide whether
this frame-field claim needs one. Without approval, 0x21c stays analysis debt.

## 6. What the ruling costs

The two sync bodies' witnesses were largely twins at the dead writer's values (412/474), which are now
out of domain (ledger: `TOUCH_Find_sync_ht40` strong 27/37 -> partial 9/37; `TOUCH_Find_sync_ht20`
52/77 -> 27/77 after two stored real-transition chains). That is case debt, not infeasibility: frames
with lengths shifted to the linked thresholds reach the same arms.

**Review 77 outcome.** Not established. To close 0x21c, a points-to/ownership lemma needs:
(a) frame provenance from sc_PackCallback and the TOUCH_Deal_with tail call back to the pp promiscuous
receive buffer; (b) a writer census bounding glob+84, so the indexed stores at +0x180, +0x1a4 and +0x1a8
stay inside the 420-byte glob; (c) write-set summaries for the ets_timer disarm/done, osi calloc,
sc_smartconfig_restart_local closure, log timestamp and log write callees; (d) the named UB windows
for the hook (W-LOG-HOOK-WRITE, A-LIVE). Until then 0x21c is analysis debt.
