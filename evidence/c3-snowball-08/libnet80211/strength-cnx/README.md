<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211 strength: wl_cnx.o, ieee80211_scan.o, ieee80211_hostap.o and four single bodies (strength-cnx)

Lane `claude/n80-s-cnx`, 2026-12-20. Scope: the 29 libnet80211 ledger entries with
`evidence_strength` `partial` in these members:

| Member | Bodies |
|---|---|
| `wl_cnx.o` | 12 |
| `ieee80211_scan.o` | 6 |
| `ieee80211_hostap.o` | 6 |
| `ieee80211_phy.o` | 2 |
| `wl_chm.o` | 1 |
| `ieee80211_action.o` | 1 |
| `ieee80211.o` | 1 |

The goal is to move bodies to `strong` honestly: through in-domain cases, or through proofs for
independent review.

## Census

The baseline is `tools/regress.py --case-edges` on origin/main `bd890504`. All 29 bodies pass, and
they have 63 one-way or never-executed sites. `census.json` classifies every site:

| Class | Sites | Meaning |
|---|---|---|
| infeasible | 7 | approved by infeasible review 53 (`infeasible-review-53/REVIEW.md`) or 55 (`cnx_sta_scan_cmd` 0x354; report not published), in `tools/infeasible_sites.json` |
| held | 13 | "held (private); see coordinator" (coordinator rulings of 2026-12-20) |
| debt | 18 | heap-field or shared-state analysis, recorded as debt (coordinator 2026-12-20) |
| open | 25 | the assert guards |

- **Open: assert guards (25).** These are NULL tests followed by `wifi_log` and `j .`. Each needs a
  per-site proof over every caller, including the `net80211_funcs` table slots (which ROM can
  reach). If such an arm turns out to be reachable in domain, the lane stops and reports privately;
  it adds no hang or fault targets.
- **Debt (19).**
  - Re-reads of shared state: `g_ic`+16 in `ieee80211_max_bandwidth_negotiation_process` (9),
    `cnx_remove_rc` 0x106, `cnx_do_handoff` 0x398 and `cnx_node_leave` 0x1f8.
  - NULL supplicant table or VAP: `cnx_do_handoff` 0x290, `scan_add_ssid_do` ×3,
    `cnx_update_bss_more` 0x54 and `ieee80211_hostap_attach` 0x4c.
  - `g_ic` is written in `ieee80211.o` through its section anchor `.LANCHOR5`, so a census by
    symbol name alone misses writers. `fieldflow.py` also reports about 30 `g_ic`-based stores whose
    offset it cannot place. Each needs an index bound before any `g_ic` field census closes.
- **Held (13).**
  - `scan_add_ssid.isra.0` ×4;
  - `scan_parse_beacon` 0x1c4, whose test value comes from received IE bytes;
  - `hostap_input` 0x428..0x4e8 (6) and `hostap_recv_mgmt` 0xf96;
  - `cnx_sta_associated` 0x17c: its index-bound census reaches a private lead (cnx3).

## Proofs

| File | Sites | Body can become strong |
|---|---|---|
| `PROOF-wifi_mode_set.md` | `wifi_mode_set` 0x122, 0x128 | yes (11/13, all other sites two-way) |
| `PROOF-scan_profile_check.md` | `scan_profile_check` 0x618, 0x820 | yes (123/125) |
| `PROOF-cnx_auth_done.md` | `cnx_auth_done` 0x82 | yes (33/34) |
| `PROOF-ieee80211_setup_ratetable.md` | `ieee80211_setup_ratetable` 0x52 | yes (7/8) |
| `PROOF-cnx_sta_scan_cmd.md` | `cnx_sta_scan_cmd` 0x354 | yes (28/29) |

- The first two are intraprocedural: callee-saved registers, one stack slot, and the CFG. The CFG
  is checked with `tools/pinned_cfg.py`.
- The third rests on `g_wifi_nvs` being constant. That is review 29's fact, re-checked here with
  the section anchor resolved: see `g_wifi_nvs-writers.txt`.
- The fourth is a dominating guard in the only caller that runs. The other caller already has a
  `no-c3-caller` disposition.
- The fifth rests on the lifetime of the IPC request block. It names the one execution it
  excludes, a request block freed while still in use, under the coordinator's 2026-12-20 ruling.

`PROOF-cnx_sta_associated.md` is held (private) and not for review. It keeps the rows of its index-bound census that did close.

Review 53 approved the first four, with text-only changes, which these files now apply:
- C0: the all-offset reference census (`reloc_census.py`);
- S1–S3: the frame-escape list, the UB window and the basis for the slot contents in
  `scan_profile_check`;
- A1–A2: the store's member and symbol, and the anchor control, in `cnx_auth_done`.

Their six sites are in `tools/infeasible_sites.json` (reviewer `infeasible-review-53`).
`tools/ledger_sync.py` then set `evidence_strength` strong for `wifi_mode_set`,
`scan_profile_check`, `cnx_auth_done` and `ieee80211_setup_ratetable`.

`PROOF-cnx_sta_scan_cmd.md` was approved by infeasible review 55, with changes now applied, and `cnx_sta_scan_cmd` is strong.

## oracle/rv32/verify.py exemption notes (updated on claude/n80-s-cnx2)

- **`cnx_do_handoff`.** The note no longer lists 0x196 and 0x320, which are now two-way: the
  `wpa_cb_16` state hook in `wave28_callbacks.py` reaches them. 0x290 and 0x398 are marked open.
- **`cnx_auth_done` 0x82.** The faults-first note is replaced by a pointer to
  `PROOF-cnx_auth_done.md`.
- **`cnx_sta_associated` 0x17c and `cnx_sta_scan_cmd` 0x354.** Their notes claimed infeasibility
  without an argument. They now point to the draft and to the proof.

## Reproduce the census

From the repository root, with ESP-IDF v6.1.1 sourced:

```sh
# the oracle's generated tables (oracle/README.md, "Generated tables"); ELF = a built c3_diagnostic.elf
python3 -B oracle/rv32/calleeargs_live.py --osi-elf "$ELF"
U="uv run -q --no-project --with pyelftools==0.33 --with unicorn==2.1.4 python -B"
$U oracle/rv32/btdm_live_args.py --calleeargs && $U oracle/rv32/table_links.py
$U tools/rom-survey/generate_rom_tables.py && $U tools/rom-survey/generate_rom_functions.py \
  && $U tools/rom-survey/classify_rom_exec.py
python3 -c 'import json; print("\n".join(json.load(open("evidence/c3-snowball-08/libnet80211/strength-cnx/census.json"))["sites"]))' > keys.txt
python3 -B tools/regress.py --keys keys.txt --receipts R --case-edges E
# one-way sites: each receipt's conditional_branch_edges entries with fewer than two targets
```

`scan_add_ssid.isra.0` and `scan_add_ssid_do.constprop.0` are the ledger keys behind the census
names.
