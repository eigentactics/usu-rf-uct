<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ieee80211_setup_ratetable 0xe2: the user rate mask vap+416 is 0 (for review; heap caveat)

Author: claude/a1222-n80, 2026-12-22. Archive: pinned C3 `libnet80211.a` (`ce1d11b7…1290`), member
`ieee80211_phy.o`.

## Site

0xde `lw a5,416(s0)`, then 0xe2 `beqz a5,.L46`. The fall-through (0xe4 `and s1,s1,a5`) needs
vap+416 ≠ 0. s0 is the entry a0, the vap (`mv s0,a0` at 0x1a). Fixture cases with a non-zero mask
(33–40, 43–50, 53–60 among the band-1 cases) are labelled beyond domain.

## Argument

1. **Allocation.** Every vap is allocated zeroed:
   - wifi_create_sta +0x26..+0x2e: `li a0,580`, then calls g_osi_funcs_p+372, which is `_wifi_zalloc`
     (offsetof in ESP-IDF's wifi_os_adapter.h);
   - wifi_create_softap: the same allocation.
2. **Direct stores.** Over libnet80211 (`objdump -dr`), the only store whose immediate covers
   +416..+419 is ieee80211_set_user_sup_rate +0x32 (`sw a1,416(a0)`).
3. **That writer never runs.**
   - No relocation in the 17 pinned archives names ieee80211_set_user_sup_rate or its section.
   - No C3 ROM linker script binds it, and no ESP-IDF v6.1.1 source names it.
   - It is `no-c3-caller` in `../dispositions.json`, and its non-execution is already approved
     (site 0x52, PROOF-ieee80211_setup_ratetable §4).

## Wider census (review 71)

Over the wifi, coex, phy and BT archives, the covering-store census of +416..+419 adds rows whose
base is not a vap:
- libpp pm_coex_separate_connectionless_window +0x1ea: base is libpp's own static `.LANCHOR0`;
- libsmartconfig TOUCH_Deal_with +0x45c and +0x56c: byte 418 through a smartconfig-private pointer
  loaded from a static;
- ROM rom_write_txrate_power_offset (rev3 and rev101): a register block.

Classing these bases is itself a points-to statement. Review 71: CONDITIONAL on a vap points-to
lemma.

## Caveat (why this is for review, not closed)

The step from §2 to "no other write" is a per-offset direct-store scan. It is not a points-to lemma.
A store through an interior pointer, or a block copy, could reach vap+416 without naming offset 416:
- memcpy/memmove from a known vap offset;
- embedded timers;
- the escape set measured in `../pointsto/DEBT-pointsto.md`, where vap is in ESC from the first pass.

The writer-census traps note (2026-12-20) says such a claim needs a points-to lemma, or it is
recorded as analysis debt. I record it here as a proof candidate with that dependency explicit. If
the reviewer applies the trap, 0xe2 stays one-way debt and the labels stand. The labels are
fail-closed either way: no case shows a writer that produces a non-zero mask.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-objdump -dr $A | awk '/^[0-9a-f]+ <[^.].*>:$/{f=$2} /\ts[bhw]\t[a-z0-9]+,41[6-9]\(/{print f,$0}'
while read sha p; do riscv32-esp-elf-objdump -r $IDF_PATH/$p; done < tools/c3-radio-archives.sha256 | grep -E "R_RISCV_\S+ +ieee80211_set_user_sup_rate"   # none
riscv32-esp-elf-objdump -dr --disassemble=wifi_create_sta $A
```
