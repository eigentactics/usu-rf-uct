<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: set_rx_sense one-way sites in the default domain (audit A-1222)

Status: **approved** (independent Claude reviewer (coordinator-run), infeasible-review-70, 2026-12-22,
with the single-task premise below added as asked; `REVIEW-70.md`). Author: a1222-phy, 2026-12-22.

Body: libphy.a (sha256 65d3591a…) `phy_feature.o` `.text.set_rx_sense`, offset 0. Sites are body offsets.

Claim: in the default domain, sites 0x3a, 0x5a, 0x78, 0xb4, 0x19e, 0x1c8, 0x202 and 0x22a each take only
one outcome, and 0x1cc and 0x206 are never reached (their reviewed infeasible-review-04 proofs, which
hold for every int8 argument, are unaffected).

| site | branch (paraphrased) | only outcome in domain | why |
|---|---|---|---|
| 0x3a | branch if s0 ≠ 0 | taken (0x13e) | s0 = a0 ≠ 0 |
| 0x5a | branch if s0 ≠ 0 | taken (0x152) | s0 ≠ 0 |
| 0x78 | branch if s0 ≠ 0 | taken (0x168) | s0 ≠ 0 |
| 0xb4 | branch if s0 = 0 | fall-through (0xb6) | s0 ≠ 0 |
| 0x19e | branch if s0 = 0 | fall-through (0x1a2) | s0 ≠ 0 |
| 0x22a | branch if s0 = 0 | fall-through (0x22c) | s0 ≠ 0 |
| 0x1c8 | branch if 680 ≥ a5 (unsigned) | taken (0x1ce) | a5 ≤ 654 on every path to 0x1a4 |
| 0x202 | branch if 32 ≥ a4 (signed) | taken (0x208) | a4 < -1 on every path to 0x1ee |

## Premise 1: the argument (a0 = s0) is in [-99, -65]

- Retail direct callers of `set_rx_sense` in the pinned archives (relocations `R_RISCV_CALL set_rx_sense`):
  libnet80211 `ieee80211_sta.o` `reset_cs_thres`+0x22 and `update_cs_thres`+0x6e, and librftest
  `wifi.o`+0x1c42. No other archive, no ESP-IDF source or header and no C3 ROM linker script names it,
  and no data relocation takes its address. ESP-IDF links librftest only with
  `CONFIG_ESP_PHY_ENABLE_CERT_TEST` (esp_phy/CMakeLists.txt; Kconfig default n): out of the default domain.
- `reset_cs_thres` passes the constant -99 in a0.
- `update_cs_thres` passes the signed byte at `g_dynamic_cs`+8 after storing v = (int8)(x - g[3]) there and then,
  if v < g[0], g[0], else if g[1] < v, g[1] (0x54..0x66). The result is in [g[0], g[1]] when g[0] ≤ g[1].
- `g_dynamic_cs` is `.data.g_dynamic_cs` in ieee80211_sta.o (12 bytes, initialised `9d bf 00 0f 00 00 00 00 9d 00 00 00`):
  g[0] = -99, g[1] = -65. Its references, anchor-aware: `.LANCHOR18` (= `.data.g_dynamic_cs`+0, symbol 13 of
  ieee80211_sta.o, section 102) is used only by `reset_cs_thres` and `update_cs_thres`; the global symbol
  `g_dynamic_cs` has no relocation in any pinned archive (`nm -A` over esp_wifi, esp_phy, esp_coex and bt
  controller archives shows only its definition). Those two functions store to +2, +4 and +8 (sb/sw) only.
  So g[0] and g[1] keep their initial values, and every in-domain argument lies in [-99, -65] (sign-extended).
- Another task's `reset_cs_thres` storing -99 to +8 between update_cs_thres's store and its reload is in range too.
- **Premise S (single task; review 70).** `update_cs_thres` stores the unclamped v to +8 at 0x54 and reloads
  +8 at 0x6a, so two *concurrent* `update_cs_thres` executions could hand one of them the other's unclamped
  value. This proof assumes ESP-IDF's default task model, in which every execution of `update_cs_thres`
  runs in the one Wi-Fi (pp) task: its only caller is `sta_recv_mgmt` (+0x1dc), reached only from
  `sta_input`, whose callers are `sta_rx_cb` (registered by `wifi_create_sta` as the station receive
  callback, run by the pp task's receive processing), `ampdu_dispatch` (from `ampdu_dispatch_*`, i.e.
  `ieee80211_ampdu_reorder` and other receive-path callers, and the reorder age-out
  `ieee80211_ampdu_age_handle`, a `g_timer_info` handler that `ieee80211_timer_do_process` runs after
  `ieee80211_timer_process` posts it to the pp task with `pp_post`) and the ROM `net80211_funcs` slot
  (the same receive path). One task cannot interleave with itself, so the reload at 0x6a sees its own
  clamped store; a `reset_cs_thres` from another task stores the in-range -99 (above).

## Premise 2: the read_hw_noisefloor result (nf) is in [-1024, -1]

`phy_reg.o` `read_hw_noisefloor`, branch-free: a0 = MMIO[0x6001c08c]; a0 &= 0xfff; slli/srai 16 (no change,
bit 15 clear); a0 -= 0x1000 → [-4096, -1]; srai 2 → [-1024, -1]. `srx_domain.py` runs the retail body for all
4,096 low-bit values under three high-bit patterns: min -1024, max -1, 1,024 distinct values. In the default
C3 configuration the call binds to this libphy definition (the ROM's `rom_read_hw_noisefloor` is another name).

## Argument (by hand)

Let s = a0 ∈ [-99, -65] and nf ∈ [-1024, -1]. At 0x10..0x34: q = (nf + 1) / 2 (truncating) ∈ [-511, 0];
a4 = sext16(2s - q) = 2s - q ∈ [-198, 381] (fits 16 bits); a5 = (4(s + 256)) & 0xffff = 4(s + 256) ∈ [628, 764].
s0 = s is never written after 0x6.

- 0x3a, 0x5a, 0x78, 0xb4, 0x19e, 0x22a test s0 against zero; s ≠ 0.
- 0x1c8 is reached only from 0x1a4, which is entered from 0xb0 when 654 ≥ a5 (unsigned) or from 0xb4 when
  s0 = 0 (impossible). So a5 ≤ 654 < 680 at 0x1c8 and its branch (680 ≥ a5, unsigned) is taken; 0x1cc (its fall-through) is
  never reached.
- 0x202 is reached only from 0x1ee, which is entered from 0x100 when a4 < -1, from 0x1ea's fall-through when
  a4 < -1 (the a4 ≥ -1 branch was not taken), or from 0x22a when s0 = 0 (impossible). a4 is not written in
  between. So a4 < -1 ≤ 32 at 0x202 and its branch (32 ≥ a4) is taken; 0x206 is never reached.

No other state feeds these branches: the MMIO loads at 0x42, 0x60, 0x7e, 0x9c, 0xba, 0xe4, 0x108, 0x122,
0x142, 0x156, 0x16c, 0x18a, 0x1a8, 0x1d2, 0x1f2 and 0x20c only feed stores. The body calls only
`read_hw_noisefloor` (no app-callback point: no log, event or registered pointer in the window).

## Machine check

`srx_domain.py` (`uv run --script`, reads the pinned libphy.a from IDF_PATH; nothing retail is stored) runs
the retail `set_rx_sense` bytes under Unicorn for all 35 × 1,024 (s, nf) pairs, with the call at 0x8 replaced
by nf, and records every relocation-marked branch site's successors. Result (`srx_domain.json`):
10 sites two-way, the 8 sites above one-way with exactly the outcomes in the table, 0x1cc and 0x206 not reached.
Control: the same runner over every int8 argument reaches both outcomes of 18 sites (the 18 the searched
pool reached), so the one-way results are not an artefact of the runner.

The oracle regrade agrees: with the screen, set_rx_sense grades 10/20 with one-way sites
{0x3a, 0x5a, 0x78, 0xb4, 0x19e, 0x1c8, 0x1cc, 0x202, 0x206, 0x22a}.

Approved: the eight sites are in `tools/infeasible_sites.json` with this file as evidence, and
`set_rx_sense` is strong at 10/20.
