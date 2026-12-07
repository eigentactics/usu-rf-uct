<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Replacement ledgers

One JSON ledger per target. A body is identified by archive SHA-256, member, executable
section and start offset; aliases at the same start share an entry.

- `esp32c3.json`: 8,321 function entries (`entries`; 2,283 `whole`, 6,038 `candidate`) and
  697 retail data objects (`data_entries`) for the ESP32-C3 archives of ESP-IDF v6.1.1.
- `esp32c3-rust.json`: Rust ports keyed by the same C3 retail body identity. A port remains
  `candidate` until a firmware link and real board caller produce a Rust-specific reach receipt
  under `tools/reach-receipts/esp32c3-rust/`.
- `esp32s3.json`: 367 entries for ESP32-S3 `libphy` (270, 3 of them revoked: listed, counted nowhere) and `libcoexist` (97, every body of the archive); 125 `whole` with a board reach receipt under `tools/reach-receipts/esp32s3/`, the rest `candidate`.
- `efr32mg21.json`: the RAIL Arm M33 accessors, MGM210L PA data, and coherent 2.4 GHz channel config and shared metadata. Data parity is recorded separately from function grading. EFR32MG21 board reach receipts live under `tools/reach-receipts/efr32mg21/`.
- `receipts/esp32c3/`, `receipts/esp32c3-rust/`, `receipts/esp32s3/`,
  `receipts/efr32mg21/`: one public grading receipt per function entry (below).
- `graded-verbatim.txt`: the S3-graded sources and their include closures, published byte for byte.
- `esp32s3-fill-variants.json`: the S3 stack-fill and arena-seed re-grading of every `strong` entry (reduced: per entry the source hash, outcome, case count and variant run counts; no observations). `tools/test_s3_fill_variants.py` binds it to the ledger.

These are the development ledgers with paths rewritten to this tree. They are not slimmed:
the build and audit tools read most fields, including `notes`.

## Fields

| Field | Meaning |
|---|---|
| `source` | The C file that implements the body (repo-relative). An S3 source prefixed `coordinator-smoke:` was written by the harness author to validate the harness, not by an independent implementer; its `notes` say so |
| `coverage` | `whole`: graded, and a real caller reached the C on a board workload, recorded in the entry's `reach_receipt` (`tools/reach-receipts/`; `tools/reach_receipts.py check` enforces it). `candidate`: graded on the oracle, not yet reached on hardware (`candidate_class` says why, e.g. `unlinked-kconfig-off`, `rom-bound`). Data rows also use `unlinked`, `rom`, `pending` |
| `evidence_strength` | `strong`: every retail conditional branch was reached both ways, or each one-way site has a reviewed infeasibility proof. `partial`: some branch sites are only excused by the verifier's exemption table. `none`: the case set cannot tell the body from an empty one (the negative control survives); the body is kept for linkage only. `unmeasured`: the verifier reports no branch edges. `unreproduced` (C3): the recorded grade does not reproduce on today's oracle (a fixture or searched case pool that no longer yields the cases or outcomes, or a behaviour difference); pending re-grade, with the failure class and pool named in `notes` (`evidence/c3-strength-audit-01/`). `revoked` (C3 as on S3): today's oracle shows the C diverging from retail. S3 adds `fixture-held` (the stored search left unclassified mutation survivors; never `strong`), `survivors-pending`, `provisional`, `single-engine`, `revoked` |
| `branch_coverage` | `both_ways/total` retail conditional branch sites |
| `runs_from` | `rom`: a normal link resolves this body to the chip's mask ROM, so the C runs only in the opt-in ROM-override build. `stub`: retail stub |
| `strict_logs` | Whether log output also matched byte for byte |
| `contract` | The supported input domain the grade covers |
| `evidence`, `oracle_evidence`, `board_reached` | Where the grading evidence lived in the development tree. Paths under `evidence/` name the private evidence archive, which is **not published** (it is mostly board logs that contain third parties' radio traffic). Treat them as identifiers |
| `mutation_survivors`, `survivor_approval`, `dual_engine`, `engines` (S3) | Mutation gate results, the reviewer approval of each survivor class, and which emulators agreed |

Strength labels are reported as they are; nothing in this tree promotes a label without
a new grade. To re-grade, regenerate the case pools (`oracle/regenerate-cases.py`) and run
the regression (`tools/regress.py`) or the S3 `oracle/xtensa` verifier.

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
| `fixture` | fixture validation digest and case-set digest where recorded, case count, S3 held state and unclassified survivor count; S3 `validated` (a known-correct source was accepted under the fixture and its wrong-C mutants rejected: C3 source, coordinator smoke, or `graded-source`, see `oracle/xtensa/oracle/validations.py`) and, for void bodies, `result_basis` (the caller-scan counts behind the void decision) |
| `mutation_sweep` | S3 has tried, caught, per-kind counts, survivor count and classes, and approval. EFR32 also records the SHA-256 of the sorted survivor coordinates. |
| `outcome`, `evidence_strength`, `branch_coverage`, `date` | as graded. A non-historical C3 receipt states the ledger's `evidence_strength` and `coverage`, or the ledger records the change (an audit or reproduction note naming the new strength; `promoted`/`demoted` for coverage); `tools/grade_receipts.py check` enforces it in tier 1. A C3 reproduction receipt states the weaker of the old label and today's grade, with today's `branch_coverage`. Historical receipts are exempt; the check prints how many of them differ from the ledger |

Receipts omit retail observation bytes, disassembly, case inputs and outputs, survivor sites and
negative-control details. Most C3 grades predate committed per-body receipts: their receipts say
`historical: true` with `receipt_unavailable` and carry only the ledger's own fields. Regrading
(`tools/regress.py` after `oracle/regenerate-cases.py`) is how such a body gets a full receipt.

The [EFR32 verdict registry](efr32mg21-survivor-verdicts.json) records independent approvals for
reviewed receipts. Each upheld row contains the byte offset, bit index, rule and review ID. The
review IDs bind the independent reports and applicable inputs by SHA-256. Tier 1 checks that the
upheld positions for a strong receipt hash to its complete measured survivor set. With the pinned
SDK, the grading replay recomputes that digest from the mutations it runs.
