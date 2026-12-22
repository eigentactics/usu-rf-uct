<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211 `ieee80211_ht.o`: census of the one-way sites of the 27 `partial` bodies

Lane: strength-ht (libnet80211 fan-out), 2026-12-20, from main `bd890504`.

## How the census was made

- **Sources.** Three were checked:
  - the ledger `branch_coverage`;
  - `oracle/rv32/verify.py`'s `assert_hangs` exemption table;
  - `tools/infeasible_sites.json`, which has no libnet80211 entries.
- **Regrade.** `tools/regress.py --case-edges` was run on these 27 keys in a fresh clone after
  tier 1+2 passed. All 27 pass; the per-body counts are in `regrade-before.json`. For every body,
  total minus two-way equals the number of exemption-table sites, so the exemption table is the
  complete list of one-way sites.
- **Cases.** None was added. Every one-way site is either:
  - the NULL or out-of-range arm of an assert that ends in `wifi_log` then `j .`; or
  - one of two sites that the regrade reaches one way because of how the code is built (0xbc and
    0x172 below).

  None is a fixture gap that an in-domain argument, global or stub value could close. A hang-outcome
  case would need the arm to be reachable in domain, and for none of them is that established.

## Classes

Status as of strength-ht2 (2026-12-20):

- **P-guard (approved).** Every entry is a direct call passing a guarded non-NULL register:
  [PROOF-ht-guarded-args.md](PROOF-ht-guarded-args.md). Approved by review 52, and the sites are in
  `tools/infeasible_sites.json`.
- **P-dispatch (approved).** Entered only through `ieee80211_send_action`'s `a0`-guarded `jr`:
  [PROOF-ht-send-action-dispatch.md](PROOF-ht-send-action-dispatch.md). Approved by review 52, and the
  sites are in `tools/infeasible_sites.json`.
- **P-open-rom (approved).** The same guarded-argument method, with the ROM callers enumerated
  across rev0/rev3/rev101: `net80211_funcs` slot reads, plus stub and copy references and data
  words, showing every ROM reader unreachable: [PROOF-ht-open-rom.md](PROOF-ht-open-rom.md).
  Approved by review 56 with changes C1–C4, which are applied. The sites are in
  `tools/infeasible_sites.json`.
- **held (private); see coordinator.** The body is on the BA receive or parse path (embargo area), or
  the site depends on a private lead or on a BAR-path caller. No case or proof work was done.
- **debt: heap-field re-read.** The tested value is loaded from a heap object field, or rests on
  such a field. A proof needs a points-to lemma plus an anchor- and addend-aware writer census that
  covers interior pointers (coordinator ruling 2026-12-20: strength-out, analysis debt).
  Covers:
  - the offset-0 back-pointer tests: setup_htrates 0x16, add_htcap_body 0x10, add_htinfo_body
    0x12, ht_updateparams 0x22, ampdu_dispatch 0x6;
  - setup_htrates 0xbc, the node rate count. One call clears the count and accepts at most 77
    indices (0..76), so only a concurrent writer of the same node's count could reach 127;
  - ht_attach 0x172, the vap+324 bit set at 0x8c. The other +324 writers are the zero stores in
    `ieee80211_ifattach` 0xb0/0xd4 and `ieee80211_ht_deattach` 0x36, and the read-modify-write
    stores in `ieee80211_max_bandwidth_negotiation_process` 0x7a/0xe8;
  - update_channel 0xf4, the channel byte read from vif+322, ni+171 or g_ic+0x1e4. The
    frame-reachability lead is refuted (coordinator, 2026-12-20), and the local-input survey is
    recorded below.
- **debt: global state.** ampdu_start_age_timer 0x18 tests `g_ic`+584, a global bitmask, not an
  argument. A proof needs an anchor-aware writer census of that byte plus a deinit/attach race
  analysis.
- **open-caller.** At least one caller passes an unguarded value (verdict lines in `guardnn/`).
  Not attempted.

## Census

| Body | Sites (one-way) | Class |
|---|---|---|
| `ieee80211_setup_basic_htrates` | 0x0 | P-guard (approved, review 52) |
| `ieee80211_add_htcap` | 0x0 | P-guard (approved, review 52) (chained through `ieee80211_beacon_construct` a3) |
| `ieee80211_add_htinfo` | 0x0 | P-guard (approved, review 52) (same chain) |
| `ieee80211_add_htinfo_vendor` | 0x0 | P-guard (approved, review 52) |
| `ieee80211_ht_deattach` | 0x4 | P-guard (approved, review 52) |
| `ieee80211_ht_node_init` | 0x8 | P-guard (approved, review 52) |
| `ht_send_action_ba_addba` | 0xc | P-dispatch (approved, review 52) |
| `ht_send_action_ba_delba` | 0xc | P-dispatch (approved, review 52) |
| `ieee80211_setup_htrates` | 0xe; 0x16; 0xbc | 0xe P-guard (approved); 0x16 and 0xbc debt: heap-field |
| `ieee80211_ht_attach` | 0x4c; 0x172 | 0x4c P-guard (approved); 0x172 debt: heap-field |
| `ieee80211_add_htcap_body` | 0xa; 0x10 | 0xa P-guard (approved); 0x10 debt: heap-field |
| `ieee80211_add_htinfo_body` | 0xa; 0x12 | 0xa P-guard (approved); 0x12 debt: heap-field |
| `ieee80211_ht_updateparams` | 0x1a; 0x22 | 0x1a held (private): its unguarded caller is `cnx_update_bss_more` from the scan beacon parser; 0x22 debt: heap-field |
| `ieee80211_parse_htcap` | 0xc; 0xe | open-caller (`ieee80211_ht_updatehtcap` a0/a1 and `ieee80211_ht_updateparams` a1 unguarded) |
| `ieee80211_update_channel` | 0xf4 | debt: heap-field (frame lead refuted; local-input survey below) |
| `ieee80211_ampdu_request` | 0x16 | P-open-rom (approved, review 56) |
| `ieee80211_ampdu_reorder` | 0x18; 0x1c | 0x18 P-open-rom (approved, review 56); 0x1c open-caller (`a1` is `sta_input`/`hostap_input`'s entry `a1`, reached through ROM/libpp rx slots) |
| `ieee80211_ampdu_start_age_timer` | 0x18 | debt: global state |
| `ampdu_dispatch` | 0x0; 0x6 | 0x0 held: every caller is NN, but one path runs through `ampdu_dispatch_upto`, which the BAR handler also calls; 0x6 debt: heap-field |
| `ampdu_dispatch_as_many_as_possible` | 0xa; 0x12 | P-open-rom (approved, review 56) |
| `ampdu_dispatch_all` | 0xa; 0x12 | P-open-rom (approved, review 56) |
| `ampdu_dispatch_upto` | 0x18; 0x1c | held: `ieee80211_process_bar_info` (BAR receive path) is a caller, and 0x18's `a0` is NOT-NN there |
| `ht_recv_action_ba_addba_request` | 0x22 | held (private); see coordinator |
| `ht_recv_action_ba_delba` | 0xa | held (private); see coordinator |
| `ieee80211_recv_bar` | 0x0; 0x2 | held (private); see coordinator |
| `ampdu_rx_start.constprop.0` | 0x24 | held (private); see coordinator |
| `ampdu_alloc_rx_ba_index` | 0x0 | held (private); see coordinator (only caller is `ampdu_rx_start`) |

Through `tools/ledger_sync.py`, 11 bodies are now `strong`:
- from review 52: setup_basic_htrates, add_htcap, add_htinfo, add_htinfo_vendor, ht_deattach,
  ht_node_init, ht_send_action_ba_addba and ht_send_action_ba_delba;
- from review 56: ampdu_dispatch_as_many_as_possible, ampdu_dispatch_all and
  ieee80211_ampdu_request.

Five more have reviewed sites but stay `partial`: setup_htrates, ht_attach, add_htcap_body,
add_htinfo_body and ieee80211_ampdu_reorder.

### update_channel 0xf4: local inputs (survey; not a proof)

The coordinator's frame analysis found that every frame-derived channel is range-checked before it
is stored. The remaining writers take local inputs:

- `esp_wifi_set_channel`, through `wifi_set_channel_process`. That calls `wifi_check_chan_param`
  at 0x46, which needs `ieee80211_regdomain_check_channel` to accept the channel, and then, for
  AP/APSTA, `ieee80211_regdomain_check_ap_channel` at 0x7a. So the bound is the local country range.
  Whether every locally settable country range (`esp_wifi_set_country` / `_code`) stays within
  1..14 has not been checked.
- AP config and NVS. `wifi_softap_start` (+0x106, +0x374) copies the configured AP channel. The
  `esp_wifi_set_config(WIFI_IF_AP)` check, and `wifi_nvs_load`'s handling of a stored channel, have
  not been audited. An application can write the Wi-Fi NVS namespace with public `nvs_*` APIs, so a
  load-time check would be needed.
- The STA vif channel and `cnx_softap_csa` (from `wifi_set_channel_process` or the RX-channel node
  byte) reduce to the two inputs above.

All three fields (vif+322, ni+171, g_ic+0x1e4) are heap or global bytes. Like the other heap-field
sites, a proof needs a writer census with interior pointers. RESULT.md's census is offset-only
(`sb …,171(` / `sb …,322(`). The site stays debt.

## Tools

`guardnn/` holds the evidence tools:
- `guardnn.py` checks one call site;
- `callers.py` runs the relocation census and checks every call site;
- `results.sh` regenerates `results.txt`;
- `controls/` holds 14 assembled guardnn controls with their expected verdicts, plus `run-mid.sh`
  (callers.py `MID` control);
- `rd.py` is an unmodified copy of review 05's reaching-definitions module, as shipped in
  `../../infeasible-review-16/argaddr_verify/`.

`romslots/` holds the ROM-side tools for PROOF-ht-open-rom:
- `romslots.py` is a comment-free CFG dataflow of the `net80211_funcs` pointer. Its `rom` mode uses
  constant-tracked seeds (optionally `--lo12seed`) and its `flash` mode relocation seeds. It reports
  slot reads, calls through slot values, and escapes;
- `romwords.py` finds data words equal to given addresses;
- `romaddr.py` finds direct jump, call and branch targets and `auipc`/`lui`-formed references,
  ignoring objdump comments;
- `run.sh` regenerates `results.txt`, including the flash slot-read listing.

Usage is in each file's docstring. Retail disassembly is not committed; the proofs give the
`objdump` commands.
