<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Domain audit C: pm_coex_recalculate_wifi_time_slice, pm_coex_separate_connectionless_window, pm_coex_tbtt_process, pm_tbtt_process

> **Lemma M withdrawn (2026-12-19, libpp gap audit, `evidence/c3-snowball-08/README.md`).**
> `g_mesh_is_started` is written: `ieee80211_mesh_quick.o` (libnet80211) stores it through its
> section anchor `.LANCHOR4` (`.dram1.2`). `ieee80211_mesh_quick_init` +0x164 stores 1, and
> `ieee80211_mesh_quick_deinit` +0x80 stores 0; both are reached in domain from `esp_mesh_start`.
> The scans behind the lemma resolved symbols only. Every statement below that `g_mesh_is_started`
> is 0, never written, or excluded by lemma M is void. The infeasible sites resting on it are
> withdrawn from `tools/infeasible_sites.json`.

Scope: only sites the edges files show reached both ways. Case indices are from the edges files; I checked them against the generator order (wave31.py:670 and wave42.py:297, 692, 1085). "Proof candidate" means no in-domain input reaches the arm. "New case" means the arm is reachable in domain but no existing in-domain case reaches it.

Facts used throughout (from retail disassembly unless stated otherwise):
- The only libpp writers of g_pm+14 (started) are pm_start (set to 1) and pm_stop (clear). pm_stop's callers are all in net80211/mesh and run in the single "wifi" task (ppTask). pm_tbtt_process also runs there.
- g_pm+542 (0x21e). pm_start clears it. pm_off_channel sets it to 1 at +0x5a, and every path out of pm_off_channel clears it again at +0xcc before returning. No other libpp store exists, and the rev0/3/101 ROMs have no `sb ...,541/542(` store. So outside pm_off_channel it is always 0.
- g_pm+541 (0x21d). pm_coex_go_to_sleep writes the old awaiting_beacon value (+19, 0 or 1) into it; pm_rx_beacon_process clears it.
- pm_dream always ends with pm_set_state(1). In pm_tbtt_process, state is therefore never 2 when pm_coex_tbtt_process is called.
- connectionless_window_time (+424/+428) has three writers: pm_attach (0), pm_update_by_connectionless_status (interval_u16*1000, key_u16*1000, or 0xffff) and pm_coex_separate_connectionless_window +0x9a (the time left in the window, clamped at 0). Its high word is therefore always 0, and its value is at most 65,535,000.
- connectionless_interval_start (+408) and connectionless_window_start (+416) are stores of esp_timer_get_time(), so they are never later than now.
- coex_period_rest (+432/+436) is overall*interval*100 - phase_dur, computed as a u32 with hi = -borrow (pm_coex_schm_process +0xea, pm_coex_recalculate +0x166). Its hi word is 0 or 0xffffffff, never 1.
- wifi_slice_end (+112/+116) is always less than 2^32 us ahead of the now it was computed from: pm_coex_schm_process uses now + u32 phase_dur, pm_coex_customized uses now + 50000, and recalc uses now - mod + u32 product.
- Coordinator fact (also confirmed in libpp: 28 lbu, no stores): g_mesh_is_started is always 0. As a result pm_mesh_set_next_tbtt always returns 0.
- g_pm+468 (tbtt_quick_wake). Its only writer is pm_tbtt_quick_wake_configure, reached only from esp_wifi_tbtt_quick_wake_configure. That function is a global symbol in libnet80211 ieee80211_api.o, but no ESP-IDF header declares it and nothing in ESP-IDF or the 17 archives calls it. Whether it counts as "public API" is a ruling for the coordinator, so arms that need +468 != 0 are marked UNSURE(qw) below.

## pm_coex_recalculate_wifi_time_slice
callers: pm_coex_update_wifi_time_slice_state (pm_coex.o), whose only caller is net80211 scan_op_end +0x310. It passes a0:a1 = esp_timer_get_time() and a2 = `li a2,1` (force = 1, passed through unchanged). ROM table: no. ROM copy: none.
- 0x28: coex_status_get()==0. taken->0x1b8: only case 0, which has force=0 (out of domain); coex 0 itself is in domain, because status can change in another task between scan_op_end +0x264 and this re-read. not-taken->0x2c: case 5 (force=1, ordinary). VERDICT: OUT(taken). Needs a new case: force=1 with coex status 0.
- 0x34: force!=0. taken->0x58: case 5. not-taken->0x36: cases 1-4 and 9-12, all with force=0. The only caller passes 1. VERDICT: OUT(not-taken), proof candidate.
- 0x4c: now_hi < (slice_end+rest)_hi. Both arms (cases 1 and 2-4) are reachable only with force=0. VERDICT: OUT(both), proof candidate.
- 0x50: same, for hi words not equal. Both arms (cases 3/2) need force=0. VERDICT: OUT(both), proof candidate.
- 0x54: now_lo < end_lo. Both arms (cases 2/4) need force=0. VERDICT: OUT(both), proof candidate.
- 0x11c: started (+14)==0. taken->0x120: case 5 (scan with coex while not connected; writer pm_stop). not-taken->0x11e: case 6 (started=1, written by pm_start; scan while connected). VERDICT: IN
- 0x17a: now_hi < deadline_hi. taken->0x186: case 5 (force=1, ordinary fixture). not-taken->0x17e: case 6. VERDICT: IN
- 0x17e: deadline_hi != now_hi. taken->0x1b4: case 8 (now_hi=2, i.e. about 2.4 h uptime). not-taken->0x182: case 6. VERDICT: IN
- 0x182: now_lo >= deadline_lo. taken->0x1b4: case 6. not-taken->0x186: case 7. VERDICT: IN

Summary: 10 sites, 5 IN. OUT: 0x28 taken (new case: force=1, coex status 0). Proof candidates (the caller always passes force=1): 0x34 not-taken; 0x4c, 0x50, 0x54 both arms.

## pm_coex_separate_connectionless_window
callers: pm_coex_schm_process, pm_connectionless_wake_window_timeout_process, pm_update_by_connectionless_status (all in pm.o). The function takes no arguments. ROM table: no. ROM copy: none.
Fixture columns: +424/+428 = window_time (c40/c44), +416/+420 = window_start (c32/c36), +408 = interval_start, +432 = rest. Cases that are out of domain for reasons other than the site in question: 5 and 9 (slice_end 2^32 ahead of now), 10/27/37 (window or interval start later than now), 12/29/30/32 (window hi word not 0), 23 (interval_start hi=1 while now hi=0), 24 (rest hi=1).
- 0x24: coex_status_get()==0. taken->0x1f2: case 0. not-taken->0x28: case 1. VERDICT: IN
- 0x3a: disconnected_state(+289) > 1. taken->0x46: case 2 (289=2, written by pm_disconnected_start). not-taken->0x3e: case 3. VERDICT: IN
- 0x42: started==0. taken->0x1f2: case 31 (289=1, written by pm_disconnected_stop/pm_start; started 0); pm_coex_schm_process calls without a gate. not-taken->0x46: case 3. VERDICT: IN
- 0x58: connectionless_awake(+396)==0. taken->0xa2: case 4. not-taken->0x5a: case 3 (awake set by pm_update_by_connectionless_status +0x13a). VERDICT: IN
- 0x5e: wake_interval(+398)==0. taken->0xa2: case 3. not-taken->0x60: case 8 (set by pm_connectionless_module_set_wake_interval). VERDICT: IN
- 0x92: window_start+window_time-now >= 0. taken->0x9a: case 8. not-taken->0x96: case 16 (call arrives after the window ended; the window-timeout event is still queued, a race). VERDICT: IN
- 0xba: window_time==0. taken->0x13c: case 16 (0 comes from the clamp at 0x96). not-taken->0xbc: case 3. VERDICT: IN
- 0xc0: wake_interval!=0. taken->0x170: case 8. not-taken->0xc2: case 3. VERDICT: IN
- 0x100: now_hi < slice_end_hi. taken->0x10c: only case 5 (slice_end hi=1, now 100: 2^32 us ahead, which no writer can produce). not-taken->0x104: case 3. VERDICT: OUT(taken). New case: near the 32-bit wrap, e.g. now=0x0:ffffff00 with slice_end=0x1:00000100.
- 0x104: hi words not equal (now_hi > slice_hi). taken->0x13c: case 6 (now=0x1_ffffffff with slice_end hi 0, a stale slice). In domain via pm_update_by_connectionless_status or the window timeout when coex resumes after more than 71 min with no pm_coex_schm_process refresh yet. A near-wrap case would remove the doubt. not-taken->0x108: case 3. VERDICT: IN
- 0x108: now_lo >= slice_lo. taken->0x13c: case 4. not-taken->0x10c: case 3. VERDICT: IN
- 0x140: awake==0. taken->0x1f2: case 4. not-taken->0x142: case 16. VERDICT: IN
- 0x170: now_hi < slice_hi (interval path). taken->0x17c: only case 9 (slice 2^32 ahead). not-taken->0x174: case 8. VERDICT: OUT(taken). New near-wrap case, as for 0x100, with +398 != 0.
- 0x174: now_hi != slice_hi. taken->0x20a: only case 30, which has window_time hi=1. not-taken->0x178: case 8. VERDICT: OUT(taken). New case: case 30 with window_time hi = 0.
- 0x178: now_lo >= slice_lo. taken->0x20a: case 13. not-taken->0x17c: case 8. VERDICT: IN
- 0x18c: (slice-now)_hi < window_hi. taken->0x198: cases 12 and 32 only (window hi word 1, or window_start later than now). not-taken->0x190: case 8. The taken arm needs window_time >= 2^32, which no writer produces. VERDICT: OUT(taken), proof candidate.
- 0x190: window_hi != (slice-now)_hi. taken->0x19a: only case 9. not-taken->0x194: case 8. The taken arm needs slice_end >= now+2^32, which no writer produces. VERDICT: OUT(taken), proof candidate.
- 0x194: (slice-now)_lo >= window_lo. taken->0x19a: case 11. not-taken->0x198: case 8. VERDICT: IN
- 0x1ac: awake!=0. taken->0x1c8: case 8. not-taken->0x1ae: case 15. VERDICT: IN
- 0x1cc: wake_interval==0. taken->0x1e0: case 3. not-taken->0x1ce: case 8. VERDICT: IN
- 0x232: interval_start+interval*1000-now < 0. taken->0x236: only case 30 (out, window hi). not-taken->0x23a: case 13. VERDICT: OUT(taken). New case: now past interval_start + interval with the interval timeout still queued, e.g. +398=1, start=100, now=5000, slice ended, window hi 0.
- 0x25a: slice_end+rest-now < 0. taken->0x25e: only case 30. not-taken->0x2bc: case 13. VERDICT: OUT(taken). New case: stale slice_end, with now past slice_end+rest and window hi 0.
- 0x262: (period-now)_hi != (next-now)_hi. taken->0x26a: only case 23. not-taken->0x266: case 13. On this path now >= slice_end, interval_start <= now and rest < 2^32, so both hi words are 0 after the clamps. VERDICT: OUT(taken), proof candidate.
- 0x266: (next-now)_lo < (period-now)_lo. taken->0x2c0: case 15 (rest 50000). not-taken->0x26a: case 13. VERDICT: IN
- 0x282: (2*gap)_hi < window_hi. taken->0x28e: cases 29 and 30 only (window hi 1). not-taken->0x286: case 13. Window hi is always 0. VERDICT: OUT(taken), proof candidate.
- 0x286: window_hi != (2*gap)_hi. taken->0x13c: only case 23. not-taken->0x28a: case 13. gap <= interval*1000 < 2^31, so 2*gap has hi 0. VERDICT: OUT(taken), proof candidate.
- 0x28a: (2*gap)_lo >= window_lo. taken->0x13c: case 13. not-taken->0x28e: case 38 (interval_start == now as pm_update_by_connectionless_status stores it; window_time 1 is a possible leftover from 0x9a). Cases 27 and 37 are out (start later than now). VERDICT: IN
- 0x2bc: (next-now)_hi >= (period-now)_hi. taken->0x262: case 13. not-taken->0x2c0: only case 24 (rest hi 1). (period-now)_hi is always 0. VERDICT: OUT(not-taken), proof candidate.

Summary: 28 sites, 18 IN. New cases needed: 0x100 taken and 0x170 taken (near-wrap slice_end/now), 0x174 taken (case 30 with window hi 0), 0x232 taken and 0x25a taken (late or stale-slice case with window hi 0). Proof candidates (window_time < 2^32, slice_end < now+2^32, rest hi never 1): 0x18c taken, 0x190 taken, 0x262 taken, 0x282 taken, 0x286 taken, 0x2bc not-taken (0x2c0).

## pm_coex_tbtt_process
callers: pm_tbtt_process +0x136 only (a0:a1 = esp_timer_get_time()). ROM table: yes; wdev_funcs_init stores it at pp_wdev_funcs+628. In the three ROMs the only reader of slot 628 in pm code is ROM pm_tbtt_process, which is dead: its only entry is __call_pm_tbtt_process 0x400016a0, commented out in rom.ld, and nothing in ROM calls it. ROM copy: none.
Entry state from pm_tbtt_process: started != 0 (checked at its 0x36; nothing in between clears it, all in the same task), state != 2 (pm_dream sets 1), and +542 == 0.
- 0x40: coex_status_get()==0. taken->0xea: case 1. not-taken->0x42: case 9. VERDICT: IN
- 0x46: on_channel(+15)==0. taken->0xac: case 7 (writer pm_off_channel). not-taken->0x48: case 9. VERDICT: IN
- 0x76: pm_is_sleeping()!=0. taken->0x92: case 8 (stub 1). This needs disconnected_state(+289)==3 while started=1. pm_start forces a nonzero +289 to 1. 2 (the precondition for 3) is written only by pm_stop, pm_disconnected_start (wifi_hw_start) and pm_disconnected_wake (3->2). The last step needed is to show wifi_hw_start cannot run while started=1. not-taken->0x78: case 7. VERDICT: UNSURE(taken), likely a proof candidate. (Also unexplained: second-loop cases 14-18 reach this taken arm although wave42_callbacks gives pm_is_sleeping a default of 0.)
- 0x7c: started==0. taken->0x8a: only case 10 (started=0). not-taken->0x7e: case 9. VERDICT: OUT(taken), proof candidate (the only caller has already checked started).
- 0x82: on_channel==0. taken->0x92: case 7. not-taken->0x84: case 9. VERDICT: IN
- 0x88: +542!=0. taken->0x92: only case 11. not-taken->0x8a: case 9. VERDICT: OUT(taken), proof candidate (+542 is always 0 outside pm_off_channel).
- 0x94: sleep_type(+36)==0. taken->0x9c: case 7. not-taken->0x96: case 12 (writer pm_set_sleep_type via esp_wifi_set_ps). VERDICT: IN
- 0x9a: wake_deferred(+27)==0. taken->0x13a: only case 11, which has +542=1 (out). not-taken->0x9c: case 12 (writers pm_go_to_wake and others). VERDICT: OUT(taken). New case: case 11 with +542=0.
- 0xa0: on_channel==0. taken->0x13a: case 7. not-taken->0xa2: case 9. VERDICT: IN
- 0xf2: pm_is_sleeping()!=0. taken->0x13a: case 0 only. not-taken->0xf4: case 1. VERDICT: UNSURE(taken), same question as 0x76.
- 0xf8: started==0. taken->0x106: cases 3 and 6 (started=0). not-taken->0xfa: case 1. VERDICT: OUT(taken), proof candidate.
- 0xfe: on_channel==0. taken->0x13a: case 4. not-taken->0x100: case 1. VERDICT: IN
- 0x104: +542!=0. taken->0x13a: only case 5. not-taken->0x106: case 1. VERDICT: OUT(taken), proof candidate.
- 0x118: ppCheckTxConnTrafficIdle()==0. taken->0x13a: case 1. not-taken->0x11a: case 2 (the callee returns 0 or 1). VERDICT: IN
- 0x11e: on_channel==0. taken->0x13a: only case 6 (started=0). Once started!=0, 0xfe has already sent on_channel==0 away, so this arm is reachable only with started==0. not-taken->0x120: case 2. VERDICT: OUT(taken), proof candidate.

Summary: 15 sites, 7 IN. New case needed: 0x9a taken (case 11 with +542=0). Proof candidates: 0x7c taken, 0xf8 taken, 0x11e taken (started is always nonzero on entry); 0x88 taken, 0x104 taken (+542 always 0). UNSURE: 0x76 taken and 0xf2 taken (pm_is_sleeping true on entry, which needs disconnected_state 3 while started).

## pm_tbtt_process
callers: pm_on_tbtt, pm_on_tsf_timer, pp_timer_tbtt, pm_beacon_monitor_tbtt_timeout_process. ROM table: yes; wdev_funcs_init stores it at pp_wdev_funcs+632, which live ROM pm_on_tbtt (0x40001684) calls with a0=0. ROM copy: 0x400016a0, commented out in rom.ld. The a0 argument is never read (it is overwritten by the esp_timer_get_time call at 0x1c), so arguments are irrelevant.
- 0x36: started==0. taken->0x6c: case 1. not-taken->0x38: case 0 (a TBTT/TSF event or timer queued before pm_stop and handled after it: a teardown race). VERDICT: IN
- 0x92: pm_enable_beacon_monitor_timer()!=0. taken->0xdc: case 1 (returns 1 when tbtt_index == tbtt_period-1, or the allowed result). not-taken->0x94: case 7. VERDICT: IN
- 0x98: beacon_monitor_enable(+360)!=0. taken->0xc2: case 7. not-taken->0x9a: case 8. Writer pm_beacon_monitor_init, from g_pm_cfg, set by esp_wifi_beacon_monitor_configure (called in wifi_init.c). VERDICT: IN
- 0xa4: coex_status_get()==0. taken->0xdc: case 5. not-taken->0xa6: case 7. VERDICT: IN
- 0xb0: overall_period_get()==1. taken->0xdc: case 8 (max(curr, flexible), and flexible is 1 without COEX_POWER_MANAGEMENT). not-taken->0xb4: case 7. VERDICT: IN
- 0xc6: tbtt_quick_wake(+468)!=0. taken->0x9a: cases 2, 3, 10 (all +468=1). not-taken->0xc8: case 5. VERDICT: UNSURE(qw) on the taken arm.
- 0xda: pm_beacon_monitor_tbtt_allowed()!=0. taken->0x9a: case 5. not-taken->0xdc: case 6. VERDICT: IN
- 0xf6: state(+1)==2. taken->0x10c: case 7. not-taken->0xfa: case 6 (sleeping at TBTT; writer pm_set_state). VERDICT: IN
- 0x10c: previous awaiting_beacon==0. taken->0x190: case 6. not-taken->0x110: case 1 (set at each TBTT, cleared by pm_rx_beacon_process). VERDICT: IN
- 0x114: on_channel!=0. taken->0x122: case 1. not-taken->0x116: case 13 (writer pm_off_channel). VERDICT: IN
- 0x14e: pm_mesh_set_next_tbtt()!=0. taken->0x1a4: only case 2 (stub 1). Because g_mesh_is_started is always 0, the callee always returns 0. not-taken->0x150: case 1. VERDICT: OUT(taken), proof candidate.
- 0x15c: tbtt_quick_wake==0. taken->0x176: case 1. not-taken->0x15e: cases 3, 4, 10 (all +468=1). VERDICT: UNSURE(qw) on the not-taken arm.
- 0x162: on_channel==0, reachable only with +468!=0. taken->0x176: case 10. not-taken->0x164: case 3. VERDICT: UNSURE(qw) on both arms.
- 0x168: probing(+16)!=0, reachable only with +468!=0. taken->0x176: case 3 (writer pm_send_probe_start). not-taken->0x16a: case 4. VERDICT: UNSURE(qw) on both arms.
- 0x182: connectionless_interval_armed(+400)!=0. taken->0x54: only case 4, which has +468=1. not-taken->0x186: case 1. Writer pm_update_by_connectionless_status +0xd0. VERDICT: UNSURE(qw) on the taken arm. A new case is trivial: case 4 with +468=0.
- 0x19a: coex_status_get()==0. taken->0x116: case 11. not-taken->0x19c: case 6. VERDICT: IN
- 0x1a0: +541!=0. taken->0x110: case 6 (+19=0 with +541=1 is exactly what pm_coex_go_to_sleep leaves). not-taken->0x1a2: only case 4 (+468=1). VERDICT: UNSURE(qw) on the not-taken arm. A new case is trivial: case 4 with +468=0.

Summary: 17 sites, 10 IN. Proof candidate: 0x14e taken (g_mesh_is_started is always 0). UNSURE(qw), waiting on a ruling about esp_wifi_tbtt_quick_wake_configure: 0xc6 taken, 0x15c not-taken, 0x162 both, 0x168 both. Also UNSURE(qw) but fixable without the ruling by a case with +468=0: 0x182 taken and 0x1a0 not-taken (case 4 with +468=0).
