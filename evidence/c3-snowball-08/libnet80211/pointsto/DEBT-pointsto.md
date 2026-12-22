<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Heap points-to lemmas (vap, node, eb/TX descriptor): analysis debt, with measurements

Lanes: claude/n80-pointsto (vap and the shared tool), claude/n80-pt-node, claude/n80-pt-eb;
2026-12-20/21. All three are merged here. The lane documents are `node/README.md` and
`eb/README.md`, and `CHANGES.md` is the tool log.

## Verdict

None of the three lemmas closes, so no PROOF file is written. Every debt site listed by
strength-out, strength-ht and strength-cnx that needs one of them stays analysis debt (ruling
2026-12-20).

The lemmas have the form "every store that can write field F of a live object of type T is one of
{list}". That needs the tracked type to stay out of the escape set ESC: the objects that reach
memory or code the model does not follow. In every full run, vap, node and every eb sub-object are
in ESC from the first pass. After that, any store through a pointer the model loaded from
untracked memory may write any field of those types. The candidate-writer lists in the
measurements below are therefore sound upper bounds, but far too large to support a proof.

What is deliverable is the tool, `ptsto.py`, merged from all three lanes, with its controls. It
is field-sensitive and interior-pointer aware:
- globals are anchor-aware (`canon`);
- the OS-adapter arity and retain/write model applies (`osi_arity.py`);
- SMEAR handles unknown-offset and block-copied contents;
- ROM front ends: `--rom`/`romview.py` and `--rom-elf`/`--rom-bound`;
- `--layout` sub-objects, `--static-obj` arrays, the NULL atom and A-NULL constants.

## Measurements

### vap (this lane)

The full set is the 8 Wi-Fi/coex archives (libnet80211, libpp, libmesh, libespnow,
libsmartconfig, libwapi, libcore, libcoexist), with `--osi-arity`, allocation sites
node=372:1008 and vap=372:580. The merged tool ran under PyPy on vathek.

(The final merged-tool run is in progress; its counts are added in the next commit.)

- **First escapes.**
  - vap first enters ESC at `ieee80211_recycle_cache_eb`+0x14, a store through an untracked base:
    the eb's descriptor chain, `eb->4->4 = eb->16 + 36`.
  - node follows through the escaped-object field closure.
  - Before the eb lane's types were merged, the first escapes were:
    - `wifi_create_softap`+0x6c/+0xb2: a NULL modelled as X (fixed by the NULL atom);
    - `ic_set_interface` and `ic_register_michael_mic_failure_cb`: named externals with no arity
      (in libpp, which resolves when libpp is in the set);
    - `ieee80211_set_hmac_stop`: a stack-unknown slot from an indirect `jr` treated as a jump to
      every label (fixed: jump tables only).
- **Debt sites that need this lemma** (all remain debt):
  - `ieee80211_auth_construct` 0x118 and `ieee80211_mgmt_output` 0x24e (vap+312 re-reads);
  - `ieee80211_ht_attach` 0x172 (vap+324 bit 19);
  - the `g_ic`+16 re-reads of strength-cnx (`ieee80211_max_bandwidth_negotiation_process` ×9,
    `cnx_remove_rc` 0x106, `cnx_do_handoff` 0x398, `cnx_node_leave` 0x1f8).

    `g_ic` is a global, so `--gfield g_ic:16:4` lists its writers anchor-aware. But vap pointers
    stored there come back from ESC, and some writers are at an unknown offset (see results).

### node (claude/n80-pt-node; from node/README.md)

- **Run D** (libnet80211 + libpp, flash, 19 passes): 6,580 unknown-offset write sites for node+0..3,
  4,898 WILD entries, node escapes under 133 reasons.
- **Stage 3, flash only:** ESC = {node, vap}, 6,415 unknown-offset node+0 writers, 4,893 WILD,
  119 escape reasons.
- **With ROM rev3 / rev101:** 8,616 / 8,622 node+0 writers, 1,433 / 1,440 of them in ROM.
- The known-offset writers are exactly the expected five (`cnx_node_alloc`+0x11a/+0xb8,
  `wifi_create_sta`+0xbe, `wifi_create_softap`+0xb2, MAC copies at +4). The positive control
  `cnx_bss_init`+0x50 is reported, at an unknown offset.

### eb / TX descriptor (claude/n80-pt-eb; from eb/README.md)

- The full runs (archives + ROM rev3/rev101, with and without A-EXT) did not converge within that
  lane's time.
- The flash-only run without A-EXT finished pass 1 with ESC holding every eb sub-object and 16,885
  recorded writes.
- The eb lane's lemma statements per debt site, and the writers found by hand, are in
  eb/README.md. None is claimed.
- Assumption rulings (COORDINATOR-NOTES, "2026-12-21 ruling: assumptions allowed in points-to
  lemmas"):
  - A-NULL is allowed (the merged tool uses 0 <= c < 0x1000 only).
  - A-LIVE is allowed only as a named UB window.
  - A-EXT (`--esc-keep-offsets`) and A-SUB are not acceptable as bare premises. Results that use
    them are not evidence.

## Unblock plan (three items) and effort

1. **Arity and retain table for every named external** (≈1–2 days).
   - For each undefined symbol the 8 archives call (ESP-IDF, newlib, libgcc, the ROM): its argument
     count, whether it keeps a pointer argument, and which arguments it writes through.
   - Seed it from `oracle/rv32/calleeargs_live.json` (argument registers per callee, generated from
     the tier-2 diagnostic image) and ESP-IDF headers. Hand-check the retaining ones (callbacks,
     queues, timers, event loop, netif).
   - This also discharges A-EXT, which the ruling requires per function.
2. **Tracked eb/descriptor and libpp container types** (≈2–3 days).
   - Make every structure that holds a vap, node or eb pointer a tracked type, so that a store of a
     vap or node into it is not an escape. These structures are esf_buf and its TX descriptor/LLD,
     libpp's TX queues and `ic_*` interface tables, and the supplicant/mesh contexts.
   - The eb lane's `--layout`/`--static-obj` options are the starting point. A-SUB needs the same
     treatment as A-EXT: a proof per pointer-arithmetic site.
3. **OS-adapter channels** (≈1 day).
   - Model `_queue_send*`/`_queue_recv`, `_timer_setfn`/timer callbacks, `_task_create` and
     `_event_post` as channels: what is sent comes back only at the matching receive, or as the
     callback's argument. Today it goes into ESC.
   - Needs the queue/timer identity (handle provenance) and the receiving task. It is also the
     basis of the "same task" argument the re-read sites need.

After all three, rerun the full set with ROM (rev0/rev3/rev101 front ends). The lemma for a type
is provable only if that type is absent from ESC. Each debt site then needs its own concurrency
argument: the listed writers against the site's read window, using the task-priority ruling.
Expect about one week of focused work, plus one review round per type. With PyPy, a full run takes
about an hour.

## Reproduction

    python3 osi_arity.py $IDF_PATH > osi_arity.json
    pypy3.11 ptsto.py --osi-arity osi_arity.json --alloc node=372:1008 --alloc vap=372:580 \
        --field vap:312:4 --field vap:324:4 --field node:0:4 --gfield g_ic:16:4 \
        --writes-out final.writes.json <extracted members of the 8 archives> > final.out
    controls/run.sh; node/controls/run.sh; bash eb/controls-eb.sh
