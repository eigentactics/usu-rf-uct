<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
<!-- Copy of the review-70 verdict (independent Claude reviewer, coordinator-run, 2026-12-22). The
reviewer's local retail listings, scripts and mutants are not published. -->
# Review 70: audit A-1222 fix proofs (branch claude/a1222-fix 206224bb)

Reviewer: independent Claude reviewer (review 70), 2026-12-22. Read-only on the worktree; all work in
~/scratch/review-70/ (tree export `tree/`, retail listings `dis/` (not for git), scripts `work/`,
mutants `mut/`). Archive hashes checked against `sdk/c3-radio-archives.sha256` (libespnow 5e122758…,
libphy 65d3591a…). ESP-IDF at ~/esp/esp-idf is v6.1.1 (shallow clone). Every claim below was re-derived from
retail `objdump -dr`, ESP-IDF source, or the TRM PDF (sha256 90ef8256…7423, the copy the author cites). I did not
start from the authors' conclusions. Held material: none of these items needed any (0 held items referenced).

| # | Item | Verdict |
|---|---|---|
| 1 | libespnow/PROOF-P-abort-pmp-null.md | **APPROVE** (non-blocking scope notes) |
| 2 | libespnow/PROOF-pre-init-espnow.md | **APPROVE** |
| 3 | libespnow/PROOF-mt_set_peer_rate_config-null-args.md | **APPROVE** (one question on the labels, not the proof) |
| 4 | libespnow/CONSTRUCTION-mt_get_key_idx-0x3a.md | **CHANGES**: as written the schedule cannot reach 25 indices |
| 5 | libphy/PROOF-set_rx_sense-domain.md (+ srx_domain.py) | **CHANGES** (minor): add the concurrency premise for g_dynamic_cs+8 |
| 6 | libsmartconfig/PROOF-w49-global-facts.md | **APPROVE** |
| 7 | libsmartconfig/PROOF-esp_smartconfig_start_local-0x222.md | **APPROVE** |
| 8 | libsmartconfig/PROOF-esp_smartconfig_start_local-0xee.md | **CHANGES**: the question is answered (yes, out of domain), but the stop premise fails in domain |
| 9 | libsmartconfig/PROOF-sc_PackCallback-0x82.md | **APPROVE** |
| 10 | libmesh/PROOF-mesh_get_subnet_nodes_num-nonnull.md | **CHANGES**: incomplete (P-39 open). What closes it is below |
| S | Four screen fixes' controls | **PASS**: every mutation caught. One value-set issue under the later a1222-fix ruling |

## 1. [P-abort-PMP]: APPROVE

Checked:
- **TRM v1.4 text.** §1.8.2 (no static priority; "succeed if it matches at least one … exception if matches
  none"), §1.8.3 (M-mode is permitted by default, a locked entry is enforced, the lock is cleared only by CPU reset,
  a load without R faults with mtval), and Register 1.10 mcause (0x5 PMP Load, 0x7 PMP Store) are quoted
  accurately. Figure 3.2-1 shows 0x0000_0000 as Reserved.
- **ESP-IDF source.** `cpu_region_protect.c` (C3) sets entry 0 `PMP_ENTRY_SET(0, SOC_DEBUG_LOW, PMP_L|PMP_TOR)`,
  with SOC_DEBUG_LOW 0x20000000, and no preprocessor guard. It is in the unconditional `srcs` of
  esp_hw_support/CMakeLists.txt:27. The call chain is `bootloader_init_mem()` (`#if !BOOTLOADER_BUILD || …`) ←
  `system_early_init()` (`#if !CONFIG_SECURE_ENABLE_TEE`) ← `call_start_cpu0()`. The ESP-TEE menu depends on
  C6/H2/C5/C61 only. Entry 1 starts at 0x20000000 (TOR), so a NULL+small address matches entry 0 alone.
- **Built image.** I disassembled `esp_cpu_configure_region_protection` in a real v6.1.1 C3 image
  (c3_diagnostic.elf). It writes 0x8000000 (0x20000000 >> 2) to pmpaddr0 and sets 0x88 (L|TOR) in pmpcfg0.
- **Nothing reprograms the PMP.** A grep of `components/` for pmpaddr/pmpcfg/PMP_ENTRY* finds only csr.h, the
  per-target region files, other targets' `sleep_cpu.c` (C5/C6/C61/H2/H21/H4/P4/S31), esp_tee and lp_core. The C3's
  `lowpower/port/esp32c3/sleep_cpu.c` has no PMP code. I also scanned the disassembly of all 14 pinned C3 radio
  archives for pmpcfg/pmpaddr/CSR 0x3a0-0x3bf and found 0 hits. Control: the same regex hits the built image's
  region-protect function.
- **The trap is terminal.** vectors.S sends mcause < 0x80000000 to `panic_from_exception` =
  `xt_unhandled_exception`, then `panic_handler`, then `esp_panic_handler`. The only return is the
  debugger-attached path. That path re-executes the same instruction (mepc unchanged), so the load still never
  completes, and an attached JTAG debugger is outside the domain anyway.

Non-blocking notes. The author may add a sentence for each:
- **Scope.** "Any sdkconfig in the domain" is correct only because the 12-22 ruling puts non-default Kconfig out
  of domain.
  - The one non-default route I found is CPU power-down light sleep. PM_POWER_DOWN_CPU_IN_LIGHT_SLEEP defaults
    to y on C3, but CPU PD happens only through `esp_pm_configure()`, which returns ESP_ERR_NOT_SUPPORTED unless
    CONFIG_PM_ENABLE=y (default n). The cpu_pd_mem buffer is set only by `sleep_cpu_configure` /
    `esp_sleep_cpu_retention_init` (private).
  - After CPU PD, the PMP is restored only by the retention DMA. TRM §9.5 says it saves "CPU registers (428
    words)" without listing the PMP CSRs.
  - State that this path is out of the default domain and not covered.
- **The bootloader is the same v6.1.1 build.** The app's writes to a locked entry would be ignored, so an older
  bootloader that locked entry 0 differently is not covered. It is out of the pinned build, but say so.
- **A board test is optional.** The TRM and source citations meet the ruling's "cited from the TRM" option. If
  wanted, run the author's one-line test with the default sdkconfig.

## 2. Pre-init lemma: APPROVE

- **Callers.** I re-ran the relocation census over all 17 archives. The calls into mt_register_send_cb,
  mt_register_recv_cb, mt_get_user_oui, mt_add_peer, mt_mod_peer, mt_set_lmk and mt_get_key_idx.constprop.0 are
  exactly the R_RISCV_CALLs in the table. There are no other relocations, no ROM aliases and no ESP-IDF source
  hits.
- **Entry sequence.** I checked it on all seven wrappers: add_peer, unregister_send_cb, register_send_cb,
  register_recv_cb, get_user_oui, mod_peer and set_peer_rate_config.
  - Each loads g_espnow_lock and P = g_osi_funcs_p.
  - If the lock is absent, the load of the adapter word at P+76 runs before anything else.
  - Otherwise, at L: P is reloaded, then the word at P+84 is loaded.
  - Every path to a listed class A/B site or an mt_ call passes one of these two loads.
- **W1.** The only by-name store to g_osi_funcs_p in any C3 archive is libnet80211 `wifi_osi_funcs_register`
  +0x60. ESP-IDF source only defines the symbol (esp32c3.rom.ld:828).
- **The lemma's two cases are sound.** Concurrent registration only turns case 1 into a trap at 0x4c, or leaves
  case 2 unchanged.

## 3. mt_set_peer_rate_config 0xe / 0x2a: APPROVE

- **One caller.** The only reference is `esp_now_set_peer_rate_config` +0x252.
- **What reaches it.** Every path to 0x24e passes `0xd4 beqz s0` (config) and `0x198 bnez a0` with s3 = the
  malloc(36) result.
  - I checked every write of s0 and s3 in the listing. 0x9a, 0xc8/0xcc, 0xee, 0x11c/0x120, 0x140, 0x16c, 0x1a0,
    0x1ce/0x1d2 and 0x206 all lie on paths that return.
  - Between 0x198 and 0x24e the only call is mt_get_peer, which preserves s registers under the psABI.
- **Callee entry.** 0xe branches on a1 non-zero, 0x28 copies a0 to s2, then 0x2a branches on a0 zero. Both NULL arms are infeasible.

Question for the coordinator, about `label_rate_config.py`'s field labels (rate > 42, phymode > 6,
phymode 0 && rate ∉ {41, 42}), not about this proof:
- These labels rest on the caller's checks of `*config`, which is app memory. The caller re-reads it at 0x1e8,
  and the callee reads it again.
- Another app task writing `*config` between the check and the read is a C data race in the application.
- No ruling yet says that app-side data races on argument memory are out of domain. Please confirm.

## 4. mt_get_key_idx 0x3a construction: CHANGES

The arm's domain question is real, and the mechanisms are right:
- The adapter's `_mutex_lock` is xSemaphoreTakeRecursive(portMAX_DELAY), and its result is ignored at add_peer
  0x80.
- `_mutex_unlock` from a non-holder returns pdFAIL (esp_adapter.c:196-203).
- The counter read-modify-writes are at 0x3d2/0x3da (peer count, checked against 19 at 0x5c) and 0x3e4/0x3ea
  (encrypted count, checked E < menuconfig+80 at 0x1e4).
- One preempted L, plus an aborted H at p+1 above it, does run before L. When A unblocks, H is the next pick in
  the p+1 ready list. That follows from vListInsertEnd relative to pxIndex.

**But the schedule as written does not reach 25 indices with the encrypt limit of 7.**
- A round preempts one L in W1 (0x3d2..0x3da) with a batch of a H-adds and in W2 (0x3e4..0x3ea) with a batch of b.
- The H-adds of either window all pass the encrypted check against the stored count, so a + b ≤ 7 − E.
  W1-batch encrypted increments are not lost: L reloads E at 0x3e4.
- The round adds 1 + a + b peers and moves (E, P) to (E + a + 1, P + 1 + b).
- An exhaustive DP over all such rounds (`work/keyidx_dp.py`) gives at most **23** adds for limit 7. The proof
  needs 26: 25 masked peers and a 26th add that passes both checks.
- The text's "one round adds 1 + (7 − e) … alternating rounds keep both counters below their limits" is the
  step that fails: every peer saved from the peer count costs encrypted count.

Any of these would fix it. Each needs its own schedule written out and re-reviewed:
- **(a) A hand-written wifi_init_config_t.** espnow_max_encrypt_num ≥ 9 (12-18 ruling). It is cfg+140, copied
  to g_wifi_menuconfig+80 by wifi_menuconfig_init at 0x1c6..0x1ce with no range check. The same DP gives 26 at 9.
- **(b) Nested preemption (a chain of aborted adders).** One round can then add about 20 peers for +1 peer count
  and +2 encrypted count. Simultaneous waiters raise the holder's inherited priority, so the abort timing must
  be spelled out.
- **(c) A mask-bit leak.** I think this is the simplest: L is preempted inside `ieee80211_mt_key_set_mask`
  between the load at 0x16 and the store at 0x1a while an aborted H runs `esp_now_del_peer(X)`. `mt_del_peer` reaches
  `mt_clear_lmk`, which clears k_X and decrements both counters. L's store then restores k_X. Each add/delete
  cycle leaks one index with the counters unchanged, and 24 cycles plus one live peer mask 0..24.

Until one of these is approved, label cases 1, 5, 9, 15, 16 and 17 as the construction itself prescribes.

## 5. set_rx_sense: CHANGES (minor)

Verified:
- The set_rx_sense callers are `reset_cs_thres` +0x22 (li -99), `update_cs_thres` +0x6e and librftest +0x1c42
  (cert-test only). There is no C3 ROM alias; only C2 has one.
- `.data.g_dynamic_cs` bytes are 9d bf 00 0f …. `.LANCHOR18` is symbol 13 in section 102 (=.data.g_dynamic_cs).
  It has 5 relocations, all in reset/update_cs_thres, and the global name has none.
- `read_hw_noisefloor` lies in [-1024, -1].
- The 0x1c8/0x202 CFG and register-liveness argument holds. a4 is written only at 0x2a/0x32, 0x126..0x132 and
  0x210+, the last two on return paths. a5 is not written on the paths to 0x1c8.
- `srx_domain.py` re-run locally (pinned unicorn) gives output byte-identical to `srx_domain.json`.

Gap: Premise 1 handles another task's `reset_cs_thres`, which passes a constant, but not two concurrent
`update_cs_thres` executions.
- update_cs_thres stores the unclamped v at 0x54. It stores the clamped value at 0x5c only when v is out of range,
  then reloads +8 at 0x6a.
- If A (in range, so no 0x5c store) and B (out of range) run on equal-priority tasks, time slicing can put B's
  0x54 between A's 0x54 and A's 0x6a. A then passes B's unclamped value.
- update_cs_thres's only caller is `sta_recv_mgmt`, reached from `sta_input`. sta_input is called by
  `sta_rx_cb`, `ampdu_dispatch` and the `net80211_funcs` slot (ROM).
- The proof must show that these all run on one task (the rx/pp task, including any A-MPDU reorder-timeout flush
  path), or state "assumes default task priorities" with the distinct-priority argument.

With that paragraph added: approve.

## 6. g_SC_Select / g_ET_TimeOut facts: APPROVE

- **References.** I re-derived them from relocations in every member of the 17 archives.
  - The only store to `.LANCHOR2` is in `esp_smartconfig_set_type_local` 0x1c, guarded by an unsigned 3 < s0 branch, and s0 is
    unchanged since 0x6.
  - The loads are exactly the ones listed.
  - In sc_channel_timer_cb_local, a4 is used only at 0x3c and s0 only at 0x64.
  - The only store to g_ET_TimeOut is in `esp_esptouch_set_timeout_local` 0x20, clamped to ≥ 15.
  - That function is referenced only by `esp_esptouch_set_timeout`, and the public uint8_t argument gives ≤ 255.
- **Initial values.** 02 00 00 00 and 2e 00 00 00.
- **Other references.** None in ESP-IDF sources or the C3 ROM ld.

## 7. esp_smartconfig_start_local 0x222: APPROVE

- 0x206 loads g_SC_Select.
- `.L313` is reached only from 0x210's taken arm (a5 > 2). 0x21e is a `j`, so there is no fall-in.
- a5 is not written between 0x206 and 0x222.
- With item 6, a5 = 3 at 0x222.

## 8. esp_smartconfig_start_local 0xee: CHANGES

**Answer to the author's question.**
- Yes: a second `esp_smartconfig_start` after SC_STATUS_LINK_OVER without `esp_smartconfig_stop` breaks the
  documented precondition.
- esp_smartconfig.h @attention 2 says "please call esp_smartconfig_stop first". The stop doc says "Whether
  connect to AP succeed or not, this API should be called to free memory taken by smartconfig_start".
- Together they say that every start must be followed by a stop before the next start, whatever the outcome.
  LINK_OVER is a sniffer status, not the end of the API run: buffers are still held and the event handler is
  still registered.
- So, under the 12-22 ruling, the run is still active. Retail agrees: status ≠ 0 makes start return -1.

**The gap.**
- §1/§5 derive SnifGlob+17 = 0 from "the app called esp_smartconfig_stop". That does not follow in domain:
  `esp_smartconfig_stop` can return without `esp_smartconfig_stop_local` ever running.
- `esp_wifi_ipc_internal` returns 257 (ESP_ERR_NO_MEM) when its malloc(24) (sync) or malloc(12) (async) fails.
  Allocation failure is in domain under the 12-18 ruling.
- It also returns early when `wifi_init_completed()` is false, for example a stop after esp_wifi_stop/deinit
  followed by re-init.
- In both cases +17 stays 1. A start after that "called" stop takes 0xee→0xf0.

**What the proof needs.**
- Restate the premise as the ruling's "no start while a run is active". A run is active from a start that reached
  0x230 until a `esp_smartconfig_stop_local` execution. A failed stop does not end it, so the retried start is
  still out of domain.
- The coordinator must confirm this reading.
- If instead "stop was called" is enough, the arm is in domain: the failed-stop sequence is a witness, and the
  site needs a case, not a proof.

§2-§4 (get_status needs +17 ≠ 0; the writers of +16/+17; stop_local clears +17 on every word+20 value) check out.

## 9. sc_PackCallback 0x82: APPROVE

- 0x16 loads g_SC_Select.
- .L10 writes only a7, sp and s0, and .L12 writes only a4. .L12 is reached only from 0x38, so a5 ≠ 3.
- a2 = 1 from 0xc and a1 = 2 at 0x7a, so 0x7a/0x7e leave for a5 = 1 or 2. At 0x82, a5 = 0.
- Item 6 settles the rest.

## 10. mesh_get_subnet_nodes_num non-NULL: CHANGES (incomplete by its own §3)

§1 and §2 check out:
- There are 2 callers.
- In esp_mesh_get_subnet_nodes_num, the branch on a0 non-zero at 0x64 leads to .L1662. That path tail-calls the body with a0 = s0
  at 0xd6, or builds the type-2 record (s0 at record+4) at .L1663.
- There are 40 push_to_nwk_queue sites, and spot checks found constant ids (wifi_recv_cb 22, delivery_toSelf 32).

**What closes P-39.** All of the following must hold:
1. **Store-through-argument census, transitive and anchor-aware.** It covers every callee that receives
   `mesh_nwk_task_main`'s sp+616 object and every callee that receives `esp_mesh_nwk_task_init`'s sp+72 object.
   It must show that none stores 39 to +0, or that any id-39 store comes with a non-zero +8.
2. **Every enqueue path to the nwk queue, not just `esp_mesh_push_to_nwk_queue` call sites.** This means all loads
   of the nwk queue handle global and its anchors, every adapter `_queue_send*` that uses it, and that the handle
   does not escape. It also needs a public-header check that no app-callable function posts to that queue.
   Today the grep finds no ESP-IDF declaration of push_to_nwk_queue or mesh_set_io_process.
3. **The receive side.** In `mesh_nwk_task_main`, the record at sp+436 that reaches `mesh_nwk_io_process` (+0x3392)
   is written only by a successful queue receive.
   - The proof must show what happens when the receive fails. portMAX_DELAY waits can be aborted in domain
     (review 21).
   - It must also show that no other handler writes the sp+432.. buffer between the receive and the type-2
     dispatch.
   - Otherwise a stale buffer could carry a modified +8.

**Related (screen value set; also affects this body's twins).**
- The a1222-fix ruling says g_log_level may take only values an in-domain writer stores.
- `w5x_global_overrides.json` admits 0..7 and twins to 7.
- The only by-name store to g_log_level in the 17 archives is `esp_wifi_internal_set_log_level`, which has no
  archive caller. It is declared only in esp_private/wifi.h, and ESP-IDF calls it only from esp_wifi_init with
  the CONFIG_LOG_MAXIMUM_LEVEL value. That value is 3 in the default build.
- So post-init bodies see {3}, and pre-init public calls see 0 (.bss).
- The set must become {3} for non-public bodies and {0, 3} for public ones, with 0 only together with the NULL
  adapter. Do this before any twin of this body is credited. The anchor-relative stores need the same census
  the ruling asks for.

## S. Screen-fix controls (one mutation each, run on a copy of the tree with pinned unicorn)

| Fix | Mutation | Control result |
|---|---|---|
| libphy callers table | delete `set_rx_sense` from phy_stub_callers.json (the audit's exact gap) | test_phy_stub_domain: 1 FAIL (callers_table_is_complete) + 2 ERROR |
| libphy range screen (extra) | `bad_r = []` in targets.py | test_phy_stub_domain: 2 ERROR |
| wave49 global fields | `gbad = []` in `_w49_stub_domain` | test_wave49_globals: 1 FAIL + 1 ERROR |
| w5x NULL adapter for non-public bodies | drop the `g_osi_funcs_p` gfields entry | test_w5x_stub_domain: FAIL null_adapter_labels_non_public_body_without_twin |
| w5x overrides (g_log_level etc.) | `rule = None` in the overrides loop | test_w5x_stub_domain: 3 FAIL (log_level, max_connection, scan_done) |
| w5x message fields (extra) | `msg_fields = ()` | test_w5x_stub_domain: 2 FAIL (child_mac_null, scan_done) |

Unmutated baseline: all four modules pass. Two wave49_domain tier-3 tests skip because the generated pools are
missing. Every control catches its target. The one problem is the g_log_level value set (0..7), which the later
a1222-fix ruling makes too wide (item 10). That is a data fix in `w5x_global_overrides.json` plus its control
(the test now expects a twin at 7).

## Re-review: item 4 v2 (claude/keyidx bd528bd6, CONSTRUCTION-mt_get_key_idx-0x3a-v2.md + keyidx_leak_sim.py)

<!-- Copy of the re-review (independent Claude reviewer, 2026-12-22); instruction mnemonics paraphrased. -->

**Verdict: APPROVE** (non-blocking text notes below). Under the 2026-12-22 (keyidx) timing ruling, the mask-bit
leak schedule exists in domain with the default config, and the six witnessing cases (1, 5, 9, 15, 16, 17) have an
in-domain state.

### Retail facts, re-derived (same pinned archives as above)

- **R1, the set_mask window.** `ieee80211_mt_key_set_mask` loads the mask word at 0x16, ORs at 0x18 and stores it back at
  0x1a, at g_ic + (112+i)*4 + 8, that is g_ic+456/460. Nothing disables interrupts and there is no critical section.
  - With mepc 0x18 or 0x1a, the load has completed and the stale word is in a register.
  - `clear_mask` is the same read-modify-write at 0x10..0x1e.
  - The only callers are `mt_set_lmk` +0x50 (after `mt_get_key_idx` at 0x38; 0xffff goes to 0x140, 0x3068) and
    `mt_clear_lmk` +0x26 (after `ic_del_key`).
- **R2, `mt_del_peer`.**
  - It unlinks the node. For a single node (head == tail == node, 0x8c..0x96) it stores 0 to both head (+28)
    and tail (+32), and fixes the +44 cursor.
  - If key state is present, it calls `mt_clear_lmk`, frees, and does E-- at 0xc2..0xc6.
  - It frees the node and does P-- at 0xe2..0xe6.
  - `ic_del_key` reaches `wDev_remove_KeyEntry`, then `hal_crypto_clr_key_entry`, which makes no calls. Nothing on
    this path blocks.
- **R3, `mt_add_peer`.**
  - `mt_set_lmk` runs at 0x2b6. Only afterwards does 0x2fc/0x300 read head and tail.
  - On an empty list it requires tail = 0 (else hang 0x340), P = 0 (else hang 0x380) and E = 0 (else hang 0x3c0).
    After H's delete all three hold.
  - Then P++ at 0x3d2..0x3da and E++ at 0x3e4..0x3ea.
  - ifidx > 1 is rejected at 0x108..0x10e (an unsigned compare against 1). The construction uses only 0 and 1.
- **R4, the wrappers ignore the lock result.**
  - `esp_now_del_peer` takes the lock at 0x7e/0x80 (`_mutex_lock` +84), ignores the result, then calls
    `ieee80211_espnow_get_init_flag` and `mt_del_peer` (0xcc). It unlocks at 0xdc (+88).
  - `esp_now_add_peer` does the same, with `mt_add_peer` at 0xcc.
  - By the wifi_osi_funcs_t layout, +76 is `_recursive_mutex_create`, which is the author's reading. The
    "`_mutex_create`" wording in PROOF-pre-init-espnow.md (and in my item 2) should be corrected; nothing depends
    on it.
  - The adapter maps lock to `xSemaphoreTakeRecursive(portMAX_DELAY)` and unlock to `xSemaphoreGiveRecursive`.
    `xQueueGiveMutexRecursive` with holder ≠ caller returns pdFAIL (queue.c 773).
- **R7, success-path calls.** I confirmed the call lists of mt_set_lmk, ic_set_key (→ wDev_Insert_KeyEntry: memcpy,
  hal_crypto_set_key_entry, hal_crypto_enable), mt_del_peer and the wrappers. Logs sit only on error branches. No
  callee blocks or touches g_mt or the mask words.
  - One omission: `hal_crypto_set_key_entry` mallocs (adapter +360) and copies when the key pointer is unaligned
    (0x24..0x52). A failed malloc logs and continues. This doesn't block and does no app callback, but R7 should
    list it.
  - None of these is ROM-bound in esp32c3.rom*.ld.

### FreeRTOS (ESP-IDF v6.1.1 kernel)

- C3 is single-core. Both `taskSELECT_HIGHEST_PRIORITY_TASK` variants (generic and port-optimised) use
  `listGET_OWNER_OF_NEXT_ENTRY`. `prvAddTaskToReadyList` uses `listINSERT_END` (tasks.c:380).
- **Ready order.**
  - When H blocks, L inherits and is inserted into the empty p+1 list, then selected, so pxIndex = L.
  - A preempting L from the ISR does not move that list's pxIndex.
  - `xTaskAbortDelay(H)` (tasks.c ~3140-3181) removes H, sets `ucDelayAborted`, and inserts H before pxIndex. It
    does not yield, because H's priority is below A's.
  - When A blocks, the next pick in the p+1 list is sentinel → H. H runs before L, as R6 says.
- **Abort and disinherit.**
  - `xTaskCheckForTimeOut` tests `ucDelayAborted` before the portMAX_DELAY branch (tasks.c 4178-4189).
  - In both `xQueueSemaphoreTake` variants, the timed-out empty-mutex path calls
    `vTaskPriorityDisinheritAfterTimeout(holder, highest-waiter)` when `xInheritanceOccurred`, a function-scope
    local set when H first blocked. It returns errQUEUE_EMPTY, and TakeRecursive returns pdFAIL.
  - L drops to p (no other waiters), so H runs `mt_del_peer` above L.

### Checker

`keyidx_leak_sim.py` (stdlib only) re-run with `python3 -I` gives output identical to the document.
- All constructions pass: interface 0, interface 1, alternating, and 200 random assignments.
- The four negative controls hold: interrupt before the load, after the store, no abort, holder-first ready order.
- The route (a) DP reproduces my numbers (23/25/26).
- The model rests on R1-R7, which I verified above.

### Mask-word writer scan (adequacy)

- The author's displacement-only scan is not a census. It would miss the indexed form that `set_mask` and
  `clear_mask` themselves use (base g_ic + computed (112+i)*4, displacement 8).
- I supplemented it with three checks:
  - (i) Addend-resolved references to g_ic+0x1c0..0x1df in net80211/espnow/pp/core/mesh/wapi/smartconfig: only
    +448 (store), +452 (rfid_locp cb) and +464 (espnow init flag), none in 456..463.
  - (ii) Functions that both reference g_ic and use the add-112 index idiom: only the four mt_key_*
    helpers. The other hits are unrelated constants.
  - (iii) Non-sp stores at displacement 456..463: `ieee80211_action_vendor_spec_attach` (g_ic, init zeroing) and
    libpp `pm_*` (bases g_pm / g_pm_cfg).
- **Residual.** An escaped `ic` pointer with a variable index is not excluded. For an existence claim this is
  adequate: the schedule calls only `esp_now_add_peer`/`esp_now_del_peer`, and a background writer would have to
  write the ESP-NOW key mask unprompted.
- **Requested text change (non-blocking).** State the scan's blind spot as above, and cite checks (i)-(iii) or
  their equivalent.

### Notes (non-blocking)

1. Add the hal_crypto unaligned-key malloc/log branch to R7.
2. Make the +76 naming consistent across PROOF-pre-init-espnow.md and this document (`_recursive_mutex_create`).
3. The domain relies on the 12-22 timing ruling: one interrupt with mepc ∈ {0x18, 0x1a}, and no tick slice between
   H's selection and its disinherit. State it once at the top.
