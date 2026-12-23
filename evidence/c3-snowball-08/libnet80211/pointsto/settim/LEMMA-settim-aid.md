<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Lemma (recorded argument): the TIM-bitmap index of ieee80211_set_tim is at most 1 (g_ic+431..432)

Lane: claude/pt-getie, 2026-12-22. Revised after review 89 (CHANGES: F1–F5) and review 92 (CHANGES: R1, R2).

**Status: argument recorded; analysis debt.** The argument gates on heap-object fields:

- node+38, node+12 bit 4 and node+0;
- softAP vif slots +236/+516;
- STA vif+228;
- `g_wifi_nvs`+1014.

It establishes those gates with offset censuses. Under the 2026-12-21 n80-triage ruling, a heap-field gate cannot
stand on an offset census alone. This lemma therefore bounds review 71's "TIM bitmap from +431" row only *modulo* a
node (and vap, `g_wifi_nvs`) points-to result. It closes that row once the node points-to lemma is established
(`../node/README.md`; today ESC = {node, vap}). Until then it is recorded, not claimed.

Mechanical checks: [settim_check.py](settim_check.py) recomputes the censuses from the pinned `libnet80211.a`
(ESP-IDF v6.1.1, esp32c3) and compares them with [settim_sites.json](settim_sites.json) (counts and set hashes).
`--list` prints the site lists for a reviewer. `--controls` appends each mutation object in `ctl/` to its own copy of
the archive, and each must be detected. The objects are review 89's `m_caught` and `m_addr`, and review 92's
single-pattern objects: `s1`–`s5` (sb at 38, sw at 36, an addi-derived base at 38, `li 16`/`sw 12`, `or 48`/`sw 12`),
`o1` (a constant through a join), `o2` (a call's result), `o3` (an addi base through a join) and `o5` (a copy of
another object's +12).

## Statement

On every in-domain execution, each byte store that `ieee80211_set_tim` makes into the TIM bitmap writes
`g_ic+431` or `g_ic+432`, so it never reaches `g_ic+436..439`. This holds given the premises below, including
the points-to premise of the Status paragraph.

## The store

`ieee80211_set_tim(node, set)`:

- takes `aid` = the halfword at node+38;
- computes the byte index `(aid >> 3) & 0x7ff` and the bit `aid & 7`;
- reads the byte at `g_ic+431+index` and, only when the bit changes, writes it back with that bit changed, at +0x4a
  (set) or +0x66 (clear).

The index is therefore at most `(aid & 0x3fff) >> 3`.

## Premises

### P1: writers of a node's AID halfword

**The census (C1).** It takes every store (`sb`/`sh`/`sw`) whose bytes may overlap offsets 38..39 of a non-sp base,
either directly or through an `addi`-derived base register. The census is join- and call-aware: when the reaching
`addi` does not reach the store cleanly, every `addi` constant of that register in the function counts, plus 0. There
are 35 sites, and `--list` prints them. Review 89 classified 26 of them (F2). The other 9 come only from the
join-aware widening (a base register with another `addi` constant elsewhere in its function); their classification is
open debt (see R2 below).

**The two real AID writes:**

- `cnx_node_join+0x2fa` stores `0xC000 | i`, with `i` the free slot index in 1..`g_wifi_nvs+1014` in the softAP
  vif's slot table.
- `sta_recv_assoc+0x2cc` stores the assigned AID on the node at STA `vif+228`. That field is written only by
  `ieee80211_mlme_connect_bss+0x16`, into `g_ic+16`'s vif, from `cnx_connect_op` ← `cnx_connect_to_bss` ←
  `cnx_rc_search`. `cnx_sta_leave` zeroes it.

**Zero stores:** `hostap_recv_mgmt+0xb9a`, `cnx_connect_to_bss+0x12e` and `cnx_node_leave+0x1f4`.

**Every other site writes an object that is not a node.** Among them:

- the `g_hmac_cnt` counter (`hostap_input+0x6fa`);
- FTM session and frame buffers (`ftm_*`);
- the BA-rx object (`ampdu_rx_start.constprop.0+0x122`);
- vif fields;
- scan and AP-record outputs;
- configuration and NVS item structures;
- TX descriptor and header copies.

### P2: the softAP AID range

`i ≤ g_wifi_nvs+1014 ≤ 15`. The byte at `g_wifi_nvs+1014` has two writers:

- `wifi_softap_set_config+0x6ba`/`+0xabe` store `min(config value, wifi_softap_max_support_num())`. That function
  returns at most 15 (C4).
- The NVS load goes through the item table. `wifi_nvs_cfg_init+0x534` registers this item with min 1, max 15 and
  default 10, and `wifi_nvs_load` stores the default when the loaded value is out of range.

So `aid & 0x3fff ≤ 15`, and the index is at most 1.

### P3: only softAP-vif nodes reach set_tim

**Call sites (C2).** There are 6 call sites in 6 functions, and set_tim's address is never taken.

**Node pools.** Nodes live in three pools: the softAP station slots, the STA rc (scan-result) pool, and each vif's
bss node. A node's vif field (node+0) is written only by:

- `cnx_bss_init+0x50`, called from `cnx_node_alloc` and, for the STA rc pool with vif = `g_ic+16`, from
  `scan_parse_beacon+0xb20`;
- `wifi_create_sta+0xbe`;
- `wifi_create_softap+0xb2`.

Each pool's vif is therefore fixed.

**Each caller:**

| Caller | Node | Why it is a softAP-vif node |
|---|---|---|
| `ieee80211_node_pwrsave` | the `hostap_input` node (only when its AID ≠ 0, +0x590) | `hostap_input` is `net80211_funcs+132`. It is called from RX dispatch (`ampdu_dispatch`, library and ROM, only when `node->vif != g_ic->sta_vif`) and from `ap_rx_cb+0x10`, a tail call with vif = `g_ic+20` and node = NULL. In that case `hostap_input` takes the node from the softAP `cnx_node_search`. `wifi_nvs_cfg_init+0xae` only null-checks the slot. |
| `ieee80211_pwrsave` | from `ieee80211_mgmt_output` (requires `vif+312 == 1` and bit 4, +0x1be) and `ieee80211_output_process` (requires bit 4, +0x242) | Bit 4 is set only on softAP-vif nodes (C3). Its address is also stored at `net80211_funcs+56` (`net80211_funcs_init+0xf8`), and no load of slot 56 was found: not in the library (objdump), and not in the rev0/3/101 ROM, where review 89 used a linear register tracker that follows spills only through sp slots. |
| `ieee80211_psq_drop_one_pkt` | from the scan of the softAP's power-save queues | softAP slot arrays |
| `ieee80211_pwrsave_txcb` | `cnx_node_search(addr1)` | the search covers only `g_ic+20`; the tx-callback flag is set only for softAP-vif frames |
| `cnx_node_leave` | guarded by bit 4 (+0x1ba); returns early for the vif's bss node | bit 4: C3 |
| one further caller: held (private); see coordinator | the `hostap_input` node register | verified privately and in review 89 |

**Bit 4 (C3).** Every non-sp store to offset 12 is checked. A value counts as bit-4-free only through a single
reaching definition, meaning no join point and no call lies between that definition and the store. The definition
must be one of:

- a bit-4-free constant;
- a mask without bit 4;
- `ori`/`or` with bit-4-free constants over such a value;
- a reload of the flag word through the same base register.

All other stores may set bit 4. There are 143 such sites, pinned by count and hash.

- On a node, only `ieee80211_node_pwrsave` (+0x22/+0x34) sets bit 4. It does so on the `hostap_input` node and on the
  softAP's bss node.
- Every other site writes an object that is not a node, or writes a value whose bit 4 is clear. That includes the
  whole-word flag writes in `hostap_recv_mgmt`, `hostap_auth_open` and `create_new_bss_for_sa_query_failed_sta`
  (constants without bit 4).
- **Open debt (review 92, R2).** No per-site node/non-node classification of the 143 C3 sites, or of the 9
  join-derived C1 sites, is recorded. Review 89 classified categories, not sites. Review 92 checked four of the new C3
  sites by hand (`ieee80211_ccmp_decrypt`, `ieee80211_ioctl_process`, `offchan_roc_req`, `scan_set_default_params`),
  and all have bases that are not nodes. The full classification is open, and P3's "only node_pwrsave sets bit 4 on a
  node" rests on it. Like the rest of the lemma, it is superseded by a node points-to result.

**Named assumptions.** The vif split depends on pointer identity with `g_ic+16`/`+20`. Two assumptions are therefore
named:

- **A-LIVE:** no stale pointer is used. Stale slot or rc pointers across mode switches (for example
  `wifi_destroy_sta` → `cnx_remove_all_rc`) are a named UB window, not an in-domain execution.
- **The lifecycle ruling:** API calls before `esp_wifi_init` returns, or concurrent with `esp_wifi_deinit`, are out
  of domain.

## Proof (given the premises)

1. By P3, every set_tim node is a softAP-vif node.
2. Such a node's AID is written only by `cnx_node_join` (P1). The STA-side writer writes the node at STA `vif+228`,
   which belongs to the STA pool. Otherwise the AID is 0 (zeroed allocation, or one of the zero stores).
3. By P2 the AID is at most `0xC000 | 15`, so the index is at most 1 and every store writes `g_ic+431..432`. ∎

## Limits

- **Census scope.** The C1 and C3 censuses see direct and `addi`-derived stores. Writes through other aliases, or a
  block copy of a node, are covered only by the points-to premise in the Status paragraph.
- **ROM.** Review 89's ROM slot tracker is linear.
- **NVS items.** The NVS blob items below +1014 end before +1011 (review 89's note; not re-checked here).

## Use

- Review 71's "TIM bitmap from +431" row is bounded to [431, 432] modulo the points-to premise.
- ptsto models sub-word stores into a global as scalars that never write the word map, so this lemma changes no C3
  points-to figure.
- The `cnx_auth_done+0x4fc` X has a different cause; see `../stack/RETM.md`, "Follow-up 4".
