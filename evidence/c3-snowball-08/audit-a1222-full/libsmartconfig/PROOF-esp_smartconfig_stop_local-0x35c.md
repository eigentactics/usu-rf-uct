<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# esp_smartconfig_stop_local 0x35c is never taken (from the approved SnifGlob+20 fact)

Author: a1222-scmesh (claude/a1222-scmesh), 2026-12-22, audit A-1222-full finding 88. Archive: the
pinned C3 `libsmartconfig.a`, member `sc_sniffer.o`; offsets from `esp_smartconfig_stop_local`.

This note adds no new fact. It applies the fact that review 32 approved for 0x286 and 0x31a
([PROOF-snifglob-state.md](../../../c3-snowball-07/smartconfig/proofs/PROOF-snifglob-state.md),
[review 32](../../../c3-snowball-07/smartconfig/infeasible-review-32/REVIEW.md)): **the word
SnifGlob+20 only ever holds 0, 1 or 3**, and the 0xec word load of s0+20 into a5 (s0 = &SnifGlob) is the only
definition of a5 on the path to the state dispatch.

## The site

| Site | Instruction | Outcome claimed unreachable |
|---|---|---|
| 0x35c | a branch to 0x4e when a5 != a2 (a2 = 3, a2 set to 3 at 0x35a) | taken (to 0x4e, the exit) |

## Argument

1. **How 0x35c is reached.** 0x35a (`.L54`) has one predecessor: the taken arm of 0x286
   a branch to 0x35a when a5 != a3 (`.L54` has a single branch relocation, at 0x286, and 0x358 ends in an
   unconditional jump, so nothing falls into 0x35a). 0x286 is reached only through .L52 (0x284), whose
   only predecessor is the taken arm of 0x1c6 a branch to 0x284 when a5 != a4 (a4 = 1), which is reached only through
   the taken arm of 0xee a branch to 0x1c4 when a5 is non-zero (review 32's text). So 0x35c runs only when the word is not 0
   (0xee), not 1 (0x1c6) and not 2 (0x286).
2. **a5 is unchanged.** The instructions on that path after 0xec are 0xee, 0x1c4 (a4 set to 1), 0x1c6,
   0x284 (a3 set to 2), 0x286, 0x35a (a2 set to 3): none writes a5. a5 at 0x35c is the 0xec load (the same
   reaching-definition fact review 32 approved for 0x286).
3. **The fact.** The word is in {0, 1, 3}. Excluding 0, 1 and 2 leaves 3, so a branch when a5 != 3 is never
   taken; only the fall-through (0x360, the state-3 teardown) runs.

The fall-through is witnessed by in-domain cases (state 3, as `sc_recv_callback_broadcast` 0xb6 and
`sc_recv_callback_ht40_ctrl` 0xee store). The taken arm was counted only through cases whose
SnifGlob+20 held a fixture fill pattern (audit A-1222-full); those cases are labelled beyond domain by
the wave49 global screen (a1222-sc), which admits only {0, 1, 3} for this word.

Same assumption as review 32, outside the claim: no out-of-bounds write from another object lands
in SnifGlob.

## Status

Listed in `tools/infeasible_sites.json` on the coordinator's instruction of 2026-12-22 (audit
A-1222-full fix lane: "add esp_smartconfig_stop_local 0x35c to infeasible_sites only via its existing
approved 0x286 proof's stated fact"), citing review 32. The reviewer may confirm steps 1 and 2 with
`tools/pinned_cfg.py sc_sniffer.o esp_smartconfig_stop_local 286:taken` and the relocation list of
`.L54`.
