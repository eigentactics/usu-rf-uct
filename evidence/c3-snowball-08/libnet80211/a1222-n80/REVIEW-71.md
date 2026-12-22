<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 71: a1222-n80 proofs (claude/a1222-n80 c2862836)

Reviewer: independent review 71, 2026-12-22. Read-only. Inputs: the 10 PROOF-a1222-*.md files in
`evidence/c3-snowball-08/libnet80211/a1222-n80/`, the 17 pinned archives (all SHA-256 verified against
`tools/c3-radio-archives.sha256`), the C3 ROM ELFs rev3 and rev101 (esp-rom-elfs 20260528), ESP-IDF
v6.1.1 sources, and c3-reach/COORDINATOR-NOTES.md rulings up to the 2026-12-22 a1222-n80 init-order
ruling. Every census below was re-derived with my own scripts (`~/scratch/review-71/`: `cover.py`
covering-store census, `callers.py` call-site census, `flow.py` CFG may-analysis with stack-slot
tracking and direct-call following, `tblscan.py`, `romread.py`; review 68's `romflow.py` for ROM g_ic
stores, and a copy retargeted to `net80211_funcs`). Retail instructions are cited only by offset.

## Summary

| Proof | Verdict | Sites approved | Sites not approved (why) |
|---|---|---|---|
| band | **CONDITIONAL** | none yet | phy_init 0x9a, setup_ratetable 0xa6: update_channel +0x1be depends on the unapproved PROOF-update-channel-local §2–3, not only on D1 |
| vap416 | **CONDITIONAL** | none yet | setup_ratetable 0xe2: needs a vap points-to lemma (writer-census trap; A-EXT/A-SUB ruling) |
| action-tables | **APPROVE** | recv_action 0x94 | — |
| output-do | **APPROVE** | esp_wifi_mesh_tx 0x22, 0x30 | — |
| extcap | **CONDITIONAL** | none yet | add_extcap 0x7e: INDEXED / BULK / ESC residuals of the g_ic census open |
| ioctl-prepost | **APPROVE** (with text change) | ioctl_process 0x5c, 0xee | 0x62 not claimed (debt, agreed) |
| softap-slots | **APPROVE** | wifi_mode_set 0x34, 0xb8, 0xce; softap_set_config 0x41a, 0x446, 0xa6c | — |
| softap-config | **CHANGES / partly CONDITIONAL** | softap_set_config 0x24, 0x430, 0x8da, 0x51e | 0x146: deinit-side window not ruled; "faults at the slot load" is faults-first |
| coex | **APPROVE** | cnx_auth_done 0x266; cnx_sta_scan_cmd 0x280, 0x284, 0x288, 0x28c, 0x292, 0x2b0, 0x2b6, 0x2bc | — |
| scan-profile-slots | **CONDITIONAL** | none yet | 0x1ec, 0x2a4, 0x502, 0x586: argument complete except that the g_ic+436 writer set has the same open INDEXED/ESC residuals as extcap (A-TIDX ruling) |

Approved: 24 sites. Conditional/not approved: 9 sites (0x9a, 0xa6, 0xe2, 0x7e, softap_set_config 0x146,
scan_profile_check 0x1ec, 0x2a4, 0x502, 0x586).

## 1. PROOF-a1222-band.md — CONDITIONAL

**Census (re-derived, all 17 archives, all relocation types, symbol and section-symbol forms).**
- ieee80211_phy_init: 8 `R_RISCV_CALL`, nothing else; ieee80211_setup_ratetable: 2 CALL;
  ieee80211_protocol_attach: 4 CALL; ieee80211_set_user_sup_rate: 0 references. None of the four is
  named by any C3 ROM linker script or by ESP-IDF source. Matches the proof.
- a1 at each phy_init call (my straight-line backward scan, `controls/c1_band.py`): ifattach +0xbc/+0xe0
  `li a1,1`; wifi_softap_start +0x228 `li a1,1`; update_channel +0x17e `li a1,1`; wifi_create_softap
  +0xb6 / wifi_create_sta +0xb2 from s2 set only at +0x7c from chm_get_current_band (`li a0,1; ret`,
  sole definition, not ROM-bound); protocol_attach +0x16 passes its entry a1; its callers set_phy_bw
  (+0x4e, +0x86: a1 from chm_get_current_band at +0x2e, untouched) and set_phy_mode (+0xe2, +0x178:
  guarded `bne s2,s4` with s4 from chm_get_current_band at +0x44, set before any branch). Confirmed.
- s3 (phy_init) and s4 (setup_ratetable) are written only by the entry copies before the sites (the
  other restores are on return paths). Confirmed.
- update_channel +0x1be: reached only by fall-through from +0x16a (no other branch targets
  +0x19e..+0x1be); a1 = (14 < vif+322 re-read at +0x1a0) + 1. Confirmed.
- Covering-store census of vif+322 (any `sb/sh/sw` whose byte range covers 322, any base) over
  libnet80211/libpp/libmesh/libespnow/libsmartconfig/libcore/libwapi/libcoexist/libphy and the BT
  archives: the 7 libnet80211 sites listed in the proof, plus BT `ecc_p256` and libphy
  `ram_iq_est_enable` rows (other objects). ROM rev3/rev101: 6 rows each, all `r_ecc_*` /
  `rom_iq_est_enable`; none in net80211 ROM code.

**Finding: the dependency is wider than D1.** The window +0x12c..+0x1a0 contains a `wifi_log` call,
and the .L596 path calls `chm_set_snd_chan` with a0 = vif+322 (an interior-pointer escape the proof
does not list; it stores only to a0+1 = vif+323, so harmless). Under the 2026-12-21 log-hook ruling a
hooked public API can run inline on the Wi-Fi task, and `ieee80211_ioctl` calls the process function
directly when on the Wi-Fi task. So the values that the listed producers store (not only the closure
of the writer set, D1) are needed, and those values come from PROOF-update-channel-local §2–3, which
is itself an unapproved conditional proof (it also rests on ni+171 / ni+684 points-to lemmas and on
triage of g_ic residuals against +484). The proof's "conditional on D1" should read "conditional on
PROOF-update-channel-local §2–3, including its D1".

**What closes it:** approval of PROOF-update-channel-local §2–3 with its points-to lemmas (vif+322 D1,
ni+171, ni+684) discharged, or a narrower lemma that vif+322 ≤ 14 at every store. Until then 0x9a and
0xa6 stay one-way debt. The labels (band ≠ 1 cases) are correct fail-closed either way.

**Mutation control** (`controls/c1_band.py`, MUT=1): injecting `li a1,2` before ifattach's +0xbc call
is reported (BAD 0 → 1).

## 2. PROOF-a1222-vap416.md — CONDITIONAL (authors' heap caveat stands)

- Allocation: wifi_create_sta and wifi_create_softap both call g_osi_funcs_p+372 with a0 = 580. I
  recomputed offsetof(wifi_osi_funcs_t, _wifi_zalloc) = 372 by compiling `esp_private/wifi_os_adapter.h`
  for the C3 with the project sdkconfig. Confirmed.
- Covering-store census of +416..+419: libnet80211 has only ieee80211_set_user_sup_rate +0x32, as stated.
  The proof scoped the scan to libnet80211; the wider census adds libpp
  `pm_coex_separate_connectionless_window` +0x1ea (base is libpp's own static `.LANCHOR0`, not a vap) and
  libsmartconfig `TOUCH_Deal_with` +0x45c / +0x56c (byte 418 through a smartconfig-private pointer
  loaded from a sc_esptouch static), and ROM `rom_write_txrate_power_offset` (both revisions; a register
  block). None is plausibly a vap, but classifying them is itself a points-to statement. Add them to the
  proof with their base classes.
- ieee80211_set_user_sup_rate: 0 relocations in the 17 archives, not ROM-bound, not in ESP-IDF source.
  Confirmed.
- The step "no other write" is an offset census, not a points-to lemma; under the writer-census traps
  note and the 12-21 A-EXT/A-SUB ruling it cannot be a bare premise. **Closes with** a vap points-to
  lemma (vap object stores and block copies into vap classed, or vap shown outside ESC for +416).
- **Mutation control** (`controls/c2_vap416.sh`): an injected `sw a5,416(s0)` in wifi_create_sta's
  listing is reported as a new writer (1 → 2 rows).

## 3. PROOF-a1222-action-tables.md — APPROVE (recv_action 0x94)

- `ieee80211_action.o` symbol/section tables: five receive tables of 12, 4, 136, 8 and 4 bytes; every
  word carries an `R_RISCV_32` to the local, defined function `recv_inval` (3+1+34+2+1).
- Relocation census of the five anchors and their section symbols (member-local, so no other member or
  ROM can name them): exactly 10 in ieee80211_recv_action_register and 10 in ieee80211_recv_action.
- Register bounds (unsigned compares on the full a1) match the table sizes for all five; recv_action's
  loads are bounded identically, out-of-range goes to the `recv_inval` jump without a load.
- 11 register call sites: each a2 is a HI20/LO12 pair naming a function defined in libnet80211 (I
  checked each symbol is defined, not weak-undefined), set immediately before the call with no
  intervening write.
- Reviewer addition (strengthens, not required by the proof's argument but closes adjacency): the
  send-side tables sit in the same member and may be adjacent after linking; the send register function
  (9 call sites) bounds every index to its own table size identically, so no send-table store can run
  into a receive table.
- **Mutation control** (`controls/c3_action.py`, MUT=1): changing the register bound before the
  12-byte table from 2 to 3 is reported as OOB (BAD 0 → 1).

## 4. PROOF-a1222-output-do.md — APPROVE (esp_wifi_mesh_tx 0x22, 0x30)

- ieee80211_output_do: 4 CALL references, not ROM-bound. Return paths: 258, 0x300f, 257 (also the
  alloc-NULL path via .L819), 0, and the sp+12 word after search_node returns NULL. sp+12 is zeroed at
  +0x14 and its address is formed only at +0x9e as a2 for search_node; no other callee gets a frame
  address. Confirmed.
- `ieee80211_search_node = 0x40001890` in esp32c3.rom.ld; the jump table goes to the rev3 and rev101
  ROM bodies. In both, the out pointer (a2 copied to a callee-saved register) is stored only with the
  constants 0x3002, 0x3004, 0x3006, 0x3007, 0x3015, 0x3016 (rev3: six stores; rev101: one shared store
  reached from all six constant paths) and is never passed to the net80211_funcs slot calls. So the
  return set has max 0x3016 and excludes 83; both arms are infeasible. (rev0 not re-checked; rev0 is
  below the default minimum revision.)
- **Mutation control** (`controls/c4_outdo.py`, MUT=1): turning 0x3016 into 0x3017 in the ROM body is
  reported in both revisions (BAD 0 → 2).

## 5. PROOF-a1222-extcap.md — CONDITIONAL (authors' residuals stand)

- Direct stores at +572..+575 in all wifi/coex/phy archives: only wifi_ioctl_ht2040_set +0x32/+0x64
  (base g_ic); the other two rows (libbttestmode, libphy) are other objects. wifi_ioctl_ht2040_set is
  referenced only by one `R_RISCV_32` (an ioctl table entry); ESP-IDF calls esp_wifi_internal_ioctl
  only with the GET command; the API is esp_private, so the writer is out of domain. Confirmed.
- ROM: review 68's romflow over rev3 and rev101 for g_ic 572..575 reports no store and no
  unknown-index store; only the escape/retention rows already classed in ESCAPES-rom.md.
- globflow (libnet80211 + ROM rev3/rev101, target g_ic:572-575): 2 STORE (the ht2040 writer), 12 BULK,
  14 INDEXED, 30 ESC_EXT, 84 ESC_IND, 2 ESC_MEM, matching the authors' residual counts. One correction:
  besides scan_profile_check +0x640, `wifi_connect_process` +0x2b6 is a BULK row with a non-constant
  destination (memcpy of 6 bytes to base + 6*index + 720); it cannot reach +572 for a non-negative index,
  but the proof's "constant destinations" sentence should list it.
- The INDEXED rows (14, e.g. the node table at +320 with a 4-byte stride reaches +572 at slot 63),
  the unknown-length BULK row and the 97 ESC rows remain untriaged, exactly as the authors say.
  **Closes with:** index bounds for the INDEXED rows that can reach +572, and ESC triage (or a
  points-to lemma for g_ic interior pointers). Until then 0x7e stays one-way debt; label stands.
- **Mutation control** (`controls/c5_extcap.sh`): an `sw a5,572(a4)` inserted after the known g_ic+582
  store in ROM wifi_rf_phy_enable is reported by romflow (0 → 1 row).

## 6. PROOF-a1222-ioctl-prepost.md — APPROVE 0x5c and 0xee (text change required)

- ieee80211_ioctl: 123 CALL sites (121 libnet80211, 2 libespnow) in 120 functions; no other reference,
  not ROM-bound, not in ESP-IDF source. ieee80211_ioctl_process: one CALL (from ieee80211_ioctl) and
  one HI20/LO12 address (ieee80211_ioctl_init, registering the config callback). Confirmed.
- 0x5c: op is checked `bgeu 116,op` before any post or direct call; ieee80211_ioctl writes only +1 and
  +16. The only async poster (op 49 with byte 8 = 2, esp_wifi_ipc_internal) does not touch the message
  after a successful post; sync posters block on the semaphore. Confirmed.
- **0xee gap in the proof text:** ieee80211_ioctl_process re-reads the flags byte (+1) after the
  handler (+0x28). A handler that set flag bits could reach 0xee on a message whose semaphore was never
  created (direct-call path, flags & 1 = 0). So the invariant must cover +1 as well as +16..+19.
- **Closing census (this review):** handlers = the 106 function symbols formed by HI20 in the 120
  callers (a superset of the msg+4 values). CFG may-analysis from entry a0 = msg, following direct calls
  transitively (any depth, memoised), callee-saved registers across calls, stack spills and reloads
  (this matters: ieee80211_sta_scan spills msg+20 and tail-calls cnx_sta_scan_cmd), with negative
  offsets counted relative to msg and any msg+register sum treated as msg+unknown (reported if stored
  through): **no store to msg+1 or msg+16..+19**. Residual edges, all classed:
  read-only libc (memcpy/memcmp with msg as source, strlen/strnlen); OS-adapter calls with msg only in a
  non-argument register (`_timer_disarm`, `_esp_timer_get_time`, `_slowclk_cal_get`, `_nvs_get_u16`
  with key/out not msg, `_wifi_zalloc`, `_free` of another object; offsets recomputed from the header);
  `ptr_beacon_offset_funcs` slots +0/+12, which the default build fills with ESP-IDF's empty functions
  (`pm_beacon_offset_funcs_init` stub, CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE off) or leaves NULL
  (tested); net80211_funcs+204 (wifi_softap_stop) and +208 (wifi_softap_set_config with msg+20), both
  analysed with the same tool: no hits. The one ROM-bound callee reached with a msg register,
  pm_disable_sleep_delay_timer, ignores its arguments in rev3 and rev101. One "store of msg" row
  (wifi_softap_set_obss_overlap_process +0x1e) stores a byte of a scalar argument into the vap, not
  into the message.
- With that, 0xee's taken arm is infeasible. Ask the authors to add the +1 clause and cite this census.
  0x62 stays debt (agreed).
- **Mutation control** (`controls/ioflow.py`, MUT=cnx_sta_scan_cmd:-19 and :-4): a store inserted in
  cnx_sta_scan_cmd at offsets that land on msg+1 and msg+16 is found through the spill/tail-call path
  (HITS 0 → 1 each).

## 7. PROOF-a1222-softap-slots.md — APPROVE (all six sites)

- net80211_funcs word stores: net80211_funcs_init +0x3e (calloc result) and net80211_funcs_deinit +0x1e
  only; no addend references. net80211_funcs_init's own stores go through the calloc result and its
  +128 copy and end at +188. Flash tracer (`tblscan.py`, all wifi/coex/phy archives, CFG, direct calls):
  the only stores at +192..+211 are net80211_softap_funcs_init's five; the only callee receiving the
  table pointer is `_free` in deinit. ROM (rev3, rev101, retargeted romflow): no store at any offset of
  interest; the escape rows are indirect calls with the table pointer left in a2..a4 after a slot load.
  **Correction:** there are more such rows than the proof says: 4 functions in rev3 and 4 in rev101
  (ROM data-path bodies; names withheld here because some sit next to an embargoed area; the list is in
  `romflow_nf.py` output). All are leftover registers after a slot load, not arguments (A-PROTO), and
  none is a store.
- Readers: wifi_mode_set +0x30/+0xb4/+0xca, softap_set_config +0x416/+0x442/+0xa68 match the six sites.
- ESP_WIFI_SOFTAP_SUPPORT defaults y (Kconfig:455); the stub is under `#ifndef` (wifi_init.c:606).
- **Premise discharged:** handlers other than ops 0 and 38 are dispatched by ieee80211_ioctl only after
  it reads init state == 3 under wifi_api_lock. esp_wifi_init_internal fills the table (+0xd2), then
  stores state 2 (+0xe0) and state 3 only after the init ioctl (+0x13e), all under the lock;
  esp_wifi_deinit_internal stores state 4 (+0xc4) under the lock before its deinit ioctl and before
  net80211_funcs_deinit (+0x11c). Messages accepted earlier are queued ahead of the deinit message. With
  the 2026-12-22 a1222-n80 ruling (calls before esp_wifi_init returns are out of domain) the window is
  closed. The authors should cite these state stores instead of "the API-lock argument".
- **Mutation control** (`tblscan.py`, MUT=wifi_stop_process:196): an injected store at table+196 after
  wifi_stop_process's table load is reported.

## 8. PROOF-a1222-softap-config.md — CHANGES (approve 0x24, 0x430, 0x8da, 0x51e; 0x146 conditional)

- §1 (0x24): the body's only references are net80211_softap_funcs_init's HI20/LO12 pair (stored at
  +208). Readers of +208: flash only wifi_set_config_process +0x574; ROM rev3/rev101 none (`romread.py`,
  positive control: search_node's slot +24 read is found in both). The call passes a0 = s0+20 where s0
  is the entry message (only reachable branch at +0x22, right after `mv s0,a0`). APPROVE.
- §3 (0x430, 0x8da): both load offset 12 of libnet80211's `wpa_crypto_funcs`; offsetof(pbkdf2_sha1) = 12
  in `wpa_crypto_funcs_t`; the 12-18 ruling pins the table to g_wifi_default_wpa_crypto_funcs, which sets
  it. APPROVE.
- §4 (0x51e): compares chm_get_band_from_chan's result with the constant 1 (not "two results" as written);
  the function is `li a0,1; ret`. APPROVE.
- §2 (0x146): slot offset re-derived (+80 = index 20 of the pointer-only struct); the setter body is under
  `CONFIG_SAE && CONFIG_ESP_WIFI_SOFTAP_SUPPORT` (both default y; the call at esp_wpa_main.c:564 is itself
  unconditional). **But** the site loads g_ic+436 and dereferences it without a NULL test. The
  init-side window is now out of domain (a1222-n80 ruling; handlers also need state 3). The deinit side
  is not: wifi_deinit_internal (wifi_init.c:227) runs esp_supplicant_deinit, which clears g_ic+436,
  *before* esp_wifi_deinit_internal moves the state from 3 to 4, and deinit needs only a stopped Wi-Fi,
  so a set_config(AP) from another task can run in that window. The proof's fallback ("NULL g_ic+436
  faults at the slot load") is faults-first; the 2026-12-22 A-1222 ruling accepts it only with a
  hardware citation that a load from 0x50 traps. **Closes with** either a ruling that API calls
  concurrent with esp_wifi_deinit are out of domain (the symmetric case of the a1222-n80 ruling), or a
  TRM/board citation for the trap. It also inherits §10's open g_ic+436 writer residuals (the claim that
  the table in g_ic+436 is the supplicant's).
- **Mutation control** (`controls/c8_softapcfg.sh`): a `lw a5,208(a5)` inserted after rev101
  search_node's table load is reported by the ROM reader census (0 → 1).

## 9. PROOF-a1222-coex.md — APPROVE (all nine sites)

- Both calls load slot +400 of the word named by g_osi_funcs_p (offsetof(_coex_status_get) = 400,
  recomputed); ESP-IDF's adapter installs coex_status_get_wrapper (esp_adapter.c:682), which returns 0
  unless CONFIG_SW_COEXIST_ENABLE (alias of ESP_COEX_SW_COEXIST_ENABLE, which depends on BT or 802.15.4)
  or external coex (default n). The 12-21 compiled-out-gate ruling and review 46 precedent apply.
- cnx_sta_scan_cmd: the block +0x282..+0x2d4 has no entry other than 0x280's fall-through (all branch
  targets inside it come from inside it). So the seven inner sites are unreachable in domain.
- **Mutation control** (`controls/c9_coex.py`, MUT=1): retargeting the +0x270 branch into the block is
  reported as an outside entry (BAD 0 → 1).

## 10. PROOF-a1222-scan-profile-slots.md — CONDITIONAL (0x1ec, 0x2a4, 0x502, 0x586)

- Each site follows an explicit non-NULL test of g_ic+436, so the pre-init/post-deinit NULL window does
  not reach the slot loads (unlike §2 of softap-config).
- g_ic+436 writers: register +0x16 and unregister +0x28 only (my covering-store census of 436..439 over
  all wifi/coex/phy archives; the only other row is libphy rom_write_txrate_power_offset on a register
  block; ROM romflow rev3/rev101: none). This is the review-53 approved fact. The use-after-free window
  in unregister (free before clearing +436) is review 53's excluded window.
- Source check (`controls/c10_scanprof.py`): the assignments to the fields at +56 and +60 in
  esp_supplicant_init are at #if depth 0, non-NULL, and before esp_wifi_register_wpa_cb_internal; field
  indices taken from the struct (no preprocessor lines inside it).
- **Why conditional, not approved.** The review-53 fact is an offset census (`fieldflow.py`). My
  globflow run for target g_ic:436-439 (libnet80211 + ROM rev3/rev101, below) finds the same 2 direct
  stores and also 13 INDEXED rows that are not bounded away from +436, among them the node table from
  +320 (4-byte stride: +436 is slot 29), `ieee80211_set_tim` from +431 (+436 is bitmap byte 5), and
  `ieee80211_ccmp_decrypt` at +432 with an unbounded index, plus 84 ESC_IND / 30 ESC_EXT / 2 ESC_MEM
  rows. By the 2026-12-21 A-TIDX ruling an index the guards don't bound cannot be assumed to stay in its
  sub-table, and extcap (§5) is held conditional on exactly these residual classes. Applying the same
  standard, these four sites are conditional on the same closure. The rest of the argument (non-NULL
  test before each slot load; registered table is ESP-IDF's with both slots set unconditionally;
  use-after-free window excluded by review 53) checks out. **Closes with:** bounds for the INDEXED rows
  that can cover +436..+439 (node count < 29 at +320; TIM index < 5 bytes past +431, i.e. AID < 40, at
  both set_tim stores; the ccmp_decrypt index) and the ESC triage, i.e. the same work that closes
  extcap. The coordinator should also decide whether review 53's approved +436 fact is re-opened on
  this basis (it underpins the approved site 0x618 too).
- **Mutation control** (`controls/c10_scanprof.py`, MUT=1): wrapping the +60 assignment in `#if 0` is
  flagged.

## Not in scope but noted

- The 2026-12-22 a1222-n80 ruling now answers the README's "ruling needed" item for scan_profile_check's
  table-NULL sites (0x1e6, 0x2a0, 0x47c, 0x4fc, 0x582); a short proof citing it can follow.
- Held material and embargoed areas: no tables, slots or sites are described beyond offsets and counts.

## globflow

Run on a build host (nice 15, ulimit -v 40 GB, oom_score_adj 1000; 86 GB free at start) with the
authors' `globflow.py` from c2862836, unchanged: libnet80211 + ROM rev3/rev101 ELFs + esp32c3.rom.ld and
rom.eco3.ld, targets g_ic:572-575 and g_ic:436-439 (`rungf1.sh`, output `out-n80only.txt`):

| Target | STORE | BULK | INDEXED | ESC_EXT | ESC_IND | ESC_MEM |
|---|---|---|---|---|---|---|
| g_ic:572-575 | 2 (ht2040_set) | 12 | 14 | 30 | 84 | 2 |
| g_ic:436-439 | 2 (register/unregister) | 12 | 13 | 30 | 84 | 2 |

A second run over 9 archives (libnet80211, libpp, libmesh, libespnow, libsmartconfig, libcore,
libwapi, libcoexist, libphy) with the same ROMs and targets plus net80211_funcs:0-3 had not finished
after ~25 minutes and was stopped; it is not needed for any verdict above (the conditional verdicts are
conditional on residuals already present in the libnet80211-only run, and the approvals do not use
g_ic+436/+572).

## Reproduce

All scripts are in `~/scratch/review-71/` (run from that directory, PATH with the esp-15.2.0 riscv32
toolchain; `dis/` and `rel/` are `objdump -dr` / `objdump -r` of the 17 archives; `rom-rev3.lst`,
`rom-rev101.lst` are `objdump -d --no-show-raw-insn` of the ROM ELFs; `obj/` is `ar x` of libnet80211):

```sh
python3 cover.py 322 322 dis/*.dis            # band covering-store census
python3 cover.py 416 419 dis/*wifi*.dis       # vap416
python3 romcover.py 416 419 rom-rev3.lst      # ROM rows
python3 ioflow.py                             # ioctl handler census (HITS [] expected)
python3 tblscan.py net80211_funcs 192 211     # softap slots, flash
python3 romflow_nf.py rom-rev3.lst 192 211    # softap slots, ROM (also rev101)
python3 romread.py rom-rev101.lst 192 211     # +208 readers, ROM
python3 romflow.py rom-rev3.lst 572 575       # extcap, ROM (review 68 tool)
# mutation controls: each prints BAD 0 / hits 0 plain, and flags the injected fault with MUT
python3 controls/c1_band.py; MUT=1 python3 controls/c1_band.py
bash controls/c2_vap416.sh
python3 controls/c3_action.py; MUT=1 python3 controls/c3_action.py
python3 controls/c4_outdo.py; MUT=1 python3 controls/c4_outdo.py
bash controls/c5_extcap.sh
MUT=cnx_sta_scan_cmd:-19 python3 ioflow.py; MUT=cnx_sta_scan_cmd:-4 python3 ioflow.py
MUT=wifi_stop_process:196 python3 tblscan.py net80211_funcs 192 211
bash controls/c8_softapcfg.sh
python3 controls/c9_coex.py; MUT=1 python3 controls/c9_coex.py
python3 controls/c10_scanprof.py; MUT=1 python3 controls/c10_scanprof.py
```
