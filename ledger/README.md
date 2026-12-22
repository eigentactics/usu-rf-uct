<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Replacement ledgers

One JSON ledger per target. A body is identified by archive SHA-256, member, executable
section and start offset. Aliases at the same start share an entry, with one exception: six C++
constructor/destructor alias pairs of `libopenthread_br` have two entries each, so the 8,321 C3
entries are 8,315 distinct bodies.

- `esp32c3.json`: 8,321 function entries (`entries`; the top-level README's C3 coverage table has
  the current `whole`/`candidate` split, 2,863 and 5,456 at main `100692af`) and 750 retail data
  objects (`data_entries`) for the 17 pinned ESP32-C3 archives of ESP-IDF v6.1.1
  (`sdk/c3-radio-archives.sha256`; `libble_mesh` is pinned in two build variants). The archives
  hold 8,353 function bodies; 38 of them, compiler-split fragments (`.part.0`, `.constprop.0`,
  `.isra.0`) and one helper, have no entry or grade of their own.
- `esp32c3-rust.json`: Rust ports of `libnet80211` bodies, keyed by the C ledger's key for the
  same retail body, with the same member and offset. For some entries the `section` field says
  `.text.NAME`, where the pinned archive and the C ledger have `.wifirxiram.N` or `.wifi0iram.N`;
  take the section from the C row. At main `063c2982` there were five: `sta_rx_cb`,
  `ampdu_dispatch`, `ieee80211_ampdu_reorder`, `wifi_softap_cur_max_ap_bss_num` and
  `chm_is_at_home_channel`. A port
  remains `candidate` until a firmware link and real board caller produce a Rust-specific reach
  receipt under `tools/reach-receipts/esp32c3-rust/`.
- `esp32s3.json`: 367 entries for ESP32-S3 `libphy` (270 of the archive's 289 bodies) and `libcoexist` (97, every body of the archive); 125 `whole` with a board reach receipt under `tools/reach-receipts/esp32s3/`, the rest `candidate`. The other seven pinned S3 archives (`sdk/s3-archives.sha256`) have no entry. The three bodies revoked on 2026-12-06 are recorded in `esp32s3-revocations.json`; they are entries again as rewritten sources.
- `efr32mg21.json`: 195 function entries for the RAIL driver archive of Simplicity SDK 2025.6.1 (of its 1,234 bodies; 194 `whole`, 1 `candidate`; the README's status row has the current `strong` and `fixture-held` counts) and 8 data sections (`data_entries`: the MGM210L PA curves and the coherent 2.4 GHz channel descriptor, entry array and shared metadata, 342 bytes). Data parity is recorded separately from function grading. EFR32MG21 board reach receipts live under `tools/reach-receipts/efr32mg21/`.
- `receipts/esp32c3/`, `receipts/esp32c3-rust/`, `receipts/esp32s3/`,
  `receipts/efr32mg21/`: one public grading receipt per function entry (below).
- `graded-verbatim.txt`: the S3-graded sources and their include closures, published byte for byte.
- `esp32s3-fill-variants.json`: the S3 stack-fill and arena-seed re-grading of every `strong` entry (reduced: per entry the source hash, outcome, case count and variant run counts; no observations). `tools/test_s3_fill_variants.py` binds it to the ledger.

These are the development ledgers with paths rewritten to this tree. They are not slimmed:
the build and audit tools read most fields, including `notes`.

## Fields

| Field | Meaning |
|---|---|
| `source` | The C file that implements the body (repo-relative). An S3 source prefixed `coordinator-smoke:` was written by the harness author to validate the harness, not by an independent implementer; its `notes` say so. EFR32 `source_kind` is `oracle-author-pilot` for every entry: the source was written by the author of the oracle and its fixture, likewise not by an independent implementer |
| `coverage` | `whole`: graded, and a real caller reached the C on a board workload, recorded in the entry's `reach_receipt` (`tools/reach-receipts/`; `tools/reach_receipts.py check` enforces it). For a C3 body with `runs_from: rom` that workload was an opt-in ROM-override build. `whole` does not imply the grade stands: a `whole` body can be `unreproduced` or `revoked`. `candidate`: graded on the oracle, not yet reached on hardware (`candidate_class` says why, e.g. `unlinked-kconfig-off`, `rom-bound`). Data rows also use `unlinked`, `rom`, `pending`. For a data row `whole` is the verdict of `tools/data_verify.py`: the object the image links comes from the C and equals retail in layout, bytes and relocations. It is not a board observation and has no reach receipt. `unlinked`: the graded image does not link the symbol. `rom`: the ROM linker scripts give the name a ROM address, so the ROM's copy is used and neither definition is linked. `pending`: not graded in any linked image yet |
| `evidence_strength` | `strong`: every retail conditional branch was reached both ways, or each one-way site has a reviewed infeasibility proof. `partial`: some branch sites are only excused by the verifier's exemption table. `none`: the case set cannot tell the body from an empty one (the negative control survives); the body is kept for linkage only. `unmeasured`: the verifier reports no branch edges. `unreproduced` (C3): the recorded grade does not reproduce on today's oracle (a fixture or searched case pool that no longer yields the cases or outcomes, or a behaviour difference); pending re-grade, with the failure class and pool named in `notes` (`evidence/c3-strength-audit-01/`). `revoked` (C3 as on S3): today's oracle shows the C diverging from retail. S3 adds `fixture-held` (the stored search left unclassified mutation survivors; never `strong`), `survivors-pending`, `provisional`, `single-engine`, `revoked`. **Bodies without branches:** a retail body with no conditional branch is `strong` once its cases match and the negative control is caught, because the branch criterion is empty for it (2,502 C3 `strong` bodies and 185 Rust ones at main `726abe2f`); no entry was `unmeasured` then. **C3 has no mutation gate:** the C3 and Rust labels rest on the cases, branch coverage and the negative control only. **EFR32** uses its own rule (`tools/grade_receipts.py`): the fixture must drive every declared branch site both ways and reject an empty body; the body is `fixture-held` while any single-bit mutation survivor lacks an upheld review verdict, and `strong` otherwise. Most EFR32 `strong` bodies therefore depend on review verdicts, which hold for one linked firmware (`docs/efr32mg21-survivor-rules.md`), and every EFR32 grade is single-engine (Unicorn's Arm M33 model); the S3 `single-engine` label is not applied to them |
| `branch_coverage` | `both_ways/total` retail conditional branch sites. For every measured C3 entry the total equals the conditional branches decoded from the pinned retail body. On the EFR32 the total is the number of sites the fixture author declared in the body's definition (`oracle/armv8m/`): the grader fails unless every declared site is covered, so the figure is always N/N, and nothing checks the declared list against the archive. At main `063c2982` (2026-12-06) a disassembly of the 195 pinned bodies found 423 conditional sites against 421 declared: `sli_rail_a414…` and `sli_rail_232a…` each have one undeclared site |
| `runs_from` | `rom`: a normal link resolves this body to the chip's mask ROM, so the C runs only in the opt-in ROM-override build. `stub`: retail stub |
| `strict_logs` | Whether log output also matched byte for byte (C3 C entries). Strict-log mode is not run for the Rust ports, so the Rust ledger has no such field |
| `contract` | The supported input domain the grade covers |
| `evidence`, `oracle_evidence`, `board_reached` | Where the grading evidence lived in the development tree. Paths under `evidence/` name the private evidence archive, which is **not published** (it is mostly board logs that contain third parties' radio traffic). Treat them as identifiers, unless the path exists in this tree (the published `evidence/` directories). S3 `evidence` values (`oracle/xtensa/oracle/evidence/...`, `local/s3-lane/...`) are development-tree identifiers too; the public record of each S3 grade is its receipt in `ledger/receipts/esp32s3/` |
| `mutation_survivors`, `survivor_approval`, `dual_engine`, `engines` (S3) | Mutation gate results, the approval of each survivor class by a session other than the one that classified it (`oracle/xtensa/oracle/survivor-approvals.json`; the review reports are not published), and which emulators agreed. The second emulator is our own Unicorn fork, not yet published (`docs/unicorn-xtensa.md`), so `dual_engine: agree` cannot be reproduced from this tree |

Strength labels are reported as they are; nothing in this tree promotes a label without
a new grade. To re-grade, regenerate the case pools (`oracle/regenerate-cases.py`) and run
the regression (`tools/regress.py`) or the S3 `oracle/xtensa` verifier. A regenerated pool is
not the graded one (`docs/RELEASE.md`, "Tier 3 and the case pools").

The free-text `notes` and `contract` fields are development history, not labels. 520 C3 entries
carry the sentence "RV32 differential oracle verified" there, and at main `726abe2f`
72 of those were `partial`, `unreproduced` or `revoked`; three `partial` Rust entries
then had a `contract` that says "across all reachable branches". Where such text and
`evidence_strength` disagree, `evidence_strength` is the claim.

## S3 and C3 Rust source hashes

`source_sha256` is the SHA-256 of the exact source bytes graded and `source_closure_sha256` the hash
of the source with its quoted-include closure (`oracle/xtensa/oracle/bundle.py`). Those files are
published unchanged: no SPDX header, path rewrite or scrub touches them (their licence is in
`REUSE.toml`), so `oracle/xtensa/oracle/ledger.py check` and `tools/grade_receipts.py check` verify the
hashes against the files in this tree. The closure hash names each file by its path relative to
the closure's directory; for the one closure that spans directories (`coex_schm_status_change`),
`bundle.py` names the files in the layout the grade was recorded in (`GRADED_LAYOUT`), and the
root-level `baseline` link keeps that source's include resolving. No hash was edited.

For the C3 Rust pilot, `rustc` compiles the crate separately for each `port_name`. The receipt's
`build.object_sha256` is therefore the stable per-function source identity. `source_sha256` records
the root `lib.rs` snapshot graded when that object last changed, while the optional
`build.source_inputs_sha256` binds every Rust source module in that raw build. An unrelated
cfg-gated port can change the current source closure without changing or republishing older objects.
So for Rust the hash that is checked against this tree is `build.object_sha256`: tier 2 rebuilds
every object to it. `source_sha256` is a historical identifier and need not match any file here
(at main `063c2982` it equalled the tree's `lib.rs` for 3 of 615 entries, and
`source_inputs_sha256` was on 202 of the 615 receipts), and every Rust entry's `source` says
`lib.rs` although many ports live in other modules. The "published unchanged" paragraph above is about the S3 sources.

## Grading receipts (`receipts/`, schema `usu-grade-receipt/1`)

One file per ledger entry, generated from the development tree's raw receipts and reduced to
fields that are deterministic, privacy-safe and free of vendor bytes:

| Field | Meaning |
|---|---|
| `body` | archive, archive SHA-256, member, section, offset |
| `source` | published `path`; `sha256` of the bytes graded (S3: also `closure_sha256`, `kind`); C3: `published_sha256` of this tree's file, which carries an SPDX header the graded bytes did not. A later edit that leaves the RV32 build unchanged (an Xtensa-only `#ifndef __riscv` branch) is never a silent hash change: the receipt's `published_rebind` list records each one (from, to, commit, the unchanged canonical RV32 object, reason). Tier 1 requires it for every published file that is not its graded bytes, apart from the 61 that already differed at the release (`ledger/esp32c3-published-baseline.json`); tier 2 recompiles each rebound source and its pre-edit version to that object (`tools/c3_published_rebinds.py`) |
| `build` | Rust only: target triple, exact `rustc -vV`, build-manifest and graded-object SHA-256, object size, optional aggregate Rust-source-input SHA-256, and hashes of `Cargo.toml`, `Cargo.lock` and `rust-toolchain.toml` |
| `oracle` | `recorded_in_commit` (the development commit that added the raw receipt; for S3 receipts made by `oracle/xtensa/oracle/receipt.py`, the commit of this tree the grade ran on), `oracle_files_sha256` (digest of the oracle files and case set the grade ran with), S3 `family` |
| `engines` | engines used, S3 `dual_engine`, and engine identities (xtemu, ucxt and libunicorn hashes, Unicorn build) |
| `fixture` | fixture validation digest and case-set digest where recorded, case count, S3 held state and unclassified survivor count; S3 `validated` (a known-correct source was accepted under the fixture: a C3 source or a coordinator smoke source; or, for `graded-source`, the graded source was accepted and every wrong-C mutant of it rejected. Only `graded-source` validations involve wrong-C mutants; see `oracle/xtensa/oracle/validations.py`) and, for void bodies, `result_basis` (the caller-scan counts behind the void decision) |
| `mutation_sweep` | S3 has tried, caught, per-kind counts, survivor count and classes, and approval. EFR32 also records the SHA-256 of the sorted survivor coordinates. C3 receipts have no sweep; in a Rust receipt the field is the single negative-control mutant (`tried: 1`). |
| `outcome`, `evidence_strength`, `branch_coverage`, `date` | as graded. A non-historical C3 receipt states the ledger's `evidence_strength` and `coverage`, or the ledger records the change (an audit or reproduction note naming the new strength; `promoted`/`demoted` for coverage); `tools/grade_receipts.py check` enforces it in tier 1. A C3 reproduction receipt states the weaker of the old label and today's grade, with today's `branch_coverage`. Historical receipts are exempt; the check prints how many of them differ from the ledger |

Receipts omit retail observation bytes, disassembly, case inputs and outputs, survivor sites and
negative-control details. Most C3 grades predate committed per-body receipts: their receipts say
`historical: true` with `receipt_unavailable` and carry only the ledger's own fields. Regrading
(`tools/regress.py` after `oracle/regenerate-cases.py`) is how such a body gets a full receipt.

The [EFR32 verdict registry](efr32mg21-survivor-verdicts.json) records review approvals for
reviewed receipts. Each upheld row contains the byte offset, bit index, rule and review ID. The
review IDs bind the review reports and applicable inputs by SHA-256. The reports themselves are
not published. The reviewers were separate AI model sessions that wrote neither the fixtures nor
the sources ([survivor rules](../docs/efr32mg21-survivor-rules.md)), so a reader can check that a
verdict exists at every survivor position of a `strong` body, but not read the argument behind it. Tier 1 checks that the upheld positions for a strong receipt
hash to its complete measured survivor set. With the pinned SDK, the grading replay recomputes
that digest from the mutations it runs.
