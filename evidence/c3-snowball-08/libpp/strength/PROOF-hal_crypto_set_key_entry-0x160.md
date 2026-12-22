<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# hal_crypto_set_key_entry 0x160 never falls through; 0x3a unreached by dominance

Author: pp-strength (`claude/pp-strength`), 2026-12-21. Desk only.
**Review.** Infeasible review 60 (2026-12-21) approved 0x160 with text changes, which this revision
applies, and answered that 0x3a is unreachable in domain by dominance alone (below).
Archive: the pinned C3 `libpp.a` (sha256 `cc2a0cf5…6b8c4b16333`), member `hal_crypto.o`. Offsets
are from the start of `hal_crypto_set_key_entry`. Ledger before this proof: 5/9, partial.

| Site | Instruction | Observed (in-domain cases) | Claim |
|---|---|---|---|
| 0x160 | `beq s0,s1,.L3` | taken only (to 0x1ac) | the fall-through (0x164: `free(s0)` as a tail call) is infeasible |

**Basis.** This is an intraprocedural corollary of the approved 0x24 entry in
`tools/infeasible_sites.json` (`PROOF-keyalign`, infeasible review 18): 0x24 `beqz a5,.L13` always
branches, because every key pointer that reaches the body is 4-byte aligned under the default
sdkconfig. The claim here holds exactly as far as that entry does. If 0x24 is withdrawn, this site
is withdrawn with it. It uses no task ordering, callback, allocator or writer census.

## 1. Registers at entry to the shared tail

- 0x1a `mv s1,a1` is the only write to s1 before the epilogues.
- s0 is written at exactly two places before the epilogues:
  - 0x38 `mv s0,a0`, the allocator result on the unaligned-key path (0x24 falls through);
  - 0x17e `mv s0,a1` (`.L13`), on the aligned-key path (0x24 taken).
- Every other write to s0 or s1 is an epilogue reload: 0x166/0x16a after 0x160 falls through, and
  0x1ae/0x1b0 after it is taken.

Check (objdump without aliases; any instruction with s0 or s1 as its first operand, less stores
and branches):

    riscv32-esp-elf-objdump -d --no-show-raw-insn -M no-aliases \
      --disassemble=hal_crypto_set_key_entry hal_crypto.o \
      | grep -E "\s(s0|s1|fp)," \
      | grep -vE "^\s*[0-9a-f]+:\s+(c\.)?(sw|swsp|sh|sb|beq|bne|beqz|bnez)\b"

The output is exactly 0x1a, 0x38, 0x166, 0x16a, 0x17e, 0x1ae and 0x1b0. The filter is checked on
a known positive: it reports the writes at 0x1a and 0x38.

**a1 at 0x17e is the entry a1.** The path 0x0 → 0x24 (taken) → 0x17e writes only sp, s1..s5 and a5
(plus prologue stores). No instruction writes a1 (0x14 `andi a5,a1,3` and 0x1a only read it). So at
0x17e, s0 = s1 = the caller's key pointer.

## 2. s0 = s1 holds from 0x180 to 0x160

0x180 `j .L4` enters the shared tail 0x56..0x160. Inside it:
- no instruction writes s0 or s1 (§1);
- the calls are `wifi_log` (0x8c; on the aligned path it is reached only on the 0x5a fall-through,
  itself approved infeasible) and `memcpy` (0x158). Both are psABI calls, and s0/s1 are
  callee-saved. Review 60 also checked the retail-linked `memcpy` (IRAM, 0xd2 bytes): it is a leaf
  that never writes s0, s1 or sp;
- `memcpy`'s destination at 0x158 is the MMIO key window (0x60034408 + 40·idx). It does not alias
  the stack, and in any case 0x160 compares registers, not the saved slots.

0x160's sole predecessor is 0x15c, in the straight-line block `.L10` (0xec)..0x160. Every path
into the tail from 0x56 reaches it (through the join points `.L6`, `.L21`, `.L8` and `.L10`, and
`.L7`/`.L9` at 0x182..0x1aa, which jump back to 0xd2/0xd4) with no write to s0 or s1.

## 3. Conclusion

0x24 is approved as always taken in domain, so every in-domain execution reaches 0x160 with
s0 = s1, and `beq s0,s1` branches to `.L3`. The fall-through, which frees the copy buffer, runs only
on the unaligned-key path. That path exists only in the beyond-domain fixture cases 4, 5, 6, 8 and
10 (`domain_label`: "key not 4-byte aligned"), which are also the only cases that take 0x160's
fall-through.

**CFG cross-check.** `tools/pinned_cfg.py hal_crypto.o hal_crypto_set_key_entry 24:taken` (RD_TOOLS
= `evidence/c3-snowball-07/smartconfig/logguards/tools/review-05`) reports that 0x24 loses its
fall-through and that 0x3a becomes unreached. It reports nothing for 0x160 because CFG pinning does
not track register equality. §1–§2 supply that part.

## 4. 0x3a: unreached under the 0x24 entry (dominance only)

0x3a lies in the block 0x28..0x3a, whose only entry is 0x24's fall-through: there is no label in
0x28..0x55, no relocation into it, and no other branch targets it. The block `.L5` (0x72..0x82) has
0x3a as its only predecessor. With 0x24 pinned taken, neither arm of 0x3a is reached
(`pinned_cfg.py ... 24:taken`: "0x3a beqz lost ['fall', 'taken'] (unreached)"; review 60's own CFG
agrees, and its unpinned CFG reaches both arms as a positive control). This is a control-flow fact
only: it makes no claim about the value 0x3a tests, and it is withdrawn with the 0x24 entry.

## Reproduce

    ar x $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a hal_crypto.o
    riscv32-esp-elf-objdump -dr --disassemble=hal_crypto_set_key_entry hal_crypto.o
    python3 -B tools/regress.py --archive libpp.a --case-edges DIR hal_crypto_set_key_entry
    # DIR/hal_crypto_set_key_entry.json: 0x160 -> 0x1ac in cases 0-3, 7, 9 (in domain);
    # 0x160 -> 0x164 only in cases 4, 5, 6, 8, 10 (beyond_domain: key not 4-byte aligned)
