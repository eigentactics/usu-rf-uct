<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Release checklist

Run all of this from a **fresh clone** of the commit you mean to tag
(`git clone <repo> /tmp/usu-release && cd /tmp/usu-release`), not from a working tree with
local data in it: untracked pools or evidence can make a test pass that a reader cannot.

## The test tiers (`tools/check.sh`)

| Tier | Needs | What it runs | Where |
|---|---|---|---|
| 1 | Python 3.10–3.14 and `requirements.txt` | privacy and vendor-bytes scan; SPDX/REUSE check; reach-receipt ledger invariant; the S3 reach-receipt check (`s3_reach_check.py`); grading receipts bound to the published sources (`grade_receipts.py check`); C3 rebind records (`c3_published_rebinds.py check`); the C3 strength ratchets (`strength_audit.py check`); `gen-wifi-iram-lf.py --check` and `gen-btdm-iram-lf.py --check`; `oracle/regenerate-cases.py --dry-run` and its test; the S3 relink-helper tests; the `bench/app-ab` tests; `unittest discover -s tools` (ledger tooling and invariants, audits, oracle unit tests) | CI (`.github/workflows/check.yml`), every push |
| 2 | ESP-IDF v6.1.1 per `sdk/esp-idf.lock`, its toolchains, `uv`, rustup with the toolchain pinned in `targets/esp32c3/rust/rust-toolchain.toml`, and full git history (not a shallow clone) | `sdk/fetch-and-verify.sh` (commit and archive pins); `targets/esp32c3/gen/regen-data.py`; `tools/check-c3-net80211-rust.sh` (rebuilds every Rust port to its receipt hash, links the Rust selection and audits ownership); `tools/check-wifi-workloads.sh` (retail and reconstructed C3 diagnostic builds, link, data and ownership audits); `c3_published_rebinds.py verify-objects` (recompiles each rebound source as it was before its edit); `tools/check-s3-glue.sh`; the tools tests again with the SDK present. No BLE image is built in any tier | CI, after tier 1 |
| 3 | tier 2 plus generated oracle data | Xtensa oracle suite; RV32 tests that read case pools or generated tables | by hand, before a release that changes grading |
| 4 | boards, an isolated test AP, the unpublished evidence archive | hardware A/B and the evidence-backed tests | maintainer only; reported as skipped |

```sh
tools/check.sh 1                                # anywhere
. ~/esp/esp-idf/export.sh && tools/check.sh 2   # pinned SDK
tools/check.sh 3                                # after regenerating pools (below)
```

The EFR32MG21 ledger checks run in tier 1. Its SDK-backed checks also replay there
when `SIMPLICITY_SDK_PATH` and the Arm GNU tools are available. To run only this
target's tests, use `python3 -B -m unittest discover -s tools -p test_efr32mg21.py`.
The ESP-IDF tier 2 remains independent of the Simplicity SDK.

A test whose data is not in this tree is **skipped with its tier and the missing path**
(`tools/_needs.py` for `tools/`, the table at the end of `oracle/xtensa/oracle/test_oracle.py`
for the Xtensa suite). Nothing converts a failure into a skip: when the data is present, the
test runs and its result counts. Count the skips per tier in the release notes.

Tier 3 data: `oracle/regenerate-cases.py` (the generated tables listed in `oracle/README.md`,
then the searched pools), starting from the authored inputs the tree ships (the hand-written
case files and `oracle/rv32/calleeargs_label_sites.json`).

### Tier 3 and the case pools

**Tier 3 cannot yet reproduce the graded pools from this tree.** The searches are seeded but
stop on wall-clock time budgets, so a regenerated pool is not the pool a grade was made with.
The grades rest on the development pools, which embed retail observations and are not
published. A full regeneration from a clean checkout (2026-12-06, 8 parallel jobs on a 24-core
host, nice 19) measured, against the development pools:

| Generator | Case files | Regenerated | Same size | Smaller | Cases regenerated / graded |
|---|---:|---:|---:|---:|---:|
| RV32 `case_search.py` | 1,083 | 1,036 | 894 | 105 | 3,463 / 3,917 (88%) |
| RV32 `btdm_flash_search.py` | 610 | 545 | 455 | 76 | 1,535 / 1,833 (84%) |
| RV32 `mesh_cases.py` | 443 | 430 | 162 | 75 | 2,705 / 2,726 (99%) |
| RV32 `ble_mesh_search.py` | 262 | 230 | 91 | 126 | 701 / 1,787 (39%) |
| S3 `phy_prepare` | 286 | 286 | 2 | 280 | 17,444 / 34,743 (50%) |

The 97 S3 libcoexist sets (`augment.py`) were all regenerated (337 cases added, 0 left
unclassified). On those pools, with the shipped hand-written cases, tier 3 fails 4 Xtensa tests
(all from the smaller `phy_prepare` sets) and 2 RV32 tests (`test_ble_mesh_generic_labels`;
`test_wave58_layout`, whose `wave58_cases.json` has no generator in the plan yet). Until the searches are made
deterministic (iteration budgets instead of time), treat tier 3 here as a check of the
machinery, not as a reproduction of the grades.

### Known failures

Known test failures: none recorded. With the searched case sets, the evidence archive and
`phy_map.json` present, the Xtensa suite passed in the development tree at the release commit
`33c3c288` (155 run, 4 skipped: the unpublished model-dispatch pilot (2), a regrade
check that reads evidence by its development-layout path (1), and a check that needs git history (1)).
That count has not been re-recorded since; the suite has grown (159 test methods on 2026-12-06),
and it cannot be re-run from the public tree, which lacks the pools and the evidence.

Known defects that are not test failures (2026-12-06):
- C3 ledger: `revoked` bodies (today's oracle shows the C diverging from retail) and
  `unreproduced` ones; the README's coverage table has the current counts
  (`evidence/c3-strength-audit-01/`, `evidence/c3-reproduce-01/`).
- The two flash-only BLE image variants do not compile from this tree (`docs/ble-workload.md`).
- Our S3 Wi-Fi MAC is not recommended for deployment (`docs/esp32s3-deployment.md`).

`Grading.test_result_evidence_is_stated_and_a_catalog_change_reopens_it`, once listed here, failed
because the public oracle looked for `phy_map.json` beside itself instead of in
`targets/esp32s3/phy-map/`; it was not a hash-binding failure.

## Before tagging

1. **Tiers 1 and 2 pass** on the tagged commit, in CI and from a fresh clone. Record the test
   counts (ran / skipped / failures / errors) and the skip reasons per tier.
   Run tier 2 once more in a clean HOME holding only the documented ESP-IDF install
   (`sdk/fetch-and-verify.sh --fetch ~/esp/esp-idf`, `install.sh esp32c3,esp32s3`) and the pinned
   Rust toolchain (rustup, `targets/esp32c3/rust/rust-toolchain.toml`), from a full clone, so a test
   cannot lean on tools that happen to be installed on a maintainer's machine; CI does the same.
2. **Tier 3** if the release changes an oracle, a fixture or a grade.
3. **Privacy and vendor bytes.** `tools/privacy_check.py .` reports 0 findings over every
   tracked and untracked-not-ignored file, and the same over the history being published:
   `for c in $(git rev-list --reverse HEAD); do git worktree add -f /tmp/pc $c && tools/privacy_check.py /tmp/pc; git worktree remove --force /tmp/pc; done`.
   Already-published history is not rewritten (owner's decision, 2026-12-07), so commits up to the
   one that added the BOARD-NAME rule are known to carry three board names and two AP-card names
   (in four files and two commit subjects): check only the commits being published for the first time.
   The DENY-TOKEN rule needs the maintainer's private deny list (see `tools/privacy_rules.py`).
   No `.a`, `.o`, `.elf`, `.bin`, `.pcap` or firmware image is tracked (`git ls-files`).
4. **Licences.** `tools/spdx_check.py .` reports 0 problems; `reuse lint` (REUSE 3.3) passes;
   every path in `NOTICE.d/espressif-derived.txt` carries Espressif's copyright line;
   `NOTICE` still describes the areas.
5. **Ledger invariants.** `tools/reach_receipts.py check --without-evidence` reports 0
   violations (every `whole` entry names a valid, privacy-clean reach receipt and every receipt
   belongs to a `whole` entry); the ledger tests pass (`test_reach_receipts`, `test_ledger_sync`,
   `test_ledger_sources`, `test_claims_audit`, `test_data_verify`); the C3 coverage table and
   status row in `README.md` match a recount of `ledger/esp32c3.json` (`test_readme_figures`),
   and the S3 figures match `ledger/esp32s3.json`; the strength ratchets hold
   (`tools/strength_audit.py check`: no `strong` body on unproven exemptions, the never-executed
   and `unreproduced` counts only go down); no entry claims a strength its evidence does not
   support (`ledger/README.md`).
6. **Dependencies.** `requirements.txt`, `requirements-optional.txt` and `pyproject.toml` agree
   (`tools/test_dependency_pins.py`); the supported Python range in `pyproject.toml` is the
   range CI tested.
7. **Signed source manifest.**

   ```sh
   tools/release_manifest.py --out local/release/usu-rf-uct-vX.Y.manifest
   gpg --armor --detach-sign local/release/usu-rf-uct-vX.Y.manifest
   git tag -s vX.Y -m "usu-rf-uct vX.Y (manifest sha256 <digest printed above>)"
   ```

   The manifest lists every tracked path with its SHA-256 and mode, the commit and tree,
   the ESP-IDF lock and the digests of the archive pins and requirement files. Publish the
   manifest and its signature with the release.
8. **Notes.** State what was verified at which tier, the known failures and known defects above
   (with the `revoked` and `unreproduced` counts on the tagged commit), and that the case pools
   and evidence are not part of the release.
