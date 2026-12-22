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
