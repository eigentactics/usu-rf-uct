<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# C3 strength audit 01 (2026-12-06)

## Why

The C3 reach lane's HCI sweep hung the ROM-override BLE image in `r_bigHexInversion256`. That body
was labelled "RV32 differential oracle verified", but:
- its 12 cases gave the input a count of 0, so the inversion loop never ran;
- the table calls it makes were no-op stubs;
- the verifier's exemption table excused 24 of its 28 branch sites as "never executed".

This audit checks every C3 entry outside libnet80211 against the verifier's exemption table, and
re-runs today's oracle for the entries that table selects (238) and for five `ecc_p256.o` bodies.
Every other entry keeps the label of its recorded grade. libnet80211 is the Rust lane's and is only
counted here; that lane re-graded it separately afterwards. The coordinator's rulings of
2026-12-07 set the rules. `tools/strength_audit.py apply` produced `audit.json` and the ledger
changes from a fresh `tools/regress.py` report.

## Rules

- **R1.** For each of the 238 R1 entries whose exemption line names "never executed" sites, the
  empty-body negative control was rerun.
  - 195 were accepted with the control caught, so none of those became `none`.
  - 246 entries outside libnet80211 have "never executed" sites, not 238. The other 8 were `strong`
    and became `partial` under R2; `audit.json` records them as R2 rows with no negative-control
    result, so the published record does not show whether any of the 8 should be `none`. Four
    libnet80211 entries (5 sites) have the same kind of site and were not rerun here.
  - The other 43 are not accepted by today's oracle and became `unreproduced`, a new C3 label
    (`ledger/README.md`).
  - Their `notes` name the failure class and the case pool involved.
- **R2.** A `strong` entry with exemption-table sites that have no reviewed proof in
  `tools/infeasible_sites.json` became `partial`. That applied to 17 entries.
  - Lines classed "(x) N in another function of the same section" don't count: those sites lie
    outside the body and outside its branch total.
  - Three libnet80211 entries have the same problem and are counted, not changed:
    `ieee80211_setup_basic_htrates`, `ieee80211_setup_phy_mode` and `ieee80211_setup_ratetable`.
- **R3.** Five `ecc_p256.o` entries are `strong` with no branch coverage. The verifier measures 0
  sites in each, the retail disassembly has 0 conditional branches, and the negative control is
  caught. All five stay `strong`: `r_AddP256`, `r_GF_Point_Jacobian_To_Affine256`,
  `r_MultiplyByU16ModP256`, `r_ecc_gen_new_public_key` and `r_ecc_is_valid_point`. R3 ran only for
  bodies in this audit's regress report: the ledger had 2,190 `strong` entries outside libnet80211
  with no measured branch sites, and the other 2,185 were not re-checked.
- **R4.** Coverage is unchanged: `whole` stays `whole`.
- **R5.** Every affected entry's `notes` gained a dated line: "oracle cases never executed N of M
  branch sites", and the reason for any label change.

Only `evidence_strength` (60 entries, all downgrades) and `notes` (255 entries) changed.

## The 43 unreproduced entries (`audit.json`, `unreproduced`)

- **Behaviour, 8.** Today's oracle sees the C differ from retail. Each had one bounded triage pass
  (2026-12-07). For the emulator faults, the check was whether retail alone completes every case
  (verify.py preflight); it did for all three.
  - **7 → `revoked`**, the fix queue. In each, retail completes the case and the candidate's
    observable behaviour differs:
    - `esp_mesh_best_effort_tx` (whole): the candidate writes write-protected memory.
    - `esp_mesh_ap_list_update_invalid` and `f_llc_op_phy_upd_ind_handler`: unmapped reads.
    - `r_hci_cmd_received` (whole): control flow differs from the second callback on.
    - `r_lld_adv_pkt_rx_connect_ind_hack` (whole): 4 callbacks against retail's 5.
    - `mesh_select_parent`: one arena byte differs.
    - `r_lld_scan_frm_eof_isr`: under the varied-fill pass it passes a fill-derived value where
      retail passes a constant.
  - None was a fix small enough to make and confirm within the pass. Coverage is unchanged, so two
    of the three `whole` ones (`esp_mesh_best_effort_tx`, `r_lld_adv_pkt_rx_connect_ind_hack`) still
    run in the removal images with known divergent C. The third, `r_hci_cmd_received`, is ROM-bound:
    a normal removal image runs the mask-ROM copy, and its C ran only in the opt-in ROM-override
    build, which no longer selects revoked bodies.
  - **1 stays `unreproduced`:** `esp_mesh_parse_conflict_assoc_ie`. Its only difference is a retail
    pointer into its own image that the argument normaliser leaves unmapped, so it is not confirmed
    as the C's.
- **Pool regenerates but lacks cases or outcomes, 32.** The searched pool in
  `oracle/case-manifest.json` was regenerated from your SDK (`oracle/regenerate-cases.py`'s commands),
  and the fixture then lacks cases, negative-control detection, or both outcomes of a branch.
  - That the regenerated pools don't reproduce the recorded grades is itself a reproducibility
    finding.
- **No pool in manifest, 3.** The three `libopenthread_br` C++ bodies have no searched pool listed.

## Kept from coming back (tier 1)

`tools/strength_audit.py check` keeps all three of these:
- No `strong` entry outside libnet80211 may have an exemption site without a reviewed proof
  (since extended to libnet80211 as well, after the Rust lane re-graded that archive).
- The total of "never executed" exemption sites may only go down; it is now 1,318.
- The count of `unreproduced` entries may only go down by this check; it was 36 after this audit
  (43, less the 7 revoked). The reproduction sweep (`evidence/c3-reproduce-01/`) has since labelled
  more entries and raised the ceiling with each batch, so the current figure is in
  `tools/strength_audit_baseline.json` and the README table.

The ceilings are in `tools/strength_audit_baseline.json`.

## Re-grade queue

`audit.json` `regrade_queue` holds 255 entries, unreproduced first, then whole before candidate.
Writing new cases to earn back strength is separate work. This audit only lowers labels.
