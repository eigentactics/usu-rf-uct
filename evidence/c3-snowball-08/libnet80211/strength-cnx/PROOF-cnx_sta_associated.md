<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# cnx_sta_associated 0x17c is never taken (g_ic+440 stays non-NULL across the wpa2_init call)

Author: strength-cnx (claude/n80-s-cnx2), 2026-12-20. **Status: held (private); see coordinator.** The index-bound census (cnx3, below) reached a premise that depends on a private lead. The draft is kept for the record and is not for review. §2's
writer census is open: see "Open premise" at the end. Sections 1 and 3–4 (including the UB window
under the coordinator's 2026-12-20 ruling) are complete. Archive: the pinned
C3 `libnet80211.a` (sha256 `ce1d11b7…1290`), member `wl_cnx.o`. The ESP-IDF code cited is
v6.1.1 `components/wpa_supplicant/esp_supplicant/src/` (`esp_eap_client.c`, `esp_wifi_driver.h`).
Offsets are from the named function.

| Site | Instruction | Observed | Claim |
|---|---|---|---|
| `cnx_sta_associated` 0x17c | `beqz a5,.L1025` (a5 = `lw 440(s1)`, s1 = `g_ic`) | falls through only | taken is infeasible in domain |

**Domain:**
- the coordinator's domain sentence;
- default sdkconfig;
- concurrency, app callbacks and allocation failure are in domain.

**Excluded window** (COORDINATOR-NOTES, 2026-12-18 retail-UB ruling, worded as in the 2026-12-20
"API message lifetime UB window" entry):
- **UB-1.** ESP-IDF frees the EAP state machine `gEapSm` (a nested `eap_peer_sm_deinit()`) before
  the last access to it by an outer `eap_peer_sm_init()` or `eap_peer_sm_deinit()` on the same
  task. Executions after that free are outside the domain.
- **In domain:**
  - the allocation failure or log call that triggers the nested call, and its failure arms;
  - a nested free after which the outer function makes no further access. Here such paths return
    non-zero from `wpa2_init`, so they never reach 0x178 (§4).

## 1. The window

On the path to 0x17c:
- 0x10e loads `g_ic`+440 and 0x112 tests it non-NULL.
- 0x114/0x116 load and test slot +12 of that table.
- 0x118 calls it (`jalr a5`).
- 0x11a: a zero return goes to `.L1031` (0x14e). That block calls `wifi_log` (a2 = 4, 0x15c) and
  `g_osi_funcs_p` slot 224 (`_timer_arm`, 0x176). 0x178 reloads `g_ic`+440, and 0x17c tests it.

A non-zero return at 0x11a goes to 0x11c..0x14c, which ends in a tail call (`jr a5`, 0x14c) and
never reaches 0x178. So the taken arm needs both of these:
- the slot +12 call returns 0;
- `g_ic`+440 changes from non-NULL to NULL between 0x10e and 0x178.

## 2. Who writes g_ic+440, and on which task

- **Stores (open premise, see the end).** `fieldflow.py` over the 17 pinned archives finds exactly
  two stores that name `g_ic`+440 directly:
  - `esp_wifi_register_wpa2_cb_internal` 0x16 stores a non-NULL argument;
  - `esp_wifi_unregister_wpa2_cb_internal` 0x28 stores zero.

  `g_ic` is defined in `ieee80211.o`, which also reaches it through its anchor `.LANCHOR5`.
  Neither of these two functions is in `ieee80211.o`, and the anchor-aware run over `ieee80211.o`
  finds no other store at +440. The one bulk write is `wifi_init_process`'s memset of `g_ic`,
  during `esp_wifi_init`.
- **Callers.** In the archives, only `esp_wifi_register_wpa2_cb_internal` calls `unregister`, and
  it always stores a non-NULL table straight afterwards. In ESP-IDF, the only callers are:
  - `esp_client_enable_fn`, which calls `register`;
  - `eap_client_disable_fn`, which calls `unregister`.

  ESP-IDF's remote-Wi-Fi variant is not built for the C3 default.
- **Task.** Those two functions run only as the `param.fn` of `esp_wifi_sta_enterprise_enable()` /
  `_disable()`:
  - The calls go through `esp_wifi_sta_wpa2_ent_enable_internal` / `_disable_internal` into
    `ieee80211_ioctl`.
  - The handlers `wifi_wpa2_ent_enable_process` / `_disable_process` call `fn` unconditionally.
  - `ieee80211_ioctl` runs a handler on ppTask: inline when the caller is ppTask, otherwise posted
    with `pp_post(6, …)`. This is the IPC row of the reviewed `PROOF-started.md` §C.

  `wpa_deattach()`'s `sm->wpa_sm_eap_disable` is `esp_wifi_sta_enterprise_disable` and takes the
  same route.

So every write of NULL to `g_ic`+440 happens on ppTask, inside `eap_client_disable_fn`.

## 3. cnx_sta_associated runs on ppTask

An all-offset, anchor-resolving census (`reloc_census.py`) finds one reference to the body: the
`R_RISCV_CALL` at offset 0 from `ieee80211_sta_new_state` +0x14c.

- Its only caller is `ieee80211_sta_new_state` +0x14c, reached only with new state a1 = 5.
- Across the 19 call sites of `ieee80211_sta_new_state` in the archives, the only one that passes
  a1 = 5 is `sta_recv_assoc` +0x71c (`li a1,5` at 0x716). Every other site's a1 is a `li` of 0, 2
  or 3. Where a label sits between that `li` and the call (`sta_auth_ft`, `sta_auth_open`,
  `sta_auth_shared`, `sta_retry_assoc`, `sta_recv_assoc` +0x214 and
  `ieee80211_mlme_connect_bss`), the label's only other predecessor is one `j` preceded by
  `li a1,0`, `li a1,3` or a jump to an `li a1,0`.
- `sta_recv_assoc`'s only caller is `sta_recv_mgmt` +0xc8. That is called by `sta_input` +0x578
  and through the `net80211_funcs` receive slot, both on the receive path. Receive dispatch runs on
  ppTask (`PROOF-started.md` §C, the rx-dispatch row).

A task that preempts ppTask (the C3 has one core) cannot write the field, because its writers run only
on ppTask (§2) and ppTask is busy in this body. Interrupt handlers do not call the writers. So the
only way the field can change inside the window is for code running on ppTask, inside the window,
to call `eap_client_disable_fn`. That requires an application callback that runs inline in the
window and calls `esp_wifi_sta_enterprise_disable()` (or `esp_wifi_deinit()` → `wpa_deattach()`,
the same route).

## 4. Callbacks inside the window

- **`wifi_log` at 0x15c (level 4).** `wifi_log` reaches the OS adapter's log slots only when
  `level ≤ g_log_level`. `g_log_level` has one store, `esp_wifi_internal_set_log_level` (an
  esp_private API). ESP-IDF calls it from `esp_wifi_init` with the level derived from
  `CONFIG_LOG_MAXIMUM_LEVEL`, which is 3 (INFO) by default. So no log hook runs here.
- **Slot 224 (`_timer_arm`).** This arms an esp_timer. It runs no callback inline.
- **Slot +12 of the `wpa2_funcs` table.** `esp_client_enable_fn` is the only filler of the table.
  Per `struct wpa2_funcs` in `esp_wifi_driver.h`, slot +12 is `wpa2_init` =
  `eap_peer_sm_init`. Its closure is ESP-IDF code:
  - `wpa_printf` is compiled out by default (`DEBUG_PRINT` needs `CONFIG_ESP_WIFI_DEBUG_PRINT`,
    default n).
  - An application callback can still run inline through any `ESP_LOGx` at an enabled level (the
    vprintf hook) or through a failed allocation (`heap_caps_register_failed_alloc_callback`).
    Allocation failure is in domain.

  Suppose such a callback disables enterprise inline. `eap_client_disable_fn` calls
  `esp_wifi_unregister_wpa2_cb_internal()` (the field becomes NULL), then
  `if (gEapSm) eap_peer_sm_deinit();`. Split on `gEapSm` at that moment:
  - **(a) `gEapSm` ≠ NULL.**
    - The callback point lies inside `eap_peer_sm_init`, after `gEapSm = sm`: the nested deinit
      frees `sm`. Every `ESP_OK` return of `eap_peer_sm_init` then executes
      `sm->workaround = 1; sm->eap_process_started = false;` after its last callback point. That is
      UB-1.
    - Or the callback point lies inside the outer `eap_peer_sm_deinit()` that `eap_peer_sm_init`
      calls first when an old `gEapSm` exists (gEapSm is set to NULL only on its last line). The
      nested deinit frees the old state machine. The outer one then continues with it, and always
      ends with `os_free(sm)` on the same object. That is UB-1.
  - **(b) `gEapSm` = NULL.**
    - In `eap_peer_sm_init`, `gEapSm` is NULL only before `sm = os_zalloc(…)` returns: the entry
      test skips the deinit, or the outer deinit has just finished.
    - The only code there that can run a callback is that `os_zalloc`. A failed-allocation
      callback runs only when the allocation fails. `eap_peer_sm_init` then returns
      `ESP_ERR_NO_MEM` ≠ 0, so 0x11a sends the path away from 0x178 (§1).
    - A log callback inside a successful `os_zalloc` does not happen: `heap_caps` logs nothing on
      success with the default sdkconfig.
  - A callback that re-enables enterprise instead goes through `register`, which leaves a fresh
    non-NULL table in the field.

So, given §2, the taken arm is reachable only through UB-1, which is outside the domain.

## Open premise (why this is a draft)

The same `fieldflow.py` run also reports stores through `g_ic`-based pointers whose offset it
cannot resolve (`STORE_ANY_OFFSET`), plus one `memcpy` at an unresolved offset. Each needs an index
bound showing it cannot reach bytes 440..443:

| Writer | Address formed | Index to bound |
|---|---|---|
| `cnx_node_alloc` +0xee, `cnx_node_remove` +0x98, `hostap_recv_mgmt` +0xafc | base + 320 + 4·(node byte +308) | node key slot ≠ 30 (base to confirm as `g_ic`) |
| `esp_wifi_set_ap_key_internal` +0x66 | `g_ic` + 320 + 4·((a2 + 1) & 0xff) | ESP-IDF's key index ≠ 29 |
| `ieee80211_set_tim` +0x4a/+0x66 | `g_ic` + 431 + (aid >> 3) | AID ∉ [72, 79] |
| `ieee80211_mt_key_set_mask` / `_clear_mask` | `g_ic` + 456 + 4·a0 | a0 ≥ 0 |
| `ampdu_alloc_rx_ba_index` / `ampdu_free_rx_ba_index` | `g_ic` + 470 + a0 | a0 ≥ 0 |
| `_do_wifi_stop` +0xe8, `wifi_connect_process` +0x2c4 / memcpy +0x2b6, `wifi_station_set_config_local_2` +0x456 | `g_ic` + 720/750 + index | index ≥ 0 |
| `wifi_set_vnd_ie_process` +0xa0/+0xd2/+0x148, `ieee80211_set_appie` (several) | `g_ic`-relative slot, index from the request | slot range |

`clear_ic_key` and `ieee80211_set_key` (320 + 4·idx with idx ≤ 24, so at most 419) are already
bounded.

**Index-bound census (claude/n80-s-cnx3, 2026-12-20).**
- **Closed:**
  - `ampdu_free_rx_ba_index`: it returns early unless a0 ≤ 7 (0x4), so it writes 470..477.
  - `ampdu_alloc_rx_ba_index`: a0 runs over 0..7 (0x4e loop, bound 8), so it writes 470..477.
- **Not closable here.** `cnx_node_alloc` sets the node key slot to (s0 + 7) & 0xff (0xaa–0xb8).
  s0 is a loop index that runs from 1 up to the byte `g_wifi_nvs`+1014 (the SoftAP connection
  limit, 0x24/0x32). Slot 30, the one that would write `g_ic`+440 (`cnx_node_alloc` +0xee,
  `cnx_node_remove` +0x98, `hostap_recv_mgmt` +0xafc), needs that byte to be at least 23.
  - The byte has no direct store: `fieldflow.py --pointer` finds no `STORE_FIELD`. Its writers
    are bulk and indexed writes into `s_wifi_nvs`, and the setters' and NVS validators' limits
    alone do not bound them.
  - One of those writers lies in the area of a private lead. So the census of this byte, and the
    site, are held (private); see coordinator.
- **Not pursued further for the same reason.** These rows were left unbounded:
  - `ieee80211_set_tim`'s AID (needs the AID allocator's limit, which is also tied to the
    connection limit);
  - `esp_wifi_set_ap_key_internal`'s key index;
  - the `g_ic`+720/750 interface-indexed writers;
  - `ieee80211_set_appie` and `wifi_set_vnd_ie_process`.

## Reproduce

From the repository root, with ESP-IDF v6.1.1 sourced:

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a   # sha256 ce1d11b7…1290
D=$(mktemp -d); cd $D && ar x $A wl_cnx.o ieee80211_sta.o ieee80211_supplicant.o ieee80211_debug.o
riscv32-esp-elf-objdump -dr --disassemble=cnx_sta_associated wl_cnx.o | sed -n '/ 10e:/,/ 17e:/p'
riscv32-esp-elf-objdump -dr --disassemble=ieee80211_sta_new_state ieee80211_sta.o | sed -n '/ fa:/,/ 150:/p'
for f in esp_wifi_register_wpa2_cb_internal esp_wifi_unregister_wpa2_cb_internal \
         wifi_wpa2_ent_disable_process; do riscv32-esp-elf-objdump -dr --disassemble=$f ieee80211_supplicant.o; done
riscv32-esp-elf-objdump -dr --disassemble=wifi_log ieee80211_debug.o | sed -n '1,/ 42:/p'
# writers of g_ic+440 (fieldflow.py: evidence/c3-snowball-07/strength/lemma-Q/; all.dis = 17 archives)
python3 -B $OLDPWD/evidence/c3-snowball-07/strength/lemma-Q/fieldflow.py all.dis g_ic,.bss.g_ic 440 4
python3 -B $OLDPWD/evidence/c3-snowball-07/strength/lemma-Q/fieldflow.py ieee80211.dis g_ic,.bss.g_ic,.LANCHOR5 440 4
S=$IDF_PATH/components/wpa_supplicant/esp_supplicant/src
grep -n 'wpa2_cb_internal\|wpa_sm_eap_disable' $S/*.c
sed -n '/^static int eap_peer_sm_init/,/^}/p;/^static void eap_peer_sm_deinit(void)$/,/^}/p' $S/esp_eap_client.c
sed -n '/^static esp_err_t eap_client_disable_fn/,/^}/p' $S/esp_eap_client.c
grep -n 'DEBUG_PRINT' $IDF_PATH/components/wpa_supplicant/port/include/supplicant_opt.h
```

## Effect

With the site approved, `cnx_sta_associated` (`branch_coverage` 9/10) has every other site two-way,
and can move partial → strong.
