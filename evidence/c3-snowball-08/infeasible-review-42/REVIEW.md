<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 42: libmesh chain harness P3 models and the review-41 corrections

> Recorded copy: the reviewer's working files (disassembly excerpts, scripts, mutant trees) are not shipped. Its mutants are in `tools/mesh_chain_mutants.py`, re-anchored to the corrected code, and `tools/test_mesh_chain_mutants.py` requires every one to be killed. Sections marked "held (private)" are redacted.

Reviewer: Claude (independent). Date: 2026-12-19.

**Material.** `proofs/` (read-only copy). It is byte-identical to the repository at b5369cdb for
`oracle/rv32/mesh_chain.py`, `tools/test_mesh_chain.py` and `tools/test_mesh_chain_models.py`.

**Pinned archives.** libmesh.a is 5158635a… and libnet80211.a is ce1d11b7…, the same as review 41. Members are
extracted in `reviewer/{mesh,net,pp,core}/`. The ESP-IDF source is v6.1.1 (`git describe`).

**Order of work.** I wrote my findings first, in `reviewer/verdicts-before-package.txt` (with one addendum), before
reading the P3 package in detail. The comparison with the package is in the last section.

**Disassembly.** `reviewer/dis.sh` disassembles one whole function (`objdump --disassemble=NAME`). Excerpts are in
`reviewer/*.dis`.

## Summary

| Item | Verdict |
|---|---|
| EVENT_LOOP_MODEL | **REJECT** |
| WIFI_STATE_MODEL | **REJECT** as stated. The set_mode order itself is right. |
| AP_STA_MODEL | **REJECT** |
| Guards | **APPROVE-WITH-CHANGES** |
| Corrected BEACON_MODEL | **APPROVE-WITH-CHANGES** (blocking: B1, B2) |
| Corrected SCAN_MODEL | **APPROVE-WITH-CHANGES** (blocking: B1, S1, S2) |
| Corrected GETTER_MODELS | **APPROVE-WITH-CHANGES** (G-order) |
| Corrected VND_MESH | **APPROVE-WITH-CHANGES** (wake guard) |

**Tests.** 41 ran, 0 were skipped, and all passed. Tier 2 ran: ESP-IDF was sourced, and the uv cache was used
offline.

**New mutants.** The tracked tests catch **4 of 17** wrong mutants. An 18th mutant is the retail-correct
behaviour, and the tracked tests reject it.

## 1. Review-41 findings

| § | Finding | Verdict | Evidence |
|---|---------|---------|----------|
| 1.1 | VND: gate on wifi_state before the nested handler | FIXED | 0x3001, then 0x3002, then 258, the same order as `esp_wifi_vnd_mesh_init` +0x10/+0x1e..0x24/+0x28..0x2a (re-read) |
| 1.2 | VND: guards for block, wake and caller-held mutex | **PARTLY** | See below |
| 1.3 | VND: list the under-reach | FIXED | P3 package §2.1 |
| 1.4 | VND: esf_buf_setup_for_mesh comment | FIXED | |
| 3.1 | BEACON: `sta_recv_mgmt` drop gates | **PARTLY** | New over-approximations B1 and B2 (§3) |
| 3.2 | BEACON: vendor pre-filters in retail order | FIXED | Re-derived `ieee80211_parse_beacon` +0x252..0x392 and +0x5f6..0x618 |
| 3.3 | BEACON: type-7 skip gated on the live `g_ic`+680 | FIXED | +0x33e, +0x368..0x392 |
| 3.4 | BEACON: RSSI int8, sign-extended | FIXED | Range check; `args & 0xFFFFFFFF` |
| 3.5 | BEACON: smoke frame | FIXED | SSID + rates + type-7 IE; no WMM IE |
| 4.1 | SCAN: insert by signed RSSI, stable among equals | FIXED | `scan_add_ssid` +0x174..0x20e: skips while existing ≥ new |
| 4.2 | SCAN: channel and filters from the config | FIXED for libmesh's config | `max_scan_ap_num` (+41) is not read. Retail evicts the weakest entry when it is non-zero (`scan_add_ssid` +0x190..0x1d2). libmesh writes 0 (memset at `mesh_nwk_task_main` +0x70c). Add an assert |
| 4.3 | SCAN: inherit the §3 gates | PARTLY | B1, B2 |
| 4.4 | SCAN: SSID from params+36 | **PARTLY** | B1: the source depends on IE order |
| 4.5 | SCAN: no RSN/WPA/HT/privacy | FIXED | Also exclude WAPI IE 68, or cite that the parser is absent (S3) |
| 4.6 | SCAN: honour alloc_fail | FIXED | All-or-nothing. The 62/13-byte partial cases are an under-approximation to state |
| 4.7 | SCAN: keep scannum | FIXED for add, clear and libmesh's pop | The start-while-active window is missing (S2) |
| 5.1 | sort_get_cur_ap_record returns 0 | FIXED in code | The `GETTER_MODELS` citation string at mesh_chain.py:1177, which is recorded with every chain, still says "returns pdTRUE" |
| 5.2 | get_ap_num(NULL) = 258 | **PARTLY** | Wrong order (G-order below) |
| 5.3 | get_ap_num, sort and scan_done use scannum | FIXED | |
| 5.4 | sort sized by scannum: model or exclude the mismatch | FIXED (guard) | Retail also has the opposite case (held (private); see coordinator) |
| 5.5 | sort_get_cur_ap_info zeroes *out first | FIXED | The order err → NULL → zero matches +0x1c..0x44 |
| 5.6 | Sorted state survives a scan start | FIXED | |
| 5.7 | Package text | FIXED in the package | The code string is not fixed (5.1) |
| 6.1 | number = scannum; scan_id per start, wrapping at 128 | FIXED | Re-derived `esp_wifi_scan_start` +0x42..0x70 (see S2 for the failure paths) |
| 6.2 | Dispatch order | **NOT FIXED** | See below. Review 41's prescription was itself wrong |
| 6.3 | State the under-approximations | FIXED (P3 §2.5) | |

**1.2: the wake guard is incomplete.** Only `_wake()` checks for a nested handler. Two paths bypass it:
- `post_event()`: OSI `_event_post` and the `wifi_mesh_event_post` model. It readies the event task with
  `sched.make_ready` and may `_yield_to` it.
- `_task_create`.

A nested handler that posts an event would therefore be preempted mid-handler by the event task (priority 20). In
retail the handler runs on ppTask (priority 23), which the event task cannot preempt. Today's
`ieee80211_mesh_quick_init` and `_deinit` do not post events, so this is latent. The only guard test,
`f_vnd_guard`, covers blocking, and mutant R16 (wake guard removed) passes every test.

**G-order: the get_ap_num(NULL) check is in the wrong place.** `esp_wifi_scan_get_ap_num` runs its checks in this
order:
1. +0x10: `wifi_init_completed`, else 0x3001;
2. +0x1c: `g_ic`+489 ≤ 1, else 0x3002;
3. only then +0x20..0x24: NULL, which gives 258.

`g_get_ap_num` tests NULL first. So with Wi-Fi not initialised or not started and a NULL argument, the harness
returns 258 where retail returns 0x3001 or 0x3002. `f_get_ap_num_null` runs only with Wi-Fi started, so it cannot
see this.

**6.2: dispatch is in registration order, not in the order the harness implements.** The harness dispatches
ANY_BASE handlers, then the base's ANY_ID handlers, then the id's own. In esp_event.c v6.1.1, registration builds
new nodes whenever a later registration would otherwise run earlier:
- `esp_event_handler_register_with_internal` (878-907) appends a **new loop node** when an ANY_BASE handler is
  registered after base-level handlers.
- `loop_node_add_handler` (289-292) appends a **new base node** when an ANY_ID handler follows id handlers of the
  same base, or follows another base that has id handlers.
- `esp_event_loop_run` (695-757) then walks loop nodes and base nodes in list order.

The net effect is registration order, with a legacy re-registration keeping its original position.

The fact test encodes the wrong order. `f_dispatch_order` registers [(5,1) id, (5,ANY) any_id, ANY_BASE]:
- retail dispatches (5,1) as [id, any_id, any_base];
- the test asserts [any_base, any_id, id], the exact reverse.

Mutant R11 implements registration order, and the test rejects it. The cited lines 463/484/505 are in
`find_and_unregister_handler`, not in the dispatch loop. Review 41 introduced that citation; this corrects it. The
error is harmless for libmesh alone, whose two ANY_ID handlers are on distinct bases. The model and its test are
wrong all the same, and P3 §1 ("registration order") contradicts P3 §2.5 and the code.

## 2. P3 models

### 2.1 EVENT_LOOP_MODEL: REJECT
**Correct:**
- queue length 32;
- the post copies its data;
- FIFO order;
- portMAX posts from other tasks block when the queue is full;
- timeout 0 returns ESP_ERR_TIMEOUT;
- `wifi_mesh_event_post` posts with timeout −1 (`ieee80211_api.o` +0x22: `li a4,-1`; −1 is OSI blocking);
- the scan_done empty-queue guard.

**Over-approximations:**
- **E1. A post from the loop task itself.** `esp_event_post_to` (esp_event.c:1071-1075) uses timeout **0** when
  the poster is the loop task. `post_event()` instead blocks the event task on its own queue with portMAX_DELAY.
  That is a deadlock state retail cannot reach, and the ESP_ERR_TIMEOUT result retail does return is never
  produced.
- **E2. Waking a blocked poster does not preempt.** `_next_handler` pops an event, readies the poster (for
  example the Wi-Fi task, priority 23), and then runs the handler on priority 20. FreeRTOS `xQueueReceive`
  unblocks the higher-priority sender and yields first. Mutant R13 (the woken poster's item is lost) passes every
  test.
- **E3. Posts made from a model do not preempt. This one shows up in the harness's own smoke chain.**
  - *Retail:* `esp_wifi_set_mode` sends `wifi_set_mode_process` to ppTask through `ieee80211_ioctl`.
    `wifi_event_post` posts with timeout −1. ppTask then gives the semaphore and blocks, so the event task
    (priority 20) runs before any caller below priority 20 resumes.
  - *Harness:* the caller simply continues. `reviewer/trace_setmode.txt`, produced by
    `reviewer/scripts/trace_setmode.py` (unmodified harness), shows the sequence:
    1. the app calls `esp_wifi_set_mode(STA)` at `mesh_process_parent_organized`+0x3a;
    2. the app sends to the MNWK queue (`esp_mesh_push_to_nwk_queue`+0xd4);
    3. only then does the AP_STOP handler run. `mesh_wifi_event_cb` id 13 goes through jump-table entry 12 to
       `.L2668` (type 4) and `.L2727`, and also pushes to the MNWK queue.
  - *Result:* the MNWK queue order in the harness is [app message, AP_STOP message]. Retail produces
    [AP_STOP message, app message].
- **E4. Register and unregister never block.**
  - `register` takes `loop->mutex` with portMAX_DELAY (876).
  - `unregister` from another task waits for that mutex while the loop is dispatching (953-974).
  - The loop holds the mutex for the whole dispatch of an event (695-777).

  A task that registers or unregisters while the event task is blocked inside a handler blocks in retail, but runs
  on in the harness. Unregistering from inside a handler marks the node, which is then skipped for the rest of the
  event, and posts a cleanup event that takes a queue slot. The harness precomputes `t.pending`, so it still runs
  the unregistered handler. Mutant R10 (a duplicate registration appends) passes every test.
- **E5. MESH_EVENT posts are missing from the queue.** libmesh calls `esp_mesh_send_event_internal`, which is
  ESP-IDF `esp_wifi/src/mesh_event.c:22`: `esp_event_post(MESH_EVENT, id, data, size, 0)`. It has no model, so it
  returns 0 and posts nothing. The smoke chain calls it once. In retail each of these posts occupies a slot, and a
  full queue returns ESP_ERR_TIMEOUT. The harness's occupancy is therefore a lower bound, so it reports room where
  retail would block or fail.
- **E6. Under-approximations to state:**
  - ESP_ERR_NO_MEM from the data copy (1036-1042) and from register;
  - ESP_ERR_INVALID_STATE before the default loop exists.

**Required changes**
1. Use timeout 0 for a post from the loop task.
2. Preempt on every wake of a higher-priority task. This covers the `_next_handler` poster wake and the model posts
   in `_post_wifi_event`. Run the posts of synchronous ioctl models as if from ppTask, and yield to the event task
   before the caller (below priority 20) resumes.
3. Model the loop mutex for register and unregister, and the mark-and-cleanup path for unregistering from inside a
   handler. Or fault on either from another task while a dispatch is in progress, and on an unregister made inside
   a handler.
4. Model `esp_mesh_send_event_internal` as a timeout-0 post of (MESH_EVENT, id, data). It has no handlers.
5. Dispatch in registration order, and fix `f_dispatch_order`.
6. Add tier-1 tests for E1-E4 and for the bound. Today the bound is tested only by the tier-2 queue probe.

### 2.2 WIFI_STATE_MODEL: REJECT as stated
**Verified in `wifi_set_mode_process` (`ieee80211_ioctl.o`):**
- mode > 4 returns 258 (+0x1c). Retail accepts mode 4 (NAN); the harness returns 258. libmesh passes only 1 or 3,
  which I checked at every call site.
- The same mode changes nothing; the NVS compare/commit result is ignored, an under-approximation.
- Not started (`g_ic`+489 ≤ 1) records the mode only.
- When started, it calls `wifi_stop_old_mode` before `wifi_mode_set`. `wifi_stop_old_mode` runs `scan_cancel`, then
  `_do_wifi_stop(1)` when the old mode has STA and the new one does not, then `_do_wifi_stop(2)` likewise.
- The starts follow: `_do_wifi_start(1)`, then `(2)`, with the same mode tests (+0xb2..0xdc, +0x112..0x126). The
  event order STA_STOP, AP_STOP, STA_START, AP_START is right.
- `esp_wifi_set_mode` returns 0x3001 at +0x10 and 257 at +0x22 (an under-approximation).
- `wifi_start_process` → `_do_wifi_start`: STA (`wifi_station_start`, which posts id 2), then AP
  (`wifi_softap_start`, which posts id 12).
- The legal initial states are a valid under-approximation.

**Over-approximations:**
- **E3** (above) is produced by this model's posts.
- **W1. AP stop with joined stations.** `wifi_softap_stop` deauthenticates each station and calls
  `cnx_node_leave`, which posts AP_STADISCONNECTED (15), at +0x15a..0x1a6. Only then does it post AP_STOP (+0x1d4).
  The harness accepts stations through `ap_sta_event` but posts only AP_STOP. After the AP goes down and up again,
  the harness still accepts a DISCONNECTED for a station that retail has already removed.
- **W2. `esp_wifi_get_mode` is unmodelled.** It returns 0 without writing `*mode`, while the harness owns the mode
  in `wifi_state`. `esp_mesh_init` +0x7a..0xac skips `set_mode(3)` when the mode it read is 3. With stack garbage
  equal to 3, the harness never starts the AP from STA mode.
- **W3. `esp_wifi_scan_stop` is unmodelled.** libmesh calls it from `esp_mesh_sta_connect` and
  `mesh_nwk_task_main`. The harness's scan stays active, so beacons are still added and a later SCAN_DONE can be
  delivered.
- **W4. HOME_CHANNEL_CHANGE (43) is not posted.**
  - *Retail:* `chm_set_home_channel` (wl_chm +0x86..0xa6) posts event 43 whenever the home channel changes, and
    `wifi_softap_start` calls it (+0x27e) before AP_START. `mesh_wifi_event_cb` stores every event id at
    `.LANCHOR82` (+0x46) and reads it back for id 5 (+0x6e).
  - *Why it is harmless today:* 43 and 12 are posted in one ppTask run and dispatched back to back. State this
    argument, or model the event.

**Required changes**
1. Fix E3.
2. Drain the station table on an AP stop, posting AP_STADISCONNECTED first, or fault when the table is not empty.
3. Model `esp_wifi_get_mode` from `wifi_state` (0x3001 when not inited) and `esp_wifi_scan_stop`, or fault on
   either.
4. State the 43 argument (W4).
5. Add a tier-1 test for:
   - a mixed transition (STA → AP gives STA_STOP before AP_START). Mutant R14, which posts starts before stops,
     passes today, because `f_set_mode_order` only tests pure-stop and pure-start transitions;
   - the not-started gate. Mutant R15 posts events while Wi-Fi is stopped and passes every test.

### 2.3 AP_STA_MODEL: REJECT
**Verified:** ids 14 and 15, and the 8- and 10-byte layouts (`cnx_node_join` +0x1a6..0x1c6, `cnx_node_leave`
+0x14c..0x1b2).

**Over-approximations:** the harness accepts all of these, and none is possible in retail:
- any `aid` from 0 to 255;
- a free `is_mesh_child`;
- a DISCONNECTED with no prior CONNECTED;
- a second CONNECTED for the same MAC;
- more stations than `max_connection`.

Counting them under "unmodelled-state choice" does not stop the harness from producing them. Nothing in the code
refuses to store such a chain, so the statement "no chain resting on them is stored" is a process promise, not a
guard.

**Required changes.** Raise a fault, or constrain the inputs:
- keep a station table;
- `aid` in 1..max_connection and unique;
- disconnect only a joined MAC;
- integrate with W1;
- add a tier-1 test.

### 2.4 Guards: APPROVE-WITH-CHANGES
**Working:**
- the `g_wifi_nvs` guard window (smoke `guard_probe`);
- the scan_done bypass guard;
- the full-queue fault on model posts.

**Changes:**
- **G1. Page 0 is mapped.** `mem_map(0, 0x1000000)` maps it, so a NULL dereference reads zeros instead of faulting.
  The linked `ieee80211_mesh_quick.o` dereferences two `g_ic` vif pointers:
  - `g_ic`+16, the STA vif: `ieee80211_public_action_send_mesh_awake` +0x3c..0x3e (`lw (g_ic+16)+228`);
  - `g_ic`+20, the AP vif: `ieee80211_vnd_mesh_fully_associated`.

  Both are non-NULL after `esp_wifi_init`, but they are 0 in the image. Unmap 0..0xFFFF (moving the
  SENTINEL/TRAMPOLINE) and guard these pointers the way `g_wifi_nvs` is guarded.
- **G2.** Complete the VND wake guard (1.2).
- **G3.** Add a guard for `esp_wifi_scan_start` while a scan is active (S2).
- Every guard needs a tier-1 test.

## 3. New BEACON and SCAN over-approximations (blocking for the corrected models)
- **B1. The SSID source depends on IE order.**
  - *Retail:* `ieee80211_parse_beacon` stores params+36 for the first SSID IE only (`.L171` +0x1e2..0x1ee, with a
    flag at 4(sp)). `is_esp_mesh_ssid` overwrites params+36 with ie+7 (+0x3b0..0x3bc) whenever it classifies an IE.
    The last writer wins.
  - *Harness:* it always prefers the override. For a frame [221 mesh-SSID, 0 SSID, 1 rates] it stores and filters
    on the override SSID, where retail uses the SSID IE. It also drops the frame when ie[8] is outside 1..32, where
    retail accepts it.
  - The byte order of received frames is in domain.
  - *Fix:* compute params+36 in walk order.
- **B2. A DS IE outside a scan.** `scan_parse_beacon` returns −1 when the DS channel differs from the RX channel.
  Outside a scan, the RX channel is the home channel, which the harness does not track. Track it, or refuse both a
  DS IE and a channel argument outside a scan. Mutant R2 (bitmap off by one) passes. It is latent, because libmesh
  never sets the bitmap.
- **S1.** Read `max_scan_ap_num` and fault when it is non-zero (4.2).
- **S2. A scan start while a scan is active.**
  - `esp_wifi_scan_start` consumes a scan id and calls `scan_set_scan_id` before its channel check (258) and
    before the ioctl.
  - `ieee80211_sta_scan` +0x22..0x26 zeroes scannum, then calls `cnx_sta_scan_cmd`.
  - `cnx_sta_scan_cmd` returns 0x3006 while the STA is connecting (+0x1c..0x3e), with nothing cleared.
  - Otherwise `cnx_sta_scan_cmd` cancels the running scan (+0x72).
  - The list is cleared only later, by `scan_start_handler`, through `chm_acquire_lock`.

  `g_scan_start` clears the list and scannum at once and never ends the old scan. Fault on a start while a scan is
  active, and cite that `scan_start_handler` runs before `esp_wifi_scan_start` returns, or model the window.
- **S3. WAPI.** IE 68 is stored at params+56 (+0x24c). `scan_add_ssid_do` +0x1ae..0x1da parses it into the entry
  when `g_ic`+628 has a WAPI parser. Exclude IE 68, or cite that the parser is absent by default.

## 4. Test adequacy

**Fresh clone.** `repo-copy/` is a clone of usu-rf-uct @ b5369cdb. I ran
`cd tools && python3 -m unittest -v test_mesh_chain test_mesh_chain_models` with ESP-IDF sourced and
`UV_OFFLINE=1`:
- 41 ran, 0 were skipped, and all passed (`reviewer/tests-baseline.txt`).
- Smoke ran through `uv run --script`, from the offline cache. Its output is in `reviewer/smoke_p3.json`.
- RetailDerived ran.
- NegativeControls passed for all 19 of the package's own mutants.

**Mutants.** The 18 new mutants are listed in `reviewer/scripts/mutants.py`; each runs in its own tree,
`reviewer/mutants/Rn/`, through `reviewer/scripts/run_mutants.sh`. They target the drop gates, the pre-filters,
RSSI order, scannum, get_ap_num(NULL), the scan_id wrap, dispatch, the queue bound and set_mode. None repeats one of
review 41's six or the package's 19.

A failure of `NegativeControls` alone does not count as a catch. It only means the mutation changed text that one
of the package's mutation anchors expects, which is a text-anchor artifact.

| # | Target | Mutation | Caught? |
|---|---|---|---|
| R1 | drop gate | mesh-SSID override with ie[8] = 0 accepted | **no** |
| R2 | drop gate / channel | bitmap read off by one | **no** (latent) |
| R3 | pre-filter | WMM taken for ie[6] ∈ {0,1,2} | **no** |
| R4 | pre-filter | WMM length gate `len > 4` | yes (`f_prefilter`) |
| R5 | RSSI order | sorted by the unsigned RSSI byte | **no**: `f_scan_order` uses only negative RSSIs |
| R6 | scannum | `sort_ap_records` also resets scannum | **no** |
| R7 | scannum | `get_ap_num` writes a u8, not a u16 | **no** (anchor artifact only) |
| R8 | get_ap_num(NULL) | NULL returns ESP_OK | yes (`f_get_ap_num_null`) |
| R9 | scan_id | wraps at 256 | yes (`f_scan_start`) |
| R10 | registration | a duplicate registration appends | **no** |
| R11 | dispatch | registration order (**the retail-correct behaviour**) | "caught": the test rejects the correct model |
| R12 | queue bound | 33 slots | yes (tier-2 Smoke queue probe only) |
| R13 | blocking post | a woken poster's item is lost | **no** |
| R14 | set_mode order | starts before stops (mixed transitions) | **no** |
| R15 | set_mode | events posted when Wi-Fi is not started | **no** |
| R16 | VND guard | the wake guard removed | **no** |
| R17 | scan filter | SSID matched by prefix | **no** |
| R18 | scan_done data | `min(scannum, 255)` instead of `& 0xFF` | **no** (anchor artifact only; differs only for ≥ 256 entries) |

**Catch rate: 4 of 17 wrong mutants (R4, R8, R9, R12).** R12 is caught only at tier 2. R11 is excluded, because it
is correct. Excluding the near-equivalent R2 and R18 as well gives 4 of 15.

**Uncaught:** R1, R2, R3, R5, R6, R7, R10, R13, R14, R15, R16, R17, R18.

**Models without a tier-1 test that fails on a realistic mutation:**
- EVENT_LOOP_MODEL: bound behaviour, poster wake, registration;
- WIFI_STATE_MODEL: mixed transitions and the not-started gate;
- AP_STA_MODEL: none at all;
- the guards (VND wake; `g_wifi_nvs` is tier 2 only);
- the SCAN config filters (SSID, BSSID, bitmap);
- the BEACON post-walk drop.

`f_dispatch_order` asserts a wrong fact.

## 5. Comparison with the package's claims
- **§1 EVENT_LOOP:** "registration order" contradicts §2.5 and the code. The cited `esp_event_post_wrapper` is
  right, but the package omits the timeout-0 self-post rule (E1) and the missing preemption (E2, E3).
- **§1 WIFI_STATE:** the stop/start order claims are right. The package does not mention stations on an AP stop
  (W1), the `get_mode`/`scan_stop` stubs (W2, W3) or event 43 (W4).
- **§1 AP_STA:** "no chain resting on them is stored" is not enforced in code.
- **§2.1:** "A guard now ends the chain … if any of the three occurs" is incomplete for wakes (1.2). The
  under-reach list matches review 41.
- **§2.2:** accurate as far as it goes. It misses B1 (IE order) and B2 (a DS IE outside a scan).
- **§2.3:** misses S1-S3. "Entry SSID taken from params+36" is right in principle, but the harness's params+36 is
  not retail's (B1).
- **§2.4:** "get_ap_num(NULL) → 258 (+0x20..0x24)" omits that the Wi-Fi checks come first (G-order). The
  `GETTER_MODELS` string in the code still says pdTRUE.
- **§2.5:** the dispatch-order claim and its citation are wrong (6.2).

## 6. Retail memory safety

I found nothing shown to be peer-reachable. One unconfirmed API-sequencing lead is held (private); see coordinator.

## Files
- `reviewer/verdicts-before-package.txt`: my findings, written before reading the package.
- `reviewer/trace_setmode.txt` and `reviewer/scripts/trace_setmode.py`: the E3 demonstration.
- `reviewer/scripts/mutants.py`, `reviewer/scripts/run_mutants.sh`, `reviewer/mutants/summary.txt` and
  `reviewer/mutants/R*/tests.txt`: the mutants and their runs.
- `reviewer/tests-baseline.txt` and `reviewer/smoke_p3.json`: the baseline run.
- `reviewer/*.dis` and `reviewer/dis.sh`: the disassembly.
