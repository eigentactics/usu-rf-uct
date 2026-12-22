<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Lemma: the TIM-bitmap index of ieee80211_set_tim is at most 1 (g_ic+431..432)

Lane: claude/pt-getie, 2026-12-22. This is for independent review.

It bounds the indexed row "TIM bitmap from +431" of review 71's g_ic census. Review 71 ruled that every unbounded
INDEXED row must be bounded away from `g_ic+436..439`.

Mechanical checks: [settim_check.py](settim_check.py), run on the pinned `libnet80211.a` (ESP-IDF v6.1.1, esp32c3)
with objdump. `--controls` adds three negative controls, each of which must be detected.

## Statement

On every in-domain execution, each byte store that `ieee80211_set_tim` makes into the TIM bitmap writes `g_ic+431` or
`g_ic+432`, and so never reaches `g_ic+436..439`.

## The store

`ieee80211_set_tim(node, set)` takes `aid` = the halfword at node+38 and computes:

- byte index `(aid >> 3) & 0x7ff`;
- bit `aid & 7`.

It loads the byte at `g_ic+431+index` and stores it back with the bit changed, at +0x4a (set) or +0x66 (clear). It
does so only when the bit changes. Because of the `& 0x7ff`, the two flag bits 14–15 do not matter, so a bound on
`aid & 0x3fff` bounds the index by `(aid & 0x3fff) >> 3`.

## Premises

### P1. Writers of node+38

libnet80211 has exactly 7 stores of a register to offset 38 of a base register (settim_check.py C1). Two of them
write a node's AID:

- `cnx_node_join+0x2fa` stores `0xC000 | i`. Here `i` is the first free slot in 1..`max_connection`, from the
  softAP's association-slot search.
- `sta_recv_assoc+0x2cc` stores the AID the station is assigned, on the node that `sta_input` passes in. That is a
  STA-vif node (see P3).

The other five do not write a node's AID:

- `hostap_recv_mgmt+0xb9a`, `cnx_connect_to_bss+0x12e` and `cnx_node_leave+0x1f4` store zero.
- `hostap_input+0x6fa` increments a counter in a global, not a node field.
- `ftm_set_t1t4_cb+0xde` writes into a frame header.

Nodes are allocated zeroed (`cnx_node_alloc`, OS-adapter `_wifi_zalloc`).

### P2. The softAP AID range

- `max_connection` is the NVS softAP configuration byte. It is clamped by `wifi_softap_max_support_num`, which
  returns 0, or `17 − n` when that is at most 14, or else 15, with n the number of encrypted ESP-NOW peers. So its
  result is at most 15 (settim_check.py C4, by shape).
- The softAP's association-slot bitmap at `g_ic+428` is 16 bits wide.
- Therefore `i ≤ 15`, which gives `aid & 0x3fff ≤ 15` and an index `≤ 1`.

### P3. Only softAP-vif nodes reach set_tim

set_tim is called from exactly 6 sites in 6 functions (settim_check.py C2, compared by count and by a hash of the
sorted caller names), and its address is never taken.

**Why each caller passes a softAP-vif node:**

- `ieee80211_node_pwrsave` passes the `hostap_input` node. RX dispatch (`ampdu_dispatch`, both the library copy and
  the ROM copy) calls `hostap_input` (`net80211_funcs+132`) only when `node->vif != g_ic->sta_vif`, and nothing else
  loads that slot.
- `ieee80211_pwrsave` is reached from `ieee80211_mgmt_output`, which requires `vif+312 == 1` (the softAP), and from
  `ieee80211_output_process`. Both paths require node flag bit 4. That bit is set only by `ieee80211_node_pwrsave`
  (settim_check.py C3), on the `hostap_input` node and on the softAP's bss node.
- `ieee80211_psq_drop_one_pkt` passes a node from its scan of the softAP's power-save queues, i.e. the softAP slot
  arrays.
- `ieee80211_pwrsave_txcb` passes `cnx_node_search(addr1)`. That search covers only `g_ic+20`: its bss node and its
  station slots. The tx-callback flag is set only for frames of the softAP vif.
- `cnx_node_leave` is guarded by node flag bit 4 (see above), and it returns early for the vif's own bss node.
- One further caller is held (private); see coordinator. It passes a node from the softAP input path; this was
  verified privately on 2026-12-22.

`node->vif` is set once, in `cnx_node_alloc`, on a freshly zeroed node, so a node's vif never changes.

## Proof

1. By P3, every node that set_tim receives is a softAP-vif node.
2. By P1, such a node's AID is written only by `cnx_node_join`. The station-side writer touches only STA-vif nodes,
   which never reach set_tim. Otherwise the AID is 0, either from the zeroed allocation or from one of the zero
   stores.
3. By P2, the AID is at most `0xC000 | 15`. So the index is at most 1, and every store writes `g_ic+431` or
   `g_ic+432`. ∎

## Scope and limits

- **Modes.** STA, softAP, APSTA, mesh and ESP-NOW are all covered:
  - mesh children join the softAP through `cnx_node_join`;
  - the mesh parent is a STA-vif node;
  - ESP-NOW peers are never given an AID.
- **Other archives.** No archive other than libnet80211 references set_tim, the power-save functions or the softAP
  input functions.
- **Limit of the P1 census.** It finds stores of the form `sh`/`sw x,38(base)`. A node written through another
  base and offset, or by a block copy of a whole node, would not be found. None was seen, but this is a stated
  limit, not a proved one.
- **Unverified tools.** The vif split (P3) and the AID formula (P1, P2) are argued from the pinned bodies. Only
  C1–C4 are mechanical.

## Use

- The "TIM bitmap from +431" row of review 71's census is bounded to `[431, 432]` and does not reach the
  `wpa_funcs` holder at `g_ic+436`.
- ptsto models sub-word stores into a global as scalars that never write the word map, so the C3 points-to
  figures do not change.
- The `cnx_auth_done+0x4fc` X has a different cause: the `wpa_funcs` table escapes at an undeclared slot (see
  `../stack/RETM.md`, "Follow-up 4").
