<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-ht-send-action-dispatch: the a0 NULL test of the two registered BA send handlers

Author: strength-ht (libnet80211 fan-out), 2026-12-20. Approved by independent review 52
(2026-12-20, both sites, no changes). The entries are in `tools/infeasible_sites.json`. The
coordinator ruled on 2026-12-20 that this send-side entry NULL test is in scope: no parsing, no frame
fields.

Scope note for the coordinator: these are the two *send-side* handlers registered by
`ieee80211_ht_attach`. The site is the entry NULL test of their first argument. No frame field and no
parsing branch is involved, and no receive-path body is covered. The receive-path BA bodies of this
member are held (README.md).

Archive: `libnet80211.a` sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`.

## Sites

| Body | Site | Instruction | Body's other one-way sites |
|---|---|---|---|
| `ht_send_action_ba_addba` (`ieee80211_ht.o`) | 0xc | `bnez a0`, after `addi sp` and five `sw` | none |
| `ht_send_action_ba_delba` (`ieee80211_ht.o`) | 0xc | `bnez a0`, after `addi sp` and five `sw` | none |

The NULL arm calls `wifi_log`, then `j .`. If approved, both bodies would become `strong` through
`tools/ledger_sync.py`.

## Claim

Both bodies are entered only by the indirect tail jump `jr a5` in `ieee80211_send_action`
(`ieee80211_action.o`). Every path to that jump has passed `beqz a0` with `a0` non-zero, and `a0` is
not redefined afterwards. So the bodies are always entered with `a0 != 0`.

## Argument

1. **Their addresses exist in one place only.** In all 17 pinned archives, the only relocations naming
   either symbol (or its section symbol, or an offset-0 alias) are in `ieee80211_ht_attach`
   (`guardnn/results.txt`, "not claimed" block):
   - `ht_send_action_ba_addba`: HI20 at 0x1e4; LO12_I at 0x1e8 and 0x1f8;
   - `ht_send_action_ba_delba`: HI20 at 0x21c; LO12_I at 0x220.

   There are no calls or tail jumps. Neither name is in the C3 ROM linker scripts or in any ESP-IDF
   source, header, linker script or fragment.
2. **The address only goes into the send-action tables.** In `ieee80211_ht_attach`:
   - For the addba address, `s0` holds only the HI20 part (`lui` at 0x1e4). The full address is
     formed in `a2` by the LO12_I `addi a2,s0,…` at 0x1e8 and again at 0x1f8, once for each of two
     calls to `ieee80211_send_action_register` (0x1f0 with `a0=3,a1=1`; 0x200 with `a0=3,a1=0`).
   - The delba address is built in `a2` (0x21c/0x220) for a third call (0x228, `a0=3,a1=2`).
   - The only calls between 0x1e4 and the epilogue's `lw s0,24(sp)` at 0x230 are these three.

   `ieee80211_send_action_register` is a leaf with no stack frame. Its only stores are `sw a2` into
   one of five tables, after bounds checks:
   - 0x32: `.LANCHOR2`;
   - 0x4c: `.LANCHOR0 + 4*a1` with `a1 <= 2`, or `.LANCHOR3 + 4*a1` with `a1 <= 1`, or
     `.LANCHOR4 + 4*a1` with `a1 <= 33`;
   - 0x58: `.LANCHOR1`.

   These anchors are `ieee80211_action.o`'s local sections:
   - `.data.vendor_send_action` (4 bytes);
   - `.data.ba_send_action` (12);
   - `.data.sa_query_send_action` (8);
   - `.data.public_send_action` (136);
   - `.data.ht_send_action` (4).

   Each bound keeps the store inside its table.
3. **Only `ieee80211_send_action` reads the tables.** The anchors are local symbols of
   `ieee80211_action.o`, so no other member can name them. Within that member, the only relocations
   naming `.LANCHOR0`–`.LANCHOR4` are in `ieee80211_send_action_register` (stores, step 2) and
   `ieee80211_send_action` (address formation at 0x32/0x36, 0x42/0x4a, 0x56/0x5a, 0x6a/0x72,
   0x80/0x88). The tables' initial contents are relocations to the local `send_inval` only
   (`.rela.data.*_send_action`). Nothing else copies a table word anywhere.
4. **The dispatcher guards `a0` before jumping.** In `ieee80211_send_action`, every table word is
   loaded into `a5` (`lw a5,0(a5)` at 0x36, 0x50 and 0x5a), and each of those paths falls to `.L26`:

       5e: beqz a0, .L18      (.L18: li a0,1; ret)
       60: beqz a5, .L18
       62: jr   a5            (.L28)

   - The only other way into `.L28` is `j .L28` at 0x20. On that path `a5` is `send_inval` (0x18/0x1c),
     reached after `beqz a0, .L18` at 0x16.
   - `a0` is not written between the test at 0x5e and the jump at 0x62.
   - `jr a5` is a tail jump that leaves `a0`–`a7` as they are, so the handler's entry `a0` is the
     tested non-zero value.
5. **The site tests that entry value.** In both bodies, instructions 0x0–0xa are `addi sp,sp,-48` and
   `sw` of `ra`, `s0`–`s3`. `a0` is unchanged when `bnez a0` executes at 0xc.

## Domain points

- **Callers.** The claim holds for any caller of `ieee80211_send_action`, because the guard is inside
  the dispatcher. That includes every flash caller, and the mask ROM if any slot reached it. It holds
  for any value of the other arguments.
- **Concurrency.** It doesn't matter whether another task re-registers or unregisters a handler
  concurrently, because whichever word is jumped to, `a0` was tested in a register. Registers aren't
  shared between tasks, ISRs or callbacks, and there is no call between the test and the jump.
- **Out-of-table indices.** Indices that would read outside a table are rejected before the load
  (`bltu` at 0x3e, 0x66, 0x7c; `bnez a2` at 0x30, 0x54). The jump can therefore only target a table
  word.
- **No faults-first and no retail-UB reliance.**

## Reproduction

Disassembly commands; the listings themselves are not committed:

    A=~/esp/esp-idf/components/esp_wifi/lib/esp32c3/libnet80211.a   # sha256 ce1d11b7…1290
    D=$(mktemp -d); (cd $D && ar x $A ieee80211_ht.o ieee80211_action.o)
    riscv32-esp-elf-objdump -dr --disassemble=ieee80211_send_action $D/ieee80211_action.o
    riscv32-esp-elf-objdump -dr --disassemble=ieee80211_send_action_register $D/ieee80211_action.o
    riscv32-esp-elf-objdump -dr --disassemble=ieee80211_ht_attach $D/ieee80211_ht.o
    riscv32-esp-elf-objdump -dr --disassemble=ht_send_action_ba_addba $D/ieee80211_ht.o
    riscv32-esp-elf-readelf -sSrW $D/ieee80211_action.o

The relocation census is in `guardnn/results.txt`. Regenerate it with `guardnn/results.sh`.
