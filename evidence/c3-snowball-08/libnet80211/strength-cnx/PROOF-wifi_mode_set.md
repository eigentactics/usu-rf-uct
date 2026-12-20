<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# wifi_mode_set 0x122 never falls through; 0x128 is never reached

Author: strength-cnx (claude/n80-s-cnx), 2026-12-20.
**Review.** Approved with text changes by infeasible review 53 (2026-12-20); this revision applies them. Archive: the pinned C3
`libnet80211.a` (sha256 `ce1d11b7…1290`), member `ieee80211.o`, section `.text.wifi_mode_set`.
Offsets are from the function start.

## Sites

| Site | Instruction | Observed | Claim |
|---|---|---|---|
| 0x122 | `beq s1,a5,.L141` (a5 = 3) | taken only | the fall-through (s1 ≠ 3) is infeasible |
| 0x128 | `bne s1,a5,.L133` (a5 = 1) | never executed | unreachable: its only predecessor is 0x122's fall-through |

The argument uses only this body's registers and control flow. It needs no caller, global-state,
task or callback fact, so the domain sentence is not used.

## Argument

**References from outside the body (review 53, C0).** An all-offset, anchor-resolving census
(`reloc_census.py`; review 53 item 1 with its own tool) lists every relocation in the 17 pinned
archives that names the body or lands in its `.text.<name>` section through any local, anchor or
section symbol, at any addend. It finds only four `R_RISCV_CALL` at offset 0, three from `wifi_set_mode_process` and one from
`wifi_start_process`. No address is taken, and no reference enters
the body anywhere but its start.


1. **s1 is the entry a0, for the whole body.** `mv s1,a0` at 0xa. The only other writes to s1 are the
   prologue spill (`sw s1,36(sp)` at 0x2) and the epilogue reload at 0x86, after which the body
   returns. Every call in between (`wifi_create_sta`, `wifi_destroy_sta`, `wifi_log`, and the
   indirect calls through `net80211_funcs` +192/+196) is a psABI call, and s1 is callee-saved.
   Those two table slots hold `wifi_create_softap` and `wifi_destroy_softap`
   (`net80211_softap_funcs_init` stores them at `net80211_funcs`+128+64/+68) or zero, and zero is
   tested before each call (0x34, 0xb8, 0xce).

2. **Entry dispatch on a0 (= s1):**
   - 0xc `beq a0,2 → .L134` (0xbe);
   - 0x10 `bltu 2,a0 → .L135` (0x76);
   - 0x14 `beqz a0 → .L136` (0x8c);
   - fall-through into `.L137` (0x16) with a0 ≤ 2, a0 ≠ 2 and a0 ≠ 0, so **a0 = 1**.

   `.L135`: `beq a0,3 → .L137` (0x7c), otherwise return with 258. No call runs between entry and
   0x7c on that path, so a0 is still the entry value. `.L137` is therefore entered with
   **s1 ∈ {1, 3}**.

3. **`.L134` (0xbe) is entered with s1 ∈ {2, 3}.** Its predecessors are exactly:
   - 0xc (s1 = 2);
   - 0x2c `bne s1,1 → .L134`, inside `.L137`, so s1 ∈ {1, 3} \ {1} = {3}.

   No other instruction targets 0xbe.

4. **`.L140` (0x120) is entered with s1 = 3.** Its only predecessor is 0xd8 `bne s1,2 → .L140`,
   reached only from `.L134` (0xbe..0xd8 is straight-line apart from the two early returns at 0xce
   and 0xd4). So s1 ∈ {2, 3} \ {2} = {3}.

5. **0x122 `beq s1,3` is always taken**, so its fall-through to 0x126/0x128 is infeasible. 0x128 has
   no other predecessor (nothing targets 0x126 or 0x128), so it is never reached.

## Reproduce

From the repository root, with ESP-IDF v6.1.1 sourced:

```sh
REPO=$PWD; A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a   # sha256 ce1d11b7…1290
D=$(mktemp -d); cd $D && ar x $A ieee80211.o ieee80211_api.o
riscv32-esp-elf-objdump -dr --disassemble=wifi_mode_set ieee80211.o
riscv32-esp-elf-objdump -dr --disassemble=net80211_softap_funcs_init ieee80211_api.o
# CFG check: with 0x122 pinned taken, 0x128 becomes unreached and nothing else changes
RD_TOOLS=$REPO/evidence/c3-snowball-08/infeasible-review-16/argaddr_verify \
  python3 $REPO/tools/pinned_cfg.py ieee80211.o wifi_mode_set 122:taken
#   0x122 beq lost ['fall']
#   0x128 bne lost ['fall', 'taken'] (unreached)
```

`RD_TOOLS` points at the directory that ships review 05's unmodified `rd.py`.

## Effect

With both sites approved, `wifi_mode_set` (`branch_coverage` 11/13) has every other site two-way
(`verify.py --case-edges`, 10 cases) and can move partial → strong.
