<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ieee80211_mgmt_output: arms counted through fixture stores in a re-read window (audit, 2026-12-20)

Body: `ieee80211_mgmt_output` (`libnet80211.a` ce1d11b7…, `ieee80211_output.o`). Before this audit
the ledger had it as whole, partial, 21/23.

## What the cases did

The `stores` rows of `oracle/rv32/case_families/wave27.py` (5 of the 19 cases) use the opt-in
`MGMT_TIMER_TAG` hook in `wave27_callbacks.py`. Inside the stubbed OS-adapter timer-arm call, the
hook writes chosen values to:
- the frame's addr1 byte;
- `vap+236` (the BSS node);
- `txdesc+20`;
- `vap+312` (the interface mode, 0 or 2).

The body then re-reads two of those fields:
- **+0x246** (`lbu 4(s5)`; `andi 1`; `bnez`): re-reads the addr1 group bit, which +0x1dc found
  clear. Its taken arm (+0x1de) was reached only by the stores cases.
- **+0x24e** (`lw 312(s3)`; `beq 1`): re-reads the interface mode, which +0x1aa found to be 1. Its
  fall-through (+0x252) was reached only by the stores cases.

`regress.py --case-edges` with the five cases removed leaves exactly these two sites one-way. No
other site depends on them.

## Why these cases are not in domain

Between the read and the re-read, the body calls only the OS adapter's `_timer_disarm` (osi +228)
and `_timer_arm` (osi +224). With the default adapter these are the ESP-IDF timer wrappers. They
run no application or library callback synchronously.

So the fixture's stores model a concurrent writer to one of two heap objects:
- the frame buffer of the eb being sent, owned by this call;
- the vap (+236, +312) of a live interface.

A retail writer in that window has not been shown. Showing one, or ruling one out, needs the same
heap points-to lemma recorded as analysis debt in README.md. The 2026-12-19 ruling on synthetic
callee outputs applies to these stores in the same way.

## Change

The five stores cases are now labelled beyond-domain. They still run and compare, but they no
longer count.

| Item | Before | After |
|---|---|---|
| Body branch coverage | 21/23 | 19/23 |
| One-way sites | 0x12, 0x1a | 0x12, 0x1a, 0x246, 0x24e |
| `ledger/esp32c3.json` `ieee80211_mgmt_output.branch_coverage` | 21/23 | 19/23 (ledger_sync) |
| `evidence_strength` | partial | partial |
| README libnet80211 branch sites both ways | 6,777 / 6,969 | 6,775 / 6,969 |

The coordinator has granted the lowering exception.

The old exemption-table comment in `verify.py` describes 0x246 and 0x24e as infeasible. I left it
alone, because editing verify.py would re-hash every receipt. With this change the two sites stay
one-way without an exemption, and the receipt lists them under `beyond_domain_sites`.
