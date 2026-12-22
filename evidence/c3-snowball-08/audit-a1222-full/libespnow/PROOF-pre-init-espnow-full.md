<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Pre-init lemma, full libespnow scope (audit A-1222-full, root cause A)

Status: for independent review. Author: a1222-wifi-small (Claude). It extends
`../../audit-a1222/libespnow/PROOF-pre-init-espnow.md` (the "first lemma", six bodies) to every
other libespnow body the full audit marked DOUBT A. It changes no site and no ledger entry. It
removes the one premise the approved class A/B entries (infeasible-review-02, amended by
infeasible-review-05) still had: "the call entered after esp_wifi_init() returned". Pre-init public
calls are in domain (coordinator 2026-12-18). The A-1222-full ruling put the esp_wifi_init window in
domain; the later a1222-n80 ruling (2026-12-22) puts calls made before esp_wifi_init returns out of
domain. The lemma holds under either reading.

Pinned archive: libespnow.a, sha256 `5e12275896a7d56ca2cef900ad8a0a8a6dc8a0279c58bf4a7bf55f996620c226`.

## Premises (cited, not re-proved)

- **W1** (infeasible-review-40 §2, as in the first lemma). `g_osi_funcs_p` is ROM-ld data. Its only
  store is at `wifi_osi_funcs_register` +0x60. That store happens only while the pointer is 0, only
  with a non-NULL argument, and the pointer is never cleared. So over a run its value is 0 until one
  store of a non-NULL pointer, then that pointer forever.
- **A-ROMBSS** (coordinator 2026-12-21). The pointer is 0 when application code starts.
- **Default adapter** (review-05 wording). Its `_log_write` slot (+332) is non-NULL, and no store
  reaches it.
- **[P-abort-PMP]** (`PROOF-P-abort-pmp-null.md`, approved in review 70). A C3 data access to an address below 0x20000000
  does not complete: the panic handler ends the execution.

## Mechanical check

`python3 -B evidence/c3-snowball-08/audit-a1222-full/libespnow/preinit_check.py` reads the pinned
archive at run time (`objdump -dr`, `readelf -s`) and stores nothing retail. Exit 0 means all of the
checks below passed.

1. **Branch targets.** Every relocated branch or jump target that objdump shows must equal a value of
   the label its relocation names.
2. **Forward must-analysis.** Over each wrapper's CFG, the state is
   `({register: safe}, dereferenced)`.
   - A `lw` with `R_RISCV_LO12_I g_osi_funcs_p` puts a P value in its destination register. That
     value is *safe* when some P value was already dereferenced on the path (W1).
   - A load or store with a non-negative offset through a P register sets `dereferenced`. It also
     marks that register safe: a NULL P traps there, because the address is below 2048.
   - `mv` copies a P register. Calls clobber ra, t0–t6 and a0–a7. Any other write drops its
     destination register.
   - At joins, register sets are intersected and both flags are ANDed.
3. **Sites.** Each infeasible site of the body and each `R_RISCV_CALL` to an `mt_*` body is checked:
   - a class A site (a branch whose tested register holds a P value) passes only if that value is
     safe;
   - every other site, and every call, passes only if `dereferenced` is set.
4. **Controls.** `mt_init` (sites 0x5e and 0xcc) and `mt_get_version` (0x1a) test a freshly loaded
   P before any dereference. Both are reported FAIL; the script exits 1 if either is missed.
5. **Caller census.** Every relocation in the 17 pinned archives (`tools/c3-radio-archives.sha256`)
   against each `mt_*` symbol or its `.text.` section symbol, plus every C3 ROM linker script.

Result (2026-12-22): all 20 wrappers pass, both controls FAIL as required, and every `mt_*`
reference is an `R_RISCV_CALL` listed below. There is no data relocation, no address formation and
no ROM alias. No ESP-IDF v6.1.1 source references an `mt_*` symbol (`grep -rn` over `components/`,
`*.c`/`*.h`/`*.ld`/`*.lf`).

## Lemma

For every call of a public wrapper in the table, whenever it is entered (before, during or after
esp_wifi_init, or after esp_wifi_deinit), and for every `mt_*` callee it reaches:
- no listed class A site takes its `g_osi_funcs_p == NULL` arm;
- no listed class B site takes its NULL-`_log_write` arm.

Proof. Take any execution path. By check 2, before the path reaches a listed site or an `mt_*`
call, it dereferences some P value V (`lw rd,off(V)`, 0 ≤ off < 2048).
- If V = 0, the access address is below 0x20000000, so by [P-abort-PMP] the execution ends there,
  before any site or callee.
- If V ≠ 0, the single store of W1 has already happened. Every later load of `g_osi_funcs_p`, in
  the wrapper or in any callee, returns that same non-NULL pointer. So class A tests on values
  loaded after the dereference are false, and check 2 requires every tested P value to be such a
  value or V itself.
- The pointer is the registered default adapter, whose +332 is non-NULL and never written. So
  class B tests are false.

**Callees.** The `mt_*` bodies load `g_osi_funcs_p` themselves, after entry. By the census, their
only entries are the calls below, each reached after the wrapper's dereference. So every load they
make returns the non-NULL pointer, and their class A/B sites hold by the same argument. ∎

**The esp_wifi_init window** (A-1222-full ruling; the a1222-n80 ruling later puts such calls out of
domain, and the argument below holds either way). In that window, `g_log_level` is 3 while the
adapter is not yet registered. These bodies never test `g_log_level`: their guards test P (class A)
and P+332 (class B). A call that loads P = 0 inside the window traps on its first adapter access
(+76 = 0x4c, or +84 = 0x54). A call that loads P ≠ 0 runs after the registration. A registration
that lands between a wrapper's load and its dereference changes nothing: the dereference uses the
value already loaded.

## Bodies covered

Sites are those in `tools/infeasible_sites.json`. For mt_set_lmk, mt_copy_peer and mt_send the ledger's
`infeasible_sites` field is empty on this branch (held entries), so the JSON is the source.

**Coverage debt, not proof debt** ([P-abort-PMP] obligation 3): pre-init calls of these wrappers fault at
+76/+84, an in-domain fault outcome (12-18). Unlike esp_now_add_peer and esp_now_unregister_send_cb,
they have no `verify.FAULT_TARGETS` pre-init case yet.

### Public wrappers

Each wrapper is entered directly as a public `esp_now.h` API. The second column is where each
wrapper calls its `mt_*` body.

| body | calls into `mt_*` | class A/B sites | check |
|---|---|---|---|
| esp_now_deinit | +0xbc mt_deinit | 0x36 0x3c 0x86 0x8c (0xc6: review 31, not class A/B) | pass |
| esp_now_del_peer | +0xcc mt_del_peer | 0x3e 0x44 0x90 0x96 | pass |
| esp_now_fetch_peer | +0xd4 mt_fetch_peer | 0x42 0x48 0x96 0x9c | pass |
| esp_now_get_peer | +0xd4 mt_get_peer | 0x42 0x48 0x96 0x9c | pass |
| esp_now_get_peer_num | +0xcc mt_get_peer_num | 0x3e 0x44 0x90 0x96 | pass |
| esp_now_get_version | +0x84 mt_get_version | 0x3e 0x44 | pass |
| esp_now_init | +0x156 mt_init | 0x38 0x3e 0x8c 0x92 0xd2 0xd8 0x11c 0x122 | pass |
| esp_now_is_peer_exist | +0xbe mt_is_peer_exist | 0x34 0x3a 0x86 0x8c | pass |
| esp_now_mod_peer | +0xcc mt_mod_peer | 0x3e 0x44 0x90 0x96 | pass |
| esp_now_register_recv_cb | +0xcc mt_register_recv_cb | 0x3e 0x44 0x90 0x96 | pass |
| esp_now_register_send_cb | +0xcc mt_register_send_cb | 0x3e 0x44 0x90 0x96 | pass |
| esp_now_send | +0xe8, +0x15e mt_send; +0x190 mt_fetch_peer | 0x48 0x4e 0xa4 0xaa 0x11c 0x122 | pass |
| esp_now_set_peer_rate_config | +0x1de mt_get_peer; +0x252 mt_set_peer_rate_config | 0x42 0x48 0x98 0x9e 0xec 0xf2 0x13e 0x144 0x16a 0x170 0x19e 0x1a4 0x204 0x20a | pass |
| esp_now_set_pmk | +0xcc mt_set_pmk | 0x3e 0x44 0x90 0x96 | pass |
| esp_now_set_user_oui | +0x84 mt_set_user_oui | 0x3e 0x44 | pass |
| esp_now_set_wake_window | +0xcc mt_set_wake_window | 0x3e 0x44 0x90 0x96 | pass |
| esp_now_unregister_recv_cb | +0xc4 mt_unregister_recv_cb | 0x3a 0x40 0x88 0x8e | pass |

The first lemma's esp_now_add_peer, esp_now_unregister_send_cb and esp_now_get_user_oui were
re-checked: they pass.

### mt_* bodies (callee clause)

Each of these is entered only through the census entries listed.

| body | entries (census) | class A/B sites |
|---|---|---|
| mt_deinit | esp_now_deinit +0xbc | 0x64 0x6a 0xf4 0xfa 0x142 0x148 0x188 0x18e 0x1be 0x1c4 (0x1be tests the P loaded at 0x182) |
| mt_del_peer | esp_now_del_peer +0xcc | 0x20 0x26 |
| mt_fetch_peer | esp_now_fetch_peer +0xd4; esp_now_send +0x190 | 0x1a 0x20 |
| mt_get_peer | esp_now_get_peer +0xd4; esp_now_set_peer_rate_config +0x1de | 0x22 0x28 |
| mt_get_peer_num | esp_now_get_peer_num +0xcc | 0x1a 0x20 |
| mt_get_version | esp_now_get_version +0x84 | 0x1a 0x20 |
| mt_init | esp_now_init +0x156 | 0x5e 0x64 0xcc 0xd2 |
| mt_is_peer_exist | esp_now_is_peer_exist +0xbe; mt_add_peer +0x13c | 0x14 0x1a |
| mt_set_pmk | esp_now_set_pmk +0xcc | 0x1a 0x20 |
| mt_add_peer | esp_now_add_peer +0xcc | its 28 ledger sites (0x16 … 0x3fc) |
| mt_mod_peer | esp_now_mod_peer +0xcc | 0x1e 0x24 0x156 0x15c 0x19c 0x1a2 |
| mt_set_lmk | mt_add_peer +0x2b6; mt_mod_peer +0xe6 | 0xa8 0xae |
| mt_copy_peer | mt_get_peer +0x8a; mt_fetch_peer +0x86 | 0x84 0x8a |
| mt_send | esp_now_send +0xe8, +0x15e | 0x32 0x38 0xbe 0xc4 (0x10e is not class A/B) |

The following bodies have no infeasible sites, and their entries are as the census lists:
`mt_set_user_oui`, `mt_set_wake_window`, `mt_unregister_recv_cb`, `mt_clear_lmk` (mt_deinit +0xae,
mt_del_peer +0xae, mt_mod_peer +0xac/+0xf0), and `mt_set_peer_rate_config` (+0x252 only; partial
for other reasons). `mt_unregister_send_cb` has no sites either. `mt_register_*`, `mt_get_user_oui` and
`mt_get_key_idx.constprop.0` were in the first lemma; the census confirms their entries.

## Out of scope; debt

- **Not reached through a wrapper.** `mt_send_cb`, `mt_recv_cb` and `mt_get_lmk` are address-taken
  only in `mt_init` (HI20/LO12 at +0x38/+0x40, +0x92/+0x96, +0xa2/+0xa6), as callbacks registered
  with libpp/libnet80211. `mt_get_peer_info` is called from esp_now_switch_channel_tx (which checks
  wifi_init_completed first) and from libnet80211's offchan_txop_start. The audit did not mark these
  bodies A, and this lemma does not cover them. The registration argument (they become callable only
  after mt_init ran, so after a non-NULL P) is plausible but not written here.
- **No debt among the listed bodies.** Every path to every listed site passes check 2.
