<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211: refreshed census of the partial bodies' one-way sites (n80-refresh, 2026-12-21)

**Question.** At main 90744c22, 80 libnet80211 entries were `partial`, with 206 one-way branch sites
between them. The strength lanes (strength-out, -ioctl, -ht, -cnx) classified most of those sites on
2026-12-20, before the 12-21 tools and rulings existed. Which sites close now?

**Inputs used.**
- `tools/regress.py --case-edges` over the 80 bodies (80/80 accepted) and `tools/partial_classes.py`
  for the class letters (a 95, u 63, b 44, n 4).
- `tools/infeasible_sites.json`; strength-out `sites.json`; strength-ioctl and strength-cnx
  `census.json`; strength-ht README table; globals README; log-reentry and hook-audit READMEs;
  claude/n80-proofs2 0e351760 (`proofs2/README.md`, not yet merged).
- Tools: strength-ht `guardnn/` (entry-argument NULL chains, approved by review 52); review 56's
  `taint56.py` (CFG dataflow of `net80211_funcs` slot reads, flash and ROM); `globals/globflow.py`
  (anchor-aware global writer census); `tools/hook_value_check.py` (the OWE stub model); proofs2's
  results for the log-hook windows and review 62's in-domain deinit/re-init race.
- Rulings through COORDINATOR-NOTES 2026-12-21 (gates whose only nonzero source is compiled-out code;
  entry/argument NULL tests (2026-12-20); reach-only; [P-abort]; app races on caller-owned
  buffers; esp_private; heap-field dispositions are debt).

**Skipped as instructed:** held bodies and sites (held (private); see coordinator) and sites that
need a heap points-to lemma (still debt).

## Outcome

[census.json](census.json) has every site with its regress class letter, the outcomes reached, any
beyond-domain reason, the class and a note. `build_census.py` regenerates it from regress receipts
and fails if any site is unclassified.

| Class | Sites | What it means here |
|---|---:|---|
| closed: case | 18 | two-way now through new in-domain cases (below) |
| approved | 18 | reviewed infeasible: 9 earlier, and the 9 sites of the two proofs here (review 66, [REVIEW-66.md](REVIEW-66.md)) |
| proof pending review (n80-proofs2) | 1 | `wifi_connect_process` 0xfc (PROOF-wcp-gic116, conditional) |
| proof candidate | 33 | a route is named in the note, not finished: 17 WAPI-gated sites ([CANDIDATE-wapi-gate.md](CANDIDATE-wapi-gate.md)) and 9 `ieee80211_max_bandwidth_negotiation_process` re-reads of `g_ic`+16 (below) |
| open-caller | 10 | an entry NULL test with a NOT-NN caller |
| open | 23 | no route with today's tools; the note says what is missing |
| debt: heap points-to | 36 | heap fields |
| debt: in-domain race arm | 1 | `wifi_connect_process` 0xf6 (review 62) |
| withheld | 63 | held (private); see coordinator: the sites of 11 held bodies and held sites elsewhere, as counts only (`withheld` in census.json; 7 more bodies have only such sites and are not listed) |
| disabled-by-esp-idf (body) | 3 | `esp_wifi_op_class_supported_internal` (MBO) |

(The counts are census.json's; regenerate to check.)

### New in-domain cases (committed with ledger syncs)

All three come from the same finding. hook-audit2 labelled cases beyond-domain where the
`scan_parse_owe_opclass_chan` stub result disagrees with the retail function on the case's own OWE
transition element bytes. Those labelled cases were the only ones reaching 18 sites the other way.
The fix keeps the labels and adds twins, appended after every other case, whose element bytes
(received-frame content, so any bytes are in domain) make the retail function agree with the stub.
`tools/hook_value_check.py` reports exactly the original labelled cases afterwards.

| Body | Before | After | Note |
|---|---|---|---|
| `scan_profile_check` | 120/125 | 123/125, **strong** | 0x618/0x820 were already approved |
| `scan_parse_beacon` | 164/179 | 177/179 | 0xb0 open; see census.json |
| `scan_add_ssid.isra.0` | 20/26 | 22/26 | see census.json |

### Proofs (approved by review 66, 2026-12-21)

| Proof | Sites | Bodies now strong |
|---|---|---|
| [PROOF-refresh-guarded-args.md](PROOF-refresh-guarded-args.md) | 8 entry NULL asserts (guardnn, review-52 method) | `chm_set_home_channel`, `ieee80211_phy_init`, `ieee80211_recv_action` |
| [PROOF-refresh-decap-open-rom.md](PROOF-refresh-decap-open-rom.md) | `ieee80211_crypto_decap` 0x6 (review-56 method; slot 96 is read only by the unreachable ROM `sta_input`) | `ieee80211_crypto_decap` |

### Not a proof yet: the WAPI gate

[CANDIDATE-wapi-gate.md](CANDIDATE-wapi-gate.md) takes the 21 sites gated on the WAPI ops table
`g_ic`+628 (17 named sites plus 4 in a held body; non-NULL only after `ieee80211_register_wapi_cb`, reached only through the esp_private
`esp_wifi_internal_wapi_init` under `CONFIG_ESP_WIFI_WAPI_PSK=n`). The direct writers are settled by
the anchor-aware census ([census-gic628.txt](census-gic628.txt)), but an all-time invariant also needs
the indexed, bulk and escape rows, some of which are held (counts in the census files). It would make `cnx_connect_op`,
`cnx_sta_leave` and `ieee80211_parse_wapi` strong.

### Not a proof yet: ieee80211_max_bandwidth_negotiation_process (9 sites)

The strength-cnx census left these as heap/shared-state debt. `g_ic`+16 is a global field, so the
12-21 tools apply. The body re-tests `g_ic`+16 against the vap it loaded at 0x0e/0x18, and the
argument has the shape of proofs2's PROOF-wcp-gic116: the body runs only on ppTask (`cg.py ctx`:
receive slots, the ieee80211 timer, `sta_rx_cb`); the window runs no application code (its only
`wifi_log`, in `get_channel_max_bandwidth`, needs a NULL regdomain that `ieee80211_is_40mhz_valid_bw`
has already excluded); and the direct writers (`wifi_create_sta`, `wifi_destroy_sta`) run only under
IPC handlers ([census-gic16.txt](census-gic16.txt)). Review 62's re-init race does not reach it: the
re-init's memset runs on the new ppTask after the survivor is deleted. What is missing is premise E
(the escape rows, as for PROOF-wcp-gic116) plus two ESC_MEM rows this target adds (`chm_init` 0xdc
and `scan_start` 0xe0 keep `g_ic` addresses in heap objects), which need heap reasoning.

### Note for the coordinator

`wifi_get_sta_list_process` is `partial` although every one-way site it has is approved: the
strength-ioctl domain check lists counted arms "not shown in domain". It is outside this census and is
listed here so it is not lost.

## Commands

    # receipts and case edges for the 80 bodies (KEYS: the base commit's libnet80211 partial keys)
    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    # needs the untracked held list local/embargo/n80-refresh-held.json (from the coordinator)
    python3 -B evidence/c3-snowball-08/libnet80211/refresh/build_census.py PC.json RC > census.json
    # OWE stub consistency (after the case changes)
    uv run --script tools/hook_value_check.py scan_profile_check scan_parse_beacon scan_add_ssid --out DIR

PC.json comes from the base commit's receipts (it lists the 206 sites); RC must hold receipts graded
on this branch, so sites closed by the new cases come out as "closed: case".
