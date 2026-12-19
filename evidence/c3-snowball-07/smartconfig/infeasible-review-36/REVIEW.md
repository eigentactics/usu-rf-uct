<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 36: libsmartconfig infeasibility claims (ht40 0xa2, sc_wifi_scan_done 0x244/0x2ae)

Reviewer: independent subagent, 2026-12-19. Author of the proofs: C3 snowball 07 lane (claude/c3-coex).
Archive: `libsmartconfig.a` sha256 `ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf`.
All 17 pinned archives match `analysis/c3-radio-archives.sha256`. ROMs: esp32c3 rev0, rev3 and rev101 from
`esp-rom-elfs/20260528`.

I did the independent analysis first (`reviewer/verdicts-before-proofs.txt`) and only then read
`proofs/.../PROOF-*.md`.

## Verdicts

| Site | Verdict | Notes |
|---|---|---|
| `sc_ht40.o` `ht40_scanning_sync_frame` +0xa2 (`bnez a4` taken) | **APPROVED** | Matches the proof; no premise needed |
| `sc_sniffer.o` `sc_wifi_scan_done` +0x244 (`beqz a5` taken) | **APPROVED WITH AMENDMENTS** | Holds in the public-API domain. Proof §2 and §3 contain false statements. |
| `sc_sniffer.o` `sc_wifi_scan_done` +0x2ae (`beqz a5` taken) | **APPROVED WITH AMENDMENTS** | Same as +0x244 |

## A: ht40_scanning_sync_frame 0xa2

I checked these independently, and they agree with the proof:

- **Tables.** `sc_fixed_offset` is in `sc_esptouch_v2.o` section `.rodata.sc_fixed_offset` (flags `A`, no `W`). Its bytes
  are `24 24 2c 2c 38 38 34 34 38 34`. `sc_sync_frame` is in `sc_broadcast.o` section `.rodata.sc_sync_frame` (flags `A`),
  and its first halfword is 0x0418.
- **No writers.** I scanned every relocation by name and through anchors (`.LANCHOR0` in `sc_broadcast.o` is the
  `sc_sync_frame` section). Every reference is an address load in `sc_is_sync_frame`, this function or
  `sc_ht40_get_qos_auth_group_info`. No other archive references either table, there are no data-relocation escapes,
  and no linker fragment moves the tables to RAM. `anchorrefs.py` agrees.
- **Loop.** s7 takes {1, 0} and s2 takes {3..0}. The test at 0x1cc is `lbu fixed[2*s2] + lhu sync[0] + 2*s7 == a2`.
  That gives the values {1102, 1106, 1094, 1086, 1100, 1104, 1092, 1084}, all distinct. The guard window is
  (164, 1102].
- **Found flag.** a4 is set to 0 at 0x72 and to 1 at 0x1ae, after every match on either arm of 0xa2. No other write to
  a4 reaches 0xa2 first.
- **Exhaustive simulation.** For every length in the window, at most one slot matches per call.

**Control.** `controls/a_values.py` builds three mutants: an exact duplicate, a cross-s7 duplicate
(`fixed[2] = fixed[0] + 2`), and `fixed[6] = fixed[4]`. All three are flagged REACHABLE. The cross-s7 duplicate is the
realistic miss: a check of "the four offsets are distinct" passes it.

**Nits.**
- The proof cites "16 pinned archives". There are 17. `anchorrefs.py` crashes with `FileExistsError` when given both
  `libble_mesh.a` copies because they share a basename. That crash is why the author used 16. It is harmless for this
  site.
- The proof's path `sdk/c3-radio-archives.sha256` should be `analysis/c3-radio-archives.sha256`.

## B: sc_wifi_scan_done 0x244 and 0x2ae

### §1 (CFG): agree

- `.L177` is entered only from 0x13a (`head->next != 0`).
- From 0x13a to the reload at 0x238, the path contains only:
  - byte stores to sScanTime and sScanTimeMax;
  - `_wifi_calloc(92,1)` (OSI +368);
  - a `memcpy` into the fresh node.
- If calloc fails, the function exits through `.L182` before any insert.
- At 0x2a6, `head->next` is node1, stored at 0x240.

### §2 (writers of head+88): disagree as worded; not fatal

"Only stores to head+88 are 0x240/0x2aa" is false. Two other stores write it:

- `sc_init_sniffer_glob`+0x2e: `newhead->next = 0`.
- `sc_add_bss`+0xea: `tail->next = node`. After init, `pAPListTral == head` (`sc_init_sniffer_glob`+0x90), so this
  writes head+88.

`sc_free_sniffer_glob` frees every node, the head included. None of these can run inside the 0x13a–0x2aa window on the
same task: the window calls nothing but calloc and memcpy. Whether they can run concurrently is §3's question.

### §3 (task context): the conclusion holds for public APIs; the stated evidence is wrong

**My method.** I built a graph from every pinned archive: direct calls, address-taken references and data
relocations. I added the indirect edges the proof's tool omits:

- the scan callback (`g_scan`+60);
- the chm lock callback (`g_chm`+28, called by `chm_cancel_op`);
- the chm op callback (`g_chm`+24);
- `pm_offchan_execute_ready_cb` → the deferred handlers.

The reverse closure from `sc_wifi_scan_done` and `sc_free_sniffer_glob` contains 226 functions and 87 roots. I
classified every root and every address-taken entry:

- **IPC/ioctl.** `ieee80211_ioctl` posts with `pp_post(6)` unless `current_task_is_wifi_task()`. In that case it runs
  synchronously on ppTask.
- **Timer tables.** `g_timer_info` and `g_pp_timer_info` entries are dispatched from ppTask. The OSI timer callback
  goes through `ieee80211_timer_process`, which calls `pp_post`. `pp_timer_process` calls the registered post
  callback, which is `ieee80211_timer_process`.
- **TX-done callbacks.** These run through `ppProcTxCallback`, called by ppTask, `lmacTxDone` and the ROM `lmacTxDone`
  slot 732.
- **RX callbacks.**
- **Mesh quick-funcs.** They are called from ppTask code or from ioctl handlers.
- **ROM slots.** Users of `pp_wdev_funcs` and `net80211_funcs` slots in rev0, rev3 and rev101 are ROM copies of
  ppTask functions.
- **Dead roots.** `cnx_sta_pm`, `scan_connect_state` and `wifi_set_phy_2nd_chan_process` have no references anywhere.

Other contexts I checked:

- **ISRs.** `wDev_ProcessFiq` (lib and ROM) and `bb_intr_handl` only post events or reach nothing in the closure.
- **Other libraries.** No `libcoexist` or `libphy` function is in the closure.
- **Application tasks.** The TX path posts: `esp_wifi_internal_tx` → `ieee80211_post_hmac_tx` → `pp_post`.
- **IDF C entry points.** The only IDF C code that calls into the closure is `wpa_deauthenticate` →
  `esp_wifi_deauthenticate_internal`. That function does not use IPC, but its callers run on ppTask:
  - the EAPOL key-frame handlers;
  - `eapol_txcb`.

  The EAP task never reaches it. The PMKSA free callback's deauth is compiled out under `ESP_SUPPLICANT`.

**The exception the proof misses.** `cnx_start_obss_scan` registers `cnx_obss_scan_timeout` directly with
`_timer_setfn`, which becomes `ets_timer_setfn` and then an esp_timer with `ESP_TIMER_TASK` dispatch. That callback
therefore runs on the **esp_timer task, not ppTask**. It then calls this chain with no IPC:

`cnx_obss_scan` → `scan_cancel` → `chm_cancel_op` → (lock callback) `scan_done` → `sc_wifi_scan_done`

The proof says "libnet80211 timer callbacks only pp_post through `ieee80211_timer_process`" and that every backwalk
root is a ppTask registration. Both statements are false. `backwalk.py` itself prints
`cnx_obss_scan_timeout <- addr: cnx_start_obss_scan` from `chm_cancel_op` and from `pm_offchan_execute_ready_cb`. The
proof's catch-all bucket "TX, RX or timer callback registered with libpp/libnet80211" hides it.

This path does not break the verdict because it is gated by `g_ic`+572 bit0. `g_ic` is in `.bss`, and the bit's only
writer is `wifi_ioctl_ht2040_set`. That is reachable only through `esp_wifi_internal_ioctl(WIFI_IOCTL_SET_STA_HT2040_COEX)`,
which is declared in `esp_private/wifi.h`. IDF calls only the GET form. So with public APIs only, the timer is never
armed and the conclusion stands. If `esp_private` `esp_wifi_internal_*` calls are admitted to the domain, the §3 premise
is false. Further detail: held (local); see coordinator.

**Tool caveat.** `backwalk.py` has three gaps:

- It ignores address-taken uses of any function that also has a direct caller. `scan_done`, for example, is the chm
  lock callback.
- It ignores data relocations.
- It models no callback edges.

A ppTask-only conclusion needs these closed by hand, root by root.

**Required amendments before B counts as strong evidence:**

1. In §2, list `sc_init_sniffer_glob`+0x2e and `sc_add_bss`+0xea (tail == head) as writers of head+88. Then argue from
   §3 that neither can run during the window.
2. In §3, name `cnx_obss_scan_timeout` as an esp_timer-task root. State the gate (`g_ic`+572 bit0, settable only
   through the private HT2040 ioctl) and the domain boundary.

**Control.** `controls/planted.s` defines `esp_wifi_planted_set_ps_now`, which calls `pm_offchan_execute_ready_cb`
directly. Assembled into `libplanted.a` and added to the graph, it appears as a new root with no registration
(`controls/reach_planted.txt`). My classification flags it because it is not an IPC handler, a timer-table entry or a
callback. Real counterpart: the same classification step is what surfaced `cnx_obss_scan_timeout`.

## Files

- `reviewer/verdicts-before-proofs.txt`: verdicts written before reading the proofs.
- `reviewer/tools/{graph,reach,path,up,down,fwd,apifwd,slots,romslots,romreach,symoffs,regctx,setfn}.py`: the analysis
  tools.
- `reviewer/reach1.txt`: the closure.
- `reviewer/wdev_slots.txt` and `net80211_slots.txt`: slot maps.
- `reviewer/controls/`: `a_values.py` and its output, `planted.s`, `libplanted.a`, `graph_planted.json`,
  `reach_planted.txt`.
- The esp_timer-task path note: held (local); see coordinator.
- `approved-sites.txt` and `rejected-sites.txt`.
