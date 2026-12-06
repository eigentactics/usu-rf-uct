<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Lane E: sequence-level differential harness (`seqdiff`)

The per-body verifier (`oracle/rv32/verify.py`) grades **one call of one body**
from a fixed starting arena, with every sibling in the member replaced by a stub. Two
kinds of bug are invisible to it:

- a body that leaves member state wrong for a later call, such as a reset missed in `pm_stop`;
- a body whose behaviour depends on what a real sibling returns or leaves behind, which
  per-body grading always replaces with a stub's return slot.

`seqdiff.py` links a **whole archive member** twice, once from retail and once from all
of its C bodies. It runs the same random sequence of entry-point calls on both, with
state persisting between calls, and compares them after every call.

```sh
# 10,000 sequences of 1..50 calls (TESTQ_JOBS or -j sets the workers)
python3 -B tools/testq.py run --jobs 8 --fetch local/seqdiff-final -- \
  uv run -q --script tools/seqdiff/seqdiff.py pm --sequences 10000 --report local/seqdiff-final/pm.json
# from pm_stop's own (clean) states only; an injected mutant in place of one body
uv run -q --script tools/seqdiff/seqdiff.py pm --initial pm_stop --source pm_stop=/tmp/mutant/pm_stop.c
# replay one reproducer, with a nested-entry diagnosis (the first sibling call whose args differ)
uv run -q --script tools/seqdiff/seqdiff.py pm --replay seq.json   # {"initial": [entry, case], "steps": [[entry, case], ...]}
```

The exit status is 1 when a hard divergence is found. The self-test is
`tools/test_seqdiff.py` (part of the unit gate, about 20 s; it is skipped without uv,
the toolchain or the SDK).

## Design

**Build (`build_pair`).** This reuses the per-body machinery.
1. `verify.build(dir, representative, None)` writes the family's `layout.ld`, `extra.o` and
   `libc.o`. The layout places every one of the member's `.bss`/`.data` sections (for
   pm.o: `g_pm`, `g_pm_cfg`, `beacon_monitor_data.0`, ...) at fixed arena addresses. The C
   resolves the same names through the layout's `PROVIDE`s, so both copies share one
   address map for state.
2. The whole retail member is extracted again (`ar p`), so none of its bodies is removed.
   It gets the family's symbol renames (`Member.prepare`; lmac.o gets
   `offchan_in_progress`→`lmac_offchan_in_progress` and `lmacDebugTxDrop`→`dbg_cnt_lmac_drop`,
   as in `verify.build`).
3. Stubs are kept only for the member's **true externals**: the family's `CALLBACKS`
   minus every symbol the member defines (`stub_asm(externals)`). Siblings are real code
   in both images. Function-pointer tables (osi, beacon-offset, mesh quick funcs) still
   point at the stubs because the fixture writes them.
4. Retail is `member.o` plus the stubs and support objects, linked with `--gc-sections`
   and every global of the member kept. The candidate is every ledger source of the member,
   compiled with the per-body flags (in parallel) and linked against the same stubs, support
   objects and layout. `--source BODY=FILE.c` swaps one body's source.

**Machines.** `SeqMachine` subclasses the family's verifier `Machine`, so the stub hooks, the
`mmio_w` write hook and strict-log decoding of `wifi_log` formats and values are the same
as per-body grading. `C3_STRICT_LOGS=1` is the default here. Its `call(entry, args)` does
not rewrite the arena. Registers, the stack fill, the instruction bound and the
preserved-register check follow `shared.Machine.run`.

**State and inputs.**
- One initial arena is written into both copies. It is the full memory of one per-body
  case (any entry's, or `--initial ENTRY`'s). The family's MMIO fill is done once (`world_fill`).
  A member with `initial_state_from_image = True` then restores only its state ranges
  from each linked ELF, so member `.data`/`.bss` starts at its production image while
  the initial case's external world and argument buffers remain intact.
- Each step picks an entry point and one of that body's existing per-body cases
  (`targets.cases`, generic and searched). It uses that case's arguments.
- Before the call, the step copies only the case's **input ranges** into both copies:
  argument buffers and callback return slots (`Member.input_ranges`). Member globals,
  function tables and lists the member owns persist from earlier calls.

**Comparison after every call.**
- **Return value:** `a0`, unless the catalog types the body `void`.
- **Whole arena:** all 16 KiB, so member globals, `.bss`/`.data`, and the world the member
  writes (frame buffers, descriptors) are all covered. Differences are reported by
  region (`g_pm+0x10`, `ac[]+0x1c`, ...).
- **Member data outside the arena:** compared by symbol, if any exists. For pm.o and
  lmac.o everything is in the arena.
- **Ordered external-call trace:** stub calls with their argument registers, MMIO writes,
  and strict-log formats and values.

Raw values are compared first. Only two values that differ are then compared by
**symbol**: code addresses as `name+off`, rodata as string contents. The two images lay
out code differently, but a constant such as `0x10001` must never be read as a pointer.

**Faults.** A step on which **retail** faults leaves the fixture's domain: an assert hang
(`for (;;)` after `wifi_log`), the instruction bound, or an unmapped access through a
pointer the state does not model. Such a step is **undone on both copies** (snapshot and
restore of the arena, MMIO and outside data) and skipped. Skipped steps are counted per
entry. A candidate fault where retail returns is a divergence.

**Return-only.** A step where only `a0` differs (trace, arena and data equal) is recorded as
`return_only`, and the sequence goes on. It is not a hard divergence, because many void
bodies are typed `uint32_t` so that per-body grading pins their leftover `a0`. It is still
reported, shrunk and investigated. The pm.o finding below came from this class.

**Argument counts.** The family `ARITY` tables default unknown table slots to 2 registers
and miscount some. For example, wave42 records `bof_slot_0`, which is `sample_start(void)`,
with 2 registers, and `osi_slot_236` with 1 of 3. In a sequence, leftover registers come
from *real* siblings, so they differ without meaning. Real arguments could also be missed.
In this process only, seqdiff sets `ARITY` for the `osi_slot_*`/`bof_slot_*` stubs from
the C headers (`net80211/osi_funcs.h`, `pp/beacon_offset.h`) and applies the argued
`Member.arity` corrections. The per-body verifier is untouched.

Two more sources lower or set a stub's count (computed once per build, `arity.json`):
- **Ledger definitions.** A stub that is itself a ledger body gets the register count of
  its C definition (`uint32_t txcal_gain_check(void) {`); naked definitions are skipped.
- **The retail callee's own reads ([`argregs.py`](argregs.py)).** The real callee is found
  in the pinned SDK archives or the ESP32-C3 ROM ELF (`esp-rom-elfs`), and a backward
  liveness pass over its disassembly gives the a0..a7 it can read before writing on some
  path. Direct calls and tail calls recurse; variadic loggers read their fixed parameters
  (`wifi_log` 4); libgcc/newlib routines use their C signatures. The count is used only
  when the analysis is **exact** (no indirect call, unknown callee or recursion beneath
  it), and only to **lower** what the family records. `phyfun_slot_<off>` stubs map to
  the ROM routine and the one `phy_get_romfunc_addr` stores there (`phy/phy_funcs.h`);
  the larger count of the two is used.

Precedence, lowest first: family `ARITY`, ledger definition, retail reads, the osi/bof
headers, `Member.arity`. A missed vararg is possible only where a caller forwards its own
incoming a4..a7 unmoved into the same vararg slot.

**Other fixture rules shared by every family.**
- The stub handlers see the entry being called (`machine.name`), as in per-body grading.
  wave27's `wpa_cb_2` records a stack address except under `ieee80211_auth_construct`.
- Any value inside the stack mapping compares as one class (`&stack`). Two frames are laid
  out differently; wave41's handler already records `SP`.
- Data the C references but does not define is linked into the candidate from the retail
  member (`retail_data.o`, sections without relocations only). Example: the 140 weak
  `coex_schm_*` phase tables of `coexist_scheme.o`.
- Production data sources that are not function-ledger entries use `Member.extra_sources`.
  If the per-body linker script also `PROVIDE`s those globals, list them in
  `Member.extra_symbols`: the stand-ins remain for the retail link, then are removed for
  the candidate so its real `.data`/`.bss` definitions survive section GC.
- Every sequence starts from the machines' initial world: mapped regions, member data
  outside the arena, and stub-handler state kept on the machine (`_w*` attributes, e.g.
  wave48's bump allocator `_w48_bump`). The same set is undone on a skipped step. Without
  this, wave48 (libespnow `manatick.o`) showed 51 false divergences in 150 sequences, and
  their reductions did not reproduce alone. A reduction that does not reproduce is now
  kept unshrunk and marked `unstable_shrink`.
- `Member.world_writes()`: world that init-time code outside the member sets up once, such
  as `g_osi_funcs_p`. It is written into both copies after every step's inputs.
  `Member.persist_ranges` and `Member.initial` keep a world range from the initial case.
- `Member.normalize_trace()`: a member may remove bytes that its retail ABI explicitly
  leaves unspecified. The scan member uses this only for the two trailing padding bytes
  of `wifi_event_sta_scan_done_t`; its status, AP count and scan ID remain compared. The
  station MLME view removes dead registers recorded after the one-argument WPA disconnect
  callback, identified by its byte-sized reason, while retaining the separate
  three-argument EAPOL callback.

- `Member.linked_with`: further members of the same archive linked with this one as one
  unit (`ld -r` of the retail members; the ledger bodies of all of them form the
  candidate, and all their bodies are entries). libespnow.a's `espnow.o` calls its
  `manatick.o` siblings directly, so its API is only stateful with both linked.
- `Member.after_stub(machine, callback, cpu, args)`: runs after the family's stub handler
  (which still records the call; `args` are a0..a7 at entry) to model world one external
  sets and another reads back, such as net80211's ESP-NOW init flag. Its state lives in
  `machine._w*` attributes, so sequence starts and skipped steps undo it. The per-body
  verifier is untouched.
- `Member.sequence_cases(material)`: inputs only sequences use, appended after an entry's
  per-body cases (whose indices keep their meaning) and drawn by grammar items with the
  `[seq]` condition. Use them for arguments that name state an earlier call built (a peer
  MAC that an add put on the list); they must stay in the body's real input domain.

**Auto state (`FamilyMember`).** The new members do not list ranges by hand. The member's
own writable sections (`.bss.*`/`.data.*`/`.dram1.*` of `member.o`, placed by the retail
link map, `-Map=retail.map`) are state, plus `state_ranges` (world the member owns, e.g.
trc's per-station objects). Every other arena byte is a per-call input. Both copies always
receive the same inputs, so this choice decides only what persists. It cannot make a
divergence. The report lists `state_regions` and `input_ranges`.

**Generation and shrinking.**
- Lengths are 1..50.
- Entry points have weights: the member's API and timer or event handlers are drawn 6×.
- Half the sequences use **swarm** testing: they draw from a random subset of 3..16
  entries, so chains of a few related calls occur.
- Half extend a prefix from a small **corpus**: sequences that first made a member-state
  byte zero or nonzero on retail.
- `--grammar F` draws that fraction of the sequences from the member's **lifecycle
  grammar** instead (next section). The corpus does not extend grammar sequences.
- A divergence is shrunk by ddmin over the steps (cut after the first divergent call).
  Case indices are then lowered, then the initial state. Each reduced form must still
  diverge the same way (hard or return-only) at the same entry.

## Lifecycle grammar mode

`Member.grammar` maps a scenario name to `(phases, repeat)`. A phase `(items, lo, hi)` makes
lo..hi calls. Each call draws one item at random and one of that entry's cases at random.
An item is `"entry"`, or `"entry[a0=1]"` to draw only cases with those argument registers,
or `"entry[case=3|6|7]"` to name per-body case indices directly (for argument-less entries such
as `wifi_softap_start`, whose cases differ only in the world they write), or `"entry[seq]"` to
draw only the member's `sequence_cases`.
The scenario repeats 1..repeat times, because a stop followed by a second start is where a
missed reset shows. After each grammar call, with probability `--noise` (default 0.25),
one or two random weighted member calls are mixed in. The grammars list legal orders only.
pm.o's `connect` grammar, for example, is attach, configure, init, start, a running mix,
stop and deattach. None of them encodes a known bug.

```sh
uv run -q --script tools/seqdiff/seqdiff.py pm --initial pm_stop --grammar 1 --sequences 2000
```

**The `beacon_monitor_lost_count` mutant from clean states.** This mutant drops
`g_pm.beacon_monitor_lost_count = 0;` from `pm_stop`. Each campaign below starts from
pm_stop's own states (`--initial pm_stop`):

| Generator | Sequences | Found | Shortest reproducer |
|---|---|---|---|
| random (swarm + corpus) | 5,000 | 0 | n/a |
| random (swarm + corpus) | 2,000 | 0 | n/a |
| grammar (`--grammar 1`) | 2,000 | 22 sequences | 6 calls |
| grammar, self-test seed | 400 | 2 sequences | 6 calls |

The shrunk reproducer is shorter than the hand-written seven-call one. It shows that
`pm_beacon_monitor_init` and `pm_set_state` are not needed:

```json
{"initial": ["pm_stop", 0], "steps": [["pm_attach", 0], ["pm_beacon_monitor_configure", 1],
 ["pm_start", 0], ["pm_active_timeout_process", 0], ["pm_beacon_monitor_timeout_process", 0], ["pm_stop", 0]]}
```

The self-test (`test_lifecycle_grammar_reaches_the_deep_mutant`) runs the 400-sequence
campaign and requires `g_pm+0x184` at `pm_stop` within 7 calls. On the ledger source,
10,000 pure-grammar sequences from pm_stop's clean states give 0 divergences
([`results/round2/pm-grammar-clean-10k.json`](results/round2/pm-grammar-clean-10k.json)).

## Per-body survivors replayed ([`survivors.py`](survivors.py))

The script regenerates each member body's surviving mutants from an
`tools/mutation_sweep.py` report (`--sweeps`, default `local/mutation`). It re-grades
each one with the per-body verifier (strict), and only the mutants accepted today count.
It then runs a seqdiff campaign with that body replaced. The ledger source passes the same
campaigns, so a kill is a real behavioural difference from retail that only a sequence
shows.

**pm.o:** a seeded sample of 48 of 445 listed survivors. All 48 are still accepted per
body, and seqdiff kills 8 of them in 300 sequences each, with reproducers of 1..3 calls
([`results/pm-survivors-48.json`](results/pm-survivors-48.json)). Examples:
- `pm_beacon_monitor_tbtt_start` `5->6@476`: one call from another body's state changes the
  `osi_slot_240` timer period (16899321 vs 16891097).
- `pm_tx_null_data_done_process` `1->0@768`: caught through its caller
  `pm_send_sleep_null_cb`, which per-body grading stubs.
- `pm_coex_tbtt_process` `4u->3u@958`: `g_pm+0x78` after
  `pm_off_channel`, `pm_beacon_monitor_tbtt_timeout_process`.

**libsmartconfig (Lane D):** 50 seeded survivors per member from a fresh strict survey,
300 sequences each. All 150 are still accepted per body.
- `sc_sniffer.o`: 19 of 50 killed ([`results/sc_sniffer-survivors-50.json`](results/sc_sniffer-survivors-50.json)).
  Ten are in `esp_smartconfig_stop_local`, five in `sc_wifi_scan_done`, two in
  `esp_smartconfig_start_local`, one in `sc_listen_next_channel`, and one in
  `smartconfig_get_status`, caught through `esp_esptouch_set_timeout_local`. Most reproduce in
  one or two calls from another body's state. For example, `sc_wifi_scan_done`
  `'&&'->'||'@1652` changes `SnifGlob+0x8/+0xc`, the channel mask.
- `sc_esptouch.o`: 6 of 50 killed ([`results/sc_esptouch-survivors-50.json`](results/sc_esptouch-survivors-50.json)).
  All six are `TOUCH_Find_sync_ht20_end` mutants, caught by `TOUCH_Init_guide_glob`
  followed by their real caller `TOUCH_Find_sync_ht20`. Per-body grading stubs that callee.
- `sc_airkiss.o`: 0 of 50 killed ([`results/sc_airkiss-survivors-50.json`](results/sc_airkiss-survivors-50.json)).
  The sample is dominated by `KISS_Find_channel_direct/_trans` frame-parsing survivors,
  which need specific frame contents rather than call order.

**coexist_core.o:** all 4 listed survivors are now killed per body. The cases were
strengthened after that sweep ran.

## Members covered and sequences run

| Member | Bodies linked | Externals stubbed | Sequences | Calls compared | Skipped steps | Hard divergences | Return-only |
|---|---|---|---|---|---|---|---|
| libpp.a(pm.o), wave42 | 165 (164 entries) | 127 | 10,000 | 286,435 | 1,077 | 0 | 0 (467 before the fix) |
| libpp.a(pm.o), from pm_stop's clean states | 165 | 127 | 5,000 | 149,913 | 622 | 0 | 0 |
| libpp.a(lmac.o), wave39 (TX completion) | 60 (60 entries) | 47 | 10,000 | 229,902 | 55,313 | 0 | 0 |

Round 2 (2026-11-29). Each run has 10,000 sequences, half from the member's grammar
(`--grammar 0.5`), through testq, with the harness rules above. pm and lmac were rerun
under those rules.

| Member | Family | Bodies linked | Externals stubbed | Calls compared | Skipped steps | Entries compared (least calls) | Hard | Return-only |
|---|---|---|---|---|---|---|---|---|
| libpp.a(pm.o) | wave42 | 165 | 127 | 251,679 | 861 | 164/165 (192) | 0 | 0 |
| libpp.a(pm.o), pure grammar from pm_stop | wave42 | 165 | 127 | 224,860 | 429 | 164/165 (90) | 0 | 0 |
| libpp.a(lmac.o) | wave39 | 60 | 47 | 218,264 | 37,951 | 60/60 (250) | 0 | 0 |
| libpp.a(trc.o) | wave31 | 74 | 257 | 285,363 | 25,889 | 74/74 (562) | 0 | 0 |
| libpp.a(rate_control.o), random | wave31 | 7 | 307 | 253,518 | 0 | 7/7 (35,862) | 0 | 0 |
| libpp.a(esf_buf.o) | wave31 | 12 | 298 | 175,734 | 74,621 | 12/12 (2,013) | 0 | 0 |
| libpp.a(hal_mac.o) | wave31 | 57 | 289 | 246,079 | 15,473 | 56/57 (1,652) | 0 | 0 |
| libpp.a(wdev.o) | wave40 | 69 | 67 | 236,037 | 4,817 | 69/69 (179) | 0 | 0 |
| libpp.a(pp.o) | wave41 | 112 | 99 | 262,591 | 12,454 | 111/112 (14) | 0 | 0 |
| libcoexist.a(coexist_scheme.o) | wave45 | 26 | 202 | 262,192 | 1,064 | 26/26 (1,268) | 0 | 0 |
| libcoexist.a(coexist_core.o) | wave45 | 15 | 213 | 285,112 | 2,637 | 15/15 (1,934) | 0 | 0 |
| libphy.a(phy_init.o) | wave44 | 19 | 435 | 203,773 | 17,358 | 18/19 (8,040) | 0 | 0 |
| libphy.a(phy_tx_cal.o) | wave43 | 19 | 307 | 199,830 | 15,811 | 18/19 (6,948) | 0 | 0 |
| libnet80211.a(ieee80211_output.o) | wave27 | 82 | 81 | 183,460 | 48,654 | 68/77 (743) | 0 | 0 |
| libnet80211.a(ieee80211_scan.o) | wave22 | 61 | 58 | 264,272 | 20,678 | 42/42 (385) | 0 | 0 |
| libnet80211.a(ieee80211_sta.o) | wave26 | 42 | 112 | 267,826 | 13,596 | 42/42 (345) | 0 | 0 |
| libnet80211.a(ieee80211_hostap.o) | wave21 | 35 | 122 | 253,072 | 23,325 | 34/34 (220) | 0 | 0 |
| libmesh.a(mesh_schedule.o) | wave50 | 50 | 746 | 277,258 | 2,320 | 45/45 (3,373) | 0 | 0 |
| libnet80211.a(wl_cnx.o) | wave28 | 82 | 127 | 254,015 | 39,670 | 82/82 (258) | 0 | 0 |
| libnet80211.a(ieee80211_hostap.o), canonical SoftAP grammar only | wave21 | 35 | 122 | 28,415 (1,000 seq.) | 246 | 17 grammar entries (754) | 0 | 0 |
| libespnow.a(espnow.o+manatick.o) | wave48 | 51 | 174 | 281,806 | 1,515 | 51/51 (803) | 0 | 0 |
| libespnow.a(espnow.o+manatick.o), pure grammar from mt_deinit | wave48 | 51 | 174 | 267,803 | 825 | 51/51 (492) | 0 | 0 |
| libespnow.a(manatick.o), send and receive enabled | wave48 | 28 | 197 | 279,198 | 3,718 | 28/28 (4,360) | 0 | 0 |
| libsmartconfig.a(sc_sniffer.o) | wave49 | 26 | 236 | 290,328 | 4,822 | 26/26 (1,191) | 0 | 0 |
| libsmartconfig.a(sc_esptouch.o) | wave49 | 12 | 250 | 268,898 | 57,504 | 12/12 (2,568) | 0 | 0 with the `d3c95f97` fix (3 in the smoke without it) |
| libsmartconfig.a(sc_airkiss.o) | wave49 | 13 | 249 | 276,011 | 32,872 | 13/13 (15,763) | 0 | 0 |

The scan row is Lane B's later 2026-11-29 addition. Its 10,000-sequence run used the
same half-grammar campaign; a separate 1,000-sequence pure lifecycle run compared 21,101
calls with no skipped step. While bringing the member up, the mixed campaign found one
apparent mismatch in the two uninitialized padding bytes of `wifi_event_sta_scan_done_t`.
The six initialized bytes already matched, and retail fills the padding from its prior
stack contents, so the member now compares only the event's defined fields. A surviving
`scan_send_probe` mutant (`index + 1` to `index + 2`) proves the harness still has teeth:
strict per-body grading accepts it, but seqdiff kills it at `scan object+0x98` after
`scan_op_start` followed by `scan_send_probe`.

The station row is Lane B's later addition. Its candidate links all 42 function-ledger
bodies plus the production definitions of the member's 11 writable data objects. The
mixed 10,000-sequence run reaches every entry. A separate canonical MLME view persists
the STA VAP, joined BSS, NVS, connection-manager tail, hardware counters, callback tables
and MAC timer world across authentication, association, beacon, comeback and disconnect
cycles. Its 5,000 pure-lifecycle sequences compare 65,931 calls with no skip, hard
divergence or return-only difference. A final 1,000-sequence mixed MLME stress run compares
22,393 calls with 758 expected invalid-state skips and no difference.

Strict per-body grading accepts a semantic `sta_recv_mgmt` mutant that always writes RSSI
samples to ring slot zero (`index & ~1u`). The two-call station sequence catches the stale
sample on its second beacon, while the ledger source passes; these three checks are
permanent self-tests. Replaying all 61 automatic station-member survivors for 400
sequences each found no additional sequence-only kill, so that result is recorded as a
coverage limit rather than evidence that the survivors are equivalent.

The HostAP row is Lane B's broad whole-member view of SoftAP receive, beacon, SA Query,
MAC-list and start/stop state. It links all 35 ledger bodies plus the production definitions
of the member's writable objects, and the mixed campaign compares every one of the 34 fixture
entries. A separate 1,000-sequence pure-grammar run compares 17,920 calls with 1,557 rejected
invalid-state draws and no difference. This is useful member-level stress coverage, but its
skips mean it is not evidence of one canonical end-to-end SoftAP lifecycle. Replaying 80 of
109 automatic HostAP-member survivors for 300 sequences each produced no sequence-only kill;
that is likewise a recorded coverage limit, not an equivalence claim.

The wl_cnx row is the connection manager: all 82 ledger bodies plus `wl_cnx_data.c`,
the production definitions of its 15 writable objects. Two harness facts mattered. The
Wave 28 layout PROVIDEs `g_cnxMgr` and `g_in_blacklist_scanned_again` at fixed addresses, so
the retail link discards member.o's sections and auto_state did not see them; the member
lists both as `state_ranges`, otherwise every step rewrote the connection manager (its four
in-place BSS records, the RC list and the blacklist head) from its case. And the first
smoke diverged in 159 of 300 sequences on a real placement difference: retail defines
`g_sta_connected_flag` in `.dram1.2` (arena+0x85c), the C emitted ordinary `.bss`
(arena+0x3454). The C now carries retail's section; `data_verify.py` grades all 15 objects
(Lane B log). The skips are retail-domain faults, mostly `cnx_auth_done` (14,234),
`cnx_sta_leave`, `cnx_connect_to_bss` and `cnx_sta_connect_cmd`. A separate 1,000-sequence
pure-grammar run compares 24,164 calls with 4,481 skips and no difference.

The canonical SoftAP row (`hostap_softap`) draws only the grammar: callback registration,
one of the successful `wifi_softap_start` cases (named with the `case=` selector, since the
entry takes no arguments), in-domain receive, control and data traffic, beacon and timer
processing, optional SA Query and MAC-list calls, and stop. Its skip rate is 0.9% against
8.7% for the broad member grammar. The remaining skips all follow MAC-list links whose
nodes live in per-case input memory (`clear_mac_queue` +0x1024e under `wifi_softap_stop`,
and `memcmp` under the list helpers); a persistent list-node world is the next fixture step.
Replaying all 109 automatic HostAP survivors for 300 sequences each, in both the broad and
the canonical views, killed none (all 109 still pass strict per-body grading).

Lane D's libwapi rows (2026-11-29, `--grammar 0.5`, 10,000 sequences each through testq;
reports in [`results/wapi/`](results/wapi/)):

| Member (view) | Family | Bodies linked | Externals stubbed | Calls compared | Skipped steps | Entries compared (least calls) | Hard | Return-only |
|---|---|---|---|---|---|---|---|---|
| libwapi.a(wapi.o), `wapi` | wave47 | 24 | 189 | 270,451 | 27,697 | 24/24 (1,415) | 0 | 0 |
| libwapi.a(wapi.o), `wapi_sm` | wave47 | 21 | 192 | 212,434 | 2,148 | 21/21 (2,660) | 0 | 0 |
| libwapi.a(wapi_glue.o), `wapi_glue` | wave47 | 12 | 201 | 281,321 | 0 | 12/12 (2,906) | 0 | 0 |

- **`wapi`** persists `gWapiSm` and the three objects `wapi_sm_init` allocates (wave47's bump
  allocator, arena 0x3800..0x3f80). Its grammars are init, the association callbacks net80211
  makes through the registered table (parse/set IE, BSSID, derive base key, notify assoc),
  receive and TX-done, then deinit; and a reassociation round without deinit. All skips are
  `wapi_sm_rx_pkt` and `wapi_txcb` after deinit: retail dereferences the NULL `gWapiSm`
  (`lw a4,4(s1)` at rx_pkt+0x2c, `lw a5,0(s0)` at txcb+0x3a). net80211 unregisters the
  receive callback in deinit, so that state is outside the domain. wave47's rx_pkt cases
  pass a length of 0..3, so this view never reaches the WAI frame handlers.
- **`wapi_sm`** drives the key negotiation directly: it persists the case's sm object
  (0x2400..0x25e0: state +4, sequence counters +368/+370, BKID, challenges, key slots, the
  fragment reassembly state +408..+427 and the rekey flags) from an initial 3/3 case. Its
  grammars are 1/3, 3/3 and 1/2 rounds with USK rekey, and fragmented frames. Probing 200
  grammar sequences reached 144 unicast key installs, 123 multicast 1/2 announcements, 404
  2/3 sends and 30 rekeys.
- **`wapi_glue`** persists the same sm object and the IE allocations across parse, set-param,
  assoc/AP IE store and free, header and negotiation-complete calls.

Three fixture problems blocked the negotiation before any comparison could reach it. None was
a divergence:
1. **`wpa_crypto_funcs.hmac_sha256_vector`** is the arena fill (0xdefe64c1 at 0x2a08), so the
   real `wapi_mk_mic`/`wapi_check_mic` jumped to garbage (`lw t1,8(a5)` at check_mic+0x40).
   esp_wifi_init always installs this table. It is now a world write pointing at the
   unused `wapi_fp_124` stub in all three views.
2. **ADDID and MIC are decided by memory that nothing writes.** The ops[2] address stub never
   writes the peer address, so the real `wapi_check_addid` compared uninitialized stack (692
   "Invalid ADDID" rejects in 200 sequences, and no 1/3 or 3/3 frame got past it). The
   HMAC stub writes no digest. `Member.keep_stubbed` was declared, but `build_pair` did not
   implement it. It now does (`unstub_member_bodies`): the retail body is made undefined and
   its `.text` is dropped, the ledger source is left out, and the body is neither an entry
   nor a survivor target. `wapi_sm` stubs `wapi_check_mic`, `wapi_check_addid` and
   `key_derivation_hmac_sha256`. The last one's 16-byte tail copies an uninitialized
   stack digest into the sm. Their verdicts come from the case's return slots, as in
   per-body grading.
3. **Arity of those stubs.** wave47 records 2 registers for both checks (its default).
   Retail `wapi_check_mic` reads a0..a5 (`mv s0,a5` at +6) and `wapi_check_addid` a0..a2
   (`mv s2,a2` at +0x14). `WapiSM.arity` records 6 and 3. `argregs.py` cannot see these
   local symbols.

Wave47's `wapi_sm_check_header` cases all fail at "Wrong WAPI Version", so `wapi_glue` never
reaches the receive-sequence checks. That gap is in the per-body cases.

Every log format of wapi.o and wapi_glue.o matches retail `.rodata`, and strict decoding
compared the values on every reached call. **Per-body survivors** (`survivors.py --limit 50`,
fresh strict sweeps of all 36 bodies): every replayed mutant is still accepted per body.
Seqdiff kills 4/50 in `wapi`, 3/50 in `wapi_sm` and 5/50 in `wapi_glue`:
- `wapi_process_packet_type` `10->9@743` tests `packet[9]` for the stale-fragment reset and
  is caught after a whole frame followed by a first fragment. This is the self-test
  `WapiFragmentState`.
- The glue kills are all `wapi_selector_to_bitfield` mutants, caught through the real
  `wapi_sm_parse_wapi_ie`, which per-body grading stubs.
- In wapi.o, the kills are in `wapi_sm_init` (allocations+0xec), `wapi_txcb` (two),
  `wapi_derive_base_key`, `wapi_unicast_1_3` and `wapi_sm_rx_pkt` (a missing deauth).

The three libsmartconfig rows are Lane D's (2026-11-29). Each member links every ledger
body plus libgcc (`sc_listen_next_channel`'s 64-bit channel mask calls `__lshrdi3`, as in
`verify.build`), and keeps wave49's bump-allocator area (0x3900..0x3d80, where the
decoder globs are allocated) as state. The grammars are a SmartConfig session
(configure, `esp_smartconfig_start_local`, scan done, the channel timer, restart and
status queries, `esp_smartconfig_stop_local`), the ESP-Touch v1 decoder (guide glob,
frames, lock and decode glob, restart flag, free) and the AirKiss decoder (guide glob,
direct/trans globs, channel search and sequence frames, free). The ESP-Touch and AirKiss
skip rates (21% and 12%) are retail faults on decoder pointers that a drawn case leaves
at its own buffers or that a prior `*_Free_*` cleared; every entry still made at least
2,568 compared calls. The smoke found divergence 7 below. Reports:
[`results/sc_sniffer-10k.json`](results/sc_sniffer-10k.json),
[`results/sc_esptouch-10k.json`](results/sc_esptouch-10k.json),
[`results/sc_airkiss-10k.json`](results/sc_airkiss-10k.json).

The tracked reports for the preceding round-2 rows are under
[`results/round2/`](results/round2/); the scan command and ignored report path are recorded
in the Lane B log. Entries never compared, where
retail faulted on every draw, are fixture work for the owning lane:
- `phy_init.o` `rf_cal_data_backup`: the real `phy_rfcal_data_sub` writes past the case's
  buffer.
- `phy_tx_cal.o` `txdc_cal_init`: unmapped write.
- `pp.o` `ppCalTxAMPDULength`: unmapped write.
- `pm.o` `pm_beacon_misc_process`: unmapped read.
- `hal_mac.o` `hal_mac_tx_set_ppdu`: unmapped read at its first load.
- `ieee80211_output.o`: the nine `*_construct`, `*_alloc_*` and `send_probe*` bodies. The
  real `ieee80211_vnd_ie_size.part.0` reads g_ic's vendor-IE pointers, which those cases
  leave unset.

esf_buf's skip rate (30%) is the same kind of problem. `esf_buf_setup` and `esf_buf_setdown`
walk `g_eb_list_desc`, which only their own cases initialise.

Reports are in [`results/`](results/): `pm-10k.json`, `pm-5k-clean-initial.json`,
`lmac-10k.json`, plus the runs before the fixes (`pm-10k-before-fix.json`,
`lmac-300-before-arity.json`). Every entry point of both members was called; the per-entry
call and skip counts are in each report. The runs went through testq on $RIG_HOST and
$BUILD_HOST_2; each 10k run takes 15..60 s on 8 workers.

The lmac.o skip rate is high (19%). The TX-completion handlers chase `eb`/descriptor/next
pointers, and a case's input buffers do not always agree with the instance array that
`lmacInit` and the earlier calls left behind. Retail then reads unmapped memory, and the
step is undone. Most skips fall on `lmacRetryTxFrame` (7,620), `lmacProcessTxopQComplete`
(6,382) and `lmacSetTxFrame` (5,884). Every lmac entry still made at least 372 compared
calls (`lmacDiscardFrameExchangeSequence`). The TX-completion entries made the most:
`lmacTxDone` 10,559, `lmacProcessTxComplete` 11,437, `lmacPostTxComplete` 10,791 and
`lmacProcessTxSuccess` 6,827. In pm.o the least-called entry made 246 compared calls
(`pm_handle_tbtt_interval`, whose cases often hit its assert hang).

### Lane D: libmesh members (2026-11-29)

`mesh_route`, `mesh_core` (mesh.o) and `mesh_parent` (members.py, the contiguous lane D
block; `mesh_schedule` is the coordinator's). Each 10,000-sequence run is half lifecycle
grammar (`--grammar 0.5`), through testq. (mesh_core's first three testq attempts died on
ssh drops, fixed in testq `cb3b6ce6`; a local run gave the same counts.)

| Member | Family | Bodies linked | Externals stubbed | Calls compared | Skipped steps | Entries compared (least calls) | Hard | Return-only |
|---|---|---|---|---|---|---|---|---|
| libmesh.a(mesh_route.o) | wave50 | 37 | 759 | 251,417 | 12,418 | 37/37 (1,758) | 0 | 0 |
| libmesh.a(mesh.o) | wave50 | 103 | 693 | 300,356 | 1,224 | 103/103 (908) | 0 | 0 |
| libmesh.a(mesh_parent.o) | wave51 | 150 | 646 | 267,406 | 1,837 | 150/150 (622) | 0 | 0 |

Grammars: mesh_route `table` (route_init, table operations, route_deinit) and `announce`
(route_init, table updates, announcement packing and the rt_change timer, route_deinit);
mesh_core `config` (init, setters/getters, start, a running mix, stop, deinit) and `groups`;
mesh_parent `children`, `parent`, `vote` and `timers`, each between conn_init and conn_deinit.
Reports: [`results/mesh_route-10k.json`](results/mesh_route-10k.json),
[`results/mesh_core-10k.json`](results/mesh_core-10k.json),
[`results/mesh_parent-10k.json`](results/mesh_parent-10k.json).

The 300-sequence smokes found three C divergences, all fixed toward retail with a per-body
case that fails on the old C (small-radio-log.md has the receipts):
- `esp_mesh_insert_group_addr` logged `"%s %s %u null args"` with four values, where retail's
  format is `"%s %u null args"`: the line number went to a `%s`. One call.
- `mesh_nwk_task_deinit` returned `esp_mesh_free_mbox`'s result when there is no task;
  retail returns the NULL it loads from `mesh_nwk_task`. Two `esp_mesh_nwk_task_deinit`
  calls; per-body grading missed it because no generic case has a NULL task with a
  nonzero free_mbox return (new case: `mesh_cases/mesh_nwk_task_deinit.json`).
- `mesh_vote_root_candidate`'s vote log had `%0.02f` where retail has `%.02f` (strict
  per-body already failed it; the sequences reached that log too rarely to show it).

Harness rules added for these members (class `MeshMember`), each from a smoke divergence:
1. **Ledger arity off.** wave50/51 record each stub's retail live-in registers
   (`mesh_live_args.json`). The ledger count replaced them with the C definition's parameter
   list, which keeps unused ABI-shape parameters: `esp_mesh_push_to_tx_queue(item,
   wait_arg, unused2, unused3)` and `esp_mesh_forward_packet(packet, arg1, arg2, arg3)`.
   Their retail bodies read only a0,a1 and a0 (every other argument register is written before
   any read or call; the only indirect calls are osi `_log_timestamp`, `_log_write` with set
   arguments, `_queue_msg_waiting` and `_queue_send_to_back` with a0..a2 set). mesh.o then
   showed a3 = 7 vs 0 after `mesh_send_stop_vote`, 0 vs 64 after `mesh_waive_root`.
2. **Image rodata class.** The family handlers class values in [0x10000, 0x20000) as
   `RODATA`. mesh_parent.o's whole-member `.rodata` ends at 0x21c88, so the same task-name
   pointer was `RODATA` in the C image and 0x205f0 in retail (`osi_slot_148` from
   `esp_mesh_nwk_task_init`). Values up to the stub block (0x2b000) get the same class.
3. **Allocations persist.** The bump region the fixture's malloc stubs hand out
   (arena+0x3900..0x3d80) is member state, as in Manatick, so objects linked into member
   state are not rewritten by the next case.
4. **libgcc** for mesh_parent.o (`__ctzsi2`, `__popcountsi2`), as `verify.build()` links it.

Skips: 8,998 of mesh_route's are `esp_mesh_delete_sub_children` after an
`esp_mesh_route_init` case whose `mesh_malloc` returned NULL (cases 0, 4, 8): retail then
`memset`s through a NULL table entry. That is retail's out-of-memory behaviour, outside the
domain a started mesh reaches, so the step is undone. mesh_parent's skips (1,837, 0.7%) are
retail unmapped reads, mostly in `mesh_select_parent` (589) and `mesh_check_last_rcandidate`
(340); they are not triaged further.

Per-body survivors replayed (`survivors.py NAME --limit 50`, sweeps from the frozen strict
survey `6d382094`): mesh_core 10 of 50 killed, every one still accepted by strict per-body
grading ([`results/mesh_core-survivors-50.json`](results/mesh_core-survivors-50.json)).
Example: `esp_mesh_get_id` `6->5@89` (a 6-byte mesh ID copy shortened to 5) is killed by
`esp_mesh_init`, `esp_mesh_set_config`, `esp_mesh_get_id` at the caller's ID buffer, and
`esp_mesh_set_non_mesh_connections` `189->188@77` by `esp_mesh_set_ap_connections` first.
mesh_route 1 of 50 (`esp_mesh_monitor_nonassociated_children` `negate-if@1383`, through its
real caller after `esp_mesh_route_init`, `esp_mesh_refresh_routing_table`) and mesh_parent 3 of
50 (`esp_mesh_set_beacon_interval` `300->301@58` through its caller `mesh_parent_select_done`;
`esp_mesh_insert_child` `negate-if@1756`; `mesh_nwk_manual_networking` `4->3@3519` after
`mesh_update_current_parent`): [`results/mesh_route-survivors-50.json`](results/mesh_route-survivors-50.json),
[`results/mesh_parent-survivors-50.json`](results/mesh_parent-survivors-50.json). The mesh_core
replay ran before the allocation-region rule; the ledger source passes either way.

## Divergences found

### 1. pm.o: `pm_enable_active_timer` leaves a different `a0`. Real, fixed toward retail.

Minimal reproducer (467 return-only hits in 10k sequences, all with the same root):

```json
{"initial": ["hal_clear_sta_tsf_active_state", 13], "steps": [["pm_send_probe_stop", 0]]}
```

`pm_send_probe_stop` returned `0x402000` (`&g_pm`) on retail and `0xae752f66` on the C.
The nested diagnosis puts the first difference at `pm_wake_done`'s incoming `a0`, which is
the value `pm_enable_active_timer` returned. Retail `pm_enable_active_timer` executes
`lui a0, %hi(g_pm)` (+0x36) before the mesh power-save test. When mesh is started, the
node is not root and `g_mesh_init_ps_type != 0`, it returns with `a0 = &g_pm`. The C was
`void` and left the disarm call's `a0`.

The catalog typed the body `void`, so per-body grading never compared `a0`. But its
callers pass that `a0` on: `pm_active_timeout_process` and `pm_tx_data_done_process`
declare it `uint32_t` and tail-return it, and `pm_send_probe_stop`, `pm_on_channel`,
`pm_rx_data_process`, `pm_process_tim` and `pm_on_data_tx_done` return it through
`pm_wake_done`. Per-body grading of each caller stubs `pm_enable_active_timer`, so none of
them could see it.

- **Fix:** `targets/esp32c3/baseline/main/rate_helpers/pm_enable_active_timer.c` now returns `uint32_t`.
  It returns the disarm result for `WIFI_PS_NONE`, `&g_pm` on the mesh return, and the arm
  result otherwise.
- **Fail-then-pass:** `oracle/rv32/catalog.py` now types
  `pm_enable_active_timer` `uint32_t`, so the per-body verifier compares its return.
  - Old C: behavior failure on case 4, the mesh case (return `0x402000` expected,
    `0xae752f66` observed), normal and strict
    ([`results/pm_enable_active_timer-per-body-before.json`](results/pm_enable_active_timer-per-body-before.json)).
  - New C: accepted, 5 cases, 4/4 branches both ways, normal and strict
    ([`results/pm_enable_active_timer-per-body-after.json`](results/pm_enable_active_timer-per-body-after.json)).
- **Sequence level:** 2,000 and then 10,000 sequences after the fix show 0 return-only.

### 2. lmac.o: `hal_mac_tx_config_timeout`'s third register. Harness false positive.

```json
{"initial": ["GetAccess", 0], "steps": [["lmacInit", 0], ["lmacSetTxFrame", 7]]}
```

On the mesh path, `lmacSetTxFrame` passes whatever its real callees
(`lmacRequestTxopQueue`, ...) left in `a2` to `hal_mac_tx_config_timeout`. Retail left 0;
the C left 40. wave39 `ARITY` records 3 registers. Retail `hal_mac.o`
`hal_mac_tx_config_timeout` reads only `a0` and `a1`
(`lbu a4,4(a0) ... slli a1,a1,0x14 ... li a0,0; ret`), so this is a leftover register, not
an argument. `LMAC.arity` records 2, with that reason. After the correction, 10,000
sequences show 0 divergences.

### 3. Header arity. Harness false positives, removed by design.

Before the header arity, pm.o showed trace differences in `bof_slot_0` (`sample_start(void)`)
and `osi_slot_452` (`_coex_schm_process_restart(void)`) "arguments". These came from
`pm_scale_listen_interval`, `pm_on_probe_resp_rx`, `pm_tbtt_process`, `pm_on_tbtt` and
`pm_coex_tbtt_process`. All were leftover registers of zero-argument calls.

### 4. Round 2: no C divergences; seven harness and fixture artefacts, fixed with evidence

The ledger sources of the 11 new members (and pm, lmac again) show no hard or return-only
divergence in 10,000 sequences each. Every divergence seen while adding them was the
harness or the fixture:

1. **pp.o, `cb_net80211_tx` (`g_net80211_tx_func`) records 4 registers.** Retail calls it
   with nothing set. `pp_process_hmac_waiting_txq` tail-calls it after
   `config_is_cache_tx_buf_enabled` (`lw a5,1664(a5); jr a5`), and ppTask calls it at
   +0x14c (`jalr a5`). The callee it registers, `ieee80211_output_pending_eb`, takes no
   arguments. `PP.arity = {"cb_net80211_tx": 0}`.
2. **phy_init.o, stubs called with leftovers.** Examples: `bb_init` → `txcal_gain_check`,
   `set_pbus_mem` with `rf_cal_level_check`'s a1; `register_chipv7_phy` →
   `phy_get_rf_cal_version`, `phyfun_slot_172/180/292/508`. All are `(void)` in their
   ledger definitions and in their retail bodies (`argregs.py`: 0 registers, exact).
   Fixed by the ledger and retail arity sources. That took phy_init from 319/500 divergent
   sequences to 0.
   *Correction (2026-11-29, lane D):* `argregs.py` then ended a body at its first local
   label (`0000006c <.L748>:`, printed for objects that keep `.L` symbols), so "exact" could
   mean "first basic block only". `set_pbus_mem` is inexact once its whole body is read (an
   indirect call); its 0 comes from the ledger definition alone. Of 973 non-table stubs of
   the families above, 14 exact counts rise (`wr_rf_freq_mem` 1→2, `coex_hw_timer_set` 2→5,
   `start_tx_tone` 5→6, ...) and 105 become inexact, so earlier runs could have dropped
   real arguments of those stubs: [`results/argregs-label-fix.json`](results/argregs-label-fix.json).
3. **wave27 handlers branch on the graded body.** `wpa_cb_2` records a stack address
   (`ieee80211_auth_construct`'s local, 0x8030b0 vs 0x8030c0) unless the body is
   `ieee80211_auth_construct`. The machine now carries the entry's name.
4. **wdev.o, `hal_crypto_set_key_entry`'s a3 is a stack address** (0x8018d4 vs 0x8018e4,
   two frame layouts). Stack values now compare as one class.
5. **coexist_scheme.o did not link.** The C references 140 weak `coex_schm_*` tables that
   only retail defines. The candidate now links those retail sections (`retail_data.o`).
6. **rate_control.o, `RC_GetCtsTime` faulted on every draw** (36,536 skips). The real
   `RC_GetDuration` reads `our_controls_ptr` (`lw a5,1056(a5)` at +0xe), which per-body
   cases leave 0 because they stub it. The pointer and its 64-entry table now persist from
   `RC_GetDuration`'s case. Result: 0 skips, all 7 entries compared.
7. **ieee80211_output.o, the TX path faulted on every draw.** The real
   `ieee80211_output_do` reads `g_osi_funcs_p` (+0x76: `lw a5,-1984(s4)`, then
   `lw a5,84(a5)`). The family's `osi_base` is now a world write. `esp_wifi_internal_tx`,
   `esp_wifi_internal_tx_by_ref`, `esp_wifi_mesh_tx` and `ieee80211_output` are now
   compared.

Teeth on the new members: deleting `coex_env.status = 0;` (coex_core_disable),
`g_per_conn_trc[i] = NULL;` (trc_deinit) or `pp_wdev_funcs = NULL;` (wdev_funcs_deinit)
is caught in 220..542 of 1,000 sequences. Each is shrunk to one call (per-body grading
catches these too). The per-body survivors section above has mutants that only a
sequence catches.

### 5. libmesh.a(mesh_schedule.o) (lane D): two C log-format bugs, two arity artefacts

The member links all 50 ledger bodies and calls 45 entries; the five task loops wait on
their mailboxes forever and are excluded. Its `start_stop` grammar follows `esp_mesh_start`
and `esp_mesh_stop` in mesh.o: `esp_mesh_send_block_init`, `esp_mesh_tx_task_init`, 1..12
TX/XON calls, `esp_mesh_send_block_deinit`, `esp_mesh_tx_task_deinit`, up to three times.
The first 300-sequence smoke had 65 divergent sequences
([`results/mesh_schedule-300-before-fix.json`](results/mesh_schedule-300-before-fix.json)):

1. **Lane D bug D-1, real.** `esp_mesh_txupQ_pending`'s two `[XON]not increase` warnings
   had a space before `[XON]`; retail `.rodata.esp_mesh_txupQ_pending.str1.4` has none.
   Seen through the callers `mesh_xon_flush_packets` and `esp_mesh_force_txupQ_pending`.
2. **Lane D bug D-2, real.** `mesh_xon_process_expired`'s null-argument log passed `""` as
   its format; retail passes `"I (%d) %s: %s %u null args\n"`.
   Neither bug was missed by strict per-body grading: it already failed both bodies
   (cases 12/25 and 17), and the ledger recorded `strict_logs: false` without triage.
3. **`esp_mesh_delivery_toDS`/`esp_mesh_delivery_toSelf` arity, artefact.**
   `mesh_xon_deliver_packet`'s calls recorded leftover a3 values (`RODATA` vs 32,
   331660857 vs 32). Both retail bodies read only a0: backward liveness with each indirect
   call resolved by its osi slot (+0x78, +0xa0, +0x14c, +0x154) gives exactly `{a0}`.
   `MeshSchedule.arity` records 1 for both
   ([`results/mesh_schedule-300-before-arity.json`](results/mesh_schedule-300-before-arity.json)
   is the run with only toDS corrected).

After these, 10,000 sequences (5,029 from the grammar) show no hard or return-only
divergence ([`results/mesh_schedule-10k.json`](results/mesh_schedule-10k.json)). The
2,320 skipped steps are retail faults on pointers outside the real domain, which only a
real sibling dereferences. No class is missing world:
- `mesh_ps_tx` (1,961): the generic cases pass a5 = 2. The real caller passes its own result
  byte. Per-body grading stubs `esp_mesh_forward_check_active`, so it never reaches the
  store, but the real sibling does. Six domain cases (a5 a mapped byte) now sit in its
  wave50 block, so the entry is compared on its full path (3,373 calls).
- `mesh_xon_process_disconnected` (302): searched cases 14 and 23 set the context's packet
  pointer to 0x3f/0x40. The real `esp_mesh_discard_context` loads through it (+0xf8, and
  `memcmp` called at +0xc2); the stub never did.
- `esp_mesh_send_block_event` (36): a log path loads `event->ctx->flags` (`lw a5,40(a5)`,
  +0x170) through a case-made ctx word.
- `esp_mesh_get_tx_pending` (21): the catalog types it `void`, but it forwards a0 as
  `mesh_tx_pending_t *` (ESP-IDF `esp_mesh_get_tx_pending(mesh_tx_pending_t *)`). Once the
  sequence has created the TX mailboxes, `mesh_get_tx_pending` stores to that garbage a0
  (+0x18e). Retyping the catalog entry is open fixture work.

Survivor replay (`survivors.py mesh_schedule --sweeps local/mutation --limit 50`, fresh sweeps
of all 50 bodies): 2,481 strict survivors listed, 50 sampled, all still accepted per body,
1 killed by sequences ([`results/mesh_schedule-survivors-50.json`](results/mesh_schedule-survivors-50.json)).
`esp_mesh_tx_task_init` `1->2@563` diverges at `mesh_self_xonseq+0x4` after
`esp_mesh_force_txupQ_pending` then `esp_mesh_tx_task_init`; the per-body cases never start
from a nonzero `mesh_self_xonseq`.

Strict per-body grading had already rejected `esp_mesh_txupQ_pending` and
`mesh_xon_process_expired`, so the frozen survey counted all of their mutants as killed
(33/33, 88/88). The real figures after D-1/D-2 are 28/33 and 65/88. Over the 50 bodies the
strict sweep kills 2,674 of 5,223 (51.2%, from 51.3%); `mesh_ps_tx` rises from 18 to 43 of 78.
### 6. Lane D, libespnow (2026-11-29): no C divergences; four fixture gaps closed

`espnow` links `espnow.o` with `manatick.o` (`linked_with`): all 51 ledger bodies, with
the esp_now_* API calling its real mt_* siblings under `g_espnow_lock`. `manatick` now
also calls `mt_send`, `mt_send_cb` and `mt_recv_cb`, which it used to exclude. Neither the
300-sequence smokes nor the 10,000-sequence runs above showed a hard or return-only
divergence, so there was no C bug to fix. No stub showed leftover argument registers
either, so no `Member.arity` was needed. The first smokes passed, but a depth probe
(retail return values and nested bodies per entry) showed that most of the API never got
past its early checks. The fixture gaps behind that, all "missing world", are closed:

1. **The init flag was a constant.** Every API body reads `ieee80211_espnow_get_init_flag`,
   and esp_now_init/esp_now_deinit write it through `_set_init_flag`. As a stub it returned
   each case's constant return slot, so `esp_now_init` rarely ran `mt_init`, and after a
   successful init, later calls still returned `ESP_ERR_ESPNOW_NOT_INIT` (0x3065).
   `EspNow.after_stub` now models the flag, starting cleared. The first version read `a0`
   after the family handler had already replaced it with the return slot (the flag stayed
   0), so `after_stub` now receives the registers from when the stub was entered.
2. **The bump allocator wrapped over live peers.** wave48's `_wifi_malloc` handler
   allocates from a 1 KiB window and wraps around. In a long sequence, the temporary
   peer that `esp_now_send`/`_get_peer` allocate then overwrote listed nodes. Both images
   were overwritten alike, so nothing diverged, but the peer list was lost.
   `Manatick.after_stub` adds a first-fit heap at arena 0x3100..0x3740 (state, unused by
   any wave48 case) with `_free` (osi +176). A zero return slot is still an injected
   allocation failure.
3. **No argument named a peer that an earlier call added.** The generic `esp_now_add_peer`
   case has a random interface (`ARG`), and the lookup cases name MACs that no add case
   adds. `sequence_cases` adds `esp_now_peer_info_t` inputs for three MACs (open on
   channel 0, encrypted on interface 1 and channel 1, and channel 6 off the home channel).
   It also adds the matching get/exist/del/send/rate inputs, `esp_now_init` with the
   privacy-MAC IPC succeeding or off, and callback registrations with code addresses
   (`mt_fp_8`, `mt_fp_12`). The grammar draws them through `[seq]`.
4. **`g_chm` was case fill.** The shared layout resolves `g_chm` at ARENA+0x828, which only
   the `mt_set_peer_rate_config` cases set. `mt_send` reads the home channel at +80 for
   a peer with a channel, so retail faulted and those steps were skipped. A world write
   now points it at wave48's chm block, with home channel 1.

After these fixes, peers are added, found, modified, sent to (`ieee80211_send_action_vendor_spec`
is reached), completed through `mt_send_cb` into the registered callback, deleted and
torn down. `test_seqdiff.EspNowLifecycle` replays this nine-call lifecycle on the
ledger C. The remaining skips are legitimate retail faults. Most are `mt_send_cb` and
`mt_recv_cb` jumping to a callback that a generic registration case set to a small
integer, outside the input domain. A few are teardown or fetch steps where a random
initial state had left the list inconsistent.

**Survivor replay** ([`results/lane-d/espnow-survivors-50.json`](results/lane-d/espnow-survivors-50.json)).
This was run on main `1db12dd9`, after the ESP-NOW send, key and peer-list round (`5b659a30`)
and the typed `manatick.o` refactor (`1d4b6f58`). The frozen lane D sweeps no longer
regenerate on the retyped sources, so eight bodies were swept again, strict, through testq:
`mt_add_peer`, `mt_deinit`, `mt_del_peer`, `mt_fetch_peer`, `mt_mod_peer`, `mt_send`,
`mt_send_cb` and `mt_set_lmk`. They left 37 survivors (16 `mt_add_peer`, 15 `mt_deinit`,
4 `mt_fetch_peer`, 2 `mt_set_lmk`). `mt_del_peer`, `mt_mod_peer`, `mt_send` and
`mt_send_cb` now have none. Per-body grading accepts all 37.

Seqdiff kills 5 of them, all in `mt_deinit` (`1->0@73`, `1->2@73`, `0->1@1167`, `1->0@1251`,
`1->2@1251`). Each is caught by one `mt_deinit` call from another body's populated
initial state, and none needs the API member. The other 32 survive 300 sequences each.

On earlier trees, with the frozen sweeps, seqdiff killed 12 of 45 (before the ESP-NOW round)
and then 3 of 17. Those kills included mutants that only this member's paths reach. For
example, `mt_send` `8->9@450` read the interface byte as the channel, and `esp_now_send`
to a channel-6 peer caught it. The round's per-body cases have since killed all of them.
The ledger C passed every reduced sequence.

### 7. sc_esptouch.o: `TOUCH_Find_sync_ht20` returns its delta cursor. Real; fixed in d3c95f97 (sc-b).

```json
{"initial": ["TOUCH_Deal_with", 19], "steps": [["TOUCH_Find_sync_ht20", 13]]}
```

Retail returned `0x802fbe`, a stack address; the C returned 0. When a frame's three length
deltas are not a sync pattern, retail leaves the delta loop (`addi a0,sp,40` at +0xf0,
`sh a4,0(a0)`, `addi a0,a0,2` at +0x3f8) straight to the epilogue at +0x3fe. It returns
`&diffs[3]`, which is the entry `sp` minus 66. No per-body case reached that exit, because
branches 0x11a and 0x15e were one-way exemptions. Lane D's sc-b round found the same
divergence per body and fixed it in `d3c95f97` (from `lane-d/sc-b`),
returning `__builtin_frame_address(0) - 66` (D-10, provisional). The seqdiff worker had
an equivalent fix with two cases. On the old C they failed in normal and strict mode
(`return_expected` 0x802fbe, observed 0), and on the new C they passed. It dropped its copy
to avoid a duplicate. The ESP-Touch 10,000-sequence report and survivor replay were taken
with that fix applied.

## The injected stateful bug (self-test)

`tools/test_seqdiff.py` removes `g_pm.beacon_parsed = 0;` from `pm_stop`.
- The per-body verifier (strict) **accepts** it: all five pm_stop cases start with
  `beacon_parsed == 0`.
- The harness reports `g_pm+0x10` (the word holding `beacon_parsed`, +0x11) after
  `pm_stop` on `{"initial": ["pm_stop", 1], "steps": [["pm_parse_beacon", 0], ["pm_stop", 0]]}`.
  The ledger source passes the same sequence.
- A 400-sequence campaign from pm_stop's clean states finds and shrinks the bug to at most
  3 calls.

A deeper mutant, dropping `g_pm.beacon_monitor_lost_count = 0;`, is also accepted by the
per-body verifier. The harness catches it in one call from the default diverse initial
states, where another body's case leaves the counter nonzero. From pm_stop's clean states,
5,000 random sequences did **not** reach it. It needs about seven calls in order:
`pm_beacon_monitor_configure` (an enabling case), `pm_beacon_monitor_init`, `pm_start`,
`pm_set_state(1)`, `pm_beacon_monitor_timeout_process`, then `pm_stop`, with nothing
resetting the state in between. This hand-written sequence reaches it, reporting
`g_pm+0x184` after `pm_stop` on the mutant and nothing on the ledger source:

```json
{"initial": ["pm_stop", 0], "steps": [["pm_attach", 0], ["pm_beacon_monitor_configure", 1],
 ["pm_beacon_monitor_init", 0], ["pm_start", 0], ["pm_set_state", 1],
 ["pm_beacon_monitor_timeout_process", 0], ["pm_stop", 0]]}
```

The random generator does not reach scenarios like this one. Lifecycle grammar mode
(above) reaches it from the same clean states.

## A wider finding for follow-up: `void` bodies whose `a0` a C caller consumes

Divergence 1 is one instance of a pattern. The catalog types a body `void`, so its `a0` is
never graded, but a C caller declares it non-void and returns or uses that `a0`. A scan of
`catalog.py` against the `extern` declarations in `targets/esp32c3/baseline/main/rate_helpers` finds 49
such bodies. Examples:
- `ic_*` wrappers tail-calling `wDev_*`, `trc_*` and `rc_*`;
- `lmacInit` (`ic_init.c`), `lmacTxFrame` (`ppReSendBar.c`), `lmacDiscardAgedMSDU` (`ppRecycleAmpdu.c`);
- `wdev_mac_sleep*` (`pm_mac_sleep*.c`), `pm_tx_data_done_process` (`pm_on_data_tx_done.c`).

Retyping those catalog entries would turn on return comparison per body. Any retail
leftover the C does not reproduce would then show up per body, as this one did. That is
a strengthening of shared tooling, so it is left for the owning lanes.

**Done (2026-11-29):** [void-a0](../fixtures/void-a0/README.md). A stricter rescan, counting only
uses of the result, finds 56 bodies; `lmacInit` turns out to be `(void)`-cast. Each was checked
against the retail callers' disassembly. 49 of them are in Claude's lane: 23 have a live (or
unresolved) retail `a0` and are retyped, with one second-order body. Four C bodies are fixed: `hal_agreement_add_rx_ba`, `hal_agreement_clr_rx_ba`, `trc_onAmpduOp` and
`pm_tx_data_done_process`. The other 7 bodies are lane B's and C's; their verdicts were sent to
those lanes on the channel.

## Adding a member

The quick path is `FamilyMember`. Most members need only the first three lines.

```python
class Mine(FamilyMember):
    archive = "libmesh.a"          # a bare name matches every ledger spelling except
    member = "mesh_schedule.o"     # log_compressed/ (give that path to select it)
    family = "wave50"              # targets.TARGETS[name][3] of the member's bodies
    representative = "..."         # any per-body target of the family in this member
    grammar = {"name": ((( ("init",), 1, 1), (("op1", "op2"), 1, 10), (("deinit",), 1, 1)), 3)}
MEMBERS["mine"] = Mine()
```

1. **The family.** Its `<family>_callbacks.py` needs `CALLBACKS`, `stub_asm()` and a stub
   address map (`ADDR_MAP`, or wave27's `CALLBACK_ADDRS`). `ARITY` is optional.
   `verify.build(dir, representative)` must write the layout and support objects. Its
   symbol renames on `retail.o` (`objcopy --redefine-sym`) go in `prepare()`, because
   seqdiff extracts the member again. The MMIO a sequence fills once comes from the
   family's `verify.Machine.run` fill. `FAMILY_WORLD` has wave27/31/39..42/45, and
   wave43/44 use `mmio_fill`. Add your family there, or override
   `world_ranges`/`world_fill`.
2. **State.** With `auto_state` the member's own writable sections persist. Add
   `state_ranges` for world the member keeps between calls, such as objects its init
   points at (trc's per-station objects). Add `world_writes()` or
   `persist_ranges`/`initial` for init-time world that a real sibling needs (an OS adapter
   table). If the per-body case fill is not a valid boot image for member state, set
   `initial_state_from_image`; use `extra_sources`/`extra_symbols` when the candidate's
   production data definitions live outside the function ledger. Check `state_regions`
   and verify that the retail and candidate initial bytes agree.
3. **Smoke:** `seqdiff.py NAME --sequences 300 -j 8 [--grammar 0.5]`. For every divergence,
   `--replay seq.json [--keep DIR]` gives the nested diagnosis and keeps `retail.elf`.
   - A leftover-register difference in a stub's arguments: run `argregs.py CALLEE`. An
     exact count is applied automatically. Otherwise argue a `Member.arity` from the
     retail disassembly.
   - A stub that records a stack address: already one class.
   - An entry whose every step is skipped: a real sibling needs world the case leaves
     unset, so add it as above.
   - A difference in a C body: fix it toward retail, with a case that fails before.
4. **Full run:** 10,000 sequences through testq. Save the report under `results/`. Then
   replay the member's per-body survivors:
   `survivors.py NAME --sweeps DIR --limit 50`.

## Round 3 (2026-11-29): the rest of Claude's lane

**Members** ([`members3.py`](members3.py)): 44 new FamilyMembers, each with a lifecycle grammar:
- 12 libpp: hal_ampdu, hal_coex, hal_crypto, hal_mac_rx, hal_mac_tx, hal_pwr, hal_tsf, if_hwctrl,
  pm_beacon_offset, pm_coex, pp_debug, pp_timer.
- 6 libcoexist: coexist_api, coexist_dbg, coexist_hw, coexist_param, external_coex, hal_external_coexist.
- 18 libphy: analog_cal, api, basic, debug, feature, hw_freq, i2c, pbus, pwdet, reg, rfpll, rom, rx_cal,
  rx_gain, track, tsens, tx_gain.
- 8 libnet80211 TX side: crypto, ccmp, gcmp, sms4, tkip, wep, power, ets.

Campaigns are 20,000 half-grammar sequences each (`campaign.sh` through testq). The seven slow phy
members (rx_gain, hw_freq, rx_cal, debug, rfpll, i2c, reg) run at about 0.1 s per call, so they use
`--max-length 16`. Reports are in [`results/round3/campaigns/`](results/round3/campaigns/).

**Harness changes:**
- `extra_symbols = "auto"`.
- Member data outside the arena compares pointers by symbol.
- World writes can exempt entries.
- New hooks: `Member.step_writes` (keep a free input in domain), `Member.setup_callbacks`
  (process-local stub models), `Member.default_writes` (Output, written only where the case left the
  base fill), and `Member.entry_args` / `Member.material`.
- The family MMIO fill is now keyed on the sequence's initial entry; before, it used the previous
  sequence's last entry, a state leak that showed as divergences that did not reproduce alone.
- shrink keeps such a sequence instead of crashing.
- Object-cache writes are atomic.

**Divergences and their triage:**
1. *Real, fixed toward retail.* `set_pbus_mem` tail-calls `save_pbus_reg` with
   a0 = DR_REG_FE_BASE, so retail returns 0x60006000; the C returned 12. The failing and passing replays
   are recorded in `regressions.json`.
2. *Harness artefact.* phy_tsens: a TSENS DAC code not in the table gives index 5, one past
   `phy_tsens_attribute`, and what is read there depends on the layout. The input is now held to the
   table's codes.
3. *Harness artefact.* phy_rx_cal: pbus_rx_dco_cal's fine-gain index `(pbus_rd >> 6) & 0xff` ran
   past the 6-byte `dco_gain_coarse` table. The input is now held in range.
4. *Harness artefacts.* Missing production data or world:
   - pp_timer: `g_pp_timer_info`;
   - coexist_api: version strings;
   - pp_debug: callback;
   - Output's nine constructors: g_ic vendor-IE pointers, frames, channel and SSID;
   - rf_cal_data_backup, hal_mac_tx_set_ppdu, ppCalTxAMPDULength, txdc_cal_init,
     pm_beacon_misc_process: argument and world setup.

   Each fix cites the retail instruction it rests on.
5. *Harness artefact.* The MMIO-fill state leak (phy_hw_freq, phy_reg).

**Campaigns** (ledger sources; the table is regenerated from the reports, `--grammar 0.5` except
rate_control, which has no grammar; the slow phy members at `--max-length 16`):

<!-- round3-table -->
| Member | Sequences | Calls compared | Skipped | Entries compared (least) | Hard | Return-only | Survivors: labels / regenerated / accepted today / seqdiff kills |
|---|---|---|---|---|---|---|---|
| [libcoexist.a(coexist_api.o)](results/round3/campaigns/coex_api-20k.json) | 20,000 | 585,808 | 2,963 | 27/27 (6,665) | 0 | 0 | 12 / 12 / 0 / 0 |
| [libcoexist.a(coexist_core.o)](results/round3/campaigns/rerun-coex_core-20k.json) | 20,000 | 568,657 | 4,626 | 15/15 (4,103) | 0 | 0 | 4 / 4 / 0 / 0 |
| [libcoexist.a(coexist_dbg.o)](results/round3/campaigns/coex_dbg-20k.json) | 20,000 | 388,863 | 46,115 | 6/6 (23,913) | 0 | 0 | n/a |
| [libcoexist.a(coexist_hw.o)](results/round3/campaigns/coex_hw-20k.json) | 20,000 | 432,845 | 0 | 7/7 (53,109) | 0 | 0 | n/a |
| [libcoexist.a(coexist_param.o)](results/round3/campaigns/coex_param-20k.json) | 20,000 | 355,927 | 0 | 3/3 (116,180) | 0 | 0 | 2 / 2 / 0 / 0 |
| [libcoexist.a(coexist_scheme.o)](results/round3/campaigns/rerun-coex_schm-20k.json) | 20,000 | 525,602 | 2,556 | 26/26 (2,516) | 0 | 0 | 10 / 10 / 5 / 0 |
| [libcoexist.a(external_coex.o)](results/round3/campaigns/external_coex-20k.json) | 20,000 | 413,208 | 0 | 6/6 (61,632) | 0 | 0 | n/a |
| [libcoexist.a(hal_external_coexist.o)](results/round3/campaigns/hal_ext_coex-20k.json) | 20,000 | 404,916 | 0 | 6/6 (58,769) | 0 | 0 | n/a |
| [libnet80211.a(ieee80211_crypto.o)](results/round3/crypto-20k.json) | 20,000 | 437,802 | 0 | 11/11 (38,069) | 0 | 0 | 77 / 60 / 60 / 0 |
| [libnet80211.a(ieee80211_crypto_ccmp.o)](results/round3/ccmp-20k.json) | 20,000 | 378,782 | 0 | 5/5 (75,506) | 0 | 0 | 16 / 9 / 9 / 0 |
| [libnet80211.a(ieee80211_crypto_gcmp.o)](results/round3/gcmp-20k.json) | 20,000 | 378,553 | 0 | 2/2 (189,093) | 0 | 0 | 3 / 3 / 3 / 0 |
| [libnet80211.a(ieee80211_crypto_sms4.o)](results/round3/sms4-20k.json) | 20,000 | 378,133 | 0 | 2/2 (188,933) | 0 | 0 | 19 / 19 / 19 / 0 |
| [libnet80211.a(ieee80211_crypto_tkip.o)](results/round3/tkip-20k.json) | 20,000 | 378,249 | 0 | 2/2 (188,955) | 0 | 0 | 2 / 0 / 0 / 0 |
| [libnet80211.a(ieee80211_crypto_wep.o)](results/round3/wep-20k.json) | 20,000 | 379,438 | 0 | 2/2 (189,674) | 0 | 0 | 7 / 7 / 7 / 0 |
| [libnet80211.a(ieee80211_ets.o)](results/round3/ets-20k.json) | 20,000 | 351,407 | 0 | 2/2 (175,633) | 0 | 0 | 9 / 9 / 9 / 0 |
| [libnet80211.a(ieee80211_output.o)](results/round3/output-20k.json) | 20,000 | 422,738 | 51,828 | 77/77 (457) | 0 | 0 | 601 / 159 / 152 / 3 |
| [libnet80211.a(ieee80211_power.o)](results/round3/power-20k.json) | 20,000 | 514,093 | 0 | 16/16 (29,893) | 0 | 0 | 28 / 28 / 28 / 0 |
| [libphy.a(phy_analog_cal.o)](results/round3/campaigns/phy_analog_cal-20k.json) | 20,000 | 410,839 | 0 | 6/6 (61,679) | 0 | 0 | 70 / 36 / 17 / 0 |
| [libphy.a(phy_api.o)](results/round3/campaigns/phy_api-20k.json) | 20,000 | 459,793 | 0 | 28/28 (15,156) | 0 | 0 | 14 / 5 / 5 / 0 |
| [libphy.a(phy_basic.o)](results/round3/campaigns/phy_basic-20k.json) | 20,000 | 405,457 | 0 | 5/5 (79,124) | 0 | 0 | 38 / 3 / 3 / 0 |
| [libphy.a(phy_debug.o)](results/round3/campaigns/phy_debug-20k.json) | 20,000 | 197,611 | 0 | 13/13 (14,706) | 0 | 0 | 33 / 24 / 24 / 0 |
| [libphy.a(phy_feature.o)](results/round3/campaigns/phy_feature-20k.json) | 20,000 | 419,477 | 13,406 | 30/31 (13,229) | 0 | 0 | 81 / 26 / 19 / 0 |
| [libphy.a(phy_hw_freq.o)](results/round3/campaigns/phy_hw_freq-20k.json) | 20,000 | 211,840 | 4,870 | 14/14 (12,805) | 0 | 0 | 149 / 132 / 14 / 6 |
| [libphy.a(phy_i2c.o)](results/round3/campaigns/phy_i2c-20k.json) | 20,000 | 205,190 | 1,779 | 15/15 (7,856) | 0 | 0 | 52 / 46 / 24 / 0 |
| [libphy.a(phy_init.o)](results/round3/phy_init-fix-20k.json) | 20,000 | 429,802 | 8,735 | 19/19 (16,284) | 0 | 0 | 179 / 68 / 21 / 0 |
| [libphy.a(phy_pbus.o)](results/round3/campaigns/phy_pbus-20k.json) | 20,000 | 405,909 | 0 | 6/6 (67,007) | 0 | 0 | 27 / 13 / 8 / 0 |
| [libphy.a(phy_pwdet.o)](results/round3/campaigns/phy_pwdet-20k.json) | 20,000 | 366,144 | 39,832 | 9/10 (39,267) | 0 | 0 | 31 / 21 / 21 / 10 |
| [libphy.a(phy_reg.o)](results/round3/campaigns/phy_reg-20k.json) | 20,000 | 213,820 | 1,280 | 37/37 (4,220) | 0 | 0 | 62 / 37 / 35 / 2 |
| [libphy.a(phy_rfpll.o)](results/round3/campaigns/phy_rfpll-20k.json) | 20,000 | 204,791 | 10,361 | 19/20 (10,178) | 0 | 0 | 34 / 26 / 23 / 2 |
| [libphy.a(phy_rom.o)](results/round3/campaigns/phy_rom-20k.json) | 20,000 | 349,865 | 0 | 2/2 (174,195) | 0 | 0 | n/a |
| [libphy.a(phy_rx_cal.o)](results/round3/campaigns/phy_rx_cal-20k.json) | 20,000 | 206,711 | 234 | 19/19 (6,185) | 0 | 0 | 359 / 143 / 79 / 6 |
| [libphy.a(phy_rx_gain.o)](results/round3/campaigns/phy_rx_gain-20k.json) | 20,000 | 168,661 | 38,483 | 7/7 (17,161) | 0 | 0 | 64 / 22 / 21 / 5 |
| [libphy.a(phy_track.o)](results/round3/campaigns/phy_track-20k.json) | 20,000 | 407,028 | 0 | 16/16 (25,057) | 0 | 0 | 104 / 7 / 7 / 0 |
| [libphy.a(phy_tsens.o)](results/round3/campaigns/phy_tsens-20k.json) | 20,000 | 433,406 | 0 | 10/10 (40,295) | 0 | 0 | 36 / 25 / 23 / 2 |
| [libphy.a(phy_tx_cal.o)](results/round3/campaigns/rerun-phy_tx_cal-20k.json) | 20,000 | 424,866 | 8,524 | 19/19 (14,038) | 0 | 0 | 172 / 86 / 66 / 3 |
| [libphy.a(phy_tx_gain.o)](results/round3/campaigns/phy_tx_gain-20k.json) | 20,000 | 328,134 | 105,928 | 14/16 (9,896) | 0 | 0 | 141 / 57 / 57 / 0 |
| [libpp.a(esf_buf.o)](results/round3/campaigns/rerun-esf_buf-20k.json) | 20,000 | 359,887 | 147,486 | 12/12 (4,007) | 0 | 0 | 29 / 4 / 4 / 2 |
| [libpp.a(hal_ampdu.o)](results/round3/campaigns/hal_ampdu-20k.json) | 20,000 | 405,608 | 0 | 6/6 (59,495) | 0 | 0 | 8 / 8 / 8 / 3 |
| [libpp.a(hal_coex.o)](results/round3/campaigns/hal_coex-20k.json) | 20,000 | 405,580 | 0 | 8/8 (49,450) | 0 | 0 | 8 / 8 / 8 / 1 |
| [libpp.a(hal_crypto.o)](results/round3/campaigns/hal_crypto-20k.json) | 20,000 | 460,407 | 0 | 9/9 (22,052) | 0 | 0 | 42 / 42 / 21 / 6 |
| [libpp.a(hal_mac.o)](results/round3/hal_mac-fix-20k.json) | 20,000 | 500,965 | 24,734 | 57/57 (3,249) | 0 | 0 | 106 / 104 / 40 / 9 |
| [libpp.a(hal_mac_rx.o)](results/round3/campaigns/hal_mac_rx-20k.json) | 20,000 | 377,581 | 0 | 5/5 (71,031) | 0 | 0 | n/a |
| [libpp.a(hal_mac_tx.o)](results/round3/campaigns/hal_mac_tx-20k.json) | 20,000 | 432,462 | 0 | 11/11 (37,439) | 0 | 0 | 48 / 4 / 4 / 1 |
| [libpp.a(hal_pwr.o)](results/round3/campaigns/hal_pwr-20k.json) | 20,000 | 571,080 | 0 | 55/55 (8,681) | 0 | 0 | n/a |
| [libpp.a(hal_tsf.o)](results/round3/campaigns/hal_tsf-20k.json) | 20,000 | 519,484 | 0 | 80/80 (5,381) | 0 | 0 | 21 / 21 / 15 / 10 |
| [libpp.a(if_hwctrl.o)](results/round3/campaigns/if_hwctrl-20k.json) | 20,000 | 636,719 | 0 | 107/107 (2,660) | 0 | 0 | 36 / 22 / 22 / 2 |
| [libpp.a(lmac.o)](results/round3/campaigns/rerun-lmac-20k.json) | 20,000 | 440,955 | 77,092 | 60/60 (539) | 0 | 0 | 85 / 55 / 31 / 12 |
| [libpp.a(pm.o)](results/round3/campaigns/rerun-pm-20k.json) | 20,000 | 508,713 | 942 | 165/165 (315) | 0 | 0 | 445 / 352 / 187 / 38 |
| [libpp.a(pm_beacon_offset.o)](results/round3/campaigns/pm_beacon_offset-20k.json) | 20,000 | 506,193 | 75,308 | 32/32 (1,317) | 0 | 0 | 25 / 25 / 19 / 3 |
| [libpp.a(pm_coex.o)](results/round3/campaigns/pm_coex-20k.json) | 20,000 | 433,665 | 0 | 10/10 (40,342) | 0 | 0 | 31 / 26 / 16 / 0 |
| [libpp.a(pp.o)](results/round3/campaigns/pp-20k.json) | 20,000 | 527,077 | 25,404 | 112/112 (48) | 0 | 0 | 508 / 232 / 133 / 15 |
| [libpp.a(pp_debug.o)](results/round3/campaigns/pp_debug-20k.json) | 20,000 | 452,753 | 10,586 | 19/19 (13,253) | 0 | 0 | 5 / 4 / 4 / 1 |
| [libpp.a(pp_timer.o)](results/round3/campaigns/pp_timer-20k.json) | 20,000 | 469,849 | 10,542 | 17/17 (15,328) | 0 | 0 | 5 / 5 / 5 / 0 |
| [libpp.a(rate_control.o)](results/round3/campaigns/rerun-rate_control-20k.json) | 20,000 | 511,102 | 0 | 7/7 (72,549) | 0 | 0 | 33 / 33 / 5 / 0 |
| [libpp.a(trc.o)](results/round3/campaigns/rerun-trc-20k.json) | 20,000 | 575,447 | 50,078 | 74/74 (1,158) | 0 | 0 | 234 / 171 / 85 / 13 |
| [libpp.a(wdev.o)](results/round3/campaigns/rerun-wdev-20k.json) | 20,000 | 471,541 | 10,957 | 69/69 (408) | 0 | 0 | 230 / 167 / 50 / 3 |

56 members, 1,120,000 sequences, 23,111,433 calls compared; 0 hard and 0 return-only divergences on the ledger sources. Survivors over 49 members: 4,335 labels, 2,382 regenerated, 1,416 accepted per body today, 158 killed by seqdiff (2 later dropped as fill-leak artefacts).
<!-- /round3-table -->

**After the argregs local-label fix (`84542c96`).** Every Claude-lane member whose family stubs appear
in [`results/argregs-label-fix.json`](results/argregs-label-fix.json) was rerun at 5,000 sequences on
the rebased branch: 47 members, plus lmac and output for safety. The reports are in
[`results/round3/argregs-rerun/`](results/round3/argregs-rerun/). Two members diverged, and both were
leftover-register artefacts: a stub that became inexact fell back to its family's default count.
- *phy_init*: bb_init → `txiq_cal_init` a1 differed (retail 1, C a stack word). Retail never reads
  a1: it writes it at +0x38/+0x48 before its first call, and the early return passes only a0.
  `PhyInit.arity = {"txiq_cal_init": 1}`.
- *pp*: ppRecycleRxPkt → `wDev_AppendRxBlocks` a3 differed. Retail writes a2/a3 at +0xa/+0x14 before
  reading them. `PP.arity` gives it 2 registers.

Both reruns are clean after the correction: phy_init 106,548 calls, pp 133,044. The runs before the
correction are kept under `argregs-rerun/before-arity/`. All 157 sequence regressions (`regressions.py`)
still hold with the fixed tool.

Remaining fixture gaps in the new members:
- `phy_feature` `phy_dig_reg_backup`, `phy_pwdet` `get_fm_sar_dout` and `phy_rfpll` `set_rfpll_freq`:
  unmapped write on every retail draw.
- `phy_tx_gain` `rom1_bt_get_tx_gain_new` and `rom1_wifi_get_tx_gain`: unmapped read on every retail
  draw.

**Survivors** ([`survivors.py`](survivors.py) with `results/round3/survivor-labels.json`, all
listed survivors, not a sample). Reports are in [`results/round3/survivors/`](results/round3/survivors/).
About 40% of the labels no longer regenerate, because the sources changed after the 2026-11-28 sweep;
of the mutants that do, about half are now rejected per body. Every mutant seqdiff kills, where the
ledger passes the same reproducer, is a regression in [`results/round3/regressions.json`](results/round3/regressions.json)
(`regressions.py`, unit test `SequenceRegressions`).
