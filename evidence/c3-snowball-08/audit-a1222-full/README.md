<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222-full fixes: libespnow, libwapi, libpp (2026-12-22)

The full audit A-1222-full (`../audit-1222/AUDIT-FULL.md`) covered these archives:
- libespnow: 8 WRONG, 27 DOUBT;
- libwapi: 1 WRONG, 4 DOUBT;
- libpp: 1 WRONG, 1 DOUBT.

This change fixes each finding at its root. It adds the missing result sets and stub-caller
entries, screens fields reached through pointer arguments, and adds in-domain twins with values
retail can produce. It also writes proofs and constructions for review where the audit's verdict
needs one. It is built on `claude/a1222-fix` (the sample-audit integration) and `claude/a1222-hold`
(the holds). The rulings followed are the coordinator's of 2026-12-22, "audit A-1222" and
"audit A-1222-full", plus the espnow-refresh lines.

## Screen changes (tier-1 controls: `tools/test_caller_domain.py`)

| Gap the audit found | Fix |
|---|---|
| `esp_wifi_ipc_internal` unscreened for `esp_now_init` | wave48 `STUB_RETURNS`: {0, 0x101, 0x3001, 0x3005, 0x3012, 0x3014}, derived from retail `esp_wifi_ipc_internal` → `ieee80211_ioctl` → `wifi_ipc_process` → the wrapped function (its existing result set {0, 0x3005}). It is listed for `esp_now_init` in `w48_stub_callers.json`. |
| `esp_now_set_peer_rate_config` missing from `w48_stub_callers.json`; `mt_get_peer` had no result set; the automatic twin picked 0x3066, which the call's arguments exclude | `mt_get_peer` {0, 0x3066, 0x3069}. New `CALL_RETURNS` narrows the set for one (caller, callee) pair (2026-12-18 rule 1): this call admits {0, 0x3069}. The twin therefore takes 0x3069. |
| `pp_register_tx_cb` unscreened (mt_init) | {0, 1} (`ppRegisterTxCallback`). The -1 base case is labelled; its twin carries 1 (`libespnow/CONSTRUCTION-mt_init-0x50.md`). |
| Crypto-table results 1 (mt_copy_peer, mt_set_lmk) | `mt_fp_16`/`mt_fp_20` (the table's AES encrypt/decrypt): {0, -1} (`aes_128_cbc_*`). Twins carry -1. |
| Screens checked register arguments only | `oracle/rv32/caller_domain.py`: per-body rules over arguments and the fields they point to, applied in `targets.cases()` to every graded stream, plus appended in-domain cases. Base-only streams, which searched pools diff against, are untouched. It is hashed as verifier input (`verify.py`). |

Per-body rules in `caller_domain.py`:
- **NULL arguments:** mt_get_peer_info a0, mt_send a0, mt_send_cb eb and eb+44.
- **mt_set_lmk:** an `aes_128_encrypt` result other than 0/-1 (with a -1 twin). Its peer-interface
  cases are labelled in `domain_overrides.json` (held (private); see coordinator).
- **hal_crypto_set_key_entry:** algorithm 9 (GCMP, non-default Kconfig).
- **wapi_supplicant_key_neg_complete:** sm+372/+376 values that `wapi_sm_set_param` cannot store.
- **wapi_parse_wapi_ie:** a parser result inconsistent with the IE. The in-domain IE is the
  minimal one, `44 02 01 00`, which the parser accepts with its defaults.
- **wapi_set_assoc_wapi_ie:** result 0 with a gWapiSm state the callee rejects.
- **lmacSetTxFrame:** a descriptor word1 byte whose TID/AC pair no writer stores (the fixture's 0x80 = AC 8,
  0x35, 0xf5, 0x00). Each such case gets a twin with the AC its TID maps to (ruling 2026-12-22).

In-domain cases:
- the three WAPI (pairwise, group) pairs;
- the minimal IE, with gWapiSm set and cleared;
- a valid sm, with AKM 0x2000 and with 0x1000;
- CCMP at hardware entry 5 and TKIP at entry 4;
- WEP-104 with a 13-byte key;
- lmacSetTxFrame: three cases with descriptor word1 0x20/0x31 (wave39), plus a valid-word1 twin of every
  case labelled for word1 (caller_domain.py).

## Regrade

**Method.** `tools/regress.py --keys` ran on a build host (nice 15, `ulimit -v` 12 GB,
oom_score_adj 1000). The tree was main plus a1222-fix plus this branch, with the audit's espnow
pools and generated tables. It graded all 51 libespnow bodies, all 42 libwapi bodies,
`hal_crypto_set_key_entry` and `lmacSetTxFrame`.

**Result.** 95/95 accepted. After the approvals below, `ledger_sync --without-evidence` agrees
with the ledger: it reports "nothing".

**Approvals applied** to `tools/infeasible_sites.json`:

| Review | Item | Applied as |
|---|---|---|
| 72 | 1 | a `note` on the 150 class A/B entries of the 31 bodies (pre-init entry) |
| 72 | 3 | the mt_init 0x50 witness |
| 72 | 6 | mt_send 0xe |
| 72 | 9 | hal_crypto_set_key_entry 0x18a (one-way) and 0x19a (never executed) |
| 75 | aborted-init construction (re-review) | the `crypto=0` witnesses of mt_copy_peer 0x50 and mt_set_lmk 0x78 |

The table below is before and after: "audit" is the ledger the audit graded, "now" is this branch,
and H marks a strength_hold.

| Key | Archive | Verdict | audit | now | Basis / waits on |
|---|---|---|---|---|---|
| esp_now_init | libespnow | WRONG | 6/14 strong | **6/14 strong**, hold lifted | result screen and twin |
| esp_now_set_peer_rate_config | libespnow | WRONG | 17/31 strong | **17/31 strong**, hold lifted | result screen, CALL_RETURNS twin |
| wapi_supplicant_key_neg_complete | libwapi | WRONG | 4/4 strong | **4/4 strong**, hold lifted | value screen and twins |
| mt_copy_peer | libespnow | WRONG | 3/5 strong | **3/5 strong**, hold lifted | `CONSTRUCTION-espnow-crypto-aborted-init.md` (approved) |
| mt_send | libespnow | WRONG | 10/15 strong | **9/15 strong**, hold lifted | 0xe approved (review 72) |
| hal_crypto_set_key_entry | libpp | WRONG | 5/9 strong | **3/9 strong**, hold lifted | 0x18a, 0x19a approved (review 72) |
| mt_get_peer_info | libespnow | WRONG | 3/5 strong | 2/5 partial, H | `PROOF-mt_get_peer_info-0x8.md`, conditional (points-to run) |
| mt_send_cb | libespnow | WRONG | 3/7 strong | 1/7 partial, H | `PROOF-mt_send_cb-0x24.md` (escape rows to class); 0x62 debt |
| mt_set_lmk | libespnow | WRONG | 6/8 strong | 5/8 partial, H (main's entry) | held (private); see coordinator. 0x78 is witnessed by the construction |
| mt_get_lmk | libespnow | WRONG | 3/5 strong | main's entry (review 69) | this lane's proof was withdrawn |
| wapi_parse_wapi_ie | libwapi | DOUBT | 2/3 strong | 2/3 strong | inconsistent cases labelled; valid-IE twins |
| wapi_set_assoc_wapi_ie | libwapi | DOUBT | 1/2 strong | 1/2 strong | inconsistent cases labelled; valid-sm twins |
| lmacSetTxFrame | libpp | DOUBT | 21/27 strong | 21/27 strong | invalid-word1 cases labelled; valid-word1 twins |
| mt_init | libespnow | DOUBT | 2/6 strong | 2/6 strong | `CONSTRUCTION-mt_init-0x50.md` (approved) |
| 24 DOUBT-A bodies | libespnow | DOUBT | strong | strong | `PROOF-pre-init-espnow-full.md` (approved) |

The other DOUBT items, mt_add_peer/mt_mod_peer and wapi_sm_get_param/wapi_sm_wpi_calc_mic, are
outside this lane: the a1222-fix lane and the revised hold ruling cover them.

No coverage (whole/candidate) changed.

## Proofs and constructions

| File | Status |
|---|---|
| `libespnow/PROOF-pre-init-espnow-full.md`, `preinit_check.py` | approved (review 72) |
| `libespnow/CONSTRUCTION-mt_init-0x50.md` | approved (review 72) |
| `libespnow/PROOF-mt_send-0xe.md` | approved (review 72) |
| `libpp/PROOF-hal_crypto_set_key_entry-gcmp.md` | approved (review 72) |
| `libespnow/CONSTRUCTION-espnow-crypto-aborted-init.md` | approved (review 75 re-review) |
| `libespnow/PROOF-mt_get_peer_info-0x8.md`, `census-gchm.txt` | conditional (review 72). The review-72 census was added on 2026-12-22 (espnow-res): `g_chm` → the `.bss` global `gChmCxt`; exact writer sets with escapes classed; four of the five ctx sites and the deferred slot bounded. The `roc_sess_handler` ctx (the app's `rx_cb`) **needs a ruling**. For re-review. |
| `libespnow/PROOF-mt_send_cb-0x24.md`, `txcbflow.py`, `txcbflow-results.txt`, `txcbflow2.py`, `txcbflow2-results.txt` | changes requested (review 72). The escape rows are now followed by `txcbflow2.py` (espnow-res, 2026-12-22): the invokers are still only `ppProcTxCallback`, and the residue is classed but not closed (index ranges; non-OS-adapter indirect a1 readers). 0x24 stays one-way. The espnow-ranges section (integer ranges) got changes from review 85; its fixes (espnow-ranges2: jump tables and relocation-formed labels in the CFG, computed jumps, per-edge slot entry states, R1/R2/R4/R5 checks) close class (a) in the default configuration (rev3 and v1.1 silicon) and rev-min 101: class (a) closed (review 93, with its stride and fail-closed fixes); (b)-(d) stay open. 0x24 stays one-way. For review. |

## Debt

- **mt_send_cb.**
  - The census's escape rows (libpp 157, ROM rev3 33, ROM rev101 28) are followed by `txcbflow2.py`.
    Its residue stays open: class (a), the index-range rows, is closed (review 93); the queue
    tails (b), the stale a1 at non-OS-adapter indirect call sites (c) and `ppProcTxCallback`'s callback arguments
    (d) remain (see the proof).
  - 0x62 (eb+44 NULL) needs a heap invariant.
- **mt_get_peer_info:** a ruling on the `wifi_roc_req_t.rx_cb` value domain, or a serialisation lemma for `chm_start_op` (the current context tables give {esp_timer, ext, ppTask}).
- **libwapi:** the `wapi_sm_parse_wapi_ie` model is by hand and covers only the minimal IE.

Retail listings stay outside the repository. To regenerate them, run
`riscv32-esp-elf-objdump -dr --disassemble=SYM` on the pinned archives.

## libsmartconfig and libmesh

The libsmartconfig and libmesh fixes are in [README-scmesh.md](README-scmesh.md) (lane a1222-scmesh).
That file covers the screens, the proofs (class L included), reviews 74 and 76, and the lowering
tables (`lowering.json`).
