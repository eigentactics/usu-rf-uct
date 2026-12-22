<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regrade: existing grading unchanged (2026-12-21)

The log-hook change touched `verify.py` (`Machine.run` calls `log_reentry.arm` and `finish` for
every body), the wave30 `wifi_log` stub, and the wave30 case family. Three checks show that only
wifi_softap_set_config's grading changed.

## 1. Full `regress.py`, base vs branch

- **Runs.** Every graded ledger entry (8,310) was graded twice:
  - on 5a37421b, the base, from a `git archive` copy;
  - on this branch, the working tree of 251212c3.
- **Comparison.** For each key: outcome, case count, branch totals, one-way sites, negative control
  and exit code.
- **First result.** 561 entries differed:
  - wifi_softap_set_config;
  - 560 libmesh bodies, which errored before grading. `verify.Machine` keeps `label_realize` in
    `self._lr`, and `log_reentry.arm` reused that name.
- **Fix and rerun.** e56b3532 renames the module's state to `_log_reentry_*`, and a unit test pins
  it. The 561 entries were graded again at e56b3532.
- **Final result.** All 8,310 entries match the base except one:

| Entry | Cases | Two-way | One-way sites |
|---|---|---|---|
| wifi_softap_set_config (base) | 146 | 117/120 | 0x586, 0x598, 0x79e |
| wifi_softap_set_config (branch) | 149 | 119/120 | 0x79e |

- **Pre-existing failures.** Both trees report the same 1,574 rv32-capacity
  `infrastructure_failure`s: bodies whose searched case pools are not shipped
  (`oracle/regenerate-cases.py`). Those outcomes are identical, key by key.
- **Unaffected by the rename.** The other 7,749 entries cannot depend on it: no other code uses the
  `_log_reentry_*` names.
- **Strict logs.** wifi_softap_set_config also passes with `C3_STRICT_LOGS=1`: 149 cases, 119/120.

## 2. Case streams and retail observations (`stream_hashes.py`)

`oracle/rv32/stream_hashes.py REPO OUT --retail wave30` was run on both trees.

- **Case streams.** It hashes every target's case stream, 5,466 targets. Only
  wifi_softap_set_config differs.
- **Retail observations.** For all 186 wave30 targets, it also builds the retail image and hashes the
  return value, compared memory and call trace of each case. Again only wifi_softap_set_config
  differs.
- **Per-case digests.** Its first 146 case digests and 146 retail-observation digests equal the
  base's. The stream only gained cases 146..148.

| File (kept under ignored `local/`) | sha256 |
|---|---|
| sh-base.json | 54ed8b2f98f1cd5459c90b4ba798a43d4532e5124cf29679fbcd50ae764c1ca0 |
| sh-new.json | 50e2e54125668350f724c74a1c69da5ebc84d4934caaeee13332311f7296eefa |

## 3. Mutants

Two candidate mutants drop the PMK-info re-check at `wifi_softap_set_config.c:306`:

- `if (0)`;
- an SSID-only re-check.

| Mutant | Base (146 cases) | Branch (149 cases) |
|---|---|---|
| `if (0)` | accepted | behavior_failure at case 147 |
| SSID-only | accepted | behavior_failure at case 148 |

## Ledger

`tools/ledger_sync.py` was run on a report holding only wifi_softap_set_config (normal and strict):

- `branch_coverage`: 117/120 → 119/120;
- `evidence_strength`: `partial` → `strong` after the rebase onto ae8b37a3 (2026-12-21). Main had
  meanwhile approved 0x79e as infeasible (review 57, `tools/infeasible_sites.json`), so every one-way
  site is now proven. The ledger lists `infeasible_sites: ["0x79e"]`;
- coverage stays `whole`.

README C3 table recounted after the rebase: libnet80211 strong 1,139 → 1,140, partial 81 → 80, both ways 6,733 → 6,735 / 6,969.

A sync from the full report was not applied. In a tree without the unshipped pools it would mark
the 1,574 pool-dependent entries unverified.

## Commands

    . $IDF_PATH/export.sh
    python3 -B tools/regress.py                       # both trees; compare report.json by key
    uv run --no-project --with pyelftools==0.33 --with unicorn==2.1.4 \
        python3 -B oracle/rv32/stream_hashes.py REPO OUT.json --retail wave30
    python3 -B tools/ledger_sync.py ONLY.json --strict STRICT.json --without-evidence --apply

# Second run: the STA effect (2026-12-21)

The STA effect touched `log_reentry.py` (a second effect, `NESTED`, `attach`), `verify.py`
(`Machine.__init__` calls `log_reentry.attach` for every body; `build` links the nested bodies for
`log_reentry.NESTED` bodies only) and the wave30 case family (two wifi_connect_process cases).
Base: 91027c3a, from a `git archive` copy. Branch: 827ee8f6.

The branch was then rebased onto ba0df29b (claude/n80-loghook after its own rebase). On the
rebased tree the same 246-key sample grades identically to the pre-rebase branch, key by key
(outcome, cases, branch totals, one-way sites, negative control, exit).
With the review 63 C1 layout check added, the sample again grades identically.
Finally rebased onto origin/main 696b7139: main vs branch on the same sample, every key matches
except wifi_connect_process (20 → 22 cases, 17/23 → 18/23, 0x26e no longer one-way).

## 1. Images

For wifi_connect_process, the only `NESTED` body, both images were built on base and branch and
compared section by section (`objcopy -O binary -j SECTION`):

- `.text`, `.rodata` and `.wave30_callbacks` are byte-identical, retail and candidate. The graded
  body, its strings and its callees keep their addresses.
- New: `.log_reentry_nested` at 0x2a000 (the two nested functions, their strings, `memset`,
  `strlen`, `strnlen`) and, in the candidate image, the two arena `.bss` sections the nested code
  uses, at the addresses the family's rules already gave those symbols (`g_wifi_menuconfig` at
  arena+0x3740, `overwrite_save_ap_id.0` at arena+0x348c).
- The stub label `wifi_station_set_config_local_2` at 0x2c850 is gone from this image (the stub's
  `ret` stays; nothing calls it).

Every other body builds exactly as before: `NESTED` names one body, and `attach` returns at once for
the rest.

## 2. `regress.py` on a broad sample, base vs branch

- **Sample.** All 186 wave30 ledger entries, plus 60 other ledger entries drawn with
  `random.Random(20261221).sample` over the remaining keys (list: [`regrade-sta-keys.json`](regrade-sta-keys.json)).
- **Result.** Both trees: 246 graded, 235 accepted, 10 infrastructure_failure, 1 no-receipt, the
  same keys. Outcome, case count, branch totals, one-way sites, negative control and exit code
  match for every key except one (the only diagnostic difference, r_lld_scan_start, is the tree
  path in a traceback for an unshipped searched-case pool):

| Entry | Cases | Two-way | One-way sites |
|---|---|---|---|
| wifi_connect_process (base) | 20 | 17/23 | 0x104, 0x124, 0x26e, 0x274, 0xf6, 0xfc |
| wifi_connect_process (branch) | 22 | 18/23 | 0x104, 0x124, 0x274, 0xf6, 0xfc |

- **Strict logs.** wifi_connect_process passes with `C3_STRICT_LOGS=1`: 22 cases, 18/23.

## 3. Case streams and retail observations (`stream_hashes.py --retail wave30`)

- **Case streams.** 5,466 targets; only wifi_connect_process differs.
- **Retail observations.** 186 wave30 targets; only wifi_connect_process differs. Its first 20 case
  digests and first 20 retail-observation digests equal the base's: the stream only gained cases
  20 and 21.

| Run | File | sha256 |
|---|---|---|
| pre-rebase base 91027c3a (author, ignored `local/regrade/`) | sh-base.json | a1fe9be2ca6efd8b2095dbae0a4bc3d7daa222b5e55aeccb15255643d473cdb0 |
| pre-rebase branch 827ee8f6 (author) | sh-new.json | 7e6cfbd45abed17ad0ae640c9be595a4203faad614858e471a69fa52a24faa65 |
| rebased base ba0df29b (review 63) | sh-base.json | 876c12d30c742ff76d135683c06497bbe4ea5995921df325c32953a56fee491f |
| rebased branch ec65b5e8 (review 63) | sh-new.json | 395889adcc24eff51629e298a22b522c0de0ebf816a83a2d0eb0b563974f222f |

The rebased pair gives the same result: only wifi_connect_process differs in all four maps, and its
first 20 case and retail digests equal the base's. The review 63 C1 layout check changes no case
stream or observation: on the branch with it, `stream_hashes.py --retail wave30` writes a file
byte-identical to review 63's rebased-branch file (sha256 395889ad…222f).

## 4. Mutant

`wifi_connect_process.c:129` reusing the first length read (`len = (int32_t)len_bits;`): accepted
on base (20 cases); behavior_failure at case 20 on the branch (7 arena bytes, call trace differs).

## 5. Hook audit

`tools/hook_audit.py wifi_connect_process`: preflight_pass, 22 runs, 3 hits, all in the new cases
and all by the nested retail body: `wifi_station_set_config_local_2+0x40` writing `g_wifi_nvs+4`
between 0x100 and 0x264 (cases 20 and 21), and `+0x496` writing slot 0's SSID length between 0x11c
and 0x22c (case 21). These are the re-entries the cases model.

## Ledger

`tools/ledger_sync.py` on a report holding only wifi_connect_process (normal and strict):
`branch_coverage` 17/23 → 18/23; `evidence_strength` stays `partial` (0xf6, 0xfc, 0x104, 0x124,
0x274 are open); coverage stays `whole`.

## Commands

    python3 -c "import json; d = json.load(open('evidence/c3-snowball-08/libnet80211/log-reentry/regrade-sta-keys.json')); print(*d['wave30'] + d['random'], sep='\\n')" > keys.txt
    python3 -B tools/regress.py --keys keys.txt -j 8 --report REPORT.json   # both trees
    uv run --no-project --with pyelftools==0.33 --with unicorn==2.1.4 \
        python3 -B oracle/rv32/stream_hashes.py REPO OUT.json --retail wave30
    uv run --script tools/hook_audit.py wifi_connect_process --out DIR
    python3 -B tools/ledger_sync.py ONLY.json --strict STRICT.json --without-evidence --apply
