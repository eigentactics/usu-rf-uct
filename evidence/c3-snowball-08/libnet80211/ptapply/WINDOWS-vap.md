<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# vap+312 / vap+324 re-read sites: window analysis (part 1 of a same-task proof; NOT a proof yet)

Author: pt-apply (claude/pt-apply), 2026-12-21. This file settles the part of each site that needs
no points-to tables: what runs inside the read/re-read window on ppTask itself. The other part, the
writers on other contexts, needs the converged contexts and writer census of a `--channels` run
(pt-channels run D, or the libmesh-inclusive run), which had not finished at this commit. Status of
each site is in the last column; none is proposed for `tools/infeasible_sites.json`.

| Site | Field | Window W (read → re-read) | Nested part (this file) | Status |
|---|---|---|---|---|
| `ieee80211_auth_construct` 0x118 | vap+312 (s11 = ni->vap, loaded once at +0x4) | +0xc → +0x114 | **closed**: no store but the function's own stack frame; one call, a leaf | debt until the other-context census |
| `ieee80211_ht_attach` 0x172 | vap+324 bit 19 (s0 = the a0 vap) | store at +0x8c → re-read +0x156 | **closed except one aliasing premise** (below) | debt until the other-context census |
| `ieee80211_mgmt_output` 0x24e | vap+312 (s3 = ni->vap) | +0x11e → +0x248 | **open**: the body's own stores in W go through the eb's TX descriptor and through ni | debt (needs the eb/node lemma for its own stores) |

## ieee80211_auth_construct 0x118

- +0x4 loads s11 = word 0 of a0 (ni->vap); s11 is not written again before +0x114.
- +0xc loads vap+312, +0x40 continues only if it is 0. +0x114 (`.L684`) is entered only from +0x4a and
  +0x52, so every path into the re-read is +0xc → +0x40 → call +0x42 → (+0x4a, or +0x4c..+0x52) → +0x114.
- Stores on those paths: only the prologue's callee-saved spills to the function's own frame
  (`sw sN,k(sp)`).
- The one call, `sta_is_wpa3_enabled`, is a leaf: three loads (`g_ic`+436 → +72/+76, and
  `g_wifi_menuconfig`+64), no store, no call, no function-pointer call; not bound to ROM.
- So W runs no application code and nothing on ppTask can write vap+312 inside W. A change between
  +0xc and +0x114 needs a writer on another context (a task that preempts ppTask, or an interrupt).

## ieee80211_ht_attach 0x172

- +0x8c stores into vap+324 a constant with bit 19 set (both `lui` values, 0x84080 and 0x4080, have it).
- Every later store to s0+324 before +0x156 is a read-modify-write that ORs a constant (+0xd0 via +0xce,
  +0xf0, +0x140, +0x152) or ANDs with 0xf6ffffff (+0x276 → +0xd0). None clears bit 19, and all go
  through the same register s0 as the re-read, so they need no points-to fact.
- Calls in W: `chm_get_current_band` (leaf, returns 1), `ieee80211_is_40mhz_valid_bw` (closure in
  PROOF-mbn-gic16.md §1: stack-only stores, its one `wifi_log` unreachable from this caller), and
  OS-adapter slot 236 `_timer_setfn(g_ic+588, ieee80211_ampdu_timeout, 0)` at +0x120 (only when the
  `g_ic`+584 byte is 0). Slot 236 is the reviewed [P-abort] point (PROOF-wcp-menuconfig97 §4): its one
  inline application callback is a failed `esp_timer_create` allocation, after which ESP-IDF aborts.
- Other stores in W: `sb` at `g_ic`+584 (+0x12e, an OR, s1 = `&g_ic`) and the 20-byte `ETSTimer` that
  `ets_timer_setfn` writes at `g_ic`+588..607.
- **Premise A1 (aliasing).** The re-read address s0+324 is not in `g_ic`+588..607. The byte OR at
  +584 cannot clear bit 19 in any case (bit 19 is in byte +2 of the word). A1 holds if s0 is a vap
  allocation and not a pointer into `g_ic`; the census will state it from the tool's atoms for the
  +0x8c store (a `g_ic` atom there would list +0x8c in a `--gfield g_ic` section).

## ieee80211_mgmt_output 0x24e

- +0x11e loads vap+312 and the path to +0x24e needs it equal to 1 (+0x1aa). The re-read is +0x248.
- Calls in W: OS-adapter slots 228 (`_timer_disarm`) and 224 (`_timer_arm`) on ni+316, on the
  +0x1f2 → +0x246 path. Their default-adapter closures run no application code and have no allocation
  (PROOF-wcp-menuconfig97 §4: `esp_timer_stop` / `esp_timer_start_once`).
- Stores in W by the body: +0x1ee and +0x208 (word +20 of the TX descriptor read from eb+44), +0x20a
  (byte ni+765), and the two timer calls (the `ETSTimer` at ni+316).
- These are writes through other heap objects (eb's descriptor, the node). Showing they cannot be
  vap+312 needs exactly the eb/TX-descriptor and node lemmas that DEBT-pointsto.md leaves open; the
  pt-channels snapshot lists all of them as possible vap+312 writers (unknown offset), because ni and
  the descriptor pointer can hold escaped atoms. So this site stays debt even if no other context writes
  vap+312.

## What the census part must show (for 0x118 and 0x172)

From a converged `--channels` run with `--field vap:312:4` / `--field vap:324:4` and `--contexts-out`:
every WRITE site of the field (known and unknown offset, i.e. including the escaped-object closure)
lies in a function whose context set is exactly {task:ppTask}, or the site is shown not to reach the
field by another argument; `isr` and `esp_timer` members named explicitly. Writers in `ext` (any task)
keep the site conditional. The writer list is a sound upper bound only with the run's accepted
assumptions (A-NULL, A-PROTO, A-MASK, the flash-twin and closed-world entry rulings) and only for code
inside the run's archive set: a run without libmesh treats libmesh callers as `ext`.

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
for f in ieee80211_auth_construct sta_is_wpa3_enabled ieee80211_ht_attach chm_get_current_band \
         ieee80211_mgmt_output; do
  riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f $A; done      # not tracked
python3 -B ../proofs2/cg.py lst desc ieee80211_is_40mhz_valid_bw sta_is_wpa3_enabled
```
