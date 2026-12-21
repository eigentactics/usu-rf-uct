<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# scan_profile_check 0x618 is never taken; 0x820 never falls through

Author: strength-cnx (claude/n80-s-cnx), 2026-12-20.
**Review.** Approved with text changes by infeasible review 53 (2026-12-20); this revision applies them. Archive: the pinned C3
`libnet80211.a` (sha256 `ce1d11b7…1290`), member `ieee80211_scan.o`, section
`.text.scan_profile_check`. Offsets are from the function start. The body has no indirect jumps
(`tools/pinned_cfg.py` refuses bodies that do, and accepts this one).

| Site | Instruction | Observed | Claim |
|---|---|---|---|
| 0x618 | `bne a2,a5,.L626` (a5 = 13) | falls through only | taken (a2 ≠ 13) is infeasible |
| 0x820 | `bltu a5,s2,.L801` (a5 = 1) | taken only | the fall-through (s2 ≤ 1) is infeasible |

Both arguments are about values in this frame: callee-saved registers and one stack slot. They use
no global state and no task or callback ordering, so the domain sentence is not needed. They do
not depend on what a received frame contains.

**References from outside the body (review 53, C0).** An all-offset, anchor-resolving census
(`reloc_census.py`; review 53 item 1 with its own tool) lists every relocation in the 17 pinned
archives that names the body or lands in its `.text.<name>` section through any local, anchor or
section symbol, at any addend. It finds only one `R_RISCV_CALL` at offset 0, from `scan_parse_beacon`. No address is taken, and no reference enters
the body anywhere but its start.
Within the body, the predecessor claims below were checked on the whole-function listing, and the
body has no indirect jump.

## 0x618: the stack word at 56(sp) is 5 or 13 there

1. `.L624` (0x606) has one predecessor, 0x5d6 `beq s5,a5,.L624` with a5 = 5. Just before it,
   `.L622` loads `lw s5,56(sp)` (0x5ca) and clears bit 3 (`andi s5,s5,-9`, 0x5d2). So on entry to
   `.L624`, s5 = 5 and the word v at 56(sp) satisfies v & ~8 = 5, that is **v ∈ {5, 13}**.
2. `.L624` calls `scan_reset_cipher_and_akm`, then reloads `lw a2,56(sp)` (0x60e).
   - That callee is a leaf with no stack frame. Its only stores are six byte/halfword stores at
     offsets 508..656 from `g_ic` (`lui`/`addi` with `R_RISCV_HI20`/`LO12_I g_ic`). `g_ic` is a .bss
     object, so it cannot overlap a task stack, and the callee does not touch sp.
   - s5 is callee-saved, so it is still 5 after the call.
   - No other code runs on this task between the two loads. An interrupt handler does not write
     into the interrupted task's frame above sp. Another task could write this frame only through
     a pointer to it. Pointers into this frame escape at these calls only (review 53 S1; none
     through a store), and no receiver keeps one; their writes stay in [55, 56] or [60, 96):
     - 0x2a: `memset(sp+60, 0, 36)`.
     - 0xfa (set up at 0xec/0xee): a1 = sp+55 and a2 = sp+56 to
       `scan_parse_owe_opclass_chan.constprop.0.isra.0` (`ieee80211_scan.o`). It is a frameless leaf
       whose only stores are `sb` through the incoming a1 and a2.
     - 0x1f8 and 0x2ae: a2 = sp+60 to the `wpa_funcs` slot at +60 (`wpa_parse_wpa_ie`;
       ESP-IDF installs `wpa_parse_wpa_ie_wrapper`). It writes only the 36-byte `wifi_wpa_ie_t`
       at sp+60 and keeps no pointer.
     - 0x58c (set up at 0x58a): a1 = sp+56 to the slot at +56 (`wpa_config_parse_string`,
       `src/utils/common.c`). It writes only `*len` and keeps no copy of `len`.
   - **Why the slots hold ESP-IDF's functions (review 53 S3).** `g_ic`+436 is stored only by
     `esp_wifi_register_wpa_cb_internal` +0x16 and `esp_wifi_unregister_wpa_cb_internal` +0x28
     (zero). These are the only offset-436 stores in the archives (`fieldflow.py`, with the
     `ieee80211.o` anchor `.LANCHOR5` as an alias there). The register function is declared only
     in wpa_supplicant's internal `esp_supplicant/src/esp_wifi_driver.h`, so it is not public
     API. ESP-IDF calls it once, from `esp_supplicant_init` (`esp_wpa_main.c`), with its own
     `os_zalloc`ed table filled as above.
   - **Excluded window (review 53 S2; NOTES retail-UB ruling of 2026-12-18).**
     `esp_wifi_unregister_wpa_cb_internal` frees that table (`_free`, slot 176) before it clears
     `g_ic`+436. A call through slot +56 or +60 made with a table pointer loaded before or
     during that free is a retail use-after-free. Executions through it are outside the domain.
   - So a2 = v ∈ {5, 13}.
3. 0x612 `beq a2,s5,.L792` takes v = 5. On the fall-through, v = 13, and 0x618 `bne a2,13` is never
   taken.

## 0x820: s2 ≥ 2 whenever s5 ≠ 0

1. **Every path to 0x81a passes through `.L640` (0x71a).**
   - 0x81a is reached only from `.L647` (0x804..0x816). `.L647` is reached by falling through from
     0x7fc..0x800, or by the `j` at 0x82e in `.L668`.
   - Both lie under `.L642` (0x7f8): `beqz s5,.L668` or its fall-through.
   - `.L642`'s predecessors are 0x730 (in `.L640`'s block 0x71a..0x730) and 0x78e (in `.L641`).
     `.L641` (0x78c) is reached only from 0x726, which is also in `.L640`'s block.
   - No other instruction targets 0x71a..0x830.
2. **`.L640` is entered in one of two states:**
   - from 0x710 `beqz s5,.L640`, with **s5 = 0**;
   - from 0x716 `bgeu a5,s2,.L639` (a5 = 1) not taken, with **s5 ≠ 0 and s2 ≥ 2** (unsigned).
3. **From 0x71a to 0x820, nothing writes s2 or s5.** On these paths s5 is only tested (0x734, 0x798,
   0x7c8, 0x7f8, 0x81a), and s2 is read only at 0x820. The one call on the way to 0x820 is
   `wifi_log` at 0x812, a psABI call; s2 and s5 are callee-saved. An application log hook that runs
   inside it is psABI code too.
4. At 0x81a, s5 = 0 goes to `.L795`. Otherwise s5 ≠ 0, so `.L640` was entered from 0x716 with
   s2 ≥ 2, and 0x820 `bltu 1,s2` is always taken.

## Reproduce

From the repository root, with ESP-IDF v6.1.1 sourced:

```sh
REPO=$PWD; A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a   # sha256 ce1d11b7…1290
D=$(mktemp -d); cd $D && ar x $A ieee80211_scan.o
for f in scan_profile_check scan_reset_cipher_and_akm scan_parse_owe_opclass_chan.constprop.0.isra.0; do
  riscv32-esp-elf-objdump -dr --disassemble=$f ieee80211_scan.o; done
RD_TOOLS=$REPO/evidence/c3-snowball-08/infeasible-review-16/argaddr_verify \
  python3 $REPO/tools/pinned_cfg.py ieee80211_scan.o scan_profile_check 618:fall 820:taken
#   0x618 bne lost ['taken']
#   0x820 bltu lost ['fall']        (no other site changes)
grep -n 'wpa_config_parse_string' $IDF_PATH/components/wpa_supplicant/esp_supplicant/src/esp_wpa_main.c
sed -n '/^char \* wpa_config_parse_string/,/^}/p' $IDF_PATH/components/wpa_supplicant/src/utils/common.c
```

The `wpa_funcs` slot index: `struct wpa_funcs` in
`components/wpa_supplicant/esp_supplicant/src/esp_wifi_driver.h`. `wpa_config_parse_string` is its
15th pointer, so it sits at +56.

## Effect

With both sites approved, `scan_profile_check` (`branch_coverage` 123/125) has every other site
two-way, and can move partial → strong.
