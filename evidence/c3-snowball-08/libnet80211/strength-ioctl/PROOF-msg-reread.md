<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-msg-reread: re-reads of the API-owned ioctl message

Author: claude/n80-s-ioctl2 (libnet80211 fan-out, strength-ioctl), 2026-12-20. Reviewed by
infeasible review 57:
- APPROVED: wifi_send_mgmt_frame 0x128, 0x288 and 0x2ca.
- APPROVED WITH CHANGES: 0x1a0, 0x272 and wifi_softap_set_config 0x79e. The changes (window
  citation, ieee80211_ioctl's write set) are applied here.

Archive: libnet80211.a, sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`.

Six one-way sites re-read a field of the ioctl message after an earlier read of the same field
already decided the outcome:

- wifi_send_mgmt_frame: 0x128, 0x1a0, 0x272, 0x288, 0x2ca
- wifi_softap_set_config: 0x79e

Each site's other arm needs the field to change between the two reads. The proof shows that
nothing in domain writes those bytes in that interval.

**Domain exclusion used: the 2026-12-20 ruling "API message lifetime UB window"
(COORDINATOR-NOTES).** That entry reads: "ieee80211_ioctl frees the request block before ppTask's
last access to it, either after a failed take or after a take satisfied by a stale give left on
the caller's per-task semaphore (osi+68, _wifi_thread_semphr_get) by an earlier aborted wait."
Executions after that free are out of domain.

This proof relies on that exclusion and on nothing else. The aborted wait itself, its failure
arms, and an abort whose free comes after ppTask's last access all remain in domain. They are not
covered here.

An application callback on ppTask, such as a log hook, could itself trigger the window, for
example by calling xTaskAbortDelay on the API caller. That is still the named window.

Regenerate the listings (not committed):

```sh
riscv32-esp-elf-objdump -d --disassemble=wifi_send_mgmt_frame   ieee80211_ioctl.o > smf.txt
riscv32-esp-elf-objdump -d --disassemble=wifi_softap_set_config ieee80211_ioctl.o > sap.txt
riscv32-esp-elf-objdump -dr ieee80211_hostap.o   # hostap_*_mac_* helpers
```

`reachdef.py` is in this directory. The softap listing ends in an indirect tail call
(`a88: jr a5`, after the epilogue), so its runs pass `--exit a88`.

## 1. The message is private to the call

- **wifi_send_mgmt_frame.** Its address is materialised only in esp_wifi_send_mgmt_frm_internal
  (relocation census of all pinned C3 archives). That function allocates the message with
  osi+372, tests it non-NULL (`84: beqz a0`), copies the caller's request to +20 (`memcpy` at
  +0xb2), stores the handler at +4, and passes the message to ieee80211_ioctl.
- **wifi_softap_set_config.** Its address is stored only in net80211_softap_funcs_init, into slot
  +208 of the table that `net80211_funcs` points to. Only wifi_set_config_process calls that slot:
  - In flash, the table is referenced only from libnet80211. Among functions that reference it,
    only wifi_set_config_process loads +208 (`574: lw a5,208(a5)` … `584: addi a0,s0,20` …
    `58c: jalr a5`). net80211_funcs_init only clears +128+80.
  - `net80211_funcs` is ROM data (0x3fcdf86c, `esp32c3.rom.ld:913`). The ROM functions that
    reference it (rev0, rev3 and rev101) never load +208, never form +128, and never load +80 off
    a non-sp base.

  wifi_set_config_process's argument s0 (`20: mv s0,a0`, no earlier call) is the message
  esp_wifi_set_config allocates (`34: beqz a0` tests it). esp_wifi_set_config copies the
  application's configuration into the message at +20. So the softap body's s2 (`34: mv s2,a0`) is
  message + 20.
- **Handlers are called only with their own message.** See the signal-6 dispatcher census in
  PROOF-ioctl-null-msg.md, summarised in PROOF-scan-msg-arg.md.
- **Who else touches the message.**
  - ieee80211_ioctl writes only +1 and +16 (`2e`, `44`, `66`, `82`), all before it posts. It reads
    +12 after its wait and then frees the message.
  - ieee80211_ioctl_process writes +12 only after the handler returns.

  So neither writes between the handler's two reads. ieee80211_ioctl is either blocked in its wait,
  or, in the direct path, is the handler's own caller.
  No pointer to the message is stored anywhere a third party could load it. So during the handler,
  the message's bytes change only through:
  - (a) the handler's own stores;
  - (b) callees given a pointer into it;
  - (c) the excluded window above.
- **Application callbacks.** A log hook or any other application callback runs Wi-Fi APIs with
  messages of its own and holds no pointer to this one. That includes callbacks reached from
  wifi_log at wifi_send_mgmt_frame +0x11a. A re-entrant API call allocates a new message.

## 2. wifi_send_mgmt_frame (s0 = message, `12: mv s0,a0`, reaching every site below)

Callees receive message pointers only as `msg+32` (a MAC address): cnx_node_search,
hostap_query_mac_in_list, hostap_add_in_mac_list and hostap_del_mac_info_from_list. The memcpy at
+0x202 takes `msg+38` as its source. In ieee80211_hostap.o, the three hostap helpers use that
argument only as a memcmp source (`70`, `a0`) or a memcpy source (`c0`); their stores go to their
own list nodes and counters. The handler's own stores never use s0 as a base. So no in-domain
write reaches msg+20, +24 or +38 inside the handler.

| Site | Re-read | Earlier fact on every path (reachdef predecessors) | Never-taken arm |
|---|---|---|---|
| 0x1a0 `beq a4,1` | `19c: lw a4,20(s0)` | 0x19c ← [0xb4, 0x174]. Both lie after `96: bne a4,a5(1)` fell through, with a4 from `5e: lw a4,20(s0)`. So +20 == 1. | fall-through 0x1a4 |
| 0x272 `bne a4,1` | `26e: lw a4,20(s0)` | 0x26a needs s3 ≠ 0. reachdef: s3's defs are `226: li s3,0` and `250: seqz s3,a0`. 0x250 is reached only after `228: bne a4,a5` fell through (+20 == 1, `222: lw a4,20(s0)`). | taken (to 0x7e) |
| 0x288 `bne a5,192` | `276: lbu a5,24(s0)` | Same s3 ≠ 0 condition. 0x250 is reached only from 0x236 taken (+24 == 176) or 0x23e not taken (+24 == 192). 0x280 has already taken 176. | taken (to 0x7e) |
| 0x2ca `bnez a5` | `2c6: lbu a5,38(s0)` | 0x2c6 ← [0x29e] ← .L1691 (0x290) ← [0x106] taken: +38 ≠ 0. | fall-through 0x2ce |
| 0x128 `beqz a5` | `122: lbu a5,38(s0)` | 0x10a ← [0x106 not taken (+38 == 0), 0x2ce]. 0x2ce is reached only when 0x2c6's re-read found 0 (the row above). | fall-through 0x12a |

The table is quoted from `reachdef.py smf.txt REG SITE` and `… zero SITE`.

## 3. wifi_softap_set_config 0x79e (`bltu a5(9),a4`, a4 = `792: lw a4,100(s2)`)

- `reachdef.py sap.txt s2 792 --exit a88`: the only s2 reaching 0x792 is `34: mv s2,a0`, i.e.
  message + 20. The body's later `582: addi s2,s1,1236` does not reach 0x792.
- `272: lw a4,100(s2)`, `278: bltu a5(9),a4,28c` and `28a: bnez a5,2a4` each dominate 0x792. With
  0x278 removed, or with 0x28a removed, 0x792 is unreachable from entry (`--forward 0 792 --exit
  a88 --exit 278` and `--exit 28a` both print False). 0x28c is the error exit (log, then `.L480`).
  So on every path, cfg+100 ≤ 9 was read before 0x792.
- The body's own stores to cfg+100 (`5c`, `24a`) and +112 (`250`) are not reachable from 0x278
  (`--forward 278 5c 24a 250` prints False for each).
- Every call reachable from 0x278 was checked for arguments a0–a7 derived from the configuration
  pointer (reachdef over each call site's argument registers). The configuration reaches callees
  only as:
  - a strnlen source (`1dc`, `340`; mask-ROM strnlen only loads);
  - a memcmp source (`9a`, `ae`, `c0`);
  - a memcpy source (`1ec`, `652`);
  - a hexstr2bin source (`39c`: `a0 = cfg+32`, `a1 = nvs+1300`).

  Other arguments are loaded field values, not pointers. Indirect calls (the net80211 and WPA
  callback slots, and the PBKDF2 slot at `5d4`) receive NVS addresses or values, never a
  configuration pointer.

So cfg+100 still holds the value read at 0x272 (≤ 9), and `bltu 9, a4` at 0x79e never branches.
Its taken arm (0x7b0) is infeasible outside the named UB window.

## Reviewer checks

1. The relocation censuses of `wifi_send_mgmt_frame` and `wifi_set_config_process`, and the ROM
   scan for `net80211_funcs` slot +208. ROM listings: `riscv32-esp-elf-objdump -d esp32c3_revN_rom.elf`.
2. That the hostap helpers do not store through their MAC-pointer argument.
3. Codegen dependency: a C change that drops a re-read, or moves one past a call that receives a
   message pointer, needs fresh evidence.
