<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ht40_scanning_sync_frame 0xa2: a frame length matches at most one sync slot

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`), member `sc_ht40.o`. Offsets are from `ht40_scanning_sync_frame`.
Approved by review 36 (`../infeasible-review-36/`).

## Claim

| Site | Instruction | Outcome claimed unreachable |
|---|---|---|
| 0xa2 | `bnez a4,19e` (a4 = "already matched in this call") | taken |

No restriction on the frame, the length argument or any state is assumed, and there is no
concurrency premise: everything the argument uses is registers, the function's own stack frame and
`.rodata`.

## The search loop

- The outer loop .L11 (0x80) runs twice: s7 = 1 (0x74), then s7 = 0 (0x1d6, after 0x1d2).
  - Each pass stores 2·s7 to `8(sp)` (0x80/0x88).
  - That slot is stored again only at 0x248, after the loop.
- The inner loop .L20 (0x1ba) runs s2 = 3, 2, 1, 0 (0x8c, then 0x1b0; 0x1b6 exits at −1).
- The match test, 0x1ba..0x1cc, is:

      off[2·s2] + sync + 2·s7 == len        (0x1c2 lbu, 0x1c6/0x1ca add, 0x1cc beq a5,s8)

  - `off` = s0 = `&sc_fixed_offset`. Its only definition is 0x3a.
  - `sync` = `16(sp)` = `sc_sync_frame`, loaded once at 0x58 and stored at 0x62. That slot is
    stored nowhere else.
  - `len` = s8, the third argument, defined only at 0x38.
- **The flag.** a4's definitions reaching 0xa2 are 0x72 (`li a4,0`, before the loops) and 0x1ae
  (`li a4,1`). 0x1ae runs after every match: each .L17 path (0x94) ends at .L12 (0x19e, entered from
  0xa2, 0xee, 0x162 and 0x19a), and then 0x1ae.
  - On .L17's paths a4 is overwritten as scratch (0xc6, 0x104), but .L12 then sets it to 1 before the
    next test.
  - So at 0xa2, a4 == 1 exactly when an earlier (s7, s2) in this call matched.

## The eight match values are distinct

- `sc_fixed_offset` is a 10-byte object in `sc_esptouch_v2.o` `.rodata.sc_fixed_offset`:
  `24 24 2c 2c 38 38 34 34 38 34`. `sc_sync_frame` is in `sc_broadcast.o` `.rodata.sc_sync_frame`.
  - Both are read-only (`.rodata`, flash-mapped on the C3).
  - The anchor-aware reference scan (`../../anchor-audit/anchorrefs.py`) finds only address loads
    of them, in `sc_is_sync_frame`, this function and `sc_ht40_get_qos_auth_group_info`. None is a
    store.
- The loop reads `off[2·s2]` for s2 = 3..0: 0x34, 0x38, 0x2c and 0x24 (52, 56, 44, 36). The values
  of `off[2·s2] + 2·s7` are:

  | s7 \ s2 | 3 | 2 | 1 | 0 |
  |---|---|---|---|---|
  | 1 | 54 | 58 | 46 | 38 |
  | 0 | 52 | 56 | 44 | 36 |

- All eight are distinct. `sync` and `len` are the same for every test in one call, so the 32-bit
  sums `off[2·s2] + sync + 2·s7` are also distinct, and at most one (s7, s2) satisfies 0x1cc. The
  second match that 0xa2's taken arm needs never happens.

## Regenerating

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_ht40.o sc_esptouch_v2.o
    riscv32-esp-elf-objdump -dr --disassemble=ht40_scanning_sync_frame sc_ht40.o
    riscv32-esp-elf-objdump -s -j .rodata.sc_fixed_offset sc_esptouch_v2.o
    python3 <repo>/evidence/c3-snowball-07/smartconfig/proofs/tools/cfgq.py sc_ht40.o ht40_scanning_sync_frame \
        a2:a4 1cc:s8 1c0:a3 1c8:a3 ba:s7 1ba:s0 1ba:s2 --preds 94 19e 1b0 1ba 80
    python3 <repo>/evidence/c3-snowball-07/anchor-audit/anchorrefs.py sc_fixed_offset sc_sync_frame --archives <the 17 pinned archives>
