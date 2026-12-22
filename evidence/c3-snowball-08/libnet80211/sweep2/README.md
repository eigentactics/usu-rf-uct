<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211: post-audit census of the partial bodies' one-way sites (n80-sweep2, 2026-12-22)

**Question.** After audit A-1222 and the 2026-12-22 rulings, which one-way sites of the libnet80211
`partial` bodies can close now, and what blocks each of the others? This repeats
[../refresh/](../refresh/README.md) (2026-12-21) with the newer tools and rulings.

**Scope.** At main a7088e06 there are 79 libnet80211 entries that are `partial` and have an in-domain
caller. These are the README's `partial` column; bodies in the "Not in the default domain" column are
excluded, per `tools/c3_dispositions.py`. Between them they have 200 one-way sites.

**Inputs.**
- Grading: `tools/regress.py --keys` with `--case-edges`, run on a build host (79/79 accepted), and
  `tools/partial_classes.py` for the class letters (a 94, u 54, b 49, n 3).
- Approvals: `tools/infeasible_sites.json`.
- Earlier censuses and proofs: refresh/ (classes and notes), a1222-n80/ (conditional proofs and
  CENSUS-a1222-gic436), ptapply/ (census-gic16 and review 68), proofs2/, and pointsto/DEBT-pointsto.md
  (lemma status).
- Global writers: the order-independent `../globals/globflow.py`, re-run here for `g_ic`+20, +116,
  +572, +580..583 and +628.
- ROM slot readers: review 56's `taint56.py`.
- Caller NULL chains: strength-ht `guardnn`, plus [guardnn_pmp.py](guardnn_pmp.py) (below).
- Rulings through COORDINATOR-NOTES 2026-12-22: A-1222, documented preconditions and @param contracts
  (review 76), the init/deinit lifecycle (a1222-n80 and review 71), [P-abort-PMP] (review 70), and
  W-ISR-API.

**Not touched.**
- Held bodies and held sites appear as counts only.
- The A-1222 holds are left alone: no body here regrades strong with in-domain witnesses only.
- The ledger was unchanged at first submission (no case was added or changed). After review 78 it
  changed by ledger_sync only (below).

**Update after review 78 (2026-12-22).** [REVIEW-78.md](REVIEW-78.md) approved both proofs: all five
sites are now in `tools/infeasible_sites.json` (reviewer "independent Claude reviewer
(coordinator-run), infeasible-review-78, 2026-12-22").
- The proof's member-name slip is fixed: `ieee80211_setup_phy_mode` is in `ieee80211_input.o`.
- The reviewer's `r78_copyload` control (a load through a copy that overwrites the argument register)
  is now in [controls/ctl_pmp.S](controls/ctl_pmp.S).
- The five bodies were regraded (all accepted) and synced with `tools/ledger_sync.py`.
  `ieee80211_ampdu_reorder` is now **strong** (0x18 and 0x1c infeasible); the other four stay
  partial on the sites listed in census.json.
- The README coverage table is recounted: libnet80211 strong 926, partial 78.
- census.json is regenerated: the five sites are class "approved" (33 approved sites, 22 bodies,
  no "proof for review" left). Its scope stays the 79 bodies partial at a7088e06.

## Outcome

[census.json](census.json) has every non-held site, with its regress class letter, the outcomes
reached, any beyond-domain label reasons, its class, the lemma it waits on (`lemma`) and a note.
[build_census.py](build_census.py) regenerates it and fails on any unclassified site.

| Class | Sites | Bodies | What it means here |
|---|---:|---:|---|
| approved | 33 | 22 | reviewed infeasible, 5 of them by review 78 (the two sweep2 proofs, below); the body is partial for other sites, except `ieee80211_ampdu_reorder` (strong after review 78) and `wifi_get_sta_list_process` (its strength-ioctl domain hold) |
| proof pending (conditional) | 13 | 5 | a1222-n80 proofs waiting on the +436 census, the +572 residue, the vap lemma or PROOF-update-channel-local; all 5 bodies carry A-1222 holds |
| proof candidate | 2 | 2 | `cnx_update_bss_more` 0x54 and `cnx_connect_to_bss` 0x13e, routes below |
| debt: points-to | 63 | 38 | the `lemma` field names the lemma: node 26, g_ic index rows +628 (WAPI gate) 17 and +436 (wpa_funcs) 6, vap 7, eb 3, NVS item-table pointers 2, IPC message 1, g_cnxMgr entry 1 |
| debt: global-writer | 7 | 7 | the `g_ic`+20 AP-vap tests (3) and the +581/582 state masks (4) |
| debt: in-domain race arm | 1 | 1 | `wifi_connect_process` 0xf6 (review 62) |
| open-caller | 6 | 6 | an entry NULL test with a caller that guardnn, with [P-abort-PMP], still cannot show non-NULL |
| open | 11 | 10 | frame and beacon length asserts (4, memory-safety adjacent, not attempted), `chm_get_chan_info` NULL returns (2), and others named in the notes |
| held | 64 | 11 held + 8 with only held sites | held (private); see coordinator. Counts only |

That is 200 sites over 60 named bodies plus 19 counted ones. The only body whose remaining
non-held sites are all approved is `wifi_get_sta_list_process`. It is partial because of its
2026-12-20 strength-ioctl domain hold: its counted arms need in-domain witnesses, and screening them
needs node+50 writers, which is the node points-to lemma.

### What changed since refresh/ (2026-12-21)

- **Closed elsewhere since then:**
  - `ieee80211_max_bandwidth_negotiation_process` (9 sites) and `wifi_connect_process` 0xfc
    (ptapply, review 68);
  - the guarded-args and decap proofs (review 66);
  - the a1222-n80 / review 71 approvals.
- **Reopened by A-1222:** scan_profile_check, wifi_softap_set_config, ieee80211_phy_init,
  ieee80211_setup_ratetable, ieee80211_add_extcap and ieee80211_ioctl_process. Their new one-way
  sites (from labels) are classed by what the a1222-n80 conditional proofs wait on.
- **WAPI gate (17 sites, 6 bodies), refreshed with the order-independent census**
  ([census-gic628.txt](census-gic628.txt)). The direct writers are still only
  ieee80211_register_wapi_cb and ieee80211_unregister_wapi_cb. The rows that still block the
  all-time invariant are:
  - the TIM bit stores of `ieee80211_set_tim` (range +431..+2478; the bound is the node's AID, so the
    node lemma);
  - `ieee80211_mt_key_set_mask` (the index comes from libespnow);
  - the `ieee80211_ccmp_decrypt` table-cell rows;
  - held rows (6 withheld from the file);
  - the two BULK rows refresh named.

  The node+308 slot rows store zero, as refresh found. So the WAPI sites are now classed as points-to
  debt ("g_ic index rows (+628)"), not as a proof candidate.
- **The g_ic+436 (wpa_funcs) NULL tests** in scan_add_ssid_do, cnx_do_handoff,
  ieee80211_hostap_attach 0x70 and wifi_softap_stop 0x120 have the a1222-n80 lifecycle ruling for
  their direct writers. The all-time part rests on CENSUS-a1222-gic436's open INDEXED rows (node
  lemma, table-cell lemma, one held BULK row), so they are points-to debt.
- **g_ic+20** ([census-gic20.txt](census-gic20.txt), order-independent). The direct writers are
  wifi_create_softap 0x4c/0x10e and wifi_destroy_softap 0x54. The INDEXED rows are bounded away from
  +20..23 except `ieee80211_ccmp_decrypt` (table cell). The escape rows (the same ESC_EXT, ESC_IND,
  ESC_MEM and ESC_STK groups as the other g_ic censuses) are not triaged here, and 5 ESC_IND rows naming
  held bodies are withheld.
  NULL is a real value (STA-only mode), so these sites also need every caller gated on AP mode. That
  is not shown, and this lane did not pursue whether an ungated caller exists.
- **g_ic+572** ([census-gic572.txt](census-gic572.txt)) is the residue for PROOF-a1222-extcap. Its only
  direct writer is wifi_ioctl_ht2040_set (two stores). Its open INDEXED rows are the same three
  families as +628.

### Proofs (approved by review 78)

**[PROOF-sweep2-pmp-guarded-args.md](PROOF-sweep2-pmp-guarded-args.md)** covers four entry NULL
asserts whose callers guardnn alone left NOT-NN:
- `cnx_node_leave` 0xe (14 callers);
- `ieee80211_setup_phy_mode` 0xa (3 callers);
- `ieee80211_parse_htcap` 0xc (2 callers);
- `ieee80211_ampdu_reorder` 0x1c (`a1`, 2 callers).

In each, the caller dereferences the argument register (offset 0..2047) before the call. Under
review 70's approved [P-abort-PMP], a NULL there would end the execution in the panic handler.
`ieee80211_ampdu_reorder` is also stored in net80211_funcs slot 92. Its slot readers are the ones
PROOF-ht-open-rom (review 56) already counted, re-checked here in [rom-slots.txt](rom-slots.txt).

The tool is [guardnn_pmp.py](guardnn_pmp.py): guardnn imported unmodified, plus that one transfer
rule. It has 9 new controls and re-runs the 14 original ones ([controls/run.sh](controls/run.sh)).

With the approval, **`ieee80211_ampdu_reorder` is strong**: 0x18 is already approved and the body has
no other one-way site. The other three keep node points-to or open-caller sites.

The same rule was applied mechanically at every non-held, non-approved `beqz`/`bnez` site, as an
intra-body check. It closes none: every tested value is freshly loaded. With the rule,
`ieee80211_crypto_encap` keeps one NOT-NN caller and `ieee80211_mgmt_output` keeps two.

**[PROOF-sweep2-encap-esfbuf-open-rom.md](PROOF-sweep2-encap-esfbuf-open-rom.md)** covers
`ieee80211_encap_esfbuf` 0x36, an entry-`a0` NULL assert (`s2 = a0` at +0x1a), by the method of the
approved PROOF-refresh-decap-open-rom:
- both flash callers pass NN;
- the address is also stored in net80211_funcs slot 52;
- slot 52 is read only by the ROM copy of `ieee80211_output_process` (taint56, all three revisions),
  whose `esp32c3.rom.ld` binding is commented out;
- review 56's `romref56.py` finds no reference to that copy except its own `__call_` stub's jump,
  and none to the stub.

The body keeps 0x3e (node debt).

### Proof candidates

**`cnx_update_bss_more` 0x54** is a `g_ic`+16 NULL test on the mesh path (g_ic+116 non-NULL). Both
writer censuses are complete: +16 in ptapply (approved, review 68) and +116 in this lane's run
(`ieee80211_ifattach` and the mesh_quick init/deinit).

Review 78 ruled the state **in domain**. ESP-IDF forbids Wi-Fi API calls between `esp_mesh_start` and
`esp_mesh_stop` only while self-organized networking is enabled. After
`esp_mesh_set_self_organized(0, 0)`, `esp_wifi_set_mode(WIFI_MODE_AP)` is allowed and destroys the
STA vap.

What the witness still needs (checked after the ruling):
- **Mode change.** Neither `esp_wifi_set_mode` nor `wifi_set_mode_process` tests any mesh state before
  `wifi_mode_set`, which calls `wifi_destroy_sta` for an AP-only mode. g_ic+116 is cleared only by
  `ieee80211_mesh_quick_deinit`, which `esp_mesh_stop` posts.
- **Receive path.** `cnx_update_bss_more`'s only caller is `scan_parse_beacon` (+0xbb4, +0xd6c), and
  `scan_parse_beacon`'s only caller is `sta_recv_mgmt`. So the witness needs a beacon (for example
  during an AP-mode scan) to reach `sta_recv_mgmt` through `sta_input` with the STA vap destroyed.
  `sta_input` takes its vap from the node it is handed, not from g_ic+16. Whether libpp's receive
  dispatch hands it such a node in AP-only mode was not settled statically here. It crosses libpp/ROM
  receive dispatch and a body whose sites are held.

**Proposed next step: a board observation** (board agent), on the usual channel and power rules:
1. mesh initialised and started on our own AP;
2. `esp_mesh_set_self_organized(0, 0)`;
3. `esp_wifi_set_mode(WIFI_MODE_AP)`;
4. `esp_wifi_scan_start` with our AP beaconing, the image instrumented for `cnx_update_bss_more`'s
   0x54 arms.

If the NULL arm is observed, the fixture twin is one line in wave28.py's `cnx_update_bss_more` list:
`mk_ubm(mesh=1, sp10=500, has_v=0, v320=5)`, i.e. +16 NULL with the mesh quick table set. If the
arm is not observed, the reachability question goes to a proof over the receive dispatch. No case
was added: without the construction it would be a counted arm without an in-domain witness.

**Static follow-up (n80-apmode, 2026-12-22).** The receive-dispatch part is settled: when `g_ic`+16
is NULL at dispatch (`WIFI_MODE_AP` after `wifi_destroy_sta`), no received frame reaches
`sta_recv_mgmt`, so no AP-mode scan result reaches `scan_parse_beacon` through the STA path. The
board scenario above (mode AP, then `esp_wifi_scan_start`) therefore cannot reach the arm. Board
round apiqs6 (claude/c3-reach 500c56df) agrees: every AP-mode `esp_wifi_scan_start` returned
`ESP_FAIL` and the arm was not reached. The static reason is `wifi_scan_start_process`, which returns
-1 unless the stored Wi-Fi mode is STA or APSTA (its first test, before any scan state is touched), so
an AP-only device never starts a scan. The other route, `g_ic`+16 changing inside the receive window, is **held
(private); see coordinator**. No witness case and no proof file: the site stays "proof candidate"
until the coordinator rules.

**`cnx_connect_to_bss` 0x13e** asserts that the STA vap is non-NULL. The vap is `g_ic`+16, loaded once
into a register at +0x26. The +16 writer census is complete, so what remains is a lifecycle argument
over the two callers: `cnx_csa_fn_process` (from `ieee80211_csa`) and `cnx_do_handoff_internal` (from
wifi_sta_connect_internal_process). The neighbouring 0x142 compares the BSS node's vap with it
(node debt).

### In-domain witnesses

None were built. Of the non-held one-way sites outside the A-1222 holds, the only one whose missing
arm might be reachable through public APIs is `cnx_update_bss_more` 0x54 (above). The g_ic+20
NULL arms are assert hangs, and this lane did not pursue whether they are reachable (see the brief's
stop rule for retail hangs).

## Files

| File | What |
|---|---|
| [census.json](census.json), [build_census.py](build_census.py) | the census and its generator |
| [PROOF-sweep2-pmp-guarded-args.md](PROOF-sweep2-pmp-guarded-args.md) | approved by review 78 (4 sites) |
| [PROOF-sweep2-encap-esfbuf-open-rom.md](PROOF-sweep2-encap-esfbuf-open-rom.md), [rom-slots.txt](rom-slots.txt) | approved by review 78 (1 site); slot 52 and 92 reader outputs |
| [REVIEW-78.md](REVIEW-78.md) | the review |
| [guardnn_pmp.py](guardnn_pmp.py), [controls/](controls/) | the [P-abort-PMP] rule over guardnn, and its controls |
| [pmp-guarded-args.sh](pmp-guarded-args.sh), [pmp-guarded-args.txt](pmp-guarded-args.txt) | the proof's caller verdicts (pmp and plain) |
| [census-gic20.txt](census-gic20.txt), [census-gic572.txt](census-gic572.txt), [census-gic628.txt](census-gic628.txt) | order-independent globflow rows, held rows withheld (counts in each header) |

## Commands

    # receipts and case edges (KEYS: the 79 keys; tools/c3_dispositions.py not_default_keys excluded)
    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    # needs the untracked held list local/embargo/n80-refresh-held.json (from the coordinator)
    python3 -B evidence/c3-snowball-08/libnet80211/sweep2/build_census.py PC.json RC > census.json
    # globflow (order-independent), libnet80211.a + ROM rev3/rev101, as review 71's rungf1.sh:
    python3 -B evidence/c3-snowball-08/libnet80211/globals/globflow.py --lst LST --idf $IDF_PATH \
      --archives $IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a \
      --rom-elf ROMELFS/esp32c3_rev3_rom.elf ROMELFS/esp32c3_rev101_rom.elf \
      --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom.ld $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom.eco3.ld \
      --target g_ic:20-23 --target g_ic:580-583 --target g_ic:628-631 --target g_ic:572-575 --target g_ic:116-119 --json gf.json
    # slot readers (slots 52, 68, 92): review 56's taint56.py and romref56.py, commands in
    # PROOF-sweep2-encap-esfbuf-open-rom.md
