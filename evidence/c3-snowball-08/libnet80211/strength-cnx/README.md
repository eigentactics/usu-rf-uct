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
| proof | 6 | a PROOF-*.md in this directory, for independent review |
| held | 5 | "held (private); see coordinator", or held on a coordinator question |
| open | 52 | the analysis still needed is named per site |

The open sites fall into these groups:
- **Assert guards (25).** These are NULL tests followed by `wifi_log` and `j .`. Each needs a
  per-site proof over every caller, including the `net80211_funcs` table slots (which ROM can
  reach), or, where the NULL is reachable in domain, a `HANG_TARGETS` case. That needs a per-body
  ruling.
- **Re-reads of shared state (13).** Examples: `g_ic`+16 in
  `ieee80211_max_bandwidth_negotiation_process` (9 sites), the candidate count in
  `cnx_remove_rc`, and the password in `cnx_do_handoff` 0x398. Each needs a writer census plus
  a context argument that every writer runs on ppTask, with the app-callback windows checked.
  `g_ic`+16 is written in `ieee80211.o` through its section anchor `.LANCHOR5`, so a census by
  symbol name alone finds no writer.
- **NULL supplicant table or VAP followed by a fault or assert (7).** `cnx_do_handoff` 0x290,
  `scan_add_ssid_do` ×3, `cnx_update_bss_more` 0x54, `ieee80211_hostap_attach` 0x4c and
  `scan_parse_beacon` 0x1c4. These need the table lifetime across
  init, stop and deinit: a proof, or a `FAULT_TARGETS` case (per-body ruling).
- **Received-frame invariants in `hostap_input` and `hostap_recv_mgmt` (7).** Received bytes are
  unconstrained, so each needs a path proof. The coordinator should first confirm they are
  independent of the private leads.

`cnx_sta_associated` 0x17c has been analysed but not written up: see its census entry.

## Proofs (pending independent review)

| File | Sites | Body can become strong |
|---|---|---|
| `PROOF-wifi_mode_set.md` | `wifi_mode_set` 0x122, 0x128 | yes (11/13, all other sites two-way) |
| `PROOF-scan_profile_check.md` | `scan_profile_check` 0x618, 0x820 | yes (123/125) |
| `PROOF-cnx_auth_done.md` | `cnx_auth_done` 0x82 | yes (33/34) |
| `PROOF-ieee80211_setup_ratetable.md` | `ieee80211_setup_ratetable` 0x52 | yes (7/8) |

- The first two are intraprocedural: callee-saved registers, one stack slot, and the CFG. The CFG
  is checked with `tools/pinned_cfg.py`.
- The third rests on `g_wifi_nvs` being constant. That is review 29's fact, re-checked here with
  the section anchor resolved: see `g_wifi_nvs-writers.txt`.
- The fourth is a dominating guard in the only caller that runs. The other caller already has a
  `no-c3-caller` disposition.

Per the fan-out brief, nothing goes into `tools/infeasible_sites.json` or the ledger until the
coordinator confirms the review.

## Held

- `scan_add_ssid.isra.0` 0x1b2, 0x1b8, 0x1c4, 0x21c: held (private); see coordinator.
- `cnx_sta_scan_cmd` 0x354: held; see coordinator.

## Stale exemption notes in oracle/rv32/verify.py (not edited here)

- **`cnx_do_handoff`.** The comment still lists 0x196 and 0x320. Both are now two-way: the
  `wpa_cb_16` state hook in `wave28_callbacks.py` reaches them.
- **`cnx_auth_done` 0x82.** The comment argues "the memcmp already dereferenced the first result".
  That is a faults-first argument, which the 2026-12-18 ruling rejects.
  `PROOF-cnx_auth_done.md` replaces it with a value argument.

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
