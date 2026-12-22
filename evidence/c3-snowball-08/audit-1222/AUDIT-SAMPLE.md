<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222: spot-check of C3 strength promotions since 2026-12-17

> Tracked copy (2026-12-22) of the A-1222 auditor's report. Edits from the scratch original: held material reduced to
> counts, retail instruction and data-byte quotes paraphrased, scratch paths shortened (the work files stay local and are not
> published). Holds applied from it: `HOLDS.md`.

Auditor: independent Claude subagent. Date: 2026-12-22. The repository was only read, never
modified. The audit grades `origin/main` at `6466fab1` (2026-12-22 00:18) against the baseline
`f69733b0`, the last first-parent commit before 2026-12-17.

## Population

- `transitions.py` walked the 124 first-parent commits that touch `ledger/esp32c3.json` in
  `f69733b0..origin/main`. Every change of `evidence_strength` to `strong` is listed in
  `promotions.tsv`, with commit, time, prior label, current label and branch coverage.
- 227 such promotions touched 224 entries:
  - 153 entries are still `strong`.
  - 71 have been lowered again: 70 libmesh entries (the 12-19 claims-audit demotion) and 1 libpp entry.
  - 3 entries are held. They are excluded from the sample and are not described.
- The 150 eligible entries (currently strong, not held), by archive and promotion reason:

| Archive | Case-driven | Infeasible-site proof |
|---|---:|---:|
| libespnow | 1 | 43 |
| libmesh | 1 | 20 |
| libnet80211 | 0 | 22 |
| libphy | 3 | 1 |
| libpp | 6 | 6 |
| libsmartconfig | 0 | 32 |
| libwapi | 5 | 10 |

The promotion reason is "infeasible" when the body has entries in `tools/infeasible_sites.json` for
its archive, and "case" otherwise.

## Sample

- `sample.py` drew a stratified random sample of 30 with seed 1222 (`random.Random(1222)`).
- Every stratum got at least one body, and the rest were allocated roughly in proportion:
  - espnow: case 1, inf 7
  - mesh: case 1, inf 3
  - net80211: inf 4
  - phy: case 1, inf 1
  - pp: case 2, inf 2
  - smartconfig: inf 5
  - wapi: case 1, inf 2
- The sample is in `sample.json`. Its 30 bodies hold 101 infeasible sites (`sample-sites.json`).

## Method

1. **Regrade.**
   - I ran `tools/regress.py --keys keys.txt --receipts --case-edges` on a build host, under nice 15,
     `ulimit -v` 16 GB and oom_score_adj 1000, on a `git archive` export of `origin/main`.
   - The generated tables (`calleeargs_*.json`, `rom-survey/*.json`) were copied from a
     tier-2 tree `t2-pt-apply` (`446c1313`). Their hashes are in `generated-tables.sha256`.
   - 7 bodies first failed for lack of their searched pools. I regenerated those pools with
     `oracle/regenerate-cases.py --only NAME --no-tables` (logs: `pool-*.log`) and regraded all 30.
2. **Counted arms.**
   - Per-case retail edges came from `--case-edges`.
   - Per-case inputs came from `casedump.py`: arguments, label, attributes, and the byte diff against
     the nearest base case.
   - `arms.py` maps every counted arm to its unlabelled witness cases. Each witness was then judged
     against the rulings: retail return sets and the 12-19 consistency rule for stubs, named in-domain
     writers for globals (anchor-aware), and real callers for arguments.
   - `tools/hook_audit.py` ran on all 30 bodies (`hook-audit/`, `hook.log`). `tools/hook_value_check.py`
     only models `scan_parse_owe_opclass_chan` and `chm_set_snd_chan`, and no sampled body calls either.
3. **Infeasible sites.**
   - Each site got one independent check from our own relocation, anchor and caller scans over the
     17 pinned archives, the ESP-IDF sources and the ROM linker scripts. The author's scripts were not
     re-run.
   - Retail objects were disassembled from the pinned ESP-IDF (archive SHA-256 verified against
     `tools/c3-radio-archives.sha256`). The listings stay in this scratch directory.

The per-body checks were split across five forks of this auditor, one per archive group. I re-checked
the key claims behind every WRONG verdict myself (see "Spot re-verification").

Verdict meanings:
- **OK:** the strong claim stands.
- **DOUBT:** a rule-level gap or a bookkeeping inconsistency that does not by itself break the claim.
- **WRONG:** the recorded `strong` is not supported under the current rules. Some counted arm has no
  in-domain witness and no proof. In most cases this is fixable with cases or proofs.

## Results

Regrade: all 30 bodies pass with today's oracle and reproduce the recorded `branch_coverage` exactly.
Every one-way site is an approved infeasible site.

| # | Key | Archive | Reason | (1) Regrade | (2) Counted arms in domain | (3) Infeasible sites | Verdict |
|---:|---|---|---|---|---|---|---|
| 1 | mt_set_wake_window | libespnow | case | 2/2 ok | yes (0x34→0x40 via the public uint16 window) | none | OK |
| 2 | mt_get_key_idx.constprop.0 | libespnow | inf | 3/5 ok | **no:** 0x3a→0x3e | 2/2 facts hold; class A pre-init gap | **WRONG** |
| 3 | mt_set_peer_rate_config | libespnow | inf | 36/52 ok | **no:** 7 arms | 16/16 hold (0x134/0x184 re-derived) | **WRONG** |
| 4 | mt_register_send_cb | libespnow | inf | 1/3 ok | yes | 2/2 hold; pre-init gap | DOUBT |
| 5 | esp_now_add_peer | libespnow | inf | 3/7 ok* | yes | 4/4 hold; pre-init gap | DOUBT |
| 6 | esp_now_unregister_send_cb | libespnow | inf | 3/7 ok* | yes | 4/4 hold; pre-init gap | DOUBT |
| 7 | mt_register_recv_cb | libespnow | inf | 1/3 ok | yes | 2/2 hold; pre-init gap | DOUBT |
| 8 | mt_get_user_oui | libespnow | inf | 1/3 ok | yes | 2/2 hold; pre-init gap | DOUBT |
| 9 | mesh_bcn_change_timeout_process | libmesh | case | 1/1 ok | yes (writers of g_is_standalone_sta store 0/1) | none | OK |
| 10 | mesh_wifi_event_init | libmesh | inf | 3/6 ok* | 0x30 NULL arm witnessed only by an out-of-domain NULL-adapter case | 4/4 hold | DOUBT |
| 11 | mesh_get_subnet_nodes_num | libmesh | inf | 8/10 ok* | **no:** 0x6, 0x12, 0x6e, 0x7a, 0xa4 arms | 4/4 hold | **WRONG** |
| 12 | mesh_nwk_process_scan_done | libmesh | inf | 18/22 ok* | **no:** 0xf0, 0xc0, 0xcc, 0x1fe arms; 4 class A sites counted only through NULL-adapter cases | 8/8 hold | **WRONG** |
| 13 | ieee80211_set_gtk | libnet80211 | inf | 1/2 ok | yes | 1/1 holds | OK |
| 14 | ieee80211_add_htinfo_vendor | libnet80211 | inf | 0/1 ok | n/a | 1/1 holds | OK |
| 15 | ieee80211_add_htinfo | libnet80211 | inf | 0/1 ok | n/a | 1/1 holds | OK |
| 16 | (1 libnet80211 body; not named in this copy) | libnet80211 | inf | ok | yes | 1/1 holds | OK |
| 17 | rx_agc_reg_opt | libphy | case | branch-free ok | n/a (6 exemptions all at or beyond body_size) | none | OK |
| 18 | set_rx_sense | libphy | inf | 18/20 ok* | **no:** no in-domain case at all | 2/2 hold | **WRONG** |
| 19 | hal_mac_deinit | libpp | case | 1/1 ok | yes (2 hook hits are MMIO reads, unconstrained) | none | OK |
| 20 | wDev_AppendRxBlocks | libpp | case | 7/7 ok | yes | none | OK |
| 21 | pm_tbtt_process | libpp | inf | 13/18 ok | yes | 5/5 hold (anchor-aware g_pm census) | OK |
| 22 | esf_buf_alloc_dynamic | libpp | inf | 9/11 ok | yes (hook hit = esf_buf_free_static deinit race) | 2/2 hold (jump table decoded) | OK |
| 23 | KISS_Init_Glob_Diret | libsmartconfig | inf | 2/6 ok | yes | 4/4 hold | OK |
| 24 | sc_cmp_bssid_crc | libsmartconfig | inf | 13/29 ok | yes | 16/16 hold | OK |
| 25 | sc_system_init_done | libsmartconfig | inf | 3/5 ok | yes (NO_MEM returns) | 2/2 hold | OK |
| 26 | sc_ciper_type_transfer | libsmartconfig | inf | 1/3 ok | yes (one residual noted) | 2/2 hold | OK |
| 27 | esp_smartconfig_start_local | libsmartconfig | inf | 12/24 ok | **no:** 0x222→0x226; DOUBT on 0xee→0xf0 | 12/12 hold | **WRONG** |
| 28 | wapi_sm_rx_pkt | libwapi | case | 7/7 ok | yes (0x12 via FAULT_TARGETS deinit race) | none | OK |
| 29 | wapi_sm_set_param | libwapi | inf | 2/5 ok | yes | 3/3 hold | OK |
| 30 | wapi_sm_wpi_crypt.part.0 | libwapi | inf | 1/2 ok | yes | 1/1 holds | OK |

\* Graded only after regenerating the body's searched pool from the manifest.

**Totals: 18 OK, 6 DOUBT, 6 WRONG.** 101 infeasible sites were checked. All 101 hold for the claim
their entry states. 8 libespnow class A sites carry the pre-init rule gap described below.

## WRONG findings

1. **esp_smartconfig_start_local: arm 0x222→0x226 (g_SC_Select ≥ 4 and ≠ 3).**
   - The only witnesses are cases 2, 4, 6, 8, 10, 11, 12 and 14. In each, g_SC_Select (arena+0x20c4)
     holds the generic fill pattern.
   - Retail g_SC_Select is `.data` initialised to 2 (`sc_sniffer.o`, `.LANCHOR2` = section
     `.data.g_SC_Select`). Its only store is `esp_smartconfig_set_type_local`+0x1c, after
     an unsigned bound check against 3, so only 0..3 are ever stored.
   - Every other `.LANCHOR2` use is a load, including the address taken in
     `sc_channel_timer_cb_local`, which is only read through. No other archive or ESP-IDF source names
     the symbol.
   - So the arm is infeasible, it has no proof, and 12/24 + 12 infeasible overstates. Fix: label the
     fill-pattern cases and add a reviewed proof; the facts above suffice.
   - Also DOUBT: 0xee→0xf0 (smartconfig_get_status ≠ 0) is reached only by case 16, i.e. start while a
     run is active. `esp_smartconfig.h` says "Can not call esp_smartconfig_start twice before it
     finish", which the 12-18 documented-precondition ruling puts out of domain. A ruling or a proof is
     needed.
   - The same pattern may exist elsewhere: wave49 base cases are fill-pattern arenas, so other wave49
     arms keyed on pattern-valued globals, not only stub slots, may have the same gap.

2. **set_rx_sense: no sampled case is in the default domain.**
   - The callers in a default build are libnet80211 `reset_cs_thres` (constant -99) and
     `update_cs_thres`, which clamps to [`g_dynamic_cs`+0, +1] = [-99, -65].
     - The `.data` initialiser is the pair (-99, -65).
     - `.LANCHOR18` (section `.data.g_dynamic_cs`) is referenced only by those two functions, which
       write +2, +4 and +8.
   - The third caller, librftest `run_rftest_case`, links only with `CONFIG_ESP_PHY_ENABLE_CERT_TEST`
     (default n).
   - `read_hw_noisefloor` returns values in [-1024, -1], but the fixture feeds values such as 2149 and
     4,200,320. `set_rx_sense` is missing from `phy_stub_callers.json`, so the libphy stub screen
     never labels these cases.
   - Under the default domain, 8 counted sites need argument 0 and are one-way in domain: 0x3a, 0x5a,
     0x78, 0x19e, 0xb4, 0x1c8, 0x202 and 0x22a. In-domain coverage is 10/20.
   - Even if the cert-test caller is admitted (any int8), 8 counted arms have no in-domain witness,
     although all are reachable.
   - The two infeasible proofs (0x1cc, 0x206) hold. An independent Python model of the branch
     structure reproduces the emulator's edges on all 43 cases.
   - Reproducibility: the manifest pins `case_search` seed 2 without an iteration bound. The
     regeneration stopped "stale" at 13,146 iterations and reproduced 18/20, but the pool is not pinned.

3. **mt_set_peer_rate_config: 7 counted arms without a caller-legal witness.**
   - The only caller is `esp_now_set_peer_rate_config`+0x252. It passes config = s0, which it checks
     non-NULL at 0xd4, and peer buffer = s3, a malloc result checked at 0x198. The function is
     undeclared in ESP-IDF.
   - So 0xe→0x10 (cases 13 and 73: a1 NULL) and 0x2a→0x10 (case 12: a0 NULL) are infeasible in
     domain, and neither has a proof.
   - 0x30→0x262, 0x274→0x276, 0x2c6→0x2c8, 0x2e8→0x2fe and 0x2ec→0x2ee are reached only with phymode 0
     and rate 0, or random memory with phymode > 6. The caller rejects these combinations. The arms
     look reachable with legal inputs (rate 41/42, or a lock-wait abort), but no case shows it.

4. **mt_get_key_idx.constprop.0: arm 0x3a→0x3e (all 25 key indices masked on interface 0 or 1).**
   - The only witnesses (cases 1, 5, 9, 15, 16 and 17) answer 1 to every `ieee80211_mt_key_is_mask`
     call.
   - Each answer is in the retail set, but no in-domain state has been shown to produce the combination
     (12-19 consistency rule).
   - `ieee80211_mt_key_set_mask` has a single caller, `mt_set_lmk`, which sets one bit per encrypted
     peer (callers: mt_add_peer and mt_mod_peer). The fork's peer-cap analysis gives at most 20 bits.
   - I did not fully re-verify that mt_mod_peer cannot leak bits. Either an invariant proof or an
     in-domain construction is needed.

5. **mesh_get_subnet_nodes_num: argument and global arms without in-domain witnesses.**
   - The public wrapper `esp_mesh_get_subnet_nodes_num` returns ESP_ERR_MESH_ARGUMENT on a NULL
     child_mac and never calls the body. The only other caller, `mesh_nwk_io_process` io type 2, is fed
     only by that wrapper.
   - Arms 0x6→0x8, 0x12→0x16/0x22 and 0x2a→0x2c/0x16 rest only on cases 13, 14 and 17 (a0 = 0). None
     of these sites has an infeasible entry.
   - 0x6e→0x72 and 0x7a→0x7c need g_log_level values such as 0xca4787af. Its only writer,
     `esp_wifi_internal_set_log_level`, stores 0..7.
   - 0xa4→0xa8 needs `g_mesh_ext_cfg`+189 = 126, but `esp_mesh_set_ap_connections` enforces 1..10.
   - A non-NULL-argument proof (review 07/16 rules) and value twins would likely restore it.

6. **mesh_nwk_process_scan_done: 4 arms without in-domain witnesses.**
   - The body is called only from `mesh_nwk_task_main`, which runs only after `esp_mesh_start`, so
     every entry is after init.
   - 0xf0→0x164: only case 16, which has a NULL adapter.
   - 0xc0→0x2a: only event ids ≥ 0x01000000 or about 0x4028xx.
   - 0xcc→0x1e4: only g_mesh_self_organized = 6 or 0xff, while writers store 1 or a C bool. The `bnez`
     outcome is the same as for 1, but the witness itself is out of domain.
   - 0x1fe→0x228: only case 22, where out[5] is pre-seeded 0xff and the
     `esp_mesh_scan_done_get_channel` stub writes no out-parameters. That is synthetic output with no
     real model or multi-fill test.
   - In-domain equivalents exist for each, so this is fixable with twins.
   - Not traced in the time available: the event-id arms 0x16, 0x20 and 0x26, the `.LANCHOR31` bit
     arms, msg+1 and `g_mesh_ext_cfg`+196.

## DOUBT findings

- **A. libespnow class A sites and pre-init entry** (mt_register_send_cb, esp_now_add_peer,
  esp_now_unregister_send_cb, mt_register_recv_cb, mt_get_user_oui; also mt_get_key_idx).
  - Review 02 (2026-12-17) proved class A only for calls entered after esp_wifi_init. The 12-18 ruling
    puts pre-init public calls with no documented precondition in domain.
  - libsmartconfig (review 26) and libmesh (review 40) were re-audited for pre-init entry. libespnow
    was not: there is no pre-init text in `evidence/c3-snowball-02/` or later, and the 12-18 domain
    re-audit item does not mention it.
  - Of the APIs involved, only esp_now_set_peer_rate_config documents a precondition ("after
    esp_wifi_start").
  - Before init, g_espnow_lock is NULL: all 20 of its stores are adapter mutex-create (+76) results.
    So every public entry dereferences g_osi_funcs_p+76 (address 0x4c) before its first class A
    guard; for example, esp_now_add_peer loads at 0x28 before the guard at 0x3e.
  - So the NULL arms never execute, but the only argument for that is "faults first", which the 12-18
    ruling rejects as a basis. The pre-init call is also an in-domain fault outcome that no case
    grades.
  - Needs a coordinator ruling, or pre-init FAULT_TARGETS cases plus a lemma that is not faults-first.
- **B. libmesh NULL-adapter search cases inflate branch_coverage** (mesh_wifi_event_init; also inside
  #11 and #12).
  - `mesh_filter.py` allows `g_osi_funcs_p := NULL`, so searched cases take class A NULL arms in bodies
    reachable only after `esp_mesh_start`. `esp_mesh_init` and `esp_mesh_start` document their
    preconditions, so these cases are out of domain.
  - These arms carry approved infeasible entries saying the same arm is impossible, so strength
    survives. But the recorded both-ways counts are overstated:
    - mesh_wifi_event_init: 2/6, not 3/6
    - mesh_get_subnet_nodes_num: 0x2a and 0x7a
    - mesh_nwk_process_scan_done: 14/22, not 18/22
  - The filter or the screen should label such cases beyond domain.

## Spot re-verification of the WRONG verdicts

- g_SC_Select: section, initial value 2, the single store to `.LANCHOR2`, and loads only elsewhere.
- g_dynamic_cs: initialiser (-99, -65), `.LANCHOR18` used only in reset_cs_thres and update_cs_thres,
  and the three relocations to set_rx_sense (two libnet80211, one librftest). No C3 ROM alias.
- mt_set_peer_rate_config: the NULL tests at 0xe and 0x2a, the caller's checks at 0xd4 and 0x198,
  the single call site, and no ESP-IDF declaration.
- `ieee80211_mt_key_set_mask`: single caller mt_set_lmk, one bit per call.

## Cross-cutting observations

1. Every WRONG verdict has the same cause: the arm was credited on a fixture value (a fill pattern,
   an out-of-range stub value, or a NULL that the caller excludes) that no screen labelled.
   - The 12-18 coordinator item said to re-audit domain-checks of the snowball-02 libespnow batch and
     the searched-pool promotions. For these libespnow and libphy bodies there is no sign that was done.
   - The screens that exist have gaps: `phy_stub_callers.json` lacks set_rx_sense, wave49 has no check
     on pattern-valued globals, `mesh_filter.py` admits a NULL adapter, and the mesh screen (iii) skips
     g_log_level, g_mesh_self_organized and message fields.
2. The regrades are reproducible. Searched pools regenerate from the manifest, with one caveat:
   set_rx_sense's pool has no iteration bound.
3. The infeasible-site proofs held up well: 101 of 101 facts confirmed independently. The weak point
   is case-set domain checking, not proofs.
4. Rough rate: 6 of 30 sampled promotions (20%) do not support `strong` as recorded, and 5 of the 6
   are in the stratum of infeasible-proof promotions with searched pools. The sample is small, so
   treat this as an order of magnitude.

## Files (auditor's local work directory, not published)

- Population and sample: `transitions.py`, `transitions.json`, `promotions.tsv`, `population.json`,
  `sample.py`, `sample.json`, `keys.txt`, `sample-sites.json`
- Regrade: `regress-report.json`, `regress.log`, `receipts/`, `case-edges/`, `pool-*.log`, `pools/`,
  `generated-tables.sha256`
- Arm and witness analysis: `casedump.py`, `casedump-all.json`, `arms.py`, `arms.json`, `hook-audit/`,
  `hook.log`
- Per-archive helpers by the forks: `peek*.py` and `peek-rate.txt` (espnow), `meshdec.py`,
  `osiscan.py`, `ids.py` (mesh), `srs_model.py` (set_rx_sense), `fork-smartconfig.txt`, and `*.dis`
  and `dis/`, which are local retail listings and must not be committed.
- Machine copy of the tree: kept on the build host.
