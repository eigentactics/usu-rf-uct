<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libsmartconfig regrade after the stub audit (2026-12-19)

- **Grading.** All 102 libsmartconfig bodies were graded at 23438889 (receipts recorded_in_commit)
  and all are accepted.
- **Baseline.** The baseline is the same grading at acce1a7b (old fixture, old stored chains).
  Per-site edges come from both gradings' raw receipts.
- **Strength.** `tools/grade_reproduce.py` lowered no strength. The bodies with new one-way sites
  were already partial, and no strong body depends on a site that changed.

## Lowered branch_coverage (grade_reproduce; exact sites)

| Body | Before → after | Sites no longer two-way in domain | Why |
|---|---|---|---|
| `KISS_Deal_with_ht20` | 50/84 → 45/84 | 0x54e 0x568 0x57e 0x59c 0x5ea 0x666 0x6c6 0x708 0x712 0x79a 0x802 | reached before only through the constant `esp_crc8` stub; it gains 0x6c 0x286 0x2da 0x2f2 0x484 0x49c |
| `TOUCH_Find_sync_ht20` | 53/77 → 52/77 | 0x1a2 | the stored chain that reached it is not kept: held (private); see coordinator |
| `sc_cmp_bssid_crc` | 18/29 → 16/29 | 0x194 0x1ec | `chm_get_band_from_chan` returns 1 (proofs/PROOF-band-mode.md, for review) |

## Raised branch_coverage (ledger_sync; coordinator exception requested)

| Body | Before → after | Gained | Lost |
|---|---|---|---|
| `TOUCH_Deal_with` | 164/245 → 175/245 | 0x1ca 0x2ae 0x43e 0x556 0x9cc 0xbe6 0xc34 0xfe2 0xff8 0x16fa 0x1912 0x1960 | 0x10e0 (band mode 3, PROOF-band-mode.md) |
| `esp_smartconfig_stop_local` | 9/16 → 10/16 | 0x18 | none |
| `sc_get_ssid_passwd` | 52/110 → 65/110 | 0xaa 0x1a6 0x1ac 0x2f0 0x52a 0x58e 0x668 0x6dc 0x92c 0xa52 0xb3e 0xc2e 0xcdc 0xd8e 0xf3a | 0x7ba 0x85c |
| `sc_recv_completed` | 26/100 → 34/100 | 0x212 0x23c 0x24a 0x624 0x63c 0x804 0xa28 0xa68 0xac8 0xb3e | 0x14c 0x1a2 |

The gains come from the new searched pools (ESP-Touch v2 decodes with the real CRC) and the
regenerated stored chains.

## Reviewed proofs

No body whose strength rests on reviews 26–28 lost a site:
- `sc_is_sync_frame` (review 27): branch coverage unchanged. Its earlier interim losses were case
  coverage only and are recovered by the twins and pools; the review stands.
- `KISS_Find_channel_trans` (review 28), `sc_init_sniffer_glob` and `TOUCH_Init_guide_glob`
  (review 27): unchanged.

## Exemption table

- 94 exempt sites became two-way, or are completed with labelled cases, and were removed by
  `case_exemptions.py`, using the fixed `one_way_sites`. Of those, 89 are two-way in domain.
- The other 5 are band-mode sites of `sc_recv_completed`, reached only by labelled cases; they count
  as one-way.
- Never-executed exemption sites: 1,228, against a ratchet of 1,229.

## Spot check (coordinator request)

Ten removed sites across seven bodies were checked, each two-way in domain:
- `sc_recv_completed` 0x63c;
- `KISS_Deal_with_ht20` 0x614;
- `sc_get_ssid_passwd` 0x52a and 0x6dc;
- `sc_wifi_scan_done` 0xc0;
- `esp_smartconfig_start_local` 0x210 and 0x214;
- `esp_smartconfig_stop_local` 0x64 and 0x1c6;
- `TOUCH_Deal_with` 0x9cc.

For each, the cases reaching the rarer outcome (1–2 per site) were rerun under an observer:
- every tabled stub they call returned a value inside its table;
- every `esp_crc8` result equalled the CRC-8/MAXIM of its input;
- none is labelled.

An earlier pass of the same check found `sc_recv_completed` 0x3ae reached by an unlabelled case
with band word 3. That is the band-mode label in README §3.
