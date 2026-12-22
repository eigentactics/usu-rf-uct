<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ieee80211_recv_action 0x94: a dispatch-table slot is never NULL (for review)

Author: claude/a1222-n80, 2026-12-22. Archive: pinned C3 `libnet80211.a` (`ce1d11b7…1290`), member
`ieee80211_action.o`.

## Site

0x94 `bnez a5,.L58` tests the handler loaded from a dispatch table. The fall-through (0x96 `li a0,0`)
needs a NULL slot. Fixture case 4, a zeroed slot, is labelled beyond domain.

## The tables

- The receive-side tables are five static objects of `ieee80211_action.o`, each in its own
  `.data.*_recv_action` section:

  | Anchor | Size | Entries |
  |---|---|---|
  | `.LANCHOR5` | 12 | 3 |
  | `.LANCHOR6` | 4 | 1 |
  | `.LANCHOR9` | 136 | 34 |
  | `.LANCHOR7` | 8 | 2 |
  | `.LANCHOR8` | 4 | 1 |

  The anchors are resolved from the member's symbol table: `.LANCHOR5..9` are section-local
  symbols at value 0 of sections 19, 23, 27, 31 and 35.
- They have no global symbol.
- **Initial values.** Every word holds an `R_RISCV_32` relocation to `recv_inval`, a defined
  function: 3 + 1 + 34 + 2 + 1 relocations, one per word.

## Who can address them

This is an all-archive relocation census over the 17 pinned archives (`objdump -r`). It covers any
relocation whose symbol is one of the five anchors, or one of the five section symbols, at any addend.
It finds only:
- `ieee80211_recv_action_register`: one HI20/LO12 pair per table (10 relocations);
- `ieee80211_recv_action`: one HI20/LO12 pair per table (10 relocations).

Nothing else forms these addresses. They are static, so no ROM code or other member can name them.
Neither function passes a table address to a callee or stores it to memory:
- register computes the slot address and stores into it;
- recv_action loads a slot and jumps to it.

So the only writes to any slot are the register function's stores.

## The register function's stores

`ieee80211_recv_action_register(category a0, index a1, handler a2)` stores a2. It stores only within
each table's bounds:
- category 3: index ≤ 2;
- category 4: index ≤ 33;
- category 7: index 0;
- category 8: index ≤ 1;
- category 127: index 0.

Any other category or index returns −1 without a store.

Its 11 call sites (census: 11 `R_RISCV_CALL`; no address taken; not ROM-bound; not named by ESP-IDF)
each form a2 with a HI20/LO12 pair naming a defined function in libnet80211 immediately before the call.
One of them (`ieee80211_recv_action_unregister`) passes `recv_inval`. No call passes a register that
could be 0.

## The reads

recv_action reads each table only after a bound that matches the register bounds above:
- 0x70: index ≤ 2;
- 0xb6/0xba: index ≤ 33;
- 0xa0: index ≤ 1;
- 0x8a: index 0;
- category 127: index 0 (no index).

Out-of-range indices go to 0x48, which jumps to `recv_inval` without a table load. So every load at
0x82, 0x90 or 0x64 reads a slot that holds `recv_inval` or a handler stored by the register function.
Neither is 0. 0x94's fall-through is infeasible.

Facts used: relocations, the symbol table and register dataflow only. No task or callback argument is
needed: no store can write 0, whatever the interleaving.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a; D=$(mktemp -d); cd $D && ar x $A ieee80211_action.o
riscv32-esp-elf-readelf -sW ieee80211_action.o | grep LANCHOR
riscv32-esp-elf-objdump -r ieee80211_action.o | grep -E 'recv_inval|LANCHOR(5|6|7|8|9)$'
riscv32-esp-elf-objdump -dr --disassemble=ieee80211_recv_action --disassemble=ieee80211_recv_action_register ieee80211_action.o
while read sha p; do riscv32-esp-elf-objdump -r $IDF_PATH/$p; done < $OLDPWD/tools/c3-radio-archives.sha256 \
  | grep -E 'ieee80211_recv_action_register$'      # 11 R_RISCV_CALL
```
