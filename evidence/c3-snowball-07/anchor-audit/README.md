<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Section-anchor audit (C3 snowball 07, 2026-12-19)

## The trap

GCC addresses a static object inside its own member through a local alias of the object's section:
a `.LANCHORn` label, or the section symbol. Relocations there name the alias, not the object. A
"no writer" claim checked by searching relocations for the object's name therefore misses every
access the defining member makes. Two snowball 07 claims failed this way:

- **`g_offchan_packet_lifetime`** (PROOF-offlife, found by lane 1).
  - libnet80211 `wl_offchan.o` stores to it through `.LANCHOR18`:
    - `offchan_action_tx_req` 0x22e (`sw s8`) and 0x2ec (`sw zero`);
    - `offchan_txop_end` 0x10a.
- **`g_mesh_is_started`** (LEMMA-g_mesh_is_started, review 09).
  - libnet80211 `ieee80211_mesh_quick.o` stores to it through `.LANCHOR4`:
    - `ieee80211_mesh_quick_init` 0x164 stores 1;
    - `ieee80211_mesh_quick_deinit` 0x80 stores 0.
  - Path from the public API: `esp_mesh_start` → `esp_mesh_ie_init` → `esp_wifi_vnd_mesh_init` →
    IPC `wifi_mesh_ie_init_progress` → `ieee80211_mesh_quick_init`.

## Tools

- `anchorrefs.py SYMBOL... --archives A.a...`: every reference to each symbol in every member.
  - It covers references by name and, in the defining member, references through any local symbol
    of the same section.
  - Each code reference is classified as store, load, address computation or other. References in
    data sections are listed as address escapes.
  - An address computation is not a store, but a later instruction may store through it. Follow
    those with a flow tool.
- `anchordiff.py SYMBOL... --nvsscan NVSSCAN.py --archives A.a...`: what a symbol-name scan misses.
  - Anchors are local, so it scans only the defining member, with review 29's `nvsscan.py`, twice:
    first aliasing only the symbol, then aliasing it plus every anchor.
  - It prints the store, bulk, unknown-offset and escape lines found only in the second run.
  - An empty difference means anchors hide nothing for that symbol.

`tools/test_anchor_audit.py` rebuilds the trap in an assembled two-member archive and checks both
tools. It needs no retail archive.

On the retail archives the positive control is `g_offchan_packet_lifetime`: `anchordiff.py` reports
exactly the three `wl_offchan.o` stores above as hidden.

    A=$(awk -v r="$IDF_PATH" '{print r"/"$2}' sdk/c3-radio-archives.sha256 | grep -v log_compressed)
    python3 evidence/c3-snowball-07/anchor-audit/anchordiff.py g_offchan_packet_lifetime \
        --nvsscan evidence/c3-snowball-07/smartconfig/infeasible-review-29/reviewer/tools/nvsscan.py --archives $A

## Audit result

The audit covered every snowball 07 "no writer / never written / only read" claim about a library
object. Each claimed symbol was run through `anchordiff.py`, and each hidden writer was checked
against the claim's own writer list.

| Claim | Result |
|---|---|
| `g_offchan_packet_lifetime` never written (PROOF-offlife, audit-D) | **False**; withdrawn (PROOF-offlife.md, audit-D.md) |
| `g_mesh_is_started` never written (lemma M, review 09) | **False**; withdrawal and cases with lane 1's libpp batch |
| `g_pm+11` never stored as 0 after `pm_attach` (`targets.py` label) | Stands. The writer list omitted `pm_start` 0x120 (stores 1). The `pm_parse_beacon` 0 path is argued in the label's docstring (no TIM returns at 0x114; 0x1a2 is guarded at 0x1a0 and clamped at 0x1a6) |
| `lmacConfMib` +0, +8, +16, +45/+46 writers (audits A, B) | Unchanged |
| `g_eb_list_desc` +4 never written (audit-B C2) | Unchanged (the hidden stores are at entry +0/+10/+14/+16) |
| `g_pm` +468 (lemma Q), +112..119 (reviews 13, 15) | Unchanged (those tools already resolved anchors) |
| `coex_schm_env` counters (review 21) | Unchanged |
| smartconfig globals (reviews 29, 32, 33; proofs) | Unchanged (those proofs aliased `.LANCHORn`) |

Symbols defined only in ROM or by the linker (`our_wait_eb`, `pTxRx`, `g_chm`, `s_sleeping`,
`pp_wdev_funcs`, `coexist_funcs`, the `*_ptr` words) have no library definition, so no library anchor
can hide a writer to them.
