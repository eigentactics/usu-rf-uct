<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-sta-list-max-conn: wifi_get_sta_list_process +0xee

Author: claude/n80-s-ioctl2 (libnet80211 fan-out, strength-ioctl), 2026-12-20. Reviewed by
infeasible review 57 (APPROVED WITH CHANGES). The changes are applied here: the cfg_init clear, the
saved-AP record writers, and citations of the two rulings.

Archive: libnet80211.a, sha256 `ce1d11b7…91290`.

**Domain exclusions used.**
- **2026-12-20 ruling "app races on caller-owned buffers"** (COORDINATOR-NOTES). An application
  writing its `wifi_sta_list_t` while esp_wifi_ap_get_sta_list is in progress is out of domain.
- **2026-12-20 ruling "API message lifetime UB window"** (COORDINATOR-NOTES). It covers reuse of
  the buffer, or of the request block, after ieee80211_ioctl has freed the request before ppTask's
  last access: after an aborted wait, or after a take satisfied by a stale give.

## The loop

```
04: lw    s2,20(a0)          # the application's wifi_sta_list_t * (message +20)
3a: call  memset(s2,0,184)   # num (+180) = 0
5a: li    s1,1
68: lw    a5,0(s3)           # s3 = &g_wifi_nvs (26: lui s3,%hi(g_wifi_nvs))
6c: lbu   a5,1014(a5)        # max_A = stored AP max_connection
70: bltu  a5,s1,f2           # leave the loop when max_A < s1
... one station node per iteration; when one is present:
9a: call  memcpy(s2 + 12*num, node+4, 6)
a2..de: lw a3,180(s2) … addi a3,a3,1; sw a3,180(s2)   # num += 1, at most once per iteration
e2: lw    a5,0(s3)
e6: lbu   a4,1014(a5)        # max_B: the same field, read again
ea: lw    a5,180(s2)         # num
ee: bge   a4,a5,15a          # the site: continue while max_B >= num
15a: addi s1,s1,1; zext.b s1,s1; j 68
```

`reachdef.py` (this directory) on the listing gives the following:
- s2 at 0xee is defined only by `04: lw s2,20(a0)`.
- s1 at 0x6c is defined by `5a` and `15c`.
- s3 at 0xe2 is defined only by `26: lui s3` (+ LO12 `g_wifi_nvs`).
- Predecessors: 0x68 ← [0x66, 0x160], 0x15a ← [0xee].

Between 0x68 and 0xee the only call is the memcpy at 0x9a (`R_RISCV_CALL memcpy`, the mask-ROM
libc routine; it calls nothing).

**Invariant.** At 0x68, num ≤ s1 − 1. It holds on entry (num = 0, s1 = 1). Each iteration adds at
most 1 to num and then adds 1 to s1. Within an iteration, num ≤ s1 ≤ max_A, because 0x70 let the
iteration run. So the fall-through at 0xee (the early return) needs one of two things: max_B <
max_A, i.e. the field changed between 0x6c and 0xe6; or num changed other than by this body.

**num changes only through this body.** The buffer belongs to the application, so a concurrent
write to it is the excluded data race. The body's own stores into the buffer go to entry num:
the memcpy at `12*num`, then bytes +6 and +7. Since num ≤ max_A − 1 ≤ 14 (see below), the highest
byte written is 12·14 + 7 = 175 < 180. No store reaches num.

## max_connection does not change during the loop

The field is s_wifi_nvs + 1014. `g_wifi_nvs` is written only by net80211_data_ptr_init: `sw a4,0(a3)`
with LO12_S `g_wifi_nvs`, value `&s_wifi_nvs`, once, guarded by a done flag. That is the only
`R_RISCV_LO12_S g_wifi_nvs` relocation in the pinned C3 archives.

Writers of +1014, anchor-aware (`s_wifi_nvs` is `.LANCHOR6` in ieee80211_nvs.o):

1. **Direct stores** with displacement 1014 off any base, in every pinned C3 archive: only
   wifi_softap_set_config, at `6ba: sb a0,1014(s1)` and `abe: sb s0,1014(s1)`.
2. **Address taken.**
   - `.LANCHOR6` is used only by wifi_nvs_cfg_init. That function registers `&s_wifi_nvs+1014`
     (`534: addi a7,s0,1014`, with s0 = `.LANCHOR6` from `de`) as configuration item 29.
     wifi_nvs_cfg_item_init stores min 1 (+36), max 15 (+40) and default 10 (+44).
   - `s_wifi_nvs` by name is referenced only by net80211_data_ptr_init and the initialiser of
     `.data.g_wifi_nvs`.
3. **Through the item table** (`g_wifi_nvs_cfg`, `.LANCHOR2`, used only in ieee80211_nvs.o):
   - **wifi_nvs_set(index, value)** stores through item->ptr. A census of every call site found
     only constant indices. Index 29 occurs once, at wifi_softap_set_config +0x6e2, and there it
     writes back the value just stored at +1014 (`6d8: lbu a1,1014(s1)`).
   - **wifi_nvs_load** stores through item->ptr (+0x106, +0x228, +0x23e). When the loaded value is
     below min or above max (`10c`, `114`), it stores the default instead (+0x23e).
   - **wifi_nvs_deinit** clears only the table pointer and +1040.
   - **wifi_nvs_cfg_init** clears all of s_wifi_nvs (`+0x6a..+0x7c`: `memset(*g_wifi_nvs, 0, 1484)`),
     which sets +1014 = 0 until wifi_nvs_load stores item 29. It runs in wifi_init_process, on
     ppTask (review 57).
4. **Bulk writes** (memcpy, memset, memmove, nvs_get_*, hexstr2bin and similar) whose destination
   resolves through the CFG to a `g_wifi_nvs` load or a `wifi_nvs_get` return:
   - Destination ranges: +4..+39, +8..+39, +47..+110, +147..+152, +876..+907, +914..+977,
     +1028..+1039, +1149..+1180, +1204..+1235 and +1236..+1299. None covers +1014.
   - wifi_nvs_load's memset (+0x74) clears its own 1024-byte read buffer.
5. **Index-scaled saved-AP record writes** (bulk writes at s_wifi_nvs + 160 + 140·i and at fields
   inside a record, including writes through pointers that the record getters return). Review 57
   enumerated their writers:
   - connect and authentication handling;
   - the record reset reached from wifi_init_process and from ieee80211_sta_new_state;
   - the supplicant's writes through returned record pointers, made from its eloop
     (`components/wpa_supplicant/port/eloop.c`, run on ppTask).

   Every one of them runs on ppTask. This proof does not depend on their index range, only on that
   serialisation.

**When the writers run.**
- wifi_softap_set_config is called only from wifi_set_config_process, through net80211_funcs slot
  +208 (see PROOF-msg-reread.md §1).
- wifi_nvs_load is called only from wifi_nvs_init (← wifi_init_process) and from wifi_nvs_restore
  (← wifi_restore_process).

wifi_set_config_process, wifi_init_process and wifi_restore_process are ioctl handlers, and so is
wifi_get_sta_list_process. Each one's address is materialised only in its public wrapper:
esp_wifi_set_config, esp_wifi_init_internal, esp_wifi_restore and esp_wifi_ap_get_sta_list. The
wrapper stores the address at message +4 and calls ieee80211_ioctl.

ieee80211_ioctl runs the handler in one of two ways:
- it posts the message with pp_post(6, msg), and ieee80211_ioctl_process runs the handler from
  ppTask's signal-6 dispatch (see the dispatcher census in PROOF-scan-msg-arg.md);
- or, when the caller is already that task (`current_task_is_wifi_task`), it calls
  ieee80211_ioctl_process directly.

Either way every writer above, including items 4 and 5, runs on the Wi-Fi task (ppTask), and so
does this body. One handler can run
inside another only through a call made from the first. The loop window's only call is the ROM
memcpy, which calls nothing, so no writer can run between 0x6c and 0xe6. Therefore max_B = max_A.

**max_connection ≤ 15.**
- wifi_softap_set_config stores `min(cfg max_connection, wifi_softap_max_support_num())`
  (`6a6`..`6b2`, then `6ba` or `abe`). wifi_softap_max_support_num returns 15 (`1c: li a0,15`), 0,
  or 17 − x ≤ 14.
- wifi_nvs_load keeps the loaded value within the item's range 1..15.
- `ESP_WIFI_MAX_CONN_NUM` is 15 (`esp_wifi_ap_get_sta_list.h:21`), so `num` sits at +180 = 15 × 12.

## Conclusion

Excluding the application's race on its own buffer (UB), max_B = max_A and num ≤ s1 ≤ max_A at
0xee. So `bge max_B, num` always branches, and the fall-through arm (0xf2) is infeasible.

Reviewer checks:
1. The four writer censuses: displacement, anchor/address, item table, bulk. The bulk-destination
   resolver follows mv/addi chains through the CFG to `g_wifi_nvs` loads and `wifi_nvs_get` returns.
2. That the three writer handlers and this body are reached only through ieee80211_ioctl.
