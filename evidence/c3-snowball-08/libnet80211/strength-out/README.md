<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211 strength: ieee80211_output.o, ieee80211_input.o, ieee80211_crypto.o (n80-s-out)

Scope: the 22 libnet80211 ledger bodies with `evidence_strength: partial` in these three members:
17 in output, 3 in input and 2 in crypto. Together they have 44 one-way branch sites. The goal is
to move bodies to strong through in-domain cases or independently reviewed proofs.

## Census

Graded on origin/main `bd890504`:

    python3 -B tools/regress.py --keys KEYS --case-edges local/so/edges --receipts local/so/rcpt

All 22 bodies were accepted, and the counts match the ledger. `sites.json` gives every one-way
site with the arm the fixture misses and a class:

| Class | Sites | Meaning |
|---|---|---|
| proof | 3 | a PROOF-*.md here, for independent review |
| proof (not written) | 10 | a route exists (the guarded-argument method below); not written in this pass |
| proof (blocked) | 4 | needs a writer census this pass could not close |
| not attempted | 4 | frame-length asserts after the IE writers; no route chosen |
| held | 23 | held (private); see coordinator |

No site was classed **case**. Every missing arm is one of these:
- an assert-and-hang guard on a node pointer;
- a jump-table bound;
- a re-read of a value an earlier branch already decided;
- a length assert after frame construction.

None has an in-domain input that the fixture merely lacks. Where an arm might be reachable in
domain, the site is held and not worked.

## Proofs for review

| Proof | Sites | Effect if approved |
|---|---|---|
| [PROOF-esp_wifi_mesh_tx-0x4c.md](PROOF-esp_wifi_mesh_tx-0x4c.md) | `esp_wifi_mesh_tx` 0x4c | esp_wifi_mesh_tx 4/5 → strong |
| [PROOF-ni-guarded-args.md](PROOF-ni-guarded-args.md) | `ieee80211_add_extcap` 0x1a, `ieee80211_getcapinfo` 0x0 | add_extcap 9/10 → strong; getcapinfo stays partial (0x4 held) |

Both proofs use only registers and control flow. Neither rests on memory contents, concurrency,
task priorities or "faults first". `argchain-output.txt` is the analysis output they cite. To
rerun it, extract `ieee80211_output.o` from the pinned archive and run `tools/argchain.py`
(header) for each function named in the output.

## Blocked routes (for whoever continues)

- **`ieee80211_auth_construct` 0x118.** This is a re-read of vap+312 (the opmode word). The
  body read it as 0 at +0xc, and only the leaf `sta_is_wpa3_enabled` runs between the reads: it
  makes no stores and no calls. A proof needs every writer of +312 of a live vap object.
  - Displacement scan: in the Wi-Fi archives (libnet80211, libpp, libmesh, libwapi, libespnow,
    libsmartconfig, libcoexist, libcore) and the three C3 ROMs, the only non-stack stores at
    +312..+315 are `wifi_create_softap` +0x44 and `wifi_create_sta` +0x40. Both write a freshly
    allocated vap before it is published to g_ic. `cnx_connect_op` +0xea/+0xee store to a node,
    not a vap.
  - Open: about 1,100 block copies (`memset`/`memcpy`/`memmove`) in those archives have
    destinations a local scan cannot attribute. A dataflow attribution of those destinations would
    close it.
- **`ieee80211_tx_mgt_cb` 0x6a, 0x16e.** These re-read the TX descriptor's word-4 interface bit,
  which the body found set at +0x34. `cnx_node_leave`,
  `create_new_bss_for_sa_query_failed_sta`, `cnx_node_search` and the hostap list helpers run in
  between. A proof needs the writers of descriptor word 4 through those call trees (libpp and ROM).
- **`ieee80211_encap_amsdu` 0xde.** This is the `eb+4 == NULL` re-check. The earlier rationale
  (eb+4 was dereferenced on every path) is "faults first", which the 2026-12-18 ruling does not
  accept. A proof needs the writers of eb+4 (libpp `esf_buf`), or a case.
- **Guarded-argument method, not yet written:** the `ni == NULL` arm (clause 1) of the entry
  asserts in `setup_phy_mode` 0xa, `alloc_proberesp` 0x24, `assoc_req_construct` 0x24,
  `assoc_resp_construct` 0x12, `beacon_alloc` 0x22, `mgmt_output` 0x12 and `send_proberesp` 0x8.
  `crypto_encap`/`crypto_decap` 0x6 and `encap_esfbuf` 0x36 are address-taken through
  `net80211_funcs_init`, so ROM slot readers join their caller set. None of these moves a body to
  strong on its own: each body's clause-2 site (`ni->vap == NULL`) is held.

## Ledger

Unchanged by this pass. Nothing is added to `tools/infeasible_sites.json` until the review
approves the proofs. Then `tools/ledger_sync.py` moves esp_wifi_mesh_tx and add_extcap.
