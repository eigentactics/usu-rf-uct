<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mt_send 0xe: the NULL-destination arm is infeasible

Status: for independent review. Author: a1222-wifi-small (Claude). Audit A-1222-full WRONG
(mt_send; fork-espnow_mt WRONG 5).

Site (retail libespnow.a `manatick.o`, `.text.mt_send`): 0x0e `beqz a0, 0x22`. The arm
0x0e -> 0x22 is `dest == NULL`; it logs and returns ESP_ERR_ESPNOW_ARG. The only witness is
generic case 0. (The data-NULL arm at 0x12 stays in domain: `esp_now_send` passes the public
`data` pointer through unchecked.)

## 1. Callers

Relocation scan of the 17 pinned archives (symbol and `.text.mt_send` section symbol): two
`R_RISCV_CALL`s, both in `esp_now_send` (`espnow.o`), at +0xe8 and +0x15e. No data relocation,
so it is not address-taken (review-07 rule applies). No ROM alias, no ESP-IDF reference.

## 2. +0xe8: a0 = s0 = peer_addr, tested

- 0x26 `mv s0, a0` (public `peer_addr`).
- On every path from 0x26 to 0xe0, s0 is not written: 0x30/0x3a branch straight to 0x88; the
  writes at 0x46, 0xa6 and 0xd4/0xd8 lie on paths that end at the return at 0x72.
- 0xe0 `beqz s0, 0x100` (NULL is the documented broadcast case, handled at 0x100).
- 0xe2 `mv a0, s0`, call at 0xe8.

So a0 != 0 at +0xe8.

## 3. +0x15e: a0 = s3, an allocation result tested and dereferenced

- 0x112 calls the adapter's `_malloc_internal` (+360) for 36 bytes; 0x114 `mv s3, a0`;
  0x116 `bnez a0, 0x18c` (NULL: error return via 0x144).
- 0x18c..0x190: `mt_fetch_peer(s4, s3)` writes the peer record into s3 (the buffer is
  dereferenced in domain); 0x198 `beqz a0, 0x158`.
- 0x15c `mv a0, s3`, call at 0x15e; the loop 0x16a -> 0x18c -> 0x158 does not write s3, and
  s3 is freed at 0x19e only on the exit path.

a0 is s3 itself (no added constant), tested non-zero at 0x116 and unchanged up to the call, so
a0 != 0 at +0x15e (review 72: neither review 16 nor the mt_fetch_peer dereference is needed).

## Claim

Every call of mt_send has a0 != 0, so the arm 0x0e -> 0x22 is never taken in domain. 0x0e goes
to `tools/infeasible_sites.json` after approval and case 0 is labelled for this body. The
approved class A/B sites on the 0x22 path (0x32, 0x38) are also reached from 0x12 (data NULL),
so they keep their witnesses.
