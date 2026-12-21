<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# cnx_sta_scan_cmd 0x354 is never taken (the scan channel byte cannot change inside the window)

Author: strength-cnx (claude/n80-s-cnx2), 2026-12-20. Archive: the pinned C3 `libnet80211.a`
(sha256 `ce1d11b7…1290`). Offsets are from the named function.

**Review.** Infeasible review 55 (2026-12-20) approved this with changes. This revision
(claude/n80-s-cnx3) applies them. The review report is not published (it details the UB window).

| Site | Instruction | Observed | Claim |
|---|---|---|---|
| `cnx_sta_scan_cmd` (`wl_cnx.o`) 0x354 | `beqz a5,.L125` (a5 = `lbu 8(s0)` at 0x23c) | falls through only | taken is infeasible in domain |

**Domain:** the coordinator's domain sentence. Concurrency, including aborted `portMAX_DELAY` waits
(review 21), is in domain.

**Excluded window:** COORDINATOR-NOTES, "2026-12-20 ruling: API message lifetime UB window",
applying the 2026-12-18 retail-UB ruling.
- **UB-2.** `ieee80211_ioctl` frees the request block (0x1c4..0x1ca, slot 176) before ppTask's
  last access to it (`ieee80211_ioctl_process` 0xec). This happens in two ways:
  - after a failed take (0x1b6, slot 60, `portMAX_DELAY`);
  - after a take satisfied by a stale give that an earlier aborted wait left on the caller's
    per-task semaphore (msg+16, filled from osi+68 `_wifi_thread_semphr_get`).

  Executions after that free are outside the domain.
- **In domain:** the aborted wait itself and its failure arms. An abort whose free comes after
  ppTask's last access (0xec) is also in domain. It is harmless here: 0xec follows the handler's
  return, and so follows this window.

## 1. The two reads and what runs between them

- 0x1f8 `lbu a0,8(s0)`, then 0x1fc `bnez a0,.L120`. `.L120` (0x234) has 0x1fc as its only
  predecessor.
- 0x234 calls `chm_check_channel_is_valid(a0)` (`wl_chm.o`). It is a leaf: no call, no store.
  It loads `g_wifi_nvs` and +1480 only.
- 0x23c `lbu a5,8(s0)`, then 0x240 `beqz a0,.L123`. `.L123` (0x354) has 0x240 as its only
  predecessor.

s0 is callee-saved, and the leaf does not touch it, so both loads read the same byte. The taken arm
at 0x354 needs that byte to go from non-zero (at 0x1f8) to zero (at 0x23c). Nothing on this task
writes it in between, so only another task could.

**References from outside the body.** An all-offset, anchor-resolving census (`reloc_census.py`)
of the three bodies in the chain finds:
- for `cnx_sta_scan_cmd`, one `R_RISCV_CALL` at offset 0 from `ieee80211_sta_scan`;
- for `ieee80211_sta_scan`, two `R_RISCV_CALL` at offset 0 from `wifi_scan_start_process`;
- for `wifi_scan_start_process`, four `HI20`/`LO12_I` pairs at offset 0, in
  `esp_wifi_scan_start` and `esp_wifi_promiscuous_scan_start`.

Nothing lands mid-body.

## 2. s0 is the scan configuration inside an IPC request block

- **Entry.** `cnx_sta_scan_cmd` sets `mv s0,a0` at 0x70, and 0x90 `bnez s0,.L112` sends non-NULL
  s0 on.
  - s0 is redefined only at 0xde and 0x104, on the NULL-argument path, which ends in a tail call
    at 0x132.
  - From 0x136 to 0x1f8, s0 is only a load base. So at 0x1f8, s0 is the entry a0 and is non-NULL.
- **Callers.** In the 17 pinned archives, the only reference to `cnx_sta_scan_cmd` is the tail call
  from `ieee80211_sta_scan` +0x34. That passes its own a0 through (spilled at 0xe, reloaded at
  0x1e).
  - `ieee80211_sta_scan`'s only callers are `wifi_scan_start_process` +0x184 and +0x1e0, with
    a0 = s2.
  - s2 is `msg+20` when `msg+8` = 0 (0x5e), and 0 otherwise (0x5a), where msg is the handler's
    argument.
- **How the handler runs.** `wifi_scan_start_process` is referenced only as a handler address,
  stored at msg+4 by `esp_wifi_scan_start` (+0xec, +0x176) and `esp_wifi_promiscuous_scan_start`
  (+0x48, +0x8c). It is called only by `ieee80211_ioctl_process` (`lw a5,4(s0)`, `jalr a5` at
  0xa2..0xa6), with a0 = msg.
  - `ieee80211_ioctl_process` is also `g_config_func`, which ROM ppTask (rev0/rev3/rev101) calls
    for signal 6 with the queued parameter.
  - Infeasible review 51's census (strength-ioctl lane) shows `g_config_func` is written only with
    `ieee80211_ioctl_process`. It also shows every signal-6 post carries NULL (logged; no handler
    runs) or an `ieee80211_ioctl` message.
- **The blocks.** Each builder allocates the block with `g_osi_funcs_p` slot 372 (`_wifi_zalloc`).
  - With a configuration: 68 bytes, `msg+8` = 0, and `memcpy(msg+20, config, 44)`.
  - The no-configuration form (`esp_wifi_scan_start` +0x166, promiscuous +0x80): 24 bytes,
    `msg+8` = 1, so s2 = 0 and 0x1f8 is never reached.
  - The builder then calls `ieee80211_ioctl(msg)`, and afterwards never touches the block itself.

So at 0x1f8, s0 = msg+20 and the byte is msg+28, inside a live 68-byte heap block. Its only
holders are the request machinery.

## 3. Nobody else writes msg+28 while the block is live

- **`ieee80211_ioctl`**
  - Before posting, it writes msg+1 (flags; 0x2e, 0x44, 0x66) and msg+16 (the semaphore, 0x82).
  - Request 5 (scan) is synchronous: byte +1 bit 1 is set unless the request is 49 with msg+8 = 2.
  - From another task, it posts with `pp_post(6, msg)` and waits at 0x1b6. Only after a successful
    take does it read msg+12, and it frees the block at 0x1ca.
  - When the caller is ppTask itself, it runs `ieee80211_ioctl_process` inline (0x1d0) and frees
    after it returns.
- **`ieee80211_ioctl_process`** calls the handler, then writes msg+12 (0x2c). It gives the
  semaphore (0xf8) only after that.
  - **So a take satisfied by this request's give happens only after the handler has returned.**
    So does the free that follows such a take, and both come after this window.
  - This ordering depends on the builders' constants. msg+0 = 5 (≤ 116) and msg+4 non-NULL (the
    handler) make 0x5c and 0x62 fall through to the handler. Those two arms reach the give
    without running a handler.
  - A take satisfied by an earlier request's stale give does not follow this order. It is UB-2.
- **The handler chain** (`wifi_scan_start_process` → `ieee80211_sta_scan` → `cnx_sta_scan_cmd`
  up to 0x23c) runs on ppTask. It never stores msg, msg+20 or s0 to memory: the only stores of
  those registers are prologue spills to the stack. So no other code obtains the block's address.
- **No other task** holds the address, except:
  - the waiting API caller, which only reads +12 after its take and then frees;
  - the pp queue entry, which is read once by ppTask.

Any write to msg+28 inside the window would therefore have to come from code that got the block
after it was freed and reallocated. A free before ppTask's last access happens only in UB-2,
after a failed take or after a take satisfied by a stale give.

## 4. Conclusion

Outside UB-2, the byte read at 0x23c equals the non-zero byte read at 0x1f8, and 0x354 is never
taken.

## Reproduce

From the repository root, with ESP-IDF v6.1.1 sourced:

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a   # sha256 ce1d11b7…1290
D=$(mktemp -d); cd $D && ar x $A wl_cnx.o wl_chm.o ieee80211_ioctl.o ieee80211_api.o
riscv32-esp-elf-objdump -dr --disassemble=cnx_sta_scan_cmd wl_cnx.o
riscv32-esp-elf-objdump -dr --disassemble=chm_check_channel_is_valid wl_chm.o
for f in ieee80211_sta_scan wifi_scan_start_process ieee80211_ioctl ieee80211_ioctl_process; do
  riscv32-esp-elf-objdump -dr --disassemble=$f ieee80211_ioctl.o; done
for f in esp_wifi_scan_start esp_wifi_promiscuous_scan_start; do
  riscv32-esp-elf-objdump -dr --disassemble=$f ieee80211_api.o; done
# references (17 pinned archives): cnx_sta_scan_cmd, ieee80211_sta_scan, wifi_scan_start_process
while read sha p; do riscv32-esp-elf-objdump -r $IDF_PATH/$p; done < $OLDPWD/tools/c3-radio-archives.sha256 \
  | grep -E 'cnx_sta_scan_cmd|ieee80211_sta_scan$|wifi_scan_start_process'
```

## Effect

With the site approved, `cnx_sta_scan_cmd` (`branch_coverage` 28/29) has every other site two-way,
and can move partial → strong.
