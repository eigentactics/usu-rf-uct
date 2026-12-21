<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 60: libpp hal_crypto_set_key_entry 0x160 (and the 0x3a dominance question)

Reviewer: independent (review 60), 2026-12-21. Read-only on the repo.
Subject: branch `claude/pp-strength` @ 9b1827cc,
`evidence/c3-snowball-08/libpp/strength/PROOF-hal_crypto_set_key_entry-0x160.md`.

Pinned inputs: libpp.a `cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333`
(checked; matches `sdk/c3-radio-archives.sha256`). Member `hal_crypto.o`, section
`.text.hal_crypto_set_key_entry` (file offset 0xc6, size 0x1be). Toolchain esp-15.2.0_20251204.
C3 ROM ELFs rev0/rev3/rev101 (esp-rom-elfs 20260528). Retail cross-check: `c3_diagnostic.elf`
(sha256 `fcb603d9ee3292ff...`).

Method: my own scripts in `work/` (`cfg_lib.py`/`cfg.py` CFG with optional arm pinning;
`rd.py` reaching definitions of s0, s1, a1 over the reachable, pinned CFG; calls clobber only
caller-saved registers). They parse `objdump -M no-aliases` and do not use symbol comments.

## Site 0x160 `beq s0,s1,.L3` (fall-through = tail-call `free(s0)`). Verdict: APPROVE-WITH-CHANGES

Independent results:
- **CFG.** 0x160's only predecessor is 0x15c (straight-line block .L10 0xec..0x160). With 0x24
  pinned taken, 0x0..0x24 -> 0x17e -> 0x180 `c.j .L4` -> shared tail 0x56..0x160.
- **Writes to s0/s1** (no-aliases census, filter positive on 0x1a/0x38): 0x1a `mv s1,a1`,
  0x38 `mv s0,a0`, 0x17e `mv s0,a1`, and epilogue reloads 0x166, 0x16a, 0x1ae, 0x1b0. Matches §1.
- **a1** is not written on 0x0..0x24 or before 0x17e; reaching-definitions gives a1 = entry at
  both 0x1a and 0x17e.
- **Reaching definitions at 0x160**, 0x24 pinned taken: s0 = {0x17e}, s1 = {0x1a}, both copies
  of entry a1, so s0 == s1 and the branch is always taken. Unpinned: s0 = {0x17e, 0x38}, which
  shows the result depends on the 0x24 entry exactly as the proof says.
- **Calls on the pinned path:** only memcpy at 0x158 (wifi_log at 0x8c needs 0x5a fall-through,
  itself approved infeasible, review 34, and impossible here anyway because s0 = aligned key).
  Beyond the psABI argument: the retail-linked memcpy (IRAM 0x40387d06, 0xd2 bytes) is a leaf
  that never writes s0, s1 or sp (62 instructions; the grep finds its two `c.jr ra`).
  In the retail image the branch sits at +0x15c (relaxed) with the same `beq s0,s1`.
- **0x24 basis.** `tools/infeasible_sites.json` holds hal_crypto_set_key_entry 0x24 (PROOF-keyalign,
  infeasible-review-18, reviewed 2026-12-18; default sdkconfig, WAPI and 11R off, private
  esp_wifi_driver.h APIs out of domain). Review 18 approves the not-aligned fall-through as
  infeasible. The 0x160 claim inherits that domain and must be withdrawn with it, as stated.
- **References into the body.** In `hal_crypto.o` no relocation outside the body's own rela
  section names the section symbol, the function or any of its local labels. The only label-
  carrying relocs inside the body are its own branches, all of which my CFG contains. There is no
  label in 0x28..0x55. Over the 9 esp32c3 wifi/bt archives (libbtdm_app, libbtdm_app_flash,
  libcore, libespnow, libmesh, libnet80211, libpp, libsmartconfig, libwapi), the only outside
  reference is `wdev.o` `R_RISCV_CALL hal_crypto_set_key_entry + 0`. Review 18 also covered all
  19 archives and the PROGBITS word scans.
- **ROM.** No `hal_crypto*`/`*key_entry` symbol in the C3 rev0/3/101 ROM ELFs (grep positive:
  memcpy, ppTask found). No hal_crypto entry in `esp_rom/esp32c3/ld`. The body is not ROM-bound
  and has no ROM callers.
- **Mutation controls** (byte-patched copies of hal_crypto.o; both flip `rd.py` to FAIL):
  M1 0x17e `c.mv s0,a1` -> `c.mv s0,a2` (0x842e -> 0x8432); M2 0x152 `c.mv a2,s2` ->
  `c.mv s1,s2` (0x864a -> 0x84ca); for M2 s1 at 0x160 becomes {0x152}.

Required changes (wording only; none affects the result):
1. §2: wifi_log (0x8c) is reached both from 0x5a's fall-through and from 0x3a taken (.L5 0x72 ->
   .L20 0x86). Say "on the aligned path, only on the 0x5a fall-through".
2. §2: 0x160 has one predecessor, 0x15c. The straight-line block is .L10 (0xec)..0x160, not
   0x94..0x15c (0xca branches to .L7; .L21, .L8 and .L10 are join points). Replace the sentence
   with "sole predecessor 0x15c; all paths into the tail from 0x56 reach it with no s0/s1 write".
3. Optional: record that the linked memcpy is a leaf with no s0/s1 writes (above), alongside the
   psABI argument.

## Question: is 0x3a unreachable in domain purely by dominance? Answer: YES

0x3a `c.beqz a0,.L5` lies in the block 0x28..0x3a, whose only entry is the fall-through of 0x24.
There is no label in 0x28..0x55, no relocation into it, and no other branch targets it. My CFG
gives pred(0x28) = {0x24} and a straight chain 0x28 -> ... -> 0x38 -> 0x3a. The memset/memcpy at
0x40/0x4e and .L5 (0x72..0x82, pred only 0x3a) are reached the same way. With 0x24 pinned taken,
0x28..0x52 and 0x72..0x82 are unreachable. This matches `pinned_cfg.py ... 24:taken`
(`0x3a beqz lost ['fall','taken'] (unreached)`). As a positive control, the unpinned CFG reaches
all of them. So both arms of 0x3a are infeasible under the approved 0x24 entry by dominance
alone, with no claim about what 0x3a tests. (This answers only the control-flow question. It is
not a verdict on any held 0x3a proof.)

## Artefacts
`work/`: `hal_crypto.o`, `f.dis`, `na.dis`, `cfg.py`, `cfg_lib.py`, `rd.py`, `full.txt`,
`pin24.txt`, `m1.o`/`m2.o` and their `.dis`, `rmc.dis` (retail memcpy), `ar/` (extracted archives).

The `work/` artefacts are not shipped.
