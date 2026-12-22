<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libespnow: refresh census, fixture-hook audit and value check (espnow-refresh, 2026-12-21)

**Question.** This applies the libnet80211 refresh method (`../libnet80211/refresh/`) and the libnet80211
fixture-hook audit (`../libnet80211/hook-audit/`) to libespnow.a (sha256 `5e122758…c226`). Which one-way
sites close? Do any hooks change state the body reads again? Do any hooks give a counted arm a value
retail cannot produce (the 2026-12-19 synthetic-output rule)? Are the counted arms reached in domain
(the 2026-12-18 audit standard)?

**Base.** main 5b383373. All 51 libespnow entries were `whole` and `strong`, with 227 of 423 branch sites
both ways, so no body was `partial` and there were no candidates. The census therefore covers every
one-way site of every body. 1 libespnow body is held (private); see coordinator. It has no branch sites
and no hook hits, and it is not named in the files here.

**Inputs.** The 23 pinned searched pools were regenerated from `oracle/case-manifest.json` (seed 1,
iteration budget, `PYTHONHASHSEED=0`). Regraded at the base, they reproduce the ledger exactly:
`tools/ledger_sync.py` would change nothing. The pools are untracked, as before.

## Results

| | Before (main 5b383373) | After |
|---|---:|---:|
| Bodies accepted | 51 / 51 | 51 / 51 |
| Branch sites both ways | 227 / 423 | 226 / 423 |
| One-way sites approved | 196 | 197 (review 69 adds `mt_get_lmk` 0xa) |
| `strong` / `partial` | 51 / 0 | 51 / 0 |
| Hook-audit hits (read, foreign write, re-read) | | 0 in 1,053 runs |

The one change is to `mt_get_lmk`. Its 0xa arm was reached only by a searched case that no real caller
can produce, so that case is now labelled, and the body went to 2/5 partial. The proof that the arm is
infeasible was then approved by review 69 (2026-12-22), so `mt_get_lmk` is strong again at 2/5.

### 1. One-way sites (`census.json`, part 1)

| Class | Sites | Bodies |
|---|---:|---:|
| approved (`tools/infeasible_sites.json`: reviews 02 and 31) | 196 | 43 |
| approved (review 69, `PROOF-mt_get_lmk-a0.md`) | 1 | 1 (`mt_get_lmk`, already counted above) |

Every one-way site the base had is already approved. The log guards are reviews 02 and 31, and the
assertion arms of `mt_deinit` and `mt_add_peer` are hang cases. The only new one-way site is the one
this branch opens.

### 2. Fixture-hook audit (`tools/hook_audit.py`; `hook-audit.json`)

- **Hits.** None in 50 bodies (1,053 tracked retail runs), and none in the held body (counts only).
  No stub or hook changes a byte that the body read before the call and reads again after it.
- **Coverage of the audit.** `hook_events.py` runs the same instrumentation and tallies what the audit
  saw short of a hit. There are 3,906 foreign writes: Python hooks, plus guest stores outside the
  body such as `memset`. None of them is a "half window", that is, a write to a byte the body had
  already touched.
- **Positive control (deliberate mutation, not committed).** The `osi_slot_84` hook (`_mutex_lock`)
  was made to flip bit 4 of the ESP-NOW lock word in a scratch tree. hook_audit then reported 12 hits
  in `esp_now_get_peer` and 17 in `esp_now_get_version`, each a read at entry or at +0x82 followed by
  a re-read after the lock call, attributed to `wave48_callback:osi_slot_84`. The tree was restored
  with `git checkout` afterwards.

### 3. Value check

There are no class-(a) windows to value-check, so the check covers the two ways a hook value can still
reach a counted arm. Both are tallied per body in `hook-audit.json`.

**Consumed writes** are bytes a hook or out-of-body store changed that the body then reads.

| Body | Writer | Body read | Verdict |
|---|---|---|---|
| `esp_now_remain_on_channel` | guest `memset` | +0x92 | real code (the retail `memset` runs) |
| `esp_now_switch_channel_tx` | `osi_slot_372` (`_wifi_zalloc`) zero fill | +0x1ba (`op_id`, +36 of the request) | zeroed, as by the retail zalloc. The byte is only copied to the caller's struct; no arm depends on it. |
| `mt_add_peer` | `osi_slot_360` (`_wifi_malloc`) zero fill | +0x2aa (node+20) | retail `memset`s the 28-byte node at +0x1c4 before this read, so the value is retail's |
| `esp_now_set_peer_rate_config` | `osi_slot_360` zero fill, and the `mt_get_peer` fill (`peer_found` tag) | +0x1ec (record +24, the interface) | the zero is what the real `mt_get_peer` copies for a peer added with the STA interface; the tagged fills with the STA or SoftAP interface are records `esp_now_add_peer` can create |
| `mt_send_cb` | `ieee80211_get_tx_info_from_eb` fill | +0x9c (tx_info+24) | only passed on to the user's send callback; no arm depends on it |

**Unwritten pointer-argument reads** are body reads, after a stubbed call, of bytes up to 0x100 above
one of the call's pointer arguments that nothing wrote since the call. These are candidate
out-parameters that the hook leaves alone. Only arguments within the callee's arity
(`wave48_callbacks.ARITY`) are counted, and `hook-audit.json` gives them per callee and argument.
They are:
- reads of input structures the callee only reads (`mt_is_peer_exist`, `mt_get_peer_info` and
  `mt_get_key_idx.constprop.0` on the caller's peer record, `mt_copy_peer` in `mt_fetch_peer`);
- the body's own stack frame (the epilogue's saved registers above a stack argument:
  `esp_wifi_ipc_internal`, `mt_fp_*`, the user send callback);
- node fields that the real callee does not store, as for `mt_clear_lmk`, whose only stores are its
  own frame, and `mt_set_lmk` on the node's buffer pointer (`mt_add_peer`, `mt_deinit`,
  `mt_del_peer`, `mt_mod_peer`);
- the LMK buffer fields +184..186 after `wpa_crypto_funcs[4]` (`aes_128_encrypt` with length 16), which writes only the 16 bytes at +168
  (`mt_set_lmk`; the fields are passed to `ic_set_key`, with no arm);
- `mt_get_peer` in `esp_now_set_peer_rate_config`, the same interface field as above.

None of these is a value that retail cannot produce feeding a counted arm, so there are no labels from
the value check.

**Held.** 2 counted arms in 2 bodies, and 1 further site, depend on held material. Held (private); see
coordinator. They are not changed here.

### 4. Counted arms only the searched pools reach (`census.json`, part 2)

The bodies were graded with and without `oracle/rv32/espnow_cases/` (23 bodies fail without them,
for lack of an outcome). 25 counted arms in 23 bodies are reached only by searched cases. The
2026-12-18 ruling asks for one domain line per arm.
- **22 arms, lazy lock creation** (19 `esp_now_*` wrappers, plus 3 arms of
  `esp_now_switch_channel_tx`). `g_espnow_lock` is a `.bss` global that only libespnow references, so
  it is 0 at the first ESP-NOW call after boot. `_recursive_mutex_create` (OS adapter +76) then
  returns a handle, or NULL on allocation failure (the 2026-12-18 ruling). In domain.
- **`mt_get_peer` 0x10 → 0x12** (peer NULL): `esp_now_get_peer` passes its public arguments through.
  In domain.
- **`mt_set_wake_window` 0x34 → 0x40** (window 0, with a different window stored): the public
  `esp_now_set_wake_window` argument, and the stored window is the body's own earlier store. In
  domain.
- **`mt_get_lmk` 0xa → 0xc** (a0 NULL): not in domain. There is no direct caller, and the one indirect
  caller, `get_iav_key`, tests a0 first (`PROOF-mt_get_lmk-a0.md`). Case 15 is labelled in
  `oracle/rv32/domain_overrides.json` (index plus `targets.case_digest`, fail closed). Site 0xa is
  added to `verify.py`'s exemption entry as "one-way, not reached".

Scope: this screens the arms that depend on the searched pools only. Family (hand and generic) cases
were screened for callee results by the 2026-12-19 stub audit. A full global-writer screen of the
family cases, of the libmesh `w5x` kind, is not done here.

## Proof (approved by review 69, 2026-12-22, [REVIEW-69.md](REVIEW-69.md))

| Proof | Site | Body strong |
|---|---|---|
| [PROOF-mt_get_lmk-a0.md](PROOF-mt_get_lmk-a0.md) | `mt_get_lmk` 0xa (entry a0 NULL test), with census [lmk-census.txt](lmk-census.txt) from `lmk_census.py` (the review's section-symbol and addend aware census, adopted with credit; it replaces the name-only `lmk-census.sh`) | `mt_get_lmk` (2/5 with 0xa, 0x14 and 0x1a approved) |

## Ledger effect

| Key | Before | Labelled (7d859196) | After review 69 |
|---|---|---|---|
| `mt_get_lmk` | 3/5, strong (infeasible 0x14, 0x1a) | 2/5, partial | 2/5, **strong** (infeasible 0xa, 0x14, 0x1a) |

The coordinator approved the return to strong. README C3 table, libespnow row: strong 51, both ways
226 / 423.

## Commands

    . $IDF_PATH/export.sh; export UV_PYTHON=3.12 PYTHONHASHSEED=0
    oracle/regenerate-cases.py --only esp_now --dry-run --no-tables   # plus mt_get_lmk, mt_get_peer,
                                                                      # mt_set_wake_window; run each line
    python3 -B tools/regress.py --archive libespnow.a --receipts RC --case-edges CE --report R.json
    mv oracle/rv32/espnow_cases X; python3 -B tools/regress.py --archive libespnow.a \
        --receipts RC0 --case-edges CE0 --report R0.json; mv X oracle/rv32/espnow_cases
    python3 -B evidence/c3-snowball-08/libespnow-refresh/build_census.py RC CE CE0 > census.json
    uv run --script tools/hook_audit.py KEYS... --out DIR          # KEYS: the libespnow ledger keys
    uv run --script evidence/c3-snowball-08/libespnow-refresh/hook_events.py KEYS... --out DIR
    uv run --script evidence/c3-snowball-08/libespnow-refresh/lmk_census.py $IDF_PATH ROM_ELF_DIR > lmk-census.txt
    python3 -B tools/ledger_sync.py R.json --apply --without-evidence

`build_census.py` needs the untracked held list `local/embargo/espnow-refresh-held.json` (from the
coordinator) and fails on any unclassified site or arm. CE and CE0 come from the base oracle files
(before the `mt_get_lmk` label), so part 2 lists the labelled arm. RC is graded on this branch.

## Addendum (2026-12-22): coordinator rulings on held material

Under the coordinator rulings of 2026-12-22 (COORDINATOR-NOTES, espnow-refresh lines), 14
`mt_set_lmk` cases are labelled beyond domain in `oracle/rv32/domain_overrides.json` (index plus
digest, fail closed): 6 pass through a UB window, and the starting state of the other 8 is not
reachable in domain without one. The arm they alone reached is now one-way, and the `verify.py`
exemption entry lists it as not reached. Held (private); see coordinator.

| Key | Before | After |
|---|---|---|
| `mt_set_lmk` | 6/8, strong | 5/8, **partial** (exception granted by the coordinator) |

README C3 table, libespnow row: strong 50, partial 1, both ways 225 / 423.
