<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211 strength: ieee80211_output.o, ieee80211_input.o, ieee80211_crypto.o (n80-s-out)

Scope: the 22 libnet80211 ledger bodies that had `evidence_strength: partial` in these three
members: 17 in output, 3 in input, 2 in crypto. They have 44 one-way branch sites. The goal is to
move bodies to strong through in-domain cases or proofs that pass independent review.

## Result

Two bodies are now strong after review 50: `esp_wifi_mesh_tx` (4/5 with 0x4c infeasible) and
`ieee80211_add_extcap` (9/10 with 0x1a infeasible). `ieee80211_getcapinfo` 0x0 is also approved,
but the body stays partial because 0x4 is still open. The other 19 bodies stay partial.

## Census

Graded on origin/main `bd890504`:

    python3 -B tools/regress.py --keys KEYS --case-edges DIR --receipts DIR

All 22 bodies were accepted, and the counts match the ledger. `sites.json` lists every one-way site
with the arm the fixture misses and its class. The census started at 44 sites; the mgmt_output audit added 2, for 46:

| Class | Sites | Meaning |
|---|---|---|
| proof (approved) | 3 | infeasible-review-50: [PROOF-esp_wifi_mesh_tx-0x4c.md](PROOF-esp_wifi_mesh_tx-0x4c.md), [PROOF-ni-guarded-args.md](PROOF-ni-guarded-args.md) |
| analysis debt | 18 | needs a heap points-to lemma (see below; 2 of them are the mgmt_output sites lowered in [MGMT-OUTPUT-AUDIT.md](MGMT-OUTPUT-AUDIT.md)) |
| proof (not written) | 10 | a register-only route exists; skipped because it moves no body to strong |
| not attempted | 4 | frame-length asserts after the IE writers; not assigned |
| held | 11 | held (private); see coordinator |

No site was classed **case**. Every missing arm is one of four kinds:
- an assert-and-hang guard;
- a jump-table bound;
- a re-read of a heap value that an earlier branch already decided;
- a length assert.

None of them has an in-domain input that the fixture merely lacks.

## Analysis debt (coordinator ruling 2026-12-20, option c)

Each of these sites needs a heap writer census to close. A sound census needs a field-sensitive
points-to analysis that handles interior pointers; that work is deferred.
- **Re-read sites, 4:**
  - `ieee80211_auth_construct` 0x118: vap+312.
  - `ieee80211_tx_mgt_cb` 0x6a and 0x16e: TX descriptor word 4, bit 19, across the
    `cnx_node_leave` / hostap helper window.
  - `ieee80211_encap_amsdu` 0xde: eb+4 after the `ieee80211_recycle_cache_eb` loop. The earlier
    "dereferenced on every path" rationale is faults-first.
- **`ni->vap == NULL` assert arms, 12:** getcapinfo 0x4, setup_phy_mode 0x12,
  alloc_proberesp 0x2c, assoc_req_construct 0x2c, assoc_resp_construct 0x18, beacon_alloc 0x2a,
  encap_esfbuf 0x3e, mgmt_output 0x1a, send_deauth_no_bss 0x4a, send_mgmt 0x12,
  send_proberesp 0xe, send_setup 0x46. These need a non-NULL lemma for ni->vap, built on the same
  points-to work, plus an argument that the writers run on the same task.

**Why a displacement scan is not enough.** A store at +312 can come through an interior pointer
(`addi a5,vap,k; sw x,312-k(a5)`), and block copies can cover the field. `tools/copies.py` (this
directory) classifies the destination of every memcpy/memset/memmove/strcpy/strncpy call through
the reaching definitions of review-05's `rd.py`. With `--cover 312` it keeps the copies a
heap-field census would still have to attribute. These are only the copies with heap or argument
destinations, so the count is a lower bound on the work:

| Archive | Copies | Survivors for +312 | Unanalysable functions |
|---|---|---|---|
| libnet80211 | 375 | 80 | 0 |
| libpp | 82 | 25 | 1 (`lmacDebugTxDrop`) |
| libmesh | 437 | 39 | 0 |
| libsmartconfig | 131 | 24 | 0 |
| libwapi | 48 | 9 | 0 |
| libespnow | 19 | 1 | 0 |
| libcore, libcoexist | 1, 0 | 0 | 0 |

The table does not cover:
- the three C3 ROMs (they have no relocations);
- ESP-IDF's own sources (wpa_supplicant, the OS adapter);
- the application.

To regenerate it: extract each archive's members, then run
`tools/copies.py --cover 312 MEMBER.o... > survivors.json`. The per-copy output stays untracked.

## ieee80211_encap_amsdu cases

[AMSDU-CASES.md](AMSDU-CASES.md) describes the new cases. With a hand-written
`wifi_init_config_t` (`amsdu_tx_enable` and the cached-TX `feature_caps` bit, no PSRAM), they reach
14 of 15 sites both ways. They use per-call models of the three retail A-MSDU helpers. The older
fixed-return cases are now labelled beyond-domain. Branch coverage is unchanged.

## Tools

| Tool | What it does |
|---|---|
| `tools/argchain.py` | A wrapper around `rd.py` that gives reaching definitions and predecessors; `argchain-output.txt` holds its output. |
| `tools/copies.py` | The block-copy census above. |
| `tools/objscan.py` | Review 29's nvsscan with the object, range and pointer variables as parameters; `menuconfig76-scan.tsv` holds its output. |
