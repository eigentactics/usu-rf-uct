<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mt_get_key_idx.constprop.0 0x3a -> 0x3e, v2: all 25 key indices masked through a mask-bit leak

Status: **approved** by review 70's re-review (`../REVIEW-70.md`, "Re-review: item 4 v2"), with its three
text notes folded in. Author: keyidx-construct (Claude), 2026-12-22.

**Timing reliance (2026-12-22 keyidx ruling).** The construction relies on timing that is possible but
not typical:
- one interrupt taken with mepc in {0x18, 0x1a} of `ieee80211_mt_key_set_mask`;
- no tick time-slice in the few instructions between H being selected (step 7) and its disinherit.

The coordinator's 2026-12-22 (keyidx) ruling says that the existence of such a schedule suffices for
in-domain reachability.

This replaces the rejected
`CONSTRUCTION-mt_get_key_idx-0x3a.md` (review 70 item 4: its lost-increment schedule reaches at most 23
adds with the default encrypt limit 7). It writes out review 70's route (c), the mask-bit leak. Route (a)
is discussed at the end and is not claimed. Checker: `keyidx_leak_sim.py` (this directory).

Pins: libespnow.a `5e122758…c226` (members `manatick.o` for `mt_*`, `espnow.o` for `esp_now_*`) and
libnet80211.a `ce1d11b7…1290` (member `ieee80211_supplicant.o` for `ieee80211_mt_key_*`), as listed in
`sdk/c3-radio-archives.sha256`. Offsets are section offsets in those members. FreeRTOS and adapter
citations refer to ESP-IDF v6.1.1 (`components/freertos/FreeRTOS-Kernel`,
`components/esp_wifi/esp32c3/esp_adapter.c`).

## The arm and what it needs

`mt_get_key_idx.constprop.0` tries k = 24 down to 0. For each k it asks `ieee80211_mt_key_is_mask(0, k)`
and, if that answers 0, `ieee80211_mt_key_is_mask(1, k)`. It returns the first k free on both
interfaces. The arm 0x3a -> 0x3e (loop exhausted, result 0xffff) therefore needs each of the 25 bits set
in the interface-0 mask word, or clear there and set in the interface-1 word. Those words are
`g_ic+456` and `g_ic+460`. Every answer sequence that exhausts the loop has this form, so one
construction covers cases 1, 5, 9 (interface 0 everywhere), case 15 (interface 1 everywhere) and the
per-call patterns of 16 and 17.

Sequential use cannot get there. A peer's bit is set only by `mt_set_lmk` (at +0x50) when an encrypted
peer is added. `mt_add_peer` refuses a 21st peer (peer count P at `g_mt+36`, checked at 0x5c) and an
encrypted peer once the encrypted count E (`g_mt+40`) reaches `g_wifi_menuconfig+80` (0x1da..0x1e4). That
limit is 7 by default. Without concurrency at most 7 bits are set (`keyidx_leak_sim.py`, sequential
control).

## Retail facts the schedule uses

R1. **The mask update is a plain read-modify-write.** `ieee80211_mt_key_set_mask(i, k)` loads the
interface word at 0x16, ORs in bit k at 0x18 and stores at 0x1a. `ieee80211_mt_key_clear_mask(i, k)`
loads, ANDs out bit k and stores, at 0x10..0x1e. Neither disables interrupts. The only call of
`set_mask` is `mt_set_lmk` +0x50, with i = the new peer's interface byte (+9) and k = the index that
`mt_get_key_idx` returned at +0x38. The only call of `clear_mask` is `mt_clear_lmk` +0x26 (tail call),
with i = the peer's interface byte and k = the index byte at key state +186.

R2. **Delete clears the bit and decrements both counters.** `mt_del_peer` finds the node by MAC and
unlinks it (0x8c..0x10c). If the node has key state (+20), it calls `mt_clear_lmk`: `ic_del_key`, then
`clear_mask`. It then frees the key state and decrements E (0xc2..0xc6). Finally it frees the node and
decrements P (0xe2..0xe6). In libpp, `ic_del_key` is a tail call to `wDev_remove_KeyEntry`, which
clears three bitmap bits and tail-calls `hal_crypto_clr_key_entry`. That function writes MMIO
registers. Nothing on this path blocks or takes a lock: the adapter `_free` (+176) is a heap free.

R3. **The add re-reads the list after `mt_set_lmk`.** `mt_add_peer` calls `mt_set_lmk` at 0x2b6. Only
after that does it read head and tail (0x2fc/0x300) and link the node. If the list is empty, it
requires tail, P and E all to be 0, or it hangs at 0x340/0x380/0x3c0. It then does P += 1
(0x3d2..0x3da) and E += 1 (0x3e4..0x3ea). Between its entry checks and the link it holds no pointer
into any other node. The only list access in that span is `mt_is_peer_exist` at 0x13c, which returns
a flag.

R4. **The lock result is ignored.** `esp_now_add_peer` and `esp_now_del_peer` take `g_espnow_lock`
through adapter `_mutex_lock` (+84) at 0x7e..0x80 and do not test the result. They release it through
`_mutex_unlock` (+88) at 0xdc..0xde. The lock is created lazily through `_recursive_mutex_create`
(+76) at 0x28. In the adapter, `_mutex_lock` is `xSemaphoreTakeRecursive(m, portMAX_DELAY)` and
`_mutex_unlock` is `xSemaphoreGiveRecursive(m)` (esp_adapter.c:196-204). `xQueueGiveMutexRecursive`
returns pdFAIL without effect when the caller is not the holder (queue.c ~773).

R5. **Aborted mutex waits (12-18 ruling: portMAX_DELAY waits can fail).**
- `xTaskAbortDelay(H)` removes a blocked H from the event list, sets `ucDelayAborted` and adds H to its
  ready list with `prvAddTaskToReadyList` (vListInsertEnd). It yields only if H's priority is above the
  caller's (tasks.c 3122-3198).
- When H next runs inside `xQueueSemaphoreTake`, `xTaskCheckForTimeOut` returns pdTRUE for the abort.
  The mutex is still held, so H calls `vTaskPriorityDisinheritAfterTimeout` on the holder, in H's own
  context, and returns errQUEUE_EMPTY (queue.c 1925-1950, single-core `queueUSE_LOCKS` path). The
  recursive take then returns pdFAIL (queue.c 835-847).

R6. **Ready-list order.** Review 70 accepted this: after the abort, H is the next pick in the p+1 ready
list, ahead of the inheriting holder. The holder entered that list when it inherited and became
pxIndex when it was selected. vListInsertEnd puts H immediately before pxIndex, and
`listGET_OWNER_OF_NEXT_ENTRY` advances past the holder and the sentinel to H. The checker models this
and includes a mutant that picks the holder first.

R7. **No application callback points on the path.** The success paths of `esp_now_add_peer`,
`mt_add_peer`, `mt_set_lmk`, `esp_now_del_peer` and `mt_del_peer` make only these calls:
- adapter calls: mutex, alloc and free;
- memset and memcpy;
- `ieee80211_espnow_get_init_flag`, `esp_wifi_sta_pmf_enabled` and `wifi_ap_pmf_enabled`, which are
  leaves with no calls;
- `wpa_crypto_funcs+16`, ESP-IDF's own `aes_128_encrypt`;
- `ic_set_key` and `ic_del_key`. These reach `wDev_Insert_KeyEntry` / `wDev_remove_KeyEntry` and
  `hal_crypto_*`, which do register writes, memcpy and `hal_crypto_enable`.
- `hal_crypto_set_key_entry`, when the key pointer is not word-aligned (0x24..0x52). It allocates a
  word-aligned copy through adapter +360, memsets and copies into it, and continues. If the allocation
  fails, it logs and continues. This does not block, and the execution chosen here has no allocation
  failure.

`ieee80211_regdomain_check_channel` is skipped for channel 0. Every log call (+332/+340) sits on an
error branch. None of these callees blocks, takes the ESP-NOW lock, or touches `g_mt` or the mask
words.

## Setup (public APIs, default sdkconfig)

1. `esp_wifi_init(&WIFI_INIT_CONFIG_DEFAULT())`, then `esp_wifi_set_mode(WIFI_MODE_APSTA)` (STA alone is
   enough for the interface-0 patterns), then `esp_wifi_start()` and `esp_now_init()`. The encrypt limit
   is the default 7. There is no hand-written config and no non-default Kconfig.
2. Three application tasks on the single core: L at priority p, H at p+1 and A at p+2, for example
   5, 6 and 7. Any values with p+2 below the system tasks the schedule doesn't involve will do. H and A
   each block on their own binary semaphore (`evH`, `evA`).
3. Two interrupt sources give those semaphores from an ISR with a yield request. An example is two
   GPTimer alarms (public `driver/gptimer.h`), whose callbacks call `xSemaphoreGiveFromISR` and return
   the higher-priority-woken flag. The FreeRTOS tick waking a `vTaskDelay` works too.
4. Every peer is a unicast MAC with `encrypt = true`, an arbitrary LMK, `channel = 0` and `ifidx` 0 or 1.
   The peer-info structs belong to the calling task, and no other task touches them during a call
   (no W-APP-RACE).

Starting state: no peers, P = E = 0, both mask words 0. `ieee80211_ifattach` zeroes them during
`esp_wifi_init`. The state is reached from boot by the calls above alone.

## One leak cycle

State before: one live encrypted peer X on interface i with key index kX, and P = E = 1. L adds peer Y
(a different MAC, same interface i):

| step | running | what happens |
|---|---|---|
| 1 | L (p) | `esp_now_add_peer(Y)` takes `g_espnow_lock` (free). |
| 2 | interrupt 1 | Lands anywhere while L holds the lock, before L reaches `set_mask` 0x16. It gives `evH`; H (p+1) preempts L. |
| 3 | H (p+1) | `esp_now_del_peer(X)` blocks on the lock. L inherits p+1. Only L is ready at p+1 (A is blocked), so L runs. |
| 4 | L (p+1) | Passes the checks: P = 1 ≤ 19, Y not present, E = 1 < 7. `mt_get_key_idx` returns kY, the highest index free on both interfaces. `mt_set_lmk` enters `set_mask(i, kY)` and executes the load at 0x16: the word holds kX's bit. |
| 5 | interrupt 2 | Taken with mepc = 0x18 or 0x1a, after the load and before the store. It gives `evA`; A (p+2) preempts L. The interrupted context (a1 = the loaded word) is saved. |
| 6 | A (p+2) | `xTaskAbortDelay(H)` returns pdPASS (R5); A blocks on `evA` again. |
| 7 | H (p+1) | Selected ahead of L (R6). Its take returns pdFAIL, and L is disinherited to p. The ignored result (R4) lets it run `mt_del_peer(X)`: unlink (the list is now empty), clear kX in word i, E = 0, P = 0. Its unlock fails without effect. H blocks on `evH`. |
| 8 | L (p) | Resumes at 0x18/0x1a and stores the stale word with kY's bit ORed in. This sets kX's bit again. `ic_set_key`, then the link at 0x2fc: the list is empty and P = E = 0, so no hang (R3). Then P = 1, E = 1, and the unlock succeeds. |

State after: one live encrypted peer Y with index kY, P = E = 1. The mask word i now holds kX, which no
peer owns, and kY. Each cycle leaks one index and leaves the counters unchanged. Two MACs alternate
(X, Y, X, …), since each cycle's X has been deleted before the next add.

## Building any interface pattern

Indices are handed out in descending order (24 first), so the plan walks k = 24 … 0. `assign[k]` is
the interface that must hold bit k.

- **k = 24:** add a peer on `assign[24]` sequentially. It gets index 24.
- **`assign[k]` equal to the live peer's interface:** run one leak cycle on that interface. The new peer
  gets k, and the old peer's index stays set.
- **`assign[k]` different from the live peer's interface:** run one leak cycle on the live peer's own
  interface. The new peer takes k, and the old index stays set. Then delete that new peer sequentially,
  which frees k. Then add a peer on `assign[k]` sequentially; it gets k.

After k = 0 the live peer holds index 0, so all 25 indices are set as assigned, with P = E = 1.
Cases 1, 5 and 9 need 1 sequential add plus 24 cycles, which is 25 adds and 24 aborted deletes.

## The final add

L calls `esp_now_add_peer(Z)` for one more encrypted peer, with no concurrency. P = 1 passes 0x5c, and
E = 1 < 7 passes 0x1e4. `mt_get_key_idx` finds every index masked and takes 0x3a -> 0x3e, returning
0xffff. `mt_set_lmk` returns 0x3068 (0x46 -> 0x140), and the add fails with ESP_ERR_ESPNOW_FULL. With
the interface-0 pattern, the 25 `is_mask` calls all answer 1. With the interface-1 pattern, 50 calls
answer 0, 1, 0, 1, …

## In domain, no UB, no held behaviour

- **Concurrency.** Concurrent `esp_now_*` callers, application tasks at any priority and aborted
  portMAX_DELAY lock waits are in domain (2026-12-18 rulings; a1222-fix ruling of 2026-12-22). Interrupts
  are taken at instruction boundaries of task code that runs with interrupts enabled. No critical
  section covers `set_mask` or its callers (R1, R7). The schedule needs one interrupt with mepc in
  {0x18, 0x1a}: a two-instruction window, but a possible one. It also needs no tick time-slice between
  H being selected in step 7 and H's disinherit, a few instructions later. The claim is that such an
  execution exists, not that it happens often.
- **No undefined behaviour.** No freed object is touched:
  - L holds no pointer into X (R3).
  - H unlinks and frees X before L reads head and tail.
  - L's node is unlisted until step 8.
  - The hardware key entries of kX (cleared by H) and kY (set by L, after H) are distinct.

  H's failed give is defined behaviour (R4). There is no deinit, no call before init and no app race
  on argument memory.
- **Interfaces.** Every `ifidx` is 0 or 1. The construction does not use any other `ifidx`.
- **Other writers of the mask words.** By name, the writers are `set_mask` and `clear_mask`. Their only
  callers are `mt_set_lmk` and `mt_clear_lmk` (R1). Re-review 70 ran three checks over net80211,
  espnow, pp, core, mesh, wapi and smartconfig:
  - **(i) Addend-resolved references** to g_ic+0x1c0..0x1df. The hits are +448 (a store), +452 (a
    callback slot) and +464 (the ESP-NOW init flag). None falls in 456..463.
  - **(ii) Functions that reference g_ic and also use the `addi …,112` index idiom.** Only the four
    `ieee80211_mt_key_*` helpers.
  - **(iii) Non-stack stores at displacement 456..463.** `ieee80211_action_vendor_spec_attach` (base
    g_ic; called by `ieee80211_ifattach` at init, where it zeroes both words) and libpp `pm_*`
    (bases g_pm / g_pm_cfg).

  **Blind spot.** A displacement-only scan misses the indexed form the helpers themselves use (base
  g_ic plus a computed (112+i)*4, displacement 8). The checks do not exclude a store through an
  escaped `ic` pointer with a variable index. That is acceptable for an existence claim: the schedule
  calls only `esp_now_add_peer` and `esp_now_del_peer`, and the execution chosen has no ESP-NOW traffic,
  so any other writer would have to write the ESP-NOW key mask unprompted.

## Checker

`python3 evidence/c3-snowball-08/audit-a1222/libespnow/keyidx_leak_sim.py [--verbose]`. It uses the
standard library only.

It models the retail updates above at the instruction boundaries that matter:
- the `set_mask` load and store as separate steps;
- the counter read-modify-writes;
- the delete;
- the link-time hang checks.

It also models the single-core FreeRTOS behaviour the schedule uses: priorities, preemption, mutex
inheritance, `xTaskAbortDelay` with disinherit-after-timeout in the waiter's context,
vListInsertEnd/pxIndex ready-list order, and a failing non-holder give. It replays the schedule with
the two interrupts as hooks and checks the outcomes.

Output (2026-12-22):

```
PASS construction (all on interface 0): masks if0=0x1ffffff if1=0x0000000; before the final add P=1 E=1 (checks: P<=19, E<7); final add -> 0x3068, 25 is_mask calls, arm 0x3a->0x3e taken 1x; aborted deletes 24; esp_now_* calls 26
PASS construction (all on interface 1): masks if0=0x0000000 if1=0x1ffffff; ... 50 is_mask calls, arm 0x3a->0x3e taken 1x; aborted deletes 24; esp_now_* calls 26
PASS construction (alternating 0/1): masks if0=0x1555555 if1=0x0aaaaaa; ... 37 is_mask calls ...; esp_now_* calls 74
PASS construction (200 random per-index interface assignments)
PASS control: interrupt before the load (mepc = set_mask 0x16) does not reach the arm: final add -> 0x0, masked bits 2
PASS control: interrupt after the store (set_mask 0x1c) does not reach the arm: final add -> 0x0, masked bits 2
PASS control: no xTaskAbortDelay (H waits for the lock) does not reach the arm: final add -> 0x0, masked bits 2
PASS control: mutant ready order: L resumes before H does not reach the arm: final add -> 0x0, masked bits 2
PASS control: sequential adds mask at most 7 indices: 7 adds succeeded, 7 bits
INFO route (a) DP: encrypt limit 7: at most 23 adds (26 needed)
INFO route (a) DP: encrypt limit 8: at most 25 adds (26 needed)
INFO route (a) DP: encrypt limit 9: at most 26 adds (26 needed)
RESULT OK
```

The controls show which premises carry the result. The arm is not reached if the interrupt misses the
load-store window, if H is not aborted, or if L resumes before H. The DP lines re-run review 70's
`keyidx_dp.py` and match its numbers (23 at limit 7, 26 at limit 9).

The model is an argument aid, not an emulation of the retail bytes. The retail behaviour it encodes is
R1-R7, each cited above. The witnessing cases' retail run is unchanged.

## Route (a), hand-written `espnow_max_encrypt_num` ≥ 9: plausible, not claimed

- **What holds.** `wifi_menuconfig_init` copies `cfg+140` (`espnow_max_encrypt_num`) to
  `g_wifi_menuconfig+80` at 0x1c6..0x1ce, with no range check there. ESP-IDF's `esp_wifi_init` does not
  check the field either. Under the 2026-12-18 hand-written config ruling, an app-written 9 is in
  domain. The Kconfig range for the C3 is 0..17, so 9 is also Kconfig-legal. With limit 9, the
  one-level lost-increment schedule reaches 26 adds (DP above).
- **Not done.** That schedule's per-round batches are not written out here. Nor is a reader census of
  `g_wifi_menuconfig+80`: some other reader could reject or clamp the value at init or in
  `esp_now_init`.
- **Status.** Route (c) needs neither, and it works with the default config, so route (a) is recorded
  only as an alternative.

## Effect if approved

The six witnessing cases (1, 5, 9, 15, 16, 17) get an in-domain state again. The labels written by
`label_key_idx.py` (on the a1222-fix branch) and their `oracle/rv32/domain_overrides.json` entries can
then be removed. The coordinator's integration does that, and the body's strength is regraded.
