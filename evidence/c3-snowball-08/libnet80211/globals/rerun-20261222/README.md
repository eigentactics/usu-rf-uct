<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# globflow.py: order independence, and the rows the committed censuses missed (pp-refresh, 2026-12-22)

Coordinator request (2026-12-22): find why globflow's escape results depended on PYTHONHASHSEED,
make the tool deterministic and order-independent, re-run the committed censuses, and list every
row a cited census lacked.

## Why the results depended on the hash seed

The worklist was a Python `set` and `queue.pop()` took whatever the hash order gave. That alone
would only change the order of work. It changed results because of three defects in the analysis,
each of which made the outcome depend on which function was analysed first:

1. **Unknown values were dropped at joins.** A value the model does not track (a heap pointer, a
   value loaded from memory, an outside caller's argument, a callee's untracked return) was
   represented by a *missing* register. Joining "missing" with a known value kept only the known
   atoms. So `sw &g_ic+304, 64(a5)` with `a5` = "a heap object, or a g_ic field" counted only as a
   store into g_ic. Its `ESC_MEM` row (a g_ic address written to memory the model does not follow)
   was recorded only if that store happened to be analysed while `a5` was still wholly unknown, that
   is, before the callee or cell that later supplied the g_ic atom. In the default (sorted) order
   the rows `chm_init` 0xdc and `scan_start` 0xe0 were lost. Those are the two ESC_MEM rows the
   n80-refresh README cites from an earlier, hash-ordered run.
2. **Hints and ranges grew without widening across calls and memory.** (The termination fix of
   2026-12-22, `../../../libpp/refresh/README.md`, plus the interprocedural part below.)
3. **Joins compared representations, not meaning.** `norm()` hulls more than 8 atoms of one object
   into one range, so the same value had two spellings, and a join could alternate between them.

## Fixes (all in `../globflow.py`, each commented)

- **Deterministic worklist:** the smallest queued function (by key) is analysed next.
  `--order-seed N` instead pops in a seeded random order, for testing.
- **`U` atom ("may also be untracked"):** a missing register reads as `U`; a join with a missing
  side keeps `U`; every `lw` result includes `U`; a call passes `U` for unknown argument registers and
  a return carries `U`; functions an outside caller can enter (ROM bodies, global or weak symbols,
  address-taken functions) start with every argument register `U`. A store of a target address
  through a base that may be untracked (`U`, an integer range, a non-DRAM constant, a frame alias)
  now records `ESC_MEM` even when the base also holds tracked addresses. A wholly unknown register
  still refines at compares, as a missing one did.
- **`SP` atom and `ESC_STK`:** a frame address (`addi aN, sp, k`) is tracked. When one is passed to a
  call (except the read-only externals `memcmp`, `strlen`, ...), passed to an indirect call, or
  stored, every frame slot holding a target address is reported as `ESC_STK`. Before, a target
  address saved in the caller's frame and handed over by frame address was invisible.
- **Interprocedural widening:** entry states, returns and memory cells widen after six updates of the
  same slot. An object's range stores collapse into one unbounded entry after 16 distinct ranges.
- **Semantic join:** a join adds nothing when every new atom is already covered by an old one (same
  object, contained range); hints are ignored.
- **`coverage` in the JSON:** per site (kind, archive, function, offset, text), the union of the
  offset ranges, as disjoint intervals.

The hint, rcells and hint-widening fixes of the termination change are kept.

**Controls** (`../controls.txt` targets): the anchor positive (`g_mesh_is_started`, the two
mesh_quick writers), the anchor negative (0 writers with `--no-anchors`) and the interprocedural
negative (`s_wifi_nvs`+4 lost with `--no-interproc`) all still hold.

## Order independence (order_sweep.py)

`../order_sweep.py` runs each census 12 times: the default order under PYTHONHASHSEED 0-3, and
`--order-seed 0`..`7` (seeded random worklist orders). It checks:

- the default run is byte-for-byte reproducible across hash seeds;
- the writer rows (STORE, INDEXED, BULK; sites and offsets) are the same in every order;
- the set of escape sites is the same in every order.

The offsets of an escape row can still move with the order (widening points move). An escape needs
an argument whatever its offset (report.py does not filter escapes by offset), so the census to cite
is the union file, whose coverage is the union over all 12 runs.

Results ([sweeps.txt](sweeps.txt); N = the census's own scope, A = 17 archives + ROM ELFs):

| Run | Reproducible | Writers same in every order | Escape sites same in every order | Escape offsets same | Writer / escape sites | Limits |
|---|---|---|---|---|---|---:|
| census-gic targets, N | yes | yes | yes | no | 87 / 267 | 0 |
| census-nvs targets, N | yes | yes | yes | no | 168 / 153 | 0 |
| census-gic16 targets, N | yes | yes | yes | no | 42 / 178 | 0 |
| census-gic628 target, N | yes | yes | yes | no | 27 / 89 | 0 |
| census-p2 targets, N | yes | yes | yes | no | 123 / 230 | 0 |
| census-gpm targets, N (libpp.a) | yes | yes | yes | yes | 17 / 232 | 0 |
| census-gpm targets, A | yes | yes | yes | no | 23 / 310 | 0 |
| census-nvs targets, A | yes | yes | yes | no | 168 / 144 | 0 |

The g_ic targets in scope A (17 archives and the ROM ELFs) did not produce a first run in about an
hour per census and were stopped. Scope A for those censuses is not part of this result; scope N is
the scope each committed census itself used.

The committed censuses' `COARSE ... LIMIT` row (`ieee80211_crypto_bip_encrypt`: the analysis hit its
step budget and the coarse retry did not converge, so that function's rows were incomplete) is gone:
every run here reports `limits: 0`.

## Rows the committed censuses lacked

[missed-rows.tsv](missed-rows.tsv) lists every row the union census has and the committed census
lacked (build_missed.py). Rows of a kind the committed file says it withheld (held, private) are
counted, not listed, and each count matches the file's own: census-nvs 33 (INDEXED and BULK),
refresh/census-gic16 4 (escape rows), census-gic628 3 INDEXED + 4 escape rows. Rows naming a held body
are counted only (none here).

| Committed census | Cited by | Missed rows (scope N) | Kind |
|---|---|---:|---|
| globals/census-gic.txt | CENSUS-g_ic.md, PROOF-update-channel-local.md | 27 | 15 ESC_MEM (5 sites x 3 targets), 12 ESC_STK |
| globals/census-nvs.txt | PROOF-update-channel-local.md | 54 | 39 ESC_STK; 9 ESC_MEM and 6 ESC_IND at sites it had, with offsets it lacked |
| ptapply/census-gic16.txt | PROOF-mbn-gic16.md, PROOF-esc-crypto_encap.md | 18 | 10 ESC_MEM, 8 ESC_STK |
| refresh/census-gic16.txt | n80-refresh README (proof candidate) | 7 | 3 ESC_MEM, 4 ESC_STK |
| refresh/census-gic628.txt | CANDIDATE-wapi-gate.md | 9 | 5 ESC_MEM, 4 ESC_STK |
| proofs2/census-p2.txt | PROOF-wcp-gic116.md, PROOF-wcp-menuconfig97.md, ESCAPES-gic.md | 10 | 5 ESC_MEM, 5 ESC_STK |
| libpp/refresh/census-gpm.txt (fd3205aa) | libpp/refresh escapes-gpm.tsv | 2 (scope A) | ESC_IND offsets at `pm_coex_schm_overall_period_get` 0x14; plus 6 rows beyond libpp (ROM `pm_tx_data_done_process`, `wifi_log` ESC_STK) |

**The missed ESC_MEM sites** (the order defect): `chm_init` 0xdc, `clear_bss_queue` 0x74,
`ieee80211_scan_attach` 0x9a, `scan_add_ssid.isra.0` 0x1ce and `scan_start` 0xe0, each storing a `g_ic`
field address into memory the model does not follow. Every g_ic census lacked all five (the
n80-refresh README names two of them, from an earlier hash-ordered run).

**The missed ESC_STK sites** (the frame gap): a target address held in a frame slot while a frame
address is passed on: `wifi_log` 0x98 (its va_list to the log hook: console text under the 2026-12-21
ruling), `scan_parse_beacon` and `scan_prefer_chan` (frame buffers passed to memcpy/memset, callees and
an event post), and others in missed-rows.tsv.

**What this means for the cited documents.** None of these censuses backs an entry in
`tools/infeasible_sites.json` (checked on origin/main 01c41e08): the proofs citing them are conditional
or for review (PROOF-update-channel-local, PROOF-wcp-gic116, PROOF-mbn-gic16), rejected
(PROOF-wcp-menuconfig97), or candidates (CANDIDATE-wapi-gate). Each needs its missed rows added to its
escape argument before review; nothing approved has to be withdrawn on this evidence.

## Commands

    # LST: objdump -dr --no-show-raw-insn of the 17 archives, objdump -d of the 3 ROM ELFs (../README.md)
    G=evidence/c3-snowball-08/libnet80211/globals
    # scope N (the census's own: libnet80211.a + ROM ld names), e.g. census-gic.txt's targets
    python3 -B $G/order_sweep.py $G/globflow.py out/gic-N --lst LST --idf $IDF_PATH \
      --archives $IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a \
      --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/*.ld \
      --target g_ic:581-582 --target g_ic:584-584 --target g_ic:484-484
    # scope A: --archives all 17 (sdk/c3-radio-archives.sha256) --rom-elf esp32c3_rev{0,3,101}_rom.elf --rom-ld ...
    # missed rows (needs the coordinator's untracked held-name lists)
    python3 -B $G/rerun-20261222/build_missed.py out OLD held-names.json ... > missed-rows.tsv

Targets per committed census: census-gic `g_ic:581-582 g_ic:584-584 g_ic:484-484`; census-nvs
`s_wifi_nvs:1480-1483 s_wifi_nvs:1011-1011 s_wifi_nvs:1028-1039 g_wifi_nvs:0-3`; ptapply and
refresh census-gic16 `g_ic:16-19 g_ic:116-119`; census-gic628 `g_ic:628-631`; census-p2
`g_wifi_menuconfig:97-97 g_ic:116-119 g_wifi_nvs:0-3` (and its two withheld targets, run but not
compared); census-gpm `g_pm:11-11 g_pm:15-15` (libpp.a for scope N).
