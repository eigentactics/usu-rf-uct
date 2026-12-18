<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 02: libespnow grades

Archive 2 of the snowball loop. libespnow's 51 bodies were already reached: 49 are `whole`, and the
2 candidates are a board task for later. But 44 were graded `partial` (43 `whole`, 1 candidate). This slice strengthens the
grades on the RV32 oracle. Nothing changes on the board, in coverage, or in the C.

| | Before (main `bafab43c`) | After |
|---|---:|---:|
| Bodies accepted / divergences | 51 / 0 | 51 / 0 |
| Retail branch sites reached both ways | 194 / 423 | 223 / 423 |
| One-way sites with an approved infeasibility proof | 0 | 192 |
| Source mutants killed (`tools/mutation_sweep.py`) | 581 / 697 | 583 / 697 |
| `strong` / `partial` | 7 / 44 | 49 / 2 |

The promotions (partial → strong) are `mt_set_wake_window`, whose sites are now all reached both
ways, and 41 bodies whose only one-way sites are approved logging guards. `mt_add_peer` and
`mt_deinit` stay `partial`: each keeps 4 assertion arms (see "Limits").

## Why the grades were partial

wave48's generic sweep gives every stubbed callee the same return value within a case. So no case
separated guards that depend on two different callees (for example, lock creation succeeding when
no lock exists yet). Two more gaps:
- The `mt_get_peer` stub never filled its output buffer.
- One callee called twice could not answer differently each time.

## Cases (commits `0cb1f0f6`, `6e938ce2`, `06908645`)

- **Search.** The existing coverage-guided `oracle/rv32/case_search.py` gains an `EspnowConfig`
  (family wave48). Retail under Unicorn is the only oracle that picks a case; the candidate C runs
  only to report divergences.
  - Domain: the OS adapter and `g_wifi_nvs` pointers, the OS adapter jump table and the CCMP tables
    never become NULL. The ESP-NOW lock, peer-list links, registered callbacks and allocation results
    may.
  - Mutations never write the fixture's model tags.
  - A fix: a mutation now touches only arguments the case has.
  - The pool is 23 files in `oracle/rv32/espnow_cases/`, git-ignored like the other pools.
- **Reproducible pool.** Each search is seeded and iteration-bound (20,000 iterations, seed 1).
  `oracle/case-manifest.json` records that budget per entry (new optional `"args"`).
  - With `--require-iteration-bound`, a search that the `--seconds` cap ends before its iteration
    budget, stale limit or full coverage exits 2 and writes no pool. Checked on the build host:
    a 0.5 s cap exits 2 with no file, and a normal run, which stopped on its stale limit, writes
    the identical pool.
  - A second full regeneration reproduced all 23 files byte for byte.
- **Hand cases** in `case_families/wave48.py`, with two opt-in callback models that are inert unless
  a case sets their tag:
  - `esp_now_set_peer_rate_config`: phymode 0 with the found peer's `ifidx` STA, SoftAP or neither
    (`peer_found`);
  - `esp_now_switch_channel_tx`: a later `_wifi_zalloc` fails;
  - `mt_get_key_idx.constprop.0`: a key index used on one interface only (`call_bits`).
- **Receipt binding.** wave48 grade receipts now list `wave48_callbacks.py` and the body's searched
  pool among their `oracle_files`.
- **Screening.** Every kept case is in an API or peer-management body. None exercises frame
  reception or IE parsing.
- **Exemption table (commit `06908645`).** `verify.py`'s `assert_hangs` entries for libespnow
  were written when the archive had no search configuration. Each now lists exactly the body's
  remaining one-way sites, taken from today's receipts; no site became newly exempt.
  - 41 bodies keep only their reviewed-infeasible logging guards.
  - `mt_set_wake_window`'s entry is gone.
  - `mt_add_peer` and `mt_deinit` keep theirs.
  - All 51 bodies still grade accepted.
  - The strength audit's never-executed count falls from 1,318 to 1,312; the ratchet baseline is
    left for the coordinator.
- **Grade receipts.** The 42 promoted bodies' receipts in `ledger/receipts/esp32c3/` are raw-derived,
  dated 2026-12-17 and recorded in commit `06908645`.

## Infeasibility proofs (192 sites, `infeasible-sites.tsv`, `tools/infeasible_sites.json`)

Every remaining one-way site in the 42 promoted bodies is an `ESP_LOGx` guard. These were found
mechanically: reaching definitions over each retail body's control-flow graph, from `objdump -dr`
of the pinned `libespnow.a`.
- **Class A (96):** the site tests a register every reaching definition of which is
  `lw R, %lo(g_osi_funcs_p)(X)`. The never-taken arm is "the OS adapter is NULL".
- **Class B (96):** the site tests `lw S, 332(R)` with R a class A load, i.e. `_log_write`. The
  never-taken arm is "`_log_write` is NULL".

**Contract domain** (appended to each promoted body's `contract`):

> After esp_wifi_init() has returned ESP_OK, where every esp_wifi_init() call since the last chip
> reset passed ESP-IDF's default, unmodified OS adapter (WIFI_INIT_CONFIG_DEFAULT: osi_funcs =
> &g_wifi_osi_funcs).

**Amended 2026-12-18 (infeasible-review-05, coordinator).** The sentence now ends "..., and the call
containing the site was entered after that return." Without that clause there is a window of a few
instructions: a call that loaded `g_osi_funcs_p` while it was still NULL, while another task's first
`esp_wifi_init()` returned before the test, would take the NULL arm. Calling these APIs before init
returns is misuse. The amendment supersedes review 02's wording for class A; class B is unaffected.
The contracts already in the ledger keep the older sentence until they are next edited.

**Class A argument.** `g_osi_funcs_p` is never NULL after `esp_wifi_init()` returns `ESP_OK`.
- It is ROM-owned bss at `0x3fcdf954` (`esp32c3.rom.ld`).
- ROM reset code zeroes it in revisions 0, 3 and 101.
- No ROM code, bootloader or heap use writes it. The BT ROM memory release starts above it, at
  `0x3fcdf96c`.
- In the pinned C3 archives, the only store to it is in `wifi_osi_funcs_register` (libnet80211).
  That writer is write-once (it returns without storing if an adapter is registered), rejects a
  NULL table, a wrong `_version` and a wrong `_magic`, and only then stores.
- `esp_wifi_init_internal` returns that function's error, and `esp_wifi_init` returns
  `esp_wifi_init_internal`'s.
- No ESP-IDF source writes `g_osi_funcs_p`.

**Class B argument.** `_log_write` is `esp_log_write_wrapper`.
- Under the domain, the registered table is `g_wifi_osi_funcs`. Its +332 is statically
  `esp_log_write_wrapper` in the linked C3 image (`.dram0.data`); +336 is the writev wrapper and +340
  `esp_log_timestamp`, matching the guard's calls.
- Nothing stores into the table: a conservative taint scan of every pinned C3 archive finds no store
  through the adapter pointer.
- ESP-IDF sources only read or call through `g_wifi_osi_funcs`.

**Review.** An independent Claude reviewer, run by the coordinator, reviewed this batch
(infeasible-review-02, 2026-12-17). It classified the sites from the site list before reading the
proofs, and agreed at every site.
- It approved class A as written.
- It approved class B only under the domain above, after finding a hole in the first wording:
  registration is write-once, so a first `esp_wifi_init` with a custom table (then deinit, then a
  default init) would leave the custom table live.
- It added the ROM-ownership facts above, and extended the store scan to libble_mesh (both) and
  libopenthread_br. The result is unchanged.

## Limits

- `mt_add_peer` (0x306, 0x346, 0x386, 0x3f0) and `mt_deinit` (0x5e, 0xee, 0x13c, 0x186) keep 8 one-way
  assertion arms: `ESP_LOGE` followed by `j .`. Retail never returns from them, so no terminating
  case reaches them. A proof would need invariants over every writer of the peer-list counters and
  over libnet80211's key-mask state. That proof is not written, and both bodies stay `partial`.
- The wave48 fixture records that a log call happened, not its arguments. Most mutant survivors
  change a log level, line number or error-log constant. C3 has no mutation gate, so no label
  depends on them.
- The review snapshots (instruction-level site table, retail disassembly, scans, receipts, mutation
  reports) are local to the coordinator's review and are not published.

## Per body

| Body | Cases | Branch sites both ways | Mutants killed | Result |
|---|---:|---:|---:|---|
| `esp_now_add_peer` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `esp_now_deinit` | 12 → 14 | 2 → 4 / 8 | 4 → 4 / 4 | partial → strong |
| `esp_now_del_peer` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `esp_now_fetch_peer` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `esp_now_get_peer` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `esp_now_get_peer_num` | 13 → 13 | 3 → 3 / 7 | 3 → 3 / 3 | partial → strong |
| `esp_now_get_user_oui` | 12 → 13 | 1 → 2 / 4 | 1 → 1 / 1 | partial → strong |
| `esp_now_get_version` | 12 → 13 | 1 → 2 / 4 | 1 → 1 / 1 | partial → strong |
| `esp_now_init` | 16 → 17 | 5 → 6 / 14 | 10 → 10 / 10 | partial → strong |
| `esp_now_is_peer_exist` | 12 → 13 | 2 → 3 / 7 | 6 → 6 / 6 | partial → strong |
| `esp_now_mod_peer` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `esp_now_register_recv_cb` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `esp_now_register_send_cb` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `esp_now_remain_on_channel` | 17 → 17 | 3 → 3 / 3 | 14 → 14 / 14 | strong (unchanged) |
| `esp_now_send` | 17 → 18 | 6 → 7 / 13 | 13 → 13 / 13 | partial → strong |
| `esp_now_set_peer_rate_config` | 57 → 67 | 14 → 17 / 31 | 29 → 29 / 30 | partial → strong |
| `esp_now_set_pmk` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `esp_now_set_user_oui` | 12 → 13 | 1 → 2 / 4 | 1 → 1 / 1 | partial → strong |
| `esp_now_set_wake_window` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `esp_now_switch_channel_tx` | 20 → 24 | 5 → 8 / 10 | 20 → 20 / 38 | partial → strong |
| `esp_now_unregister_recv_cb` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `esp_now_unregister_send_cb` | 12 → 13 | 2 → 3 / 7 | 2 → 2 / 2 | partial → strong |
| `mt_add_peer` | 29 → 29 | 16 → 16 / 48 | 48 → 48 / 74 | stays partial |
| `mt_clear_lmk` | 12 → 12 | 0 → 0 / 0 | 0 → 0 / 0 | strong (unchanged) |
| `mt_copy_peer` | 16 → 16 | 3 → 3 / 5 | 15 → 15 / 18 | partial → strong |
| `mt_deinit` | 13 → 13 | 3 → 3 / 17 | 36 → 36 / 50 | stays partial |
| `mt_del_peer` | 26 → 26 | 9 → 9 / 11 | 23 → 23 / 25 | partial → strong |
| `mt_fetch_peer` | 20 → 20 | 6 → 6 / 8 | 25 → 25 / 31 | partial → strong |
| `mt_get_key_idx.constprop.0` | 12 → 16 | 2 → 3 / 5 | 18 → 18 / 20 | partial → strong |
| `mt_get_lmk` | 15 → 16 | 2 → 3 / 5 | 8 → 9 / 9 | partial → strong |
| `mt_get_peer` | 15 → 16 | 3 → 4 / 6 | 8 → 9 / 9 | partial → strong |
| `mt_get_peer_info` | 15 → 15 | 3 → 3 / 5 | 7 → 7 / 7 | partial → strong |
| `mt_get_peer_num` | 13 → 13 | 1 → 1 / 3 | 3 → 3 / 3 | partial → strong |
| `mt_get_user_oui` | 12 → 12 | 1 → 1 / 3 | 2 → 2 / 2 | partial → strong |
| `mt_get_version` | 12 → 12 | 1 → 1 / 3 | 2 → 2 / 2 | partial → strong |
| `mt_init` | 12 → 12 | 2 → 2 / 6 | 14 → 14 / 21 | partial → strong |
| `mt_is_peer_exist` | 15 → 15 | 3 → 3 / 5 | 11 → 11 / 11 | partial → strong |
| `mt_mod_peer` | 24 → 24 | 10 → 10 / 16 | 31 → 31 / 32 | partial → strong |
| `mt_recv_cb` | 12 → 12 | 1 → 1 / 1 | 2 → 2 / 2 | strong (unchanged) |
| `mt_register_recv_cb` | 12 → 12 | 1 → 1 / 3 | 2 → 2 / 2 | partial → strong |
| `mt_register_send_cb` | 12 → 12 | 1 → 1 / 3 | 2 → 2 / 2 | partial → strong |
| `mt_send` | 30 → 30 | 11 → 11 / 15 | 28 → 28 / 28 | partial → strong |
| `mt_send_cb` | 17 → 17 | 3 → 3 / 7 | 11 → 11 / 19 | partial → strong |
| `mt_set_lmk` | 24 → 24 | 6 → 6 / 8 | 35 → 35 / 41 | partial → strong |
| `mt_set_peer_rate_config` | 73 → 73 | 38 → 38 / 52 | 117 → 117 / 137 | partial → strong |
| `mt_set_pmk` | 12 → 12 | 1 → 1 / 3 | 2 → 2 / 2 | partial → strong |
| `mt_set_user_oui` | 12 → 12 | 1 → 1 / 1 | 2 → 2 / 2 | strong (unchanged) |
| `mt_set_wake_window` | 12 → 13 | 1 → 2 / 2 | 5 → 5 / 5 | partial → strong |
| `mt_unregister_recv_cb` | 12 → 12 | 0 → 0 / 0 | 0 → 0 / 0 | strong (unchanged) |
| `mt_unregister_send_cb` | 12 → 12 | 0 → 0 / 0 | 0 → 0 / 0 | strong (unchanged) |
| `wifi_sta_restore_default_mac_wrapper` | 12 → 12 | 0 → 0 / 0 | 0 → 0 / 0 | strong (unchanged) |
