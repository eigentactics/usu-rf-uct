<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 41: libmesh chain harness P2 models, and PROOF wifi_event_id2str +0x6

> Recorded copy: the reviewer's working files (disassembly excerpts, scripts, mutants) are not shipped; the model fact tests in `tools/test_mesh_chain_models.py` carry the checks. Sections marked "held (private)" are redacted.

Reviewer: Claude (independent). Date: 2026-12-19.
Material: `proofs/` (read-only copy). It is byte-identical to `~/code/github/usu-rf-uct` @ 4bd0155d for
`oracle/rv32/mesh_chain.py` and `tools/test_mesh_chain.py`.
Pinned archives: `~/esp/esp-idf/components/esp_wifi/lib/esp32c3`. I checked all 17 against
`analysis/c3-radio-archives.sha256` (all OK). libmesh.a is 5158635a… and libnet80211.a is ce1d11b7….
Members were extracted into `reviewer/allobj/` (the 7 Wi-Fi archives) and `reviewer/all17/` (all 17
archives, 440 members). ROMs: esp-rom-elfs 20260528, esp32c3 rev0, rev3 and rev101.

My findings were written first, in `reviewer/verdicts-before-package-claims.txt`. That file has a process
note: I had read the 91-line package once before starting. The comparison with the package's claims
and "Check:" lines is below.

## Verdicts

| § | Model | Verdict |
|---|-------|---------|
| 1 | VND_MESH | **APPROVE-WITH-CHANGES** |
| 2 | g_log_level, g_wifi_global_lock, event bases | **APPROVE** |
| 3 | BEACON_MODEL | **REJECT** |
| 4 | SCAN_MODEL | **REJECT** |
| 5 | GETTER_MODELS | **REJECT** |
| 6 | Events and scheduling | **APPROVE-WITH-CHANGES** |
| B | wifi_event_id2str +0x6 infeasible | **APPROVE** |

Offsets below are relative to the function in the pinned member.

---

## 1. VND_MESH: APPROVE-WITH-CHANGES

**The citations check out.**
- `esp_wifi_vnd_mesh_init` (ieee80211_api.o):
  - It checks `wifi_init_completed` (+0x10) and returns 0x3001 when that fails.
  - It returns 0x3002 when `g_ic+489 ≤ 1` (+0x1a..0x24), and 258 when a0 or a1 is NULL.
  - It returns 257 when the 24-byte `_wifi_zalloc` fails.
  - The message is built as msg+0 = 55, +8 = low byte of a2, +12 = a0, +20 = a1, and
    +4 = `wifi_mesh_ie_init_progress`. The function then tail-calls `ieee80211_ioctl` (+0x6a).
- `wifi_mesh_ie_init_progress`:
  - It calls `ieee80211_mesh_quick_init(msg+12, msg+20, snez(byte msg+8))`.
  - On a 0 result it tail-calls `esf_buf_setup_for_mesh`. That function writes three libpp halfwords
    and returns 0.
- `ieee80211_ioctl_process` stores the handler result at msg+12. `ieee80211_ioctl` returns msg+12
  (+0x1be) after the semaphore wait.
- The model's `1 if a[2] & 0xFF` matches the byte store and the `snez`. Deinit is the same shape.

**Is running the handler on the caller's task equivalent?** In retail the handler runs on ppTask
(priority 23) while the caller waits. The model runs it on the caller, at priority 1. Today this is
observationally equivalent, for three reasons:
- `ieee80211_mesh_quick_init` calls the libmesh callback with `jalr s2` (+0xe8). Deinit does the same
  with `jalr s1`, and the callbacks are `mesh_init_cb` and `mesh_deinit_cb`. They only memset, store and
  free. They do not block, and they wake no task.
- quick_init and quick_deinit only lock and unlock the recursive `g_wifi_global_lock`.
- libmesh never holds that lock on this path. Its only reference to the lock is in
  `ieee80211_vnd_mesh_quick_set`.

The package does not state this argument. Nothing in the harness enforces it either.

**Over-approximation.**
- The nested call ignores the harness's own `wifi_state`.
- The module says "stopping Wi-Fi is a step choice". With `started=False`, the harness would run the
  real quick_init where retail returns 0x3002 without running it.

**Unstated under-reach:**
- 257 from the message allocation or from the ioctl semaphore creation;
- 0x3001 when `wifi_get_init_state() != 3`;
- 0x3014 when a stop is in progress;
- 0x3012 when `pp_post` fails;
- errors from `wifi_api_lock`.

**Required changes**
1. Return 0x3001 or 0x3002 from `wifi_state` before running the nested handler.
2. Add a guard that ends the chain as unmodelled in each of these cases:
   - the nested handler, or any callback it runs, blocks in an OSI call;
   - it wakes another task;
   - it takes a mutex the caller holds.

   Record the equivalence argument with the citation.
3. List the under-approximations above.
4. Fix the comment "then esf_buf_setup_for_mesh, a stub". That function is never called. This is
   harmless, because it returns 0 and writes only libpp data.

## 2. Data models: APPROVE

**`g_log_level` = 3.**
- The variable is in libcore misc_nvs.o, section `.bss.g_log_level`.
- An anchor-aware search covered all 17 archives. No `.LANCHOR` in misc_nvs.o lands in that section.
  The search found exactly one writer: `esp_wifi_internal_set_log_level`, which stores a0 if a0 ≤ 7.
- That writer is called only from `wifi_init.c:142` (`esp_private`, not public).
- `log/Kconfig.level` sets `LOG_MAXIMUM_LEVEL = LOG_DEFAULT_LEVEL = INFO = 3`, and
  `WIFI_LOG_INFO = 3`. The model is correct for the default sdkconfig, as the package states.

**`g_wifi_global_lock`.**
- It is ROM data at 0x3fcdf930 (`esp32c3.rom.ld:839`).
- Its only writer in the archives is `wifi_init_in_caller_task` +0x2a. That writer runs only when the
  lock is still 0, and stores the result of `_recursive_mutex_create` (slot 76).
- No function both references the lock and calls `_mutex_delete` (slot 80).
- No ROM revision stores through `-1744(rX)`. This was a pattern check, not a full data-flow check.
- After `esp_wifi_init` the lock is a valid recursive mutex, and it stays valid.

**Event bases.** libmesh registers handlers with the loaded values of `WIFI_EVENT` and
`WIFI_MESH_EVENT` (`mesh_wifi_event_init`). The model gives them distinct non-NULL pointers, which
matches.

## 3. BEACON_MODEL: REJECT

**Over-approximation 1: missing receive-path gates.** `sta_recv_mgmt` makes the libmesh call only
when both of these hold:
- `ieee80211_parse_beacon` returns 0 (checked at +0x284);
- `scan_parse_beacon` returns something other than −1 (checked at +0x2b2).

`ieee80211_parse_beacon` returns non-zero in each of these cases:
- **Supported Rates.** There is no Supported Rates IE: id 1 stores params+40 (jump table `.L167` at
  rodata+0x38, entry 1), and at +0x114..0x118 the result is 2 when that pointer is NULL. A rates
  length ≥ 16 also gives 2.
- **Rates plus extended rates.** `15 − rates_len < ext_len` sets bit 4.
- **SSID.** There is no SSID, or the SSID is longer than 32 (+0x140, +0x50a..0x512, bit 8). The SSID
  checked is params+36. `is_esp_mesh_ssid` overwrites params+36 with ie+7, so for a mesh SSID IE the
  length checked is ie[8].
- **CSA.** Mesh is on and a CSA IE (37) has length ≤ 2 (bit 128).
- **Channel.** The channel is outside the regdomain range (+0x5bc..0x5e6, returns −1).

`scan_parse_beacon` returns −1 in these cases:
- the DS channel is out of range, or differs from the RX channel (+0xda..0x124);
- on the hidden-SSID path when `g_scan+163` (the last `show_hidden`) is 0 (+0x1d4..0x1dc).

The harness calls `esp_mesh_parse_beacon` and adds a scan entry for every frame. Its own smoke beacon
has no Supported Rates IE, so retail drops it: no scan entry and no libmesh call. The test
`test_plain_beacon_reaches_parse_beacon_without_classification`, and `scan_entries == 1` in the
scan-done test, both assert behaviour that retail does not have.

**Over-approximation 2: vendor-IE pre-filters are missing.** Before the mesh dispatch (+0x252..0x33e),
these IEs are taken by net80211 and never reach `check_vnd_ie`:

| IE | Condition | Stored at |
|----|-----------|-----------|
| 00:50:f2:01 (WPA) | len > 3 | +52 |
| RSNE-override OUI | nvs-gated | +152 |
| 50:6f:9a:2b | nvs-gated | +156 |
| 00:50:f2:02 with ie[6] ∈ {0,1} (WMM) | len > 5 | +64 |
| 00:50:f2:04 (WPS) | — | +80 |
| 50:6f:9a:1c | — | +128 |

The harness sends every one of them to `check_vnd_ie` and the classifiers. The smoke beacon's
`00 50 F2 02 00 01` IE is a WMM IE in retail.

**Unstated under-reach: the type-7 skip.**
- The 18:fe:34:07 skip (+0x368..0x3ae) runs only when `g_ic+680 != 0` (+0x33e).
- `ieee80211_ifattach` zeroes `g_ic+680`. It is set only by `esp_wifi_vnd_lora_enable`, which
  `ieee80211_phy_init` calls when `g_wifi_nvs+1185` (LR mode, set through the public
  `esp_wifi_set_protocol`) is set.
- By default the flag is 0, so type-7 IEs go to libmesh. The harness skips them unconditionally.

**Domain gap: RSSI.** The RSSI is any Python int and goes into a3 unchanged. The ruling allows int8
only.

**Verified correct:**
- **IE walk:** +0x10a and +0x14e. It continues while more than one byte remains, and requires
  len + 1 < remaining; otherwise it returns 1.
- **Classifier order and fields** (+0x354..0x412): +76→+84, +84→+36 (ie+7), +88/+92/+96/+100 → the
  same offsets, +80→+104, +104→+108. These match the `esp_mesh_quick_funcs` layout from
  `esp_mesh_quick_funcs_init`.
- **check_vnd_ie:** called as `check_vnd_ie(ie, frame+10)`; a non-zero result skips the IE.
- **Call arguments** (+0x462..0x48a): a0 = `is_connected()` = 0, a1 = frame+10, a2 = 0,
  a3 = `sta_recv_mgmt` a3, a4 = {+84, +104}, a5 = {+88, +92, +96, +100}.
- **Wi-Fi task priority:** 23.

**Required changes**
1. Model the `sta_recv_mgmt` gates in `beacon()`, computed from the stored fields after the walk:
   parse_beacon == 0 and scan_parse_beacon ≠ −1. The libmesh classifier calls during the walk still
   happen for a dropped frame. Alternatively, restrict the builder to frames that pass by
   construction and state that restriction:
   - one SSID IE of 1..32 bytes, not hidden;
   - one rates IE of 1..15 bytes, with rates plus extended rates ≤ 15;
   - no DS IE, or a DS IE equal to the RX channel;
   - no CSA IE;
   - no mesh-SSID IE with ie[8] > 32.
2. Add the vendor-IE pre-filters, in retail order.
3. Gate the type-7 skip on the live `g_ic+680` value.
4. Constrain RSSI to −128..127 and pass it sign-extended. Confirm the extension in `sta_input`'s
   caller.
5. Fix the smoke test and its expectations: add a rates IE and drop the WMM IE, or expect no libmesh
   call.

## 4. SCAN_MODEL: REJECT

**Over-approximation 1: list order.**
- `scan_add_ssid.isra.0` inserts each entry by RSSI (entry+45, signed), strongest first, keeping
  arrival order among equal RSSIs (+0x16c..0x20e).
- The header comment on `max_scan_ap_num` in `wifi_scan_config_t` also says "sorted by RSSI".
- The harness appends in arrival order. Its `get_cur_ap_record` pop order, and its ties in the
  mesh-key sort, are orders retail cannot produce. My check gives [−80, −40] where retail gives
  [−40, −80].

**Over-approximation 2: the scan config is ignored.** libmesh has one `esp_wifi_scan_start` call
(`mesh_nwk_task_main` +0x708..0x772). It sets these fields:
- channel = the mesh channel (`.LANCHOR72`), or the event's channel;
- `show_hidden` = 1;
- the scan type and passive time;
- in event 43, when a flag is set, an SSID filter (`g_mesh_ext_cfg+12`);
- `max_scan_ap_num` = 0.

Retail applies the SSID and BSSID filters through `scan_parse_beacon` +0x702..0x83c, using
`g_scan+153`, `+116`, `+120`, `+156` and `+162`. The `cnx_sta_scan_cmd` copy is at +0x250..0x268.
The harness fixes channel 6 and filters nothing.

**More over-approximations:**
- **Gates.** The entry inherits every gate in §3 (1).
- **SSID source.** The SSID comes from params+36, which may be the mesh-SSID override; the harness
  uses IE 0.
- **"No RSN/WPA/HT IEs are generated" is not enforced.** `beacon()` accepts such IEs, so authmode and
  the secondary channel can be wrong. `scan_add_ssid_do` sets +44 from the HT operation IE and +46
  from RSN/WPA parsing.
- **Allocation failure is ignored.** `scan_entry` ignores `chain.alloc_fail`. In retail:
  - if the 96-byte entry allocation fails, no entry is added;
  - if the 62-byte allocation fails, the entry is freed;
  - if the 13-byte allocation fails, the entry has no +56.

**Verified correct:**
- the +52/+56 rule (+0x38..0x120), including (params+108 ≠ 0) == (`g_mesh_init_ps_type` ≠ 0);
- the sizes 62 and 13;
- the entry fields: bssid +4, ssid +10 with length +42, primary +43, second +44, rssi +45,
  authmode +46.

Deduplication by `check_bss_queue` is a stated under-approximation: the harness raises on a repeat.

**Required changes**
1. Insert entries by signed RSSI, strongest first, keeping arrival order among equal RSSIs.
2. Take the channel and the SSID/BSSID filters from the config argument of the
   `esp_wifi_scan_start` call that started the scan. Deliver beacons only on that channel, or on any
   valid channel when the config channel is 0.
3. Apply the §3 gates.
4. Take the SSID from params+36.
5. Reject RSN, WPA, HT and privacy-bit frames in the builder, or model them.
6. Honour `alloc_fail`.
7. Keep a `scannum` counter (see §5).

## 5. GETTER_MODELS: REJECT

**Values retail cannot produce:**
1. `esp_wifi_scan_sort_get_cur_ap_record` returns **0** on success. At +0x15a..0x166 it unlocks and
   then runs `li a0,0`. The harness returns 1, and the package's claim "returns the OSI mutex-unlock
   result, pdTRUE = 1" is wrong.
2. `esp_wifi_scan_get_ap_num(NULL)` returns **258** (+0x20..0x24). The harness returns 0.
3. `get_ap_num` returns `scannum` (`scan_get_apnum`: `lhu scannum`; scannum is ieee80211_scan.o's
   `.LANCHOR10`).
   - The internal pop `esp_wifi_scan_get_cur_ap_record` frees the entry but never decrements
     scannum. Only the public pop does (`wifi_get_ap_record_process` +0x7c..0x8a).
   - The harness returns the current list length.
4. `esp_wifi_scan_sort_ap_records` sizes its array by scannum, not by the list. A path where they
   disagree is held (private); see coordinator. The harness returns 0 without changing anything.
5. `esp_wifi_scan_sort_get_cur_ap_info` writes `*out = 0` (+0x44) before both −1 paths. The harness
   leaves `*out` as it was, so libmesh would see a stale value.
6. A new scan start clears the list and scannum (`scan_start_handler` → `clear_bss_queue`). It does
   not touch the sorted array, count or cursor: `.LANCHOR71/72/73` are used only by the three sort
   APIs. `g_scan_start` resets `sorted` and `cursor`, so later sort reads return −1 where retail
   returns the leftover entry.
7. The pop order follows from §4.

**Verified correct:**
- 0x3001 when `wifi_init_completed` is 0, and 0x3002 when `g_ic+489 ≤ 1`, in all getters except
  `sort_ap_records`, which has neither check in retail or in the harness;
- `get_cur_ap_info`: zeroes `*out` first, returns −1 on an empty list, sizes 1:58, 16:62, 8:13,
  9:58+13 and 24:62+13, and handles a NULL out;
- `get_cur_ap_record`: pops the head and fills 92 bytes — bssid 0, ssid 6 (length +42), primary 39,
  second 40 (u32 from a byte), rssi 44, authmode 48 (u32 from a byte); IE copies per selector; frees;
  returns 0;
- `sort_ap_records`: key +52[15], or LE16 +52[60..61] when `g_mesh_topology ≠ 0`; descending, stable
  insertion; 0 when nothing is counted; 257 on allocation failure, keeping the old array;
- `sort_get_cur_ap_record` and `_info`: 258 on a NULL rec or out; advance; free and reset at the end.

**Required changes**
1. Make `sort_get_cur_ap_record` return 0.
2. Return 258 from `get_ap_num` for a NULL argument.
3. Keep `scannum` with the retail increment, reset and decrement points, and use it in `get_ap_num`,
   `sort_ap_records` and the scan-done event.
4. Zero `*out` first in `sort_get_cur_ap_info`.
5. Do not reset the sorted state on scan start.
6. The path where scannum and the list disagree in `sort_ap_records`: held (private); see coordinator. Model that
   path or state its exclusion.
7. Correct the package text for (1).

## 6. Events and scheduling: APPROVE-WITH-CHANGES

**Verified:**
- `ESP_TASKD_EVENT_PRIO = ESP_TASK_PRIO_MAX − 5` (`esp_task.h:48`), with `configMAX_PRIORITIES = 25`
  (`FreeRTOSConfig.h:93`). The default loop task uses it (`default_event_loop.c:102`), so the
  priority is 20.
- The Wi-Fi task priority is 23. In `pp_create_task` +0x12e..0x148 the priority is
  `_task_get_max_priority() − 2`, passed to `_task_create_pinned_to_core` (slot 144).
  `esp_adapter.c:268-271` returns 25.
- Registering the same handler again on the legacy path overwrites the argument in place
  (`esp_event.c:186-193`).
- The scan-done data is {u32 status, u8 number, u8 scan_id} (`scan_done` +0x24a..0x266).
- The scheduler unit tests run, and their negative control (FIFO-only scheduler) is caught.
- The OS-model queue bound is correct: a send to a full queue blocks, or fails at timeout 0.

**Required changes**
1. Set `number` to scannum, and `scan_id` to the per-scan id. In retail that id is
   `esp_wifi_scan_start`'s `.LANCHOR25` counter:
   - 0 for the first scan, then +1 per start, wrapping at 128;
   - `scan_done` can OR in 0x80 on its internal path.

   The harness always uses 0. libmesh reads both values at `mesh_wifi_event_cb` +0x2d2, which is
   logging.
2. Dispatch in retail order: loop-level handlers, then base ANY_ID handlers, then id-specific
   handlers (`esp_event.c:463/484/505`, `722/732/742`). The harness uses registration order. This is
   harmless today, because libmesh registers only ANY_ID handlers. Implement the retail order, or
   assert it.
3. State the under-approximations:
   - dispatch is synchronous, with no default event queue (`CONFIG_ESP_SYSTEM_EVENT_QUEUE_SIZE` = 32),
     no latency and no interleaving;
   - `ESP_ERR_NO_MEM` from register is not modelled;
   - app handlers and ANY_BASE handlers are not modelled.

The brief's STA_STOP/AP_STOP example does not apply: the harness has no stop events yet.

---

## Comparison with the package's claims and "Check:" lines

- **§1 "Check: +0x0..0x6e; +0x0..0x24":** confirmed. The package's "Only libmesh's path is modelled
  (Wi-Fi initialised and started)" is not enforced. The code ignores `wifi_state`.
- **§2:** agrees in full.
- **§3:**
  - The cited offsets are accurate where cited.
  - The package presents the type-7 skip as unconditional. It omits the `g_ic+680` gate (+0x33e) and
    the five pre-filters at +0x252..0x33e.
  - It omits both return-value gates in `sta_recv_mgmt` (+0x284, +0x2b2). Its "+0x41e..0x438" range
    starts after both of them.
  - Its "the walk stops" is actually "parse_beacon returns 1 and the beacon is dropped". This does not
    matter for well-formed frames.
- **§4 "Check: … no beacon with a non-mesh shape produces a +52/+56 copy … and the reverse":** the
  +52/+56 rule itself passes. The package does not consider list order, the scan config or the drop
  gates.
- **§5:** the package's "returns the OSI mutex-unlock result, pdTRUE = 1" is wrong. It returns 0. The
  package's "n = list length" is also wrong: n is scannum.
- **§6:** agrees, apart from `scan_id` and `number`.

## Controls

**The harness tests run.** In a fresh clone (`repo-copy/`, usu-rf-uct @ 4bd0155d) I ran
`cd tools && python3 -m unittest -v test_mesh_chain` with ESP-IDF sourced and `UV_OFFLINE=1`:
- 11 tests ran, 0 were skipped, and all passed.
- pytest is not installed in the IDF venv, so I used unittest, which is the module's own entry
  point.
- The Smoke class needs unicorn. It gets it through `uv run --script` from the offline uv cache, the
  repo's documented runtime path. No network was used.
- The smoke output is in `reviewer/smoke_orig.json`.

**My own check.** `reviewer/check_models.py` runs under
`uv run --offline --with unicorn==2.1.4 --with pyelftools==0.33`.
- It re-derives the classifier order from objdump at run time.
- It checks the other retail facts cited above against the harness functions and a live Chain.
- On the unmodified harness, 4 of 12 checks pass. The 8 failures are the findings in §3–§5
  (`reviewer/baseline.check.txt`).

**Mutants.** Each mutant is a copy of the harness under `mut-N/`. Results are in
`reviewer/mut-N.check.txt`.

| # | Mutation | Harness tests | My check |
|---|----------|---------------|----------|
| 1 | Classifier order: ssid before assoc | pass (not caught) | **caught** |
| 2 | `get_cur_ap_info` size 58 → 57 | pass (not caught) | **caught** |
| 3 | 18:fe:34:07 skip removed | pass (not caught) | **caught** (detail flips to skipped=False/passed=True) |
| 4 | `EVENT_TASK_PRIO` 20 → 19 | **caught** (`test_five_tasks…`: 19 != 20) | not covered |
| 5 | VND a2 mapped from the whole word, not the low byte | pass (not caught) | **caught** |
| 6 | +52 copy may end one byte past the frame (the bound loosened by 1) | pass (not caught) | **caught** |

Conclusion: the harness's own tests guard only the scheduler and the task priorities. None of the
P2 models is under test. Each model needs a targeted test of the kind in `check_models.py`, with a
negative control.

## (B) PROOF wifi_event_id2str +0x6: APPROVE

**Independent check, done before I read the proof:**
- At +0x6 the body has `bltu a5(=68), a0, .L59`.
- `reviewer/refs.py` scanned all 440 members of the 17 pinned archives. It is anchor-aware: it
  matches relocations by symbol name or by any symbol inside the body's section. I tested it on the
  known positive.
- It found exactly one outside reference: `R_RISCV_CALL` at libmesh mesh_parent.o
  `mesh_wifi_event_cb` +0x2bc. The other matches are the body's own jump-table relocations and its
  +0x6 branch.
- +0x2ba is `li a0,1`, and no label or relocation targets +0x2bc.
- The string is absent from the C3 ROM ELFs (rev0, rev3, rev101). In the ESP-IDF tree it appears only
  in the per-target libmesh.a binaries; there is no source reference.
- 1 ≤ 68, so the branch always falls through.

**Comparison with the proof:** the proof reaches the same conclusion. Two small gaps:
- Its ROM argument cites only the linker scripts. The ROM ELF check above closes that gap.
- Its archive search for non-Wi-Fi archives used `nm -A`. That is sufficient here, because any
  cross-object reference must go through the symbol name.

The site goes to `approved-sites.txt`.

## Retail memory safety

I found nothing peer-reachable. One API-sequencing observation is held (private); see coordinator.

## Files
- `reviewer/check_models.py`, `reviewer/refs.py` (copy of the scratchpad script),
  `reviewer/*.check.txt`, `reviewer/smoke_orig.json`.
- `reviewer/*.dis`: disassembly excerpts (parse_beacon, sta_recv_mgmt, scan.o, mesh_parent).
- `approved-sites.txt`, `rejected-sites.txt`.
