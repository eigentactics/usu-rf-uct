<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# The AirKiss lock flag is 0 or 1: KISS_Deal_with_ht20 0x79a

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Draft for independent review. Archives:
the pinned C3 archives (`sdk/c3-radio-archives.sha256`). Offsets are from the named function, all in
`libsmartconfig.a` `sc_airkiss.o`.

## Claim

`KISS_Deal_with_ht20(frame, g)` reads the byte `g+24` twice in its SSID walk: 0x662 loads it and
0x666 `bnez` sends a non-zero byte to 0x79a, where `bne a5,s7` (s7 = 1, set at 0x5dc) compares it
with 1. The byte is 0 or 1 whenever the body runs, so **0x79a never takes its branch** (to 0x7b8).
0x7b8 stays reachable from 0x678 and 0x7ac, so no other site depends on this claim.

## 1. What g is

`KISS_Deal_with_ht20` has one caller, `KISS_Deal_with(frame, type)` (the only call or address
relocation naming it in the pinned archives). `KISS_Deal_with` returns at once unless the frame's
signed RSSI byte (+0) is at least -84 (0x8) and type is 2 (0xe). It then compares 6 bytes at
frame+52 with `AK_Group_bssid` (0x28, `memcmp`; `.LANCHOR3` in `sc_airkiss.o`):

- equal: a1 is the word at `pAkTrans` (0x32/0x36, via `.LANCHOR1`);
- not equal: a1 is the word at `pAkDiret` (0x4a/0x4e, via `.LANCHOR2`).

It then tail-calls `KISS_Deal_with_ht20(frame, a1)` (0x42). When a1 is NULL the body's first
instruction, 0x0 `bnez a1`, falls through to a tail call out of the body before anything reads g. So
when the SSID walk runs, g is a live object that `pAkTrans` or `pAkDiret` points to. The claim
holds for both objects (§3 bounds the byte in each), so which one a frame selects does not matter.

## 2. Who stores the pointers, and what the objects start as

`anchorrefs.py pAkTrans pAkDiret` (anchor-aware; output regenerable, §6) lists every reference:

- `KISS_Init_Glob_Trans` / `KISS_Init_Glob_Diret`: the only stores of a non-NULL value. Each stores
  the result of `g_osi_funcs_p->calloc(1, 216)` (osi_funcs slot +368, pinned to ESP-IDF's default
  `calloc`), so every object starts all-zero.
- `KISS_Free_Glob_Trans` / `KISS_Free_Glob_Diret`: free the object and store NULL.
- Loads only: `KISS_Find_channel_end` (`pAkTrans`, into s1 at 0xae), `KISS_Find_channel_direct`
  (`pAkDiret`, into s0 at 0x144), `KISS_Deal_with` (both, §1), and `sc_sniffer.o`
  `smartconfig_get_status` (by name; reads +0 only).

No data relocation takes either pointer's address, so no other code reaches the objects through
them.

## 3. Every store that can reach g+24

The object address escapes only into the four loaders above and, from `KISS_Deal_with_ht20`, into
the call to `KISS_Get_sequ_data` (0x86a, a1 = g). Every store in those bodies through the address,
or a register derived from it, was followed:

- `KISS_Find_channel_end` 0xb8: `sb s0,24(s1)`, s0 = 1 (0xb6). **Stores 1.** Its other stores
  through s1: +4 (0xbc), +0 (0xee, a word: bytes 0..3), and two 6-byte `memcpy` to +5 and +11.
- `KISS_Find_channel_direct` 0x184: `sb zero,24(s0)`. **Stores 0.** Its other stores through s0:
  +20, +22 (a halfword: bytes 22..23) and 6-byte `memcpy` to +5 and +11.
- `KISS_Deal_with_ht20`: every store with base g is at +0 (word), +18, +26, +28, +30, +32, +34,
  +68, +70..+88 (none covers +24). Its bulk writes into g: `memset`/`memcpy` at g+35 (the stored
  SSID, 0x642/0x65a), at g+90+len+1 (0xc4), and `memset(g+70, 0, 8)` (0x41a). The others write the
  stack.
- `KISS_Get_sequ_data`: stores with base g at +0, +30, +32, +198, +210, `memmove`/`memset` at
  +188 and +200 (10 bytes each), and byte stores at g+90+4k..g+93+4k, where k is an unsigned
  halfword (`lhu`), a right-shifted halfword (`srli`), or `andi 127` of one: never negative.

`KISS_Find_channel_trans` also stores at +24 (0x19c, 0x2fa), but through `pAKGuideGlob`
(`.LANCHOR0`), a different object; it never loads `pAkTrans` or `pAkDiret`.

The two +24 stores also run when their pointer is NULL. `KISS_Find_channel_end` loads `pAkTrans`
into s1 at 0xae and `KISS_Find_channel_direct` loads `pAkDiret` into s0 at 0x144 without a NULL
branch before 0xb8 / 0x184 (`KISS_Find_channel_direct` 0x148 tests s0 only to choose whether to log).
After the matching `KISS_Init_Glob_*` calloc failed, each stores to address 24, not into any object.
These are the allocation-failure cases of review 28's fault material and of `FAULT_TARGETS` in
`oracle/rv32/verify.py` (stored `sc_chains` captures with `fault_at`). They write no live g, and
§1 shows that `KISS_Deal_with_ht20` reads no g while the pointer is NULL.

Per object, the +24 writers are:

| Object | Writers of +24 | Values |
|---|---|---|
| `*pAkTrans` | `KISS_Init_Glob_Trans` (calloc), `KISS_Find_channel_end` 0xb8 | 0, 1 |
| `*pAkDiret` | `KISS_Init_Glob_Diret` (calloc), `KISS_Find_channel_direct` 0x184 | 0, 0 |

So g+24 holds 0 or 1.

## 4. The pinned branch

With g+24 in {0, 1}, 0x666 sends only the value 1 to 0x79a, and `bne a5,s7` with s7 = 1 never
branches. `tools/pinned_cfg.py sc_airkiss.o KISS_Deal_with_ht20 79a:fall` (with `RD_TOOLS` as in `PROOF-g_change_ap.md`) lists no other
unreachable site.

## 5. Assumptions

- The pinned default `osi_funcs` (`calloc` zeroes; per the domain rule for `wifi_init_config_t`).
- The writer set is the anchor-aware scan of §2 with every address register followed (§3). A write
  that reaches g only by running past the end of another object is not a writer here; that would be
  a defect of its own.
- No other lock-flag value is reachable through the fixture: wave49 case memory that fills g+24
  with another value has no in-domain writer.

## 6. Regenerating

No disassembly is tracked. With ESP-IDF's toolchain on PATH and `IDF_PATH` set:

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_airkiss.o sc_sniffer.o
    for f in KISS_Deal_with KISS_Deal_with_ht20 KISS_Get_sequ_data KISS_Find_channel_end \
             KISS_Find_channel_direct KISS_Init_Glob_Trans KISS_Init_Glob_Diret \
             KISS_Free_Glob_Trans KISS_Free_Glob_Diret; do
        riscv32-esp-elf-objdump -dr --disassemble=$f sc_airkiss.o; done

The reference scan (from the repository root):

    A=$(awk -v r="$IDF_PATH" '{print r"/"$2}' sdk/c3-radio-archives.sha256)
    python3 evidence/c3-snowball-07/anchor-audit/anchorrefs.py pAkTrans pAkDiret --archives $A
