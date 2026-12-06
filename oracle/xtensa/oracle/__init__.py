# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ESP32-S3 (Xtensa LX7) function-grading harness: the S3 counterpart of oracle/rv32.

It mirrors the C3 harness's formats (outcome codes, receipt fields, ledger identity, ready.json rows,
packet shape) and shares none of its RISC-V code.  Design notes: ../oracle-proto/MEMO.md.

What "dual_engine: agree" means.  Every packet runs on xtemu and on the Unicorn engine, and any
difference blocks.  Integer, memory and register-window semantics are implemented independently
(xtemu's Python against QEMU's translators and the real window/alloca handler code), so there,
agreement is two opinions.  FP is NOT: Unicorn's fpu_helper was rewritten to xtemu's measured model,
so on FP the engines share one model and agreement checks the implementation only.  The FP semantics
rest on silicon: results/silicon/fp-phase2.txt (205,883 vectors) and the held-out run (9,360 vectors
predicted before the board saw them), not on the second engine.

Coverage figures.  Ledger entries carry source_kind; "coordinator-smoke" C was written by the
coordinator to validate fixtures and is not a worker's output.  `ledger.py check` reports the split,
and any coverage figure must keep that label visible (same rule as on C3).  An entry that a regrade
REVOKED (the cited bytes were rejected under the current fixture) stays listed and is in no figure:
take every count over ledger.counted(), never over the raw entries.

  layout.py    address map shared by both linked images, toolchain lookup
  objfile.py   ar and ELF32 readers (no toolchain needed)
  catalog.py   pinned archives (../oracle-proto/inputs.sha256) and their bodies
  ledger.py    s3-replacements.json and s3-attempts.jsonl
  engines.py   Xt-interface engines (xtemu; Unicorn when its adapter lands) and the dual-engine rule
  insn.py      Xtensa conditional-branch sites, register roles, 2/3-byte retail mutations, caveats
  models.py    MMIO read models (MMIO/TICK/BITS/BUSY) and callee models (RET/OUT/ABS/SNAP/FILL/RUNS)
  build.py     link the pinned member and the candidate against the same addresses; decode gate
  machine.py   the engine-neutral Machine with run(case, index)
  targets.py   per-function specifications; families/ holds their cases and fixtures
  verify.py    preflight a fixture or grade a candidate (the CLI the coordinator runs)
  packet.py    what the C-generation worker receives
  ready.py     preflight every unreviewed target and write ready.json
  survey.py    per-body survey of a pinned archive (size, FP, special registers, branches, calls)
  mutants.py   wrong-C mutants of coordinator smoke source, graded as negative controls
  pilot.py     preflight a family, grade its smoke sources and mutants, keep the evidence
  c3trial.py   grade the C3 reconstructions of same-named bodies, unchanged or with names adapted through the
               phy-map's renamed pairs (a lead and a fixture validation, never a ledger entry)
  phy_prepare.py   libphy: derive each body's declaration and result evidence, search its cases (paths, table
               entries, wide inputs, boundary mutants), and recheck the evidence when the catalog changes
  families/phy_smoke.py, candidates/phy/   coordinator-authored libphy smoke sources and their wrong-C mutants
  survivors.py the class of every retail mutation the cases do not catch, its review sheet and approvals
  sweep.py     the mutants of the gate: instruction, immediate, literal and read-only data (the classified preflight sweep)
  equiv.py     mechanical class (a) and (b) arguments: possible ones, certain ones, differing bits
  augment.py   add cases and mechanical classifications to a hand-written fixture for the gate (families/searched/libcoexist/)
  families/c3_mutants.py   wrong-C mutants of the C3 sources that validate a fixture only after name adaptation
  case_search.py   search a pool of cases for a covering set (families/searched/), for bodies with many branches
  s3-catalog.json, s3-replacements.json, s3-attempts.jsonl   the S3 namespace (never ledger/esp32c3.json)

Commands, from the repository root (source ~/esp/esp-idf/export.sh is not needed; the toolchain is
found under ~/.espressif/tools and the archives under $IDF_PATH or ~/esp/esp-idf):

  python3 -B -m unittest discover -s oracle/xtensa/oracle
  python3 -B oracle/xtensa/oracle/catalog.py                       # check s3-catalog.json against the pins
  python3 -B oracle/xtensa/oracle/survey.py libcoexist.a
  python3 -B oracle/xtensa/oracle/verify.py NAME [CANDIDATE.c] [--receipt R.json] [--engines xtemu,unicorn]
  python3 -B oracle/xtensa/oracle/packet.py NAME
  python3 -B oracle/xtensa/oracle/ready.py --output local/s3-oracle/preflight
  python3 -B oracle/xtensa/oracle/mutants.py [NAME ...]
  python3 -B oracle/xtensa/oracle/pilot.py --evidence DIR --family coexist --family coexist_wrap --family coexist_state \\
          --family phy_demo [--record]
  python3 -B oracle/xtensa/oracle/ledger.py check
  python3 -B oracle/xtensa/oracle/case_search.py coex_schm_status_change
  python3 -B oracle/xtensa/oracle/phy_prepare.py [NAME ...] [--jobs N]      # libphy fixtures; --recheck after a catalog change
  python3 -B oracle/xtensa/oracle/c3trial.py --family phy_auto [--validate] [--json FILE] [--record NAME ... --evidence DIR]
  python3 -B oracle/xtensa/oracle/augment.py [--family F ...] [NAME ...]    # hand-written families: cases and classes for the gate
  python3 -B oracle/xtensa/oracle/survivors.py review --evidence DIR        # and `approve --by REVIEWER`, never the author
"""
