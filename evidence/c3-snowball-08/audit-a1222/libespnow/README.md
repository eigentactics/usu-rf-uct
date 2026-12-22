<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222: libespnow fixes (2026-12-22)

Scope: the libespnow findings of the independent audit A-1222 (WRONG #3 mt_set_peer_rate_config,
WRONG #4 mt_get_key_idx.constprop.0, DOUBT A: pre-init entry for the class A/B log guards of
mt_register_send_cb, esp_now_add_peer, esp_now_unregister_send_cb, mt_register_recv_cb,
mt_get_user_oui and mt_get_key_idx) and the coordinator's ruling of 2026-12-22 on [P-abort].

## For review

| file | claim | effect if approved |
|---|---|---|
| `PROOF-P-abort-pmp-null.md` | a C3 data access below 0x20000000 is a precise, terminal load/store access fault (TRM v1.4 §1.8, ESP-IDF v6.1.1 PMP entry 0 locked no-access) | proofs may name [P-abort-PMP] |
| `PROOF-pre-init-espnow.md` | the approved class A/B sites of the six bodies hold for every call, not only after esp_wifi_init returned | DOUBT A closed; no ledger change |
| `PROOF-mt_set_peer_rate_config-null-args.md` | 0xe -> 0x10 and 0x2a -> 0x10 are infeasible (only caller passes non-NULL config and malloc result) | 0xe and 0x2a go to tools/infeasible_sites.json; the body returns to strong (34/52 + 18 proven) |
| `CONSTRUCTION-mt_get_key_idx-0x3a.md` | an in-domain schedule (aborted lock waits, lost counter increments; 2026-12-18 rulings) masks all 25 key indices | rejected (review 70); superseded by v2 |
| `CONSTRUCTION-mt_get_key_idx-0x3a-v2.md` (+ `keyidx_leak_sim.py`) | a mask-bit leak (an aborted `esp_now_del_peer` inside `ieee80211_mt_key_set_mask`'s read-modify-write) masks all 25 indices with the default config | approved (review 70 re-review): labels removed, strong at 3/5 |

## Oracle changes

- `oracle/rv32/case_families/wave48.py`:
  - mt_set_peer_rate_config: 11 caller-legal cases (phymode 0 with rate 41/42, phymode 1 rate 5,
    phymode 6; old rate config present; allocation failure; peer missing from the list; a two-node
    list). They take the arms the audit found only on illegal inputs. They pass through the
    existing stub screen, whose twins (real `chm_get_band_from_chan` result) are the counted cases.
  - esp_now_add_peer and esp_now_unregister_send_cb: one pre-init case each (`g_osi_funcs_p` and
    `g_espnow_lock` NULL). Appended after the family's existing cases, so the stored searched-pool
    diffs keep their base indices.
- `oracle/rv32/verify.py`: both bodies join `FAULT_TARGETS`; retail and the candidate both fault
  on a load at 0x4c. Control: without the entry the body fails `UC_ERR_READ_UNMAPPED`.
- `oracle/rv32/domain_overrides.json`: 20 mt_set_peer_rate_config cases labelled beyond domain by
  `label_rate_config.py` (index and case digest; `--check` re-derives them): config or peer NULL,
  rate > 42, phymode > 6, or phymode 0 with a rate other than 41/42 (the only caller's checks at
  esp_now_set_peer_rate_config +0xd4..+0x198).

Missing peer (0x2c6 -> 0x2c8): esp_now_set_peer_rate_config calls mt_get_peer and then this body
under g_espnow_lock; with the lock wait aborted (xTaskAbortDelay, in domain since 2026-12-18) another
task's esp_now_del_peer can unlink the peer between the two. That case is kept in domain.

## Regrade (build host, nice 15, ulimit -v 12 GB)

`tools/regress.py --keys` over the seven bodies, before (origin/main cc9186ec) and after: all pass.
`lowering.json` has the rows; only mt_set_peer_rate_config changes (36/52 strong -> 34/52 partial,
until the null-argument proof is reviewed). Per-arm witnesses after the change: every arm the audit
named (0x30, 0x274, 0x2c6, 0x2e8, 0x2ec) has an unlabelled caller-legal witness.

Retail listings used here stay outside the repository (regenerate with
`riscv32-esp-elf-objdump -dr --no-show-raw-insn` on the pinned libespnow.a / libnet80211.a).
