<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ieee80211_encap_amsdu: in-domain cases for the A-MSDU arms (hand-written wifi_init_config_t)

Body: `ieee80211_encap_amsdu` (`libnet80211.a` ce1d11b7…, `ieee80211_output.o`). Ledger: candidate,
partial 14/15. The one-way site +0xde is analysis debt (see README). This note covers the other 14
sites. All of them sit behind the gate at +0xa, and the 2026-12-20 runtime-gate ruling puts that
gate in domain.

## The gate is a public config field

- **The gate value.** +0xa tests `g_wifi_menuconfig` +76. The only store to it is
  `wifi_menuconfig_init` +0x1a0, which copies `config->amsdu_tx_enable` (wifi_init_config_t +100)
  unchanged, after the +0x1c memset that zeroes the whole 104-byte object.
  - `tools/objscan.py` (review 29's nvsscan, with the object and range made parameters) searched all
    22 members of the Wi-Fi archives that name the object; `menuconfig76-scan.tsv` has the output.
    The only other uses are argument and escape reports:
    - `wdev_data_init` stores the object's address into ROM's `g_wifi_menuconfig_ptr`. The ROM
      readers through that pointer (`esf_buf_alloc`, `esf_buf_recycle`,
      `config_is_cache_tx_buf_enabled`; rev0/rev3/rev101) only load +8, +64 and +84.
    - Two `wifi_log` calls, and one call whose callee overwrites a5 before reading it.
- **The app sets it.** In its own `wifi_init_config_t` the application writes:
  - `amsdu_tx_enable = 1`;
  - `ampdu_tx_enable = 0` (see the node premise below);
  - the cached-TX bit `CONFIG_FEATURE_CACHE_TX_BUF_BIT` (1<<1) in `feature_caps`;
  - `cache_tx_buf_num >= 4`. Each queued frame holds a type-9 buffer, and the three-queued cases
    hold the target's plus three at once (review 54).

  The 12-18 and 12-20 rulings put hand-written config fields in domain.
- **No PSRAM needed.** ESP-IDF's only checks of these fields (`esp_wifi_psram_check`, wifi_init.c)
  are compiled only under `CONFIG_SPIRAM`, which is unset on the C3 default.
  - `esf_buf_setup` allocates the cached-TX buffers (type 9, `cache_tx_buf_num` of them, from
    menuconfig +20) through `esf_buf_alloc_dynamic`. That goes through OS-adapter slot +360,
    `_wifi_malloc`, which is `wifi_malloc` → `malloc` in `esp32c3/esp_adapter.c`.
  - So the allocation comes from the internal heap. Four buffers of about 1.7 KB each fit.
  - This is a static reading. It has not been run on a board.
- **What the cache bit does.** `config_is_cache_tx_buf_enabled` (menuconfig +64 bit 1) is what lets
  `ieee80211_output_process` queue data frames on `s_tx_cacheq`. That list is what the body walks
  (`.LANCHOR1`, at arena +0x3614 in the fixture).

## Cases

The new `model_case` cases are in `oracle/rv32/case_families/wave27.py`. Each one has:
- complete ebs: lldesc and buffer, txdesc with word 0, tid in word 1 and the interface bit in
  word 4, and the length;
- unicast DA `02:a5:a5:00:00:01`, with ethertype 0 (or EAPOL in one case);
- the target's tid preset to 0. In retail the target enters with tid 15 (`esf_buf_alloc` ORs 15
  into txdesc word 1), and `send_check` classifies it and writes the result: 0 for these frames. A
  preset of 0 gives the same helper return sequence and the same body branches (review 54). The
  model raises on tid 15;
- a well-formed `s_tx_cacheq` (head, link at +40, tail pointer).

The three helpers the body calls return what the retail helpers return on that state
(`wave27_callbacks.amsdu_helper_model`, opted in by `AMSDU_MODEL_MAGIC`; per call, not per case):

| Helper | How the model computes it |
|---|---|
| `ieee80211_amsdu_length_check` | Exact retail arithmetic: `roundup4(len + 8) + acc < 1551` (16-bit). |
| `ieee80211_amsdu_send_check` | Returns 0 for txdesc word 0 bit 14, `len + 8 > 1550`, or ethertype 0x888e at buf+12 (retail reads +12 whatever bit 15 says; review 54). Otherwise 1, given the node premise below. |
| `ieee80211_amsdu_encap_check` | Returns 0 when the interface bits differ. Otherwise compares the target's tid with `ieee80211_classify`'s result. For a STA, unicast, ethertype-0 frame that result is 0 (classify +0x17e, +0xe8..+0xf4, +0x182 → +0x11c..+0x13e) under the same premise. |

The model raises on any state it does not cover, so a case cannot quietly rely on a value the
retail helper would not return.

Grading cannot catch an error in the model, because retail and candidate both see the model's
value. `tools/test_amsdu_helper_model.py` (tier 2) therefore runs
`oracle/rv32/amsdu_model_replay.py`, which links the retail helpers and the real classify from the
pinned archive and compares them with the model over a state grid.
- The model must agree on every state it accepts: 205 compared, 28 refused, 0 mismatches.
- The replay must disagree when the premise is broken. Flag 0x800 gives 48 mismatches, and BE ACM
  = 1 gives 2.
- Review 54's mutants M1 (threshold 1651) and M3 (send_check reading +20 under bit 15) give 10 and
  24 mismatches. The method follows review 54's harness.
- The opt-in tag moved from arena+0x3f50 (verify.py's `gcmp` PROVIDE) to the free arena+0x3fb0.

**Node premise (review 54).** `ieee80211_search_node` returns the STA's BSS node N. N's flags (+12)
have 0x2 (QoS) and 0x80000 set and 0x800 clear, N+151 is 0, and N's vap is the STA vap.
- **Scope.** encap_amsdu never reads N. The premise only fixes the helpers' returns.
- **0x80000 (A-MSDU TX).** Set by `ieee80211_amsdu_negotiate` +0x4c/+0x6e/+0x88 (from `cnx_node_join`
  and `scan_parse_beacon`) and by `ieee80211_ht_node_init` +0x88. The latter needs vap
  `iv_flags_ht` bit 22, which `ieee80211_ht_attach` sets from menuconfig +76.
- **0x2 (QoS).** Set by `sta_recv_assoc` +0x30c for a WMM AP.
- **0x800 (A-MPDU TX).** Its only setter is `ieee80211_ht_node_init` +0x76 (`or 0xc40`), and only the
  `cnx_bss_init` +0x44 node memset clears it.
  - The setter runs when vap+324 bit 20 (AMPDU_TX) is set. `ieee80211_ht_attach` sets that bit from
    menuconfig +32, which is config `ampdu_tx_enable` (default y). For a STA it also needs a
    pairwise cipher other than TKIP.
  - **The cases therefore assume a hand-written `ampdu_tx_enable = 0`** (12-18 ruling). A TKIP or
    non-HT AP would equally leave 0x800 clear.
  - With the default `ampdu_tx_enable = 1` and a CCMP HT AP, 0x800 is set, `send_check` consults
    the per-TID BA state instead, and these cases would not apply.
- **+151.** The ACM byte for ESP AC index 2, which is **BE**: the access category classify uses for
  tids 0 and 3. `ieee80211_parse_wmeparams` writes it from the AP's WMM Parameter element. It is 0
  for an AP without admission control, and after the memset.

| Case | Queue (len, interface) | Arm outcomes it adds (measured by `--case-edges`) |
|---|---|---|
| gate off (default config) | none | +0xa taken |
| EAPOL target | (50, STA) | +0x34 send_check 0 |
| empty queue | none | +0x7e head NULL, +0x9a bit 15 clear |
| one match | (50, STA) | aggregation: +0x11a, +0x128, +0x15c head, +0x164 tail, +0x184 first, +0xbe both, +0x9a set |
| two matches | (50), (46) | +0x164 non-tail, +0x184 already set, +0x200 both |
| three | (50), (46), (50) | +0x82 s4 == 3 |
| length fails | target 800, (800) | +0x11a length check 0 |
| tid differs (beyond-domain) | target tid 3, (50) | none counted: an ethertype-0 target gets tid 0 from send_check, so tid 3 is not producible (review 54); +0x128's 0 arm comes from the SoftAP-head cases |
| SoftAP head | (50, AP), (46), (50) | +0x15c not head, +0x1b0 successor present |
| match as tail | (50, AP), (46) | +0x1b0 no successor (tail pointer moves) |
| non-matching successor | (50, AP), (46), (50, AP) | +0x1b0 successor present |
| two links behind head | (50, AP), (46, AP), (50) | +0x1a6 loops back |
| length fails, then stop | (1500, STA), (50, STA) | the walk stops after a failed length check (kills review 54's break→continue mutant C3) |

- These cases plus the gate-off case reach 14 of 15 sites both ways (`regress.py --case-edges`).
  Only +0xde stays one-way.
- The earlier fixture cases set fixed helper returns that the case state contradicts: for example,
  queued ebs with no txdesc, and length-keyed encap answers. They now carry a beyond-domain label
  (`domain_label`). They still run and compare, but they no longer count.
- Branch coverage is unchanged at 14/15, and the body stays partial because of +0xde.
