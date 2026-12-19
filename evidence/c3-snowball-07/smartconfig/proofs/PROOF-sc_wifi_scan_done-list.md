<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_wifi_scan_done 0x244 and 0x2ae: the inserted node always has a successor

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`), member `sc_sniffer.o`. Offsets are from `sc_wifi_scan_done`
unless named.

**Status: premise open; not for counting yet.** §1 and §2 are complete. §3's serialisation
premise holds on every path except one that hasn't been settled: libpp's deferred off-channel
callback (link 1 in §3). Until it is closed, the sites stay one-way and the proof is not submitted.

## Claim

| Site | Instruction | Outcome claimed unreachable |
|---|---|---|
| 0x244 | `beqz a5,256` (a5 = `lw 88(s0)`, the new node's next) | taken (next == NULL) |
| 0x2ae | `beqz a5,2c0` (a5 = `lw 88(s0)`, the second new node's next) | taken (next == NULL) |

Premise, stated as the rule requires: execution is serialised on the Wi-Fi task under the pinned
default sdkconfig (§3). No restriction on scan results, arguments or callee returns is assumed.

## 1. Both inserts go after the list head, whose next is non-NULL

- s3 = `&pAPListHead` (`.LANCHOR3`, section 69 `.bss.pAPListHead`; 0x12a/0x134). It is the only
  definition of s3 reaching 0x238 and 0x2a2 (`cfgq.py`).
- `--avoid 13a 238 2a2`: neither insert is reachable from the entry without passing 0x13a.
  - 0x138 `lw a3,88(head)`; 0x13a `bnez a3,196`, so the path continues only when `head->next != 0`.
  - .L177 (0x196) is entered only from 0x13a.
- From 0x13a to the first insert (0x238..0x240), the path runs:
  - 0x196..0x19e: two flag stores, to `.LANCHOR7` (s2) and `.LANCHOR8` (a5). Both are bytes in their
    own sections, not list nodes.
  - 0x1a2..0x1ac: a load of `.LANCHOR2` (exit if 3).
  - 0x1c2: `_wifi_calloc(92, 1)`, whose result is s0. 0x1c6 continues only if it is non-NULL.
  - 0x230: `memcpy(new + 0, .LANCHOR13, 6)` into the new node.
  - No other store or call lies between. So `head->next` is unchanged and non-NULL at 0x23c.
- 0x23c..0x240: `new->next = head->next; head->next = new`. So at 0x242/0x244, `new->next` is the old
  `head->next`, which is non-NULL, and 0x244 is never taken.
- The second insert (0x2a2..0x2aa) is again after `*s3`, the head. Between the two inserts the path
  runs 0x246..0x252 (stores into the first new node at +84/+46), 0x256..0x264 (the second
  `_wifi_calloc`, continuing at 0x268 only if non-NULL) and 0x29a (`memcpy` into the second node).
  So `head->next` is the first new node, non-NULL, at 0x2a6. The second node's next is that node,
  and 0x2ae is never taken.

## 2. No other code writes the head node's link on this path

`../../anchor-audit/anchorrefs.py pAPListHead` lists every reference, with `.LANCHOR3` resolved in
`sc_sniffer.o`. Review 29's `nvsscan.py`, with `LO, HI = 88, 92`, follows the head pointer
(`--alias pAPListHead=g_wifi_nvs`, plus `.LANCHOR3` in `sc_sniffer.o`) over every libsmartconfig
member:
- **Stores to head+88.** Only this function's two inserts, 0x240 and 0x2aa.
- **Escapes of the head pointer.**
  - `sc_init_sniffer_glob` 0x90 and this function's 0xe8 store it into `pAPListTral`, the tail
    through which `sc_add_bss` links nodes.
  - `sc_free_sniffer_glob` 0x46 passes it to the OS free.
  - The rest pass it to read-only callees (`memcmp`, `strcmp`, `esp_crc8`).
- **`sc_add_bss`** is called only from this function, at 0xb8 and 0xf2. Both are in the scan-list
  loop before 0x138, and no path from 0x13a returns to that loop: .L177 runs straight to the
  inserts.
- **Calls between 0x13a and 0x2aa.** The two `_wifi_calloc`s (0x1c2, 0x264, OS adapter), two
  `memcpy`s into the fresh nodes (0x230, 0x29a), and the log calls on the NULL paths, which return.
  None reaches a writer of the list.

## 3. Serialisation

`sc_wifi_scan_done` runs only on the Wi-Fi task (ppTask).
- It is the callback `sc_system_init_done` passes to `esp_wifi_promiscuous_scan_start`. That sends
  it through `ieee80211_ioctl`, and `scan_start` +0xdc stores it in `g_scan`+60. `scan_done` +0x14
  loads it, and +0x1c8 calls it.
- `scan_done` is reached only from `scan_start`, `scan_next_channel` and `scan_op_end`, and through
  `chm_acquire_lock`.
- libnet80211 timer callbacks only `pp_post` through `ieee80211_timer_process`. Their handlers run in
  `ieee80211_timer_do_process`, which is called only from `ppTask` through `g_timer_func`.
- **Closed: the channel-manager path.** `chm_acquire_lock` stores the callback at `g_chm`+28
  (+0x42), and `chm_cancel_op` tail-calls it (+0x4e). Its other two `jalr`, at +0x2c and +0x3e, are
  osi+228 timer disarms. Walking back from `chm_cancel_op`, `chm_acquire_lock` and
  `chm_end_op_timeout_process`, every root is a registration: all 34 `esp_wifi_*`, mesh and
  ESP-NOW registrars pass their handler through `ieee80211_ioctl` or `esp_wifi_ipc_internal`, and
  timer handlers go through `pp_post` to `ppTask`.
- **Open: the deferred off-channel callback.** `scan_pm_offchan` +0x26 can defer the scan's start
  handler through libpp `pm_offchan_ready_or_defer`, which stores it in `pm.o`
  `g_offchan_ready_cb`/`_ctx` (`.LANCHOR8`/`.LANCHOR10`).
  - Only `pm_offchan_execute_ready_cb` calls the stored handler. Its callers are libnet80211
    `offchan_txop_end`, `roc_op_end` and `scan_done`, and libpp `pm_tx_null_data_done_process` +0xa2.
  - There is a direct-call chain from the TX path:
    `ppTxPkt` +0xea → `ppMapTxQueue` +0xa2 → `pm_on_data_tx` → `pm_tx_data_process` +0x184 →
    `pm_go_to_wake` +0xc4 → `pm_tx_null_data_done_process` +0xa2.
  - `ppTxPkt` is also entered from application and tcpip tasks (`ieee80211_output_process`,
    `ieee80211_output_raw_process`; PROOF-started.md). A deferred scan start handler that ran there
    would reach `scan_next_channel` → `scan_done` → `sc_wifi_scan_done` on that task.
  - Not yet settled:
    - whether that chain's branch conditions can hold while a scan's off-channel request is
      deferred;
    - the task that runs `pm_on_tsf_timer`/`pm_on_tbtt` (`wdev_funcs_init` slots), which reach
      `pm_tbtt_process` +0x16e.

The list's only freer, `sc_free_sniffer_glob`, runs only from `esp_smartconfig_stop_local`, an
`esp_wifi_ipc_internal` handler, also on the Wi-Fi task (PROOF-glob-null-rechecks). So no free or
other writer interleaves with §1's path.

## Regenerating

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_sniffer.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_wifi_scan_done sc_sniffer.o
    python3 <repo>/evidence/c3-snowball-07/smartconfig/proofs/tools/cfgq.py sc_sniffer.o sc_wifi_scan_done \
        238:s3 2a2:s3 238:s0 --preds 196 1c6 2a2 290 268 --avoid 13a 238 2a2
