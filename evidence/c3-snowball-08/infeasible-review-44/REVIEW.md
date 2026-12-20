<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 44: the review-42 corrections, P4a (disconnect reasons), and the mutation suite

> Recorded copy: the reviewer's working files (disassembly excerpts, probe scripts, mutant trees) are not shipped. Its mutants N1-N17 are in `tools/mesh_chain_mutants.py`, re-anchored; N18-N22 target the reason model and are re-anchored with its correction. Sections marked "held (private)" are redacted.

Reviewer: Claude (independent). Date: 2026-12-20.

**Material.** `proofs/` is byte-identical to the repository at 41b49176 for `oracle/rv32/mesh_chain.py`,
`reason_sweep.py`, `mesh_disconnect_reasons.json` and the four test files (checked with `cmp`).

**Pinned archives.** libmesh.a 5158635a…, libnet80211.a ce1d11b7…, ESP-IDF v6.1.1. Members are extracted under
`reviewer/{mesh,net,pp}/`.

**Disassembly.** `reviewer/dis.sh` uses `objdump -dr --disassemble=NAME`. Excerpts:
- `reviewer/ns.dis`: ieee80211_sta_new_state;
- `reviewer/pb.dis`: ieee80211_parse_beacon;
- `reviewer/srm.dis`: sta_recv_mgmt;
- `reviewer/spb.dis`: scan_parse_beacon;
- `reviewer/{mesh,net}/*.dis`: full members.

**Order of work.** I wrote `reviewer/verdicts-before-package.txt` before reading P3 §3 and the P4 package. §6
compares the two.

## Summary

| Item | Verdict |
|---|---|
| Review-42 findings | 18 FIXED, 2 PARTLY (E2, B1), 0 NOT FIXED. One new over-approximation (S4) |
| P4a DISCONNECT_REASON_MODEL | **REJECT**. The low-byte rule is confirmed. The table is wrong for every libmesh chain (mesh on), and "no event" is really a deferred post |
| Tracked mutation suite | Runs clean: all 24 mutants are killed, and the unmutated copy passes |
| New mutants | **9 of 20** wrong mutants caught. 11 survive, one of them only as an anchor artifact. A retail-correct mutant (N22) is rejected |
| Fresh-clone tests | 65 ran, 0 skipped, OK. Mutation suite: 4 ran, 0 skipped, OK |
| Smoke harness | Its queue-probe assertion is vacuous: a variable is shadowed (§4.3) |
| Retail memory safety | One new lead: held (private); see coordinator |

## 1. Review-42 findings, re-verified against retail and IDF source

| Finding | Verdict | Evidence |
|---|---|---|
| E1 self-post timeout 0 | FIXED | esp_event.c 1069-1075: with a dedicated task, `loop->task == current` uses timeout 0. `post_event` forces 0 when the event task posts |
| E2 poster wake | **PARTLY** | See E2' |
| E3 model posts preempt | FIXED | `_model_posted` yields when the event task outranks the caller (set_mode) |
| E4 loop mutex | FIXED (guard) | 932-975: from another task, unregister blocks, then removes directly. From a handler, it marks the node and posts a cleanup event. Both are faulted, an under-approximation |
| E5 MESH_EVENT posts | FIXED | mesh_event.c:22 `esp_event_post(MESH_EVENT, …, 0)` |
| E6 under-approximations | FIXED | Stated in EVENT_LOOP_MODEL |
| 6.2 dispatch order | FIXED | Re-derived from 262-316, 870-907 and 704-740 (base_node is the **last** match). The result is pure registration order for distinct registrations. Latent residue in §5 |
| W1 AP stop with stations | FIXED (refusal) | No station can join |
| W2 get_mode | FIXED | +0x10 gives 0x3001. +0x12..0x16: NULL gives 258. +0x20..0x2c: `*mode` = the zero-extended `g_wifi_nvs[0]`, stored as a word |
| W3 scan_stop | FIXED | +0xc gives 0x3001 and +0x18 gives 0x3002 (g_ic+489 ≤ 1). Then the harness faults |
| W4 event 43 | FIXED (argument correct) | mesh_wifi_event_cb stores the id at +0x46. Ids above 15 that are not in 54..68 go to `.L2654` and do nothing. +0x6e reads the id back only for id 5, and compares it with 4 |
| 2.3 AP_STA | FIXED (refusal) | |
| G1 page 0 | FIXED | `MEMORY_MAPS` starts at 0x10000. g_ic+16 and g_ic+20 are guarded |
| G2 / 1.2 VND wake guard | FIXED | `_wake`, `post_event` and `_task_create` all fault inside a nested handler |
| G3 / S2 scan start while active | FIXED (refusal) | |
| G-order get_ap_num(NULL) | FIXED | +0x10 gives 0x3001, then +0x1c gives 0x3002, then +0x20..0x24: NULL gives 258 |
| 5.1 GETTER_MODELS text | FIXED | |
| B1 params+36 by walk order | **PARTLY** | See B1' |
| B2 DS / channel outside a scan | FIXED | Both `check_beacon_shape` and `beacon()` refuse |
| S1 max_scan_ap_num | FIXED | Offset 41 re-derived from `wifi_scan_config_t` |
| S3 WAPI | FIXED | IE 68 is refused |

**E2' (blocking). A poster below the loop task gets its slot too early.**

`_take_event` appends a woken poster's item to the queue at take time. FreeRTOS `xQueueReceive` only readies the
sender. The sender copies its item when it runs again in `xQueueGenericSend`.

Every poster below 20 can block in `wifi_mesh_event_post` (portMAX) on a full queue: MNWK 15, MTX/MRX 13, MTXBLK 7,
and the app. For such a poster, retail and the harness diverge:
- *Retail:* the loop (20) runs its handlers first. A timeout-0 post from a handler takes the freed slot and
  succeeds. The woken poster later re-blocks, or posts after that item.
- *Harness:* the handler's post gets ESP_ERR_TIMEOUT, and the poster's item is ordered first.

`reviewer/demo_e2_lowprio.txt` (from `scripts/demo_e2_lowprio.py`) shows `handler post result 0x107`. Retail
cannot produce that result in this state.

Fix: keep a woken poster's item out of the queue until the poster runs (retry the send), or fault when a woken
poster ranks at or below the loop task.

**B1' (blocking). Three gaps remain in the SSID override.** `ssid_writer` is right: the first SSID IE is the writer
(`.L171` +0x1e2..0x1ee), then is_esp_mesh_ssid overrides (+0x3b0..0x3bc), and the last writer wins.
- **parse_beacon accepts length 0.** Its only post-walk SSID check is `params+36[1] > 32` → `s0 |= 8`
  (`.L206` +0x50a..0x512).
  - Length 0 passes. scan_parse_beacon then calls `scan_check_hidden(params+36)` (+0x9a), which returns hidden for
    length 0 or all-zero bytes, and takes its hidden branch (+0x1b2…). That branch includes `return -1` when
    `g_scan`+163 == 0.
  - `ssid_len_ok(0)` reports "dropped by parse_beacon", and `f_ssid_source` asserts it. Neither is a retail fact.
- **Hidden override SSIDs bypass the builder's rule.** An override SSID made of zero bytes is hidden in retail,
  but the harness treats it as a normal SSID.
- **Override bytes outside the IE.** held (private); see coordinator. The model must refuse such frames.

Fix:
1. Drop only when the length is above 32.
2. Raise `ValueError` (not generated) when the winning params+36 is hidden, or when the override's bytes lie
   outside the IE.
3. Add a `beacon()`-level override test. Mutant N16 (ie+6) survives today.

**S4 (new, blocking for SCAN_MODEL). The channel check in `esp_wifi_scan_start` is missing.**
- *Retail:* the start consumes a scan id first (+0x42..0x74). Then +0x78..0xb0: a non-zero config channel that
  fails `ieee80211_regdomain_check_channel` returns 258.
- *Harness:* `g_scan_start` starts the scan with any channel.
- *Where libmesh's channel comes from:* `.LANCHOR72`, or a byte of an nwk message (mesh_nwk_task_main
  +0x718..0x7c0). Its writers include message bytes (mesh_process_parent_organized +0x12..0x1e), and I did not
  audit their range.

Fix: apply the chm model and return 258 after consuming the id, or fault.

## 2. P4a: REJECT

**The low-byte rule is confirmed structurally.**
- new_state +0x1e is `srai s6,a2,8`, and +0x3c is `zext.b s0,s6`.
- On the nstate-0 paths, `s6` and `s4` are otherwise used only through `zext.b`, `andi 223`, `bnez`, or as log
  arguments.
- The exhaustive sweep agrees.

**Hand re-derivation, mesh off (the rig's state), matches the table:**

| State | Frame | Reason |
|---|---|---|
| 2 | deauth, disassoc | 0→3, 2→2, 5→5, else 202 (`.L255`/`.L300`) |
| 3 | deauth, disassoc | 4→4, 5→5, 39→39, 0→3, else 203 (`.L284`, `.L352`) |
| 3 | assoc_resp | 17→5, 53→49, 208→208, else 203 (`.L279`..`.L287`) |
| 5 | deauth, disassoc | the low byte (+0x370) |

**The rig is unsound for libmesh.** `reviewer/scripts/sweep_probe.py` re-runs the tracked rig in variants. Its
output is in `sweep_probe.json` and `sweep_probe_summary.txt`.

1. **Mesh-on is zero in the rig.** g_ic+116 is set in every libmesh chain once `esp_mesh_start` runs (the real
   ieee80211_mesh_quick_init). new_state branches on it:
   - In state 2 (`.L294` +0x8d4), 17 becomes 5, and 100..111 keep the code. The table has 202.
   - In state 3 deauth/disassoc (`.L291` +0x878), every other code becomes **202**, and 100..111 keep the code.
     The table has 203.
   - The probe confirms it: 13 rows in state 2 and 252 rows in state 3 differ.
2. **"No event" is a deferred post, not retail silence.**
   - For state-3 low bytes 0 and 39, new_state sends a deauth (+0x748), and `s5` takes `ieee80211_send_mgmt`'s
     result.
   - At +0x4c0, `s5 == 0` copies the 41-byte event to `.LANCHOR2` and sets `.LANCHOR1` = 1. The event is posted
     later, by `ieee80211_sta_tx_disconnect_cb` (+0x0..0x2a), by `wifi_station_stop` (+0x6e..0x8a), or by the next
     new_state(INIT) (+0x16e..0x192).
   - `s5 != 0` posts the event at once. With the stub returning 1, the probe gets 3 and 39 (deauth/disassoc) and 203
     (assoc_resp).
   - The stub's 0 is the only reason the table says null.
3. **The knobs miss the members that matter:**
   - g_ic+116;
   - g_mesh_is_root;
   - g_cnxMgr+0xfde and +0xfc8. In state 5, with mesh off or root, a non-zero count calls cnx_connect_next_ap and
     posts **no** event. The rig cannot explore this: it faults at +0x438;
   - `.LANCHOR1`. A pending deferred event makes the entry at +0x18a post a **second** STA_DISCONNECTED, carrying
     the stale reason;
   - callee results (`ieee80211_send_mgmt`).

   The package's claim that the knobs cover "the members new_state branches on" is false.
4. **Minor: a0 is not g_ic.**
   - Both retail callers pass g_ic. The rig passes a separate object whose +16 is the station, while g_ic+16 points
     to another zero structure.
   - The probe (`a0_is_gic`) shows no change on the swept paths. Use g_ic anyway.

**Required:**
- Re-sweep with mesh on, and with `is_root` both ways.
- Model the deferred post: the send result is a step choice, and the TX-done/stop/INIT post comes later. Or fault.
- Model or fault the g_cnxMgr next-AP path.
- Add the members above, and callee results, to the knobs.
- Correct the P4 package and `f_disconnect_reason`. N21 and N22 are retail-correct for mesh on, and N22 is rejected
  today.

## 3. Mutation testing

**Tracked suite** (`reviewer/tracked-mutants.txt`): `TestAnchors` (2) and `TestKilled` (2) passed in 43 s. All 24
mutants are killed, and the unmutated copy passes. In my runs, each tree ran 63 tests with 2 skipped (ReasonSweep,
by `MESH_CHAIN_MUTATION_RUN`). Smoke runs in the trees.

**New mutants.** These are `reviewer/scripts/new_mutants.py` and `run_new_mutants.py`, run in the same tree layout
and environment. Logs are in `reviewer/new-mutants/`. A failure in NegativeControls alone is an anchor artifact,
not a catch.

| # | Target | Kind | Caught? |
|---|---|---|---|
| N1 | self-post timeout 0 also for the Wi-Fi task | wrong | yes (`event_bound`, Smoke bound) |
| N2 | self-post on a full queue returns ESP_OK | wrong | yes (`self_post`, `event_bound`, `mesh_send_event`) |
| N3 | the loop runs its handler before a woken poster that outranks it | wrong | **no** |
| N4 | the woken poster's item goes to the front | wrong | yes (`poster_wake`) |
| N5 | the woken poster's post returns ESP_ERR_TIMEOUT | wrong | **no** (see §4.3) |
| N6 | waiters woken FIFO, ignoring priority | wrong | **no** |
| N7 | a base's ANY_ID handlers before its id handlers | wrong | yes (`dispatch_order`) |
| N8 | a duplicate registration moves to the end | wrong | yes (`register_dedup`) |
| N9 | the registration guard ignores a handler blocked mid-dispatch | wrong | **no** (anchor artifact only) |
| N10 | a post with room does not preempt a lower-priority poster | wrong | **no** |
| N11 | `_model_posted` yields even when the caller outranks the loop | wrong | **no** |
| N12 | get_mode returns 0x3002 when not started | wrong | **no** |
| N13 | the scan_stop gate tests the STA bit, not started | wrong | **no** |
| N14 | the guard windows are mapped | wrong | yes (Smoke guards) |
| N15 | page 0 is unmapped only to 0x1000 | wrong | yes (`memory_guards`) |
| N16 | the override SSID is read at ie+6 | wrong | **no** |
| N17 | an override before the SSID IE still wins | wrong | yes (`ssid_source`) |
| N18 | state-3 deauth 208 posts no event | wrong | **no** |
| N19 | disassoc accepted in state 4 | wrong | **no** |
| N20 | the low-byte rule breaks above 0x7FFF | wrong | yes (`disconnect_reason`) |
| N21 | state 2, code 17 → 5 | retail-correct (mesh on) | no (not counted) |
| N22 | state-3 codes 0 and 39 post 3 and 39 | retail-correct (deferred post) | "caught": the test rejects retail |

**Catch rate: 9 of 20.** The uncaught mutants are N3, N5, N6, N9 (anchor artifact only), N10, N11, N12, N13, N16,
N18 and N19.

## 4. Fresh clone and tests

1. **Clone.** `reviewer/repo-copy` is a clone of the repository at 41b49176. ESP-IDF was sourced, and
   uv ran with `UV_OFFLINE=1` from the offline cache.
2. **Tests.** `python3 -B -m unittest -v test_mesh_chain test_mesh_chain_models test_mesh_chain_mutants.TestAnchors`
   ran **65 tests, 0 skipped, OK** in 491 s. ReasonSweep, Smoke and RetailDerived all ran. The log is in
   `reviewer/tests-baseline.txt`. `test_mesh_chain_mutants` ran **4, 0 skipped, OK**.
3. **The Smoke queue probe is vacuous.** In `smoke()`, the probe's `r, outcome = q.call(...)` (line 1639) is
   overwritten by the alt-order loop (`r, outcome = alt.call(fn, args)`, line 1649) before
   `out["queue_probe"]` is built (line 1665). `test_event_loop_is_bounded_and_blocks_the_poster` therefore checks
   the result of `esp_mesh_start`, not the poster's.
   - The same probe under N5, run directly (`reviewer/dbg/probe.py`), returns 263 (0x107). Smoke reports 0.
   - "blocked" and "left" are unaffected.
   - Fix: rename the probe's variables.

## 5. Latent (not blocking; libmesh alone does not reach them)
- **Duplicate registrations.**
  - *Retail:* legacy de-duplication only searches the handler list being added to (`handler_instances_add`
    186-195). A re-registration after a new loop node or base node has been appended adds a **duplicate**, which
    runs twice. Unregistering a duplicated handler (`loop_remove_handler`) removes only the first copy.
  - *Harness:* `g_event_register` de-duplicates globally, and unregister removes every copy.
- **ESP_ERR_INVALID_ARG cases.** An ANY_BASE registration with a specific id (862-866), and a post with ANY_BASE or
  ANY_ID (1004-1006), return ESP_ERR_INVALID_ARG in retail. The harness does not check either.

## 6. Comparison with the packages
- **P3 §3, E2.** "`_take_event` gives a blocked poster its slot" is the over-approximation in E2'. "`run()` lets a
  poster that outranks the loop run first" is true, but no test covers it (N3).
- **P3 §3, B1.** "only an override's ie[8] is length-checked" misses two things: retail checks only `> 32`, and
  that check applies whatever the writer is; and the hidden path.
- **P3 §3, other rows.** They match my verdicts, except for S4, which is not mentioned.
- **P4 §2.** "'No event' is retail behaviour" is wrong (§2, point 2).
- **P4 §3.** "The knobs vary the members new_state branches on" is wrong (§2, points 1 and 3).
- **P4 §1.** The case gates and the call sites are right (sta_recv_mgmt +0x7b2/+0x8a6/+0x836, sta_recv_assoc
  +0x202). Both callers pass `a0 = g_ic`, which the package calls "conn".

## 7. Retail memory safety

One new lead: held (private); see coordinator.

## Files
- `reviewer/verdicts-before-package.txt`: my findings, written before reading the packages.
- `reviewer/sweep_probe.json`, `sweep_probe_summary.txt` and `scripts/sweep_probe.py`: the P4a rig probes.
- `reviewer/demo_e2_lowprio.txt` and `scripts/demo_e2_lowprio.py`: the E2' demonstration.
- `reviewer/new-mutants/` (`summary.json`, per-mutant logs), `scripts/new_mutants.py` and
  `scripts/run_new_mutants.py`: the new mutants and their runs.
- `reviewer/tests-baseline.txt` and `reviewer/tracked-mutants.txt`: the test runs.
- `reviewer/dbg/`: the N5 probe, which shows the Smoke shadowing.
