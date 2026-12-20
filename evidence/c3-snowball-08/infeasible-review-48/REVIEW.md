<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 48: the review-44 corrections, P4a re-sweep, and mutation suite

> Recorded copy: the reviewer's working files (disassembly, probe scripts, mutant trees) are not shipped. Its mutants M1-M22 are in `tools/mesh_chain_mutants.py` (M12, M18 and M21 re-anchored after the fixes); C1 and C2 became the model; they are kept as retail-correct controls, re-targeted to it. Sections marked "held (private)" are redacted.

Reviewer: Claude (independent). Date: 2026-12-20.

**Material.** `proofs/` is byte-identical (`cmp`) to the repository at 739dbf71 for all 13 files.

**Pinned archives.** libmesh.a 5158635a…, libnet80211.a ce1d11b7…, libpp.a cc2a0cf5…; ESP-IDF v6.1.1.

**Disassembly.** The reviewer worked from the pinned members' disassembly (ieee80211_sta_new_state,
ieee80211_parse_beacon, esp_wifi_scan_start); it is not shipped (regenerate with objdump from the pinned archives).

**Order of work.** `reviewer/verdicts-before-package.txt` was written before I read P3 §4 or the P4 package. The
packages changed none of its verdicts (§6).

## Summary

| Item | Verdict |
|---|---|
| E2' woken poster | **FIXED** |
| B1' SSID drop / hidden / override bounds | **FIXED** (the beacon()-level test review 44 asked for is still missing; 4 mutants survive there) |
| S4 scan-start channel check | **PARTLY**: the order is right, but the range is wrong. It also inherits a new blocking error, C1 |
| P4a disconnect table | **Table ACCEPTED**: 36 hand rows match. **Prose REJECTED**: the send axis is described backwards. Mesh on is not enforced |
| Smoke probe | **FIXED** |
| esp_event latents | **FIXED** as listed; a small unregister residue is latent |
| New: C1 | **Blocking.** `chm_check_channel_is_valid` and S4 use "CN 1..13". Retail default is 1..14 |
| New: S5 | `alloc_fail` is not honoured by scan_start or post_event. Event-data copies crash under it |
| Tracked suite | 44 killed, N21/N22 survive. N8 is killed only via a NegativeControls anchor and is now an equivalent mutant |
| New mutants | **11 of 22 caught.** Uncaught: M2, M3, M4, M6, M7, M8, M10, M11, M18, M20, M21. A retail-correct control (C1) is rejected by `scan_start_channel` |
| Fresh clone | 70 ran, 0 skipped, OK (262 s). Mutation suite: 5 ran, 0 skipped, OK (98 s) |
| Retail safety | Nothing peer-reachable shown. One low-severity unverified lead: held (private) |

## 1. Review-44 open items

**E2': FIXED.**
- *Take.* `_take_event` readies the highest-priority waiter on the event queue and parks its item in `retry`.
- *Retry.* `run()` retries only when that task is picked, as in `xQueueGenericSend`'s loop:
  - with room, the item is appended and the post returns ESP_OK;
  - with the queue full, the task blocks again.
- *Poster above 20.* It runs before the loop's first handler (`_loop_yields` after setup). It also runs before the
  next take ("yield" when the event has no handler).
- *Poster below 20.* The handlers run first. A handler's timeout-0 post takes the freed slot (`f_poster_wake` c2).
  Review 44's E2' demonstration now gives 0.
- *Equal priority.* There is no switch, because time slicing is not modelled. That is an under-approximation.
- *Test gap.* The retry is tested only on the `Fake` object and never through `run()`, so M2, M3, M4 and M6 survive
  (§3).

**B1': FIXED.**
- *Drop.* `ssid_dropped` is now `n > 32`, which matches `.L206` +0x50a..0x512. (No SSID at all also sets s0 |= 8 at
  `.L205`/`.L276`; the builder forbids that case.)
- *Hidden.* `ssid_hidden` is exactly `scan_check_hidden`: length 0 or all zero bytes (ieee80211_scan.o +0x0..0x22).
- *Refused frames.* A hidden winning SSID, and an override whose length byte or bytes lie outside its IE, raise
  `ValueError`.
- *Residues:*
  - Review 44 asked for a `beacon()`-level override test, and there still is none. The wiring is untested: the IE
    end that `beacon()` passes, and the selection of slot 84. M7, M8, M10 and M11 survive.
  - The `ValueError` is raised after real libmesh classifiers ran on the Wi-Fi task. Nothing says the chain must
    then be discarded. This is latent until a generator exists.

**S4: PARTLY.** The order is right:
- `.LANCHOR25` holds the old id, which wraps at 128 (`scan_set_scan_id` +0x42..0x74);
- the channel check follows (+0x78..0xb0).

The range is wrong. This is C1.

**C1 (new, blocking): the channel range is 1..14, not 1..13.**
- *The retail check.* `ieee80211_regdomain_check_channel` returns `chm_check_channel_is_valid(ch) &&
  ieee80211_regdomain_chan_in_range(ch)`.
- *`chm_check_channel_is_valid`* (wl_chm.o +0x0..0x20) does not look at the country. With bit 0 of g_wifi_nvs+1480
  set it accepts 1..14. That bit is the band mode, and its default is 1 (2.4 GHz only): ieee80211_nvs item 62.
- *`chan_in_range`.*
  - `ieee80211_regdomain_max_chan` and `min_chan` return **14 and 1** whenever g_wifi_nvs+1036 is 0. That field is
    the country policy, and 0 is `WIFI_COUNTRY_POLICY_AUTO`.
  - The default after first boot comes from `wifi_nvs_validate_country`: "01", schan 1, nchan 11, policy AUTO.
    `esp_wifi.h` @attention 2 says the same.
  - Neither "CN" nor 13 appears anywhere on this path.
- *Effect.* Two over-approximations, both shown in `reviewer/demo_channel14.txt`:
  - `esp_mesh_set_config` with channel 14 is a public-API step. Libmesh checks the channel through the chm model
    (mesh.o +0x164). The harness returns **0x4008**; retail's check passes. `mesh_set_parent` +0xca has the same
    problem.
  - `esp_wifi_scan_start` with channel 14 returns **258** in the harness. Retail starts the scan.
- *Tests.* `f_scan_start_channel` asserts the wrong value (control C1 is killed). No test covers the chm model
  (control C2 survives).

**P4a: see §2. Smoke: FIXED.** The probe has its own `q_result`/`q_outcome`. The test asserts 0, "app", 32 left at
return, and the queue then drains to 0. This matches FreeRTOS: the Wi-Fi task (23) outranks the loop (20), so its
retry runs before the loop drains.

**esp_event latents: FIXED.**
- *INVALID_ARG.* The harness now returns it for an ANY_BASE registration with a specific id (862-866), and for a
  post with ANY_BASE or ANY_ID (1004-1006).
- *De-duplication.*
  - A re-registration that matches a registration other than the newest now faults.
  - A re-registration that matches the newest one overwrites its argument in place.
  - I re-derived that retail does the same in that case: `loop_node_add_handler` and `base_node_add_handler` pick
    the last matching node, and that node holds the newest registration, so `handler_instances_add` de-duplicates.
- *Latent residue.*
  - `g_event_unregister` returns 0 for a handler that is not registered. Retail returns ESP_ERR_NOT_FOUND
    (391-405).
  - It also accepts ANY_BASE with a specific id, where retail returns 0x102 (937-940).
  - Libmesh is not affected: it passes only (base, -1) and ignores the result.

**S5 (new, medium): `alloc_fail` is inconsistent.** `alloc_fail` is a global step choice: `scan_entry` and
`sort_ap_records` honour it. Other models do not:
- *scan_start.* `g_scan_start` returns 0. Retail mallocs 68 bytes (+0xd2), or 24 bytes for a NULL config (+0x166),
  after taking the id, and returns 257 on failure.
- *Posts with data.* `post_event` returns ESP_OK. Retail's data copy (`esp_event_calloc`) fails first and returns
  ESP_ERR_NO_MEM. EVENT_LOOP_MODEL calls this an under-approximation, but with `alloc_fail` set the harness returns
  a value retail cannot produce.
- *Event data.* `_take_event` and `scan_done` copy event data with the failing allocator and raise `UcError`
  (demo). Retail copied the data at post time.

## 2. P4a in depth

**Hand re-derivation, mesh on.** I traced 36 rows through ieee80211_sta_new_state's disassembly; they are in `reviewer/p4a_rows.txt`. All match
`disconnect_outcome`. They include every row the brief asked for:

| Row | Hand path | Table |
|---|---|---|
| st3 deauth 0, root+next_ap | `.L276`→`.L280` blacklist→`.L281` send(3)→`.L290` 3→`.L312` root→`.L315` count≠0→`.L317` | no event, next AP (stale first if pending) |
| st3 deauth 0, send=0 | send→s5=0; +0x4c0 copies to .LANCHOR2, .LANCHOR1=1 | deferred 3 |
| st3 deauth/disassoc 0 / 39, send=1 | s5=1→+0xa04 | post 3 / 39 ("stale" first if pending) |
| st3 deauth 7 / 105 / 208 / 4 | `.L291` mesh on: 100..111 kept, else 202; 208 takes `.L276` without a send→202; `.L284` 4 | 202 / 105 / 202 / 4 |
| st3 assoc 17 / 53 / 208 / 39 / 0x100 | `.L279` (arg & 0xDF)==0x10: 17→5, 53→49, 208→208, else 203; low byte 0/39 sends at `.L281` | 5 / 49 / 208 / d203 or 203 / d203 |
| st2 deauth 17 / 0 / 100..111 / 2 / 6,202 / 112 | `.L294` mesh on: 5,17→5; `.L302` 100..111 kept; `.L303` 0→3, else 202; `.L297` 2 | 5 / 3 / kept / 2 / 202 / 202 |
| st5 any | `.L260` +0x370 stores the low byte, s5=1 | the low byte (0x1234→52) |

**The high byte.** Two checks agree that it never matters:
- *Structural.* new_state uses `s6 = arg >> 8` only through `zext.b` (+0x3c, giving s0) and as a log argument
  (+0x814, +0x898). It uses `s4 = arg` only through `zext.b`, `andi 223` and `bnez`, and the subtype is never zero.
- *Sweep.* The sweep checks all 65,536 codes in all 16 contexts.

**memcpy as a stub cannot mask the copy.**
- After the stack `memcpy`s (+0x470 bssid and +0x482 ssid), new_state reads only g_wifi_nvs+4.
- The reason (59(sp)) and RSSI (60(sp)) are byte stores.
- The deferred copy (+0x4cc) is captured from its source at the call, with an exact `.LANCHOR2` destination and
  length 41. .LANCHOR2 is `.bss.s_pending_disconnect_evt` (0x29 bytes, addend 0); .LANCHOR1 is
  `.bss.s_disconnect_evt_pending`.
- Nothing reads the copied bytes later in the same run.
- The "stale" marker (RSSI 0x5A) cannot collide with a new event: the node's +164 knob never takes 0x5A.

**Knobs.** The claim is now limited to the members it varies, and that is honest. Two members are not swept, and
both change outcomes (`reviewer/rig_probe.json`):
- **g_ic+116 = 0 (mesh off).** State-3 code 7 becomes 203, state-2 code 17 becomes 202, and next_ap applies without
  root. `disconnect_outcome` cannot see mesh state and does not require it.
- **sta+228 = NULL (no BSS node).** Codes 0 and 39 then post at once whatever send returns. That outcome is the
  send=1 column, so a chain that held a NULL node and chose send=0 would produce a deferral that retail cannot.

**Verdict on the prose: REJECT, because the send axis is described backwards.**
- *Retail.*
  - `ieee80211_send_mgmt` returns 1 on its failure paths (+0x9c), and on success it tail-calls
    `ieee80211_mgmt_output`.
  - new_state defers when the result is 0 (+0x4c0), that is, when the deauthentication was queued.
  - `ieee80211_sta_tx_disconnect_cb` then posts the event on TX done.
- *Where it is inverted.* Three places say "deferred because/when the send failed":
  - DISCONNECT_REASON_MODEL;
  - the JSON `encoding` field;
  - the P4 package (§2 outcome text and table rows).
  The N22 control's label ("when the send succeeds", for send=1) is inverted too.
- *Code.* The code itself (`reason_sweep.py` "0 defers", `expected_disconnect`) is right.
- *Risk.* A P4 step wired from the prose would pair a failed send with a later TX-done post.

**For P4.** The deferred event's other fields are snapshots taken at new_state time:
- ssid: g_wifi_nvs+8;
- ssid_len: g_wifi_nvs+4;
- bssid: sta+156;
- rssi: node+164, or −128 with no node.

The deferred post must carry those snapshots, not values read at post time.

## 3. Mutation testing

**Tracked suite.** `reviewer/tracked-mutants.txt` shows 5 tests, 0 skipped, OK. All 44 mutants are killed, and
N21/N22 survive.

I re-ran every suite mutant with per-test attribution (`reviewer/suite-mutants/summary.json`):
- 43 are caught by model or Smoke assertions;
- **N8 is killed only by `NegativeControls`**, because its anchor overlaps the `register_dedup` fact's anchor.
  Since the de-dup fix it is also **equivalent**: a match is reached only when k is the last index, and
  remove-then-append yields the same list.

`TestKilled` counts any failure as a kill, so anchor artifacts are invisible to it.

**New mutants.** The mutants are in `reviewer/scripts/new_mutants.py`, and `run_new_mutants.py` runs them. They
use the suite's tree layout and environment. Logs and `summary.json` are in `reviewer/new-mutants/`.

| # | Target | Wrong behaviour | Caught? |
|---|---|---|---|
| M1 | E2' retry | a retried post is queued into a full queue (33) | yes (`poster_wake`) |
| M2 | E2' retry | a poster that re-blocks forgets its item | **no** |
| M3 | E2' retry | a retried post into an empty queue does not wake the blocked loop | **no** |
| M4 | E2' yield | after its retry readies the loop (20), a lower poster keeps running | **no** |
| M5 | E2' wake | a take readies a poster only if it outranks the loop | yes (`poster_wake`) |
| M6 | E2' retry | `retry` is not cleared, so the next pick posts again | **no** |
| M7 | B1' bounds | `beacon()` passes an IE end one byte too far | **no** |
| M8 | B1' writer | overrides taken from slot 76, not 84 | **no** |
| M9 | B1' hidden | hidden means "first byte 0" | yes (`ssid_source`) |
| M10 | B1' hidden | a hidden override SSID is generated | **no** |
| M11 | B1' drop | the >32 drop uses the SSID IE's length, not the winner's | **no** |
| M12 | S4 order | channel checked before the id is taken | yes (`scan_start_channel`) |
| M13 | S4 | a rejected channel still starts the scan | yes |
| M14 | P4a | the stale event is posted after the new one | yes (`disconnect_outcome`) |
| M15 | P4a | send axis inverted (as the prose says) | yes |
| M16 | P4a | send and pending axes swapped | yes |
| M17 | P4a domain | assoc_resp status 0 accepted | yes |
| M18 | INVALID_ARG | ANY_BASE with id 0 accepted | **no** |
| M19 | INVALID_ARG | a post with ANY_ID accepted | yes (`event_invalid_arg`) |
| M20 | INVALID_ARG | on a full queue an invalid post returns ESP_ERR_TIMEOUT | **no** |
| M21 | INVALID_ARG | (ANY_BASE, ANY_ID) registration rejected | **no** |
| M22 | INVALID_ARG | an invalid post is queued before returning 0x102 | yes |
| C1 | control | S4 range 1..14 (retail-correct) | "caught": `scan_start_channel` rejects retail |
| C2 | control | chm model 1..14 (retail-correct) | survives: nothing tests the chm model |

**Catch rate: 11 of 22.** None of the survivors is equivalent. Uncaught: M2, M3, M4, M6, M7, M8, M10, M11, M18, M20,
M21.

## 4. Fresh clone

1. **Clone.** `reviewer/repo-copy` is a fresh clone of the repository at 739dbf71. ESP-IDF was sourced, and uv
   ran with `UV_OFFLINE=1`; no network was used.
2. **Tests.** `python3 -B -m unittest -v test_mesh_chain test_mesh_chain_models test_mesh_chain_mutants.TestAnchors`
   ran **70 tests, 0 skipped, OK** in 262 s (`reviewer/tests-baseline.txt`). ReasonSweep, Smoke and RetailDerived
   all ran.
3. **Mutation suite.** `test_mesh_chain_mutants` ran **5 tests, 0 skipped, OK** in 98 s.
4. **Mutant trees.** Each ran 68 tests with 2 skipped: ReasonSweep, by `MESH_CHAIN_MUTATION_RUN`, as the suite
   intends.

## 5. Required changes

1. **C1 / S4 (blocking).**
   - Model `chm_check_channel_is_valid` as 1..14 (2.4 GHz band bit) and S4 as 1..14 (policy AUTO). Cite wl_chm.o
     +0x0..0x20, regdomain max/min_chan, and `wifi_nvs_validate_country`.
   - Fix `f_scan_start_channel` and add a chm fact test.
   - Country and policy changes made through `esp_wifi_set_country` are app steps. Either model them or state them
     as excluded.
   - Beacons on channel 14 can stay ungenerated; that is an under-approximation.
2. **P4a prose (blocking for P4 steps).** Correct the send-axis wording to "deferred when ieee80211_send_mgmt
   returns 0 (queued); posted at once when it fails" in four places: DISCONNECT_REASON_MODEL, the JSON `encoding`,
   the P4 package §2, and the N22 label.
3. **P4a preconditions.**
   - `disconnect_outcome` must refuse a call when mesh is off: take the chain or a `mesh_on` flag.
   - State, or fault on, the non-NULL BSS-node assumption (sta+228).
4. **S5.**
   - With `alloc_fail` set, `g_scan_start` returns 257 after taking the id, and a post with data returns 0x101.
   - Event-data copies for queued events must not use the failing allocator. Alternatively, define `alloc_fail`'s
     scope and fault in these models.
5. **Tests for the survivors.**
   - A `run()`-level E2' test on a real Chain, with posters below and above 20 (M2, M3, M4, M6).
   - The `beacon()`-level override test (M7, M8, M10, M11).
   - INVALID_ARG cases: id 0, a full queue, and an (ANY, ANY) registration that must be accepted (M18, M20, M21).
6. **Suite hygiene.**
   - Retire N8 or re-target it.
   - Make `TestKilled` report a kill only when a failure lies outside `NegativeControls`.
7. **Latent.**
   - `g_event_unregister`: retail returns NOT_FOUND for a handler that is not registered, and 0x102 for ANY_BASE
     with a specific id.
   - Document that a chain is discarded after `beacon()` raises.

**May P4 model building proceed?** Yes, with conditions. The P4a table is correct and can be built on. Items 2 and 3
must land before any P4 step consumes it. Item 1 must land before any chain uses an app-chosen mesh or scan channel.
Items 4–6 should come in the same batch.

## 6. Comparison with the packages
- **P3 §4.**
  - The E2', B1', smoke and latent rows match my verdicts.
  - The S4 row ("outside 1..13") carries C1.
  - "Each fact failed on the uncorrected model" is true for the facts listed, but they leave the gaps in §3.
- **P4 §2.**
  - The table and its 14 rows agree with my hand rows.
  - "deferred when the send fails" is wrong (§2).
- **P4 §3.** The claim is now limited to the members it varies, which is honest. Mesh-off and the NULL node are
  outside it.
- **P4 §5.** The package lists the other fields as not covered. I add that they are snapshots taken at new_state
  time.

## 7. Retail memory safety
Nothing peer-reachable or hang-causing was found. One low-severity lead is unverified, with no peer path shown;
held (private).

## Files (`reviewer/`)
- `verdicts-before-package.txt`: my verdicts, written before reading the packages.
- `p4a_rows.txt`: the hand rows.
- `rig_probe.json` and `scripts/rig_probe.py`: the unswept members.
- `demo_channel14.txt` and `scripts/demo_channel14.py`: the C1 and S5 demonstrations.
- `new-mutants/`, `suite-mutants/`, `scripts/new_mutants.py` and `scripts/run_new_mutants.py`: the mutation runs.
- `tests-baseline.txt` and `tracked-mutants.txt`: the test runs.
