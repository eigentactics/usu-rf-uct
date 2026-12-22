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
node=372:1008 and vap=372:580. The merged tool ran under PyPy on a build host.

- **Snapshot.** `--max-passes 1` gives a lower bound. The fixpoint needs many passes: a run
  stopped in pass 2 after more than 20 minutes. By then, after one pass, 2,773 functions were still
  dirty, and every count below can only grow.
  - ESC = {node, vap}.
  - 56 escape reasons:
    - store-through-untracked, copy-to-untracked and field-of-escaped;
    - stack escapes;
    - the retaining OS-adapter slots `_queue_send`, `_queue_send_from_isr`, `_timer_setfn`,
      `_event_post` and `_coex_wifi_request`;
    - 39 named externals with no arity entry: libgcc soft-float, `free`, `roundup2`, `hexstr2bin`,
      `esp_crc8`, `ets_*`, the `phy_*`/`rom_*` helpers, and the `printf` family.
  - 3,076 WILD entries.
- **vap+312..315:** at least 2,062 candidate writers, 1,966 of them at an unknown offset.
  - Known-offset direct stores: `wifi_create_softap`+0x44 (`sw s4,312(s0)`) and
    `wifi_create_sta`+0x40 (`sw zero,312(s0)`).
  - Block writes of unknown length from a known vap offset could also cover +312:
    - `memcpy`/`memmove` in `ieee80211_copy_eb_header`, `ieee80211_encap_amsdu`,
      `ieee80211_encap_esfbuf`, `ieee80211_send_setup` and `ieee80211_mlme_connect_bss`;
    - OS-adapter timer calls on embedded timers in `scan_start` and `ieee80211_sta_new_state`.
  - These are possible vap atoms only because the base registers also hold ESC.
- **vap+324..327:** at least 2,060 candidate writers, 1,966 at an unknown offset.
- **node+0..3:** at least 1,971 candidate writers, 1,966 at an unknown offset. Compare the node
  lane's 6,415 at the fixpoint.
- **g_ic+16..19** (anchor-aware, `--gfield`): at least 1,453 candidate writers, 1,383 at an unknown
  offset.
  - Direct stores: `wifi_create_sta`+0x4c (`sw s0,16(s1)`) and +0x120 (`sw zero,16(s1)`), and
    `wifi_destroy_sta`+0x4c (`sw zero,16(s0)`).
  - Known-offset block and OS-adapter writes that could reach +16 because their length is unknown:
    - `memset` at +0 in `wifi_init_process`;
    - `memcpy`/`memset` through `esf_buf` and `cnx_owe_resync_data` interiors;
    - timer calls on `g_ic`'s embedded timers (+588, +700).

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

## Step 1 done: arity and retain table (pt-arity, 2026-12-21)

`ext/ext_table.json` has an entry for each of the 79 named externals the 8 archives call (80
entries). Every entry has its provenance, 61 entries are machine-checked against the bodies a
default build runs, and two entries are conservative. The format, the bindings, the checker rules
and the controls are in `ext/EXT-TABLE.md`. This discharges A-EXT for named externals, per
function. Indirect calls are not covered (see below).

Measurements: the same 8-archive vap/node run as above, `--max-passes 1` snapshots (lower bounds),
PyPy on a build host. The table runs B and C use the new ptsto.py. Run D uses the new ptsto.py
without a table, to separate the fixes from the table.

| run | ESC | escape reasons | named-external reasons | WILD | vap+312 writers (unknown off) | vap+324 | node+0 | g_ic+16 |
|---|---|---|---|---|---|---|---|---|
| A: before (old tool) | {node, vap} | 50 | 31 `extern:*` | 3,260 | 2,930 (2,819) | 2,934 (2,819) | 2,822 (2,817) | 1,124 (1,076) |
| D: new tool, no table, `--indirect-ext ignore` | {node, vap} | 81 | 62 (`extern:` + `extern-content:`) | 3,260 | 2,930 (2,819) | 2,934 (2,819) | 2,822 (2,817) | 1,124 (1,076) |
| B: table, `--indirect-ext ignore` | {node, vap} | 22 | 3 | 3,255 | 2,905 (2,794) | 2,909 (2,794) | 2,797 (2,792) | 1,130 (1,081) |
| C: table, indirect fix (sound default) | {node, vap} | 24 | 3 | 3,316 | 2,946 (2,835) | 2,950 (2,835) | 2,840 (2,835) | 1,187 (1,137) |

- **Named externals.** With the table, all 31 `extern:` escapes of run A disappear. Three named
  reasons remain, all real:
  - `ext-content:esp_mesh_send_event_internal`: esp_event_post copies the event data to the
    handlers (mesh_nwk_*);
  - `ext-xfer-to-untracked:hexstr2bin` at `wifi_softap_set_config`+0x39c;
  - `ext-xfer-to-untracked:sprintf` at `esp_mesh_set_config`+0x364.

  In the last two, the destination buffer is untracked memory, and the source carries ESC.
  The conservative entries (`phy_change_channel`, `ets_backup_dma_copy`) cause no escape in pass 1.
  In pass 2 (run C, stopped), `phy_change_channel` becomes an escape reason
  (`ext-retain-content:phy_change_channel` at `chm_phy_change_channel.constprop.0`+0x26). Replacing
  that conservative entry needs set_chanfreq's call tree checked deeper than ext_check.py's
  MAXDEPTH.
- **Passes beyond the first do not finish.** Each run uses more than 15 GB by pass 2. Two of the
  three pass-3 runs were killed for memory on a shared 60 GB build host, and the third was stopped.
  As before, only the pass-1 snapshots are reported.
- **ESC is unchanged.** vap and node still escape in pass 1, through `store-through-untracked`,
  `copy-to-untracked` and the OS-adapter channels:
  - run B: the first escape of both is `copy-to-untracked` at `ieee80211_ccmp_encrypt`+0xc4, as
    before;
  - run C: vap first escapes at `ieee80211_crypto_encap`+0x72 through `indirect-ext` (the cipher's
    function pointer), and node follows through field-of-escaped.

  Steps 2 and 3 of the plan are therefore still what stands between these lemmas and a proof.
- **The indirect fix is a soundness fix**, and it is the next blocker. Almost every indirect call
  loads its target from memory, so `indirect-ext` fires at hundreds of sites:
  - the cipher ops and the `net80211_funcs`/`pp_wdev_funcs` ROM tables;
  - the RX callbacks into esp_netif, `s_netstack_free`, coex adapter tables.

  Removing it needs slot tables (which routine is in each slot) in the same form as this table.
  That work belongs with step 3 (OS-adapter channels).

Open items that need a ruling are listed in `ext/EXT-TABLE.md`:
- the printf and console contract entries;
- `free` content escape against the OS-adapter `_free` slot, which does not content-escape;
- the checker's A-MASK rule.

Reproduction (extracted members under ignored `local/`):

    ptsto.py --ext-table ext/ext_table.json [--indirect-ext ignore] --osi-arity osi_arity.json \
        --alloc node=372:1008 --alloc vap=372:580 --field vap:312:4 --field vap:324:4 \
        --field node:0:4 --gfield g_ic:16:4 --max-passes 1 <pp net80211 mesh espnow core smartconfig wapi coexist members>
    ext/run.sh

## Step 2 done as far as types go: tracked eb, descriptor and container types (pt-types, 2026-12-21)

`types/README.md` has the measurements. eb, its lldesc and descriptor, and every heap container (allocation
sites, `--auto-alloc`) are tracked, and the two first escapes above are gone as root escapes. Getting there
needed four more precision options (`--exact-ret`, `--fnptr` with `--entry-refs`, `--zero-init`,
`--copy-exact`), and `--fnptr` closes three soundness gaps of the earlier model (unresolved indirect calls,
returns to outside callers, escaped globals). vap, node and every eb sub-object are still in ESC; the
remaining root escapes are listed there by owner. The lemmas stay analysis debt. Two new assumptions need
a ruling: the closed world over ESP-IDF's sources (`--entry-refs`) and A-PROTO (outside callers follow the C
declarations). A-SUB is now applied per listed site (`--asub-sites`); no per-site proof is written, because
no lemma can close while eb is in ESC.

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
