# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture validation: a fixture is `fixture_validated` only if at least one known-correct
implementation has been ACCEPTED under it (integrator rule, 2026-12-04).

A preflight shows that the cases cover the retail body and kill its mutants; it does not show that
the fixture accepts correct C.  A wrong declaration, a callee kind that compares a dead register, or
a result compared where the function is void would all reject every candidate.  So a fixture counts
as ready for dispatch only after a known-correct source passed it:
  c3-unchanged       the project's C3 reconstruction of the same function, compiled unchanged (c3trial.py)
  c3-adapted         that source with only the S3 names of stripped statics substituted (c3trial.py)
  coordinator-smoke  C written by the coordinator from the S3 disassembly, labelled as such (pilot.py)
  graded-source      the hash-bound graded source itself, accepted, with every mechanical wrong-C mutant of it
                     rejected (graded_validation.py; coordinator ruling 2026-12-06)
Each record in fixture-validations.json is bound to the fixture it was accepted under by a digest of
the pinned body, the declaration, the callee kinds and the cases; change any of them and the record
no longer counts.  verify.py puts fixture_validated in every receipt, ready.py keeps unvalidated
fixtures out of ready.json and lists them with the reason, and the packets it writes say so.
"""
import hashlib
import json
from pathlib import Path

from . import catalog, layout

VALIDATIONS = layout.HERE / "fixture-validations.json"
KINDS = ("c3-unchanged", "c3-adapted", "coordinator-smoke", "graded-source")
UNVALIDATED = "no known-correct implementation has been accepted under this fixture"


def fixture_digest(spec, cases):
    state = (spec.name, catalog.identity(spec.body), spec.body["sha256"], spec.ret, spec.params, spec.ret_kind, cases,
             sorted(spec.callees.items()), sorted(spec.exempt.items()), sorted((k, repr(v)) for k, v in spec.base_memory.items()),
             sorted((name, key, tuple(allowed)) for name, (key, allowed) in spec.return_domains.items()), sorted(spec.builtins))
    if getattr(spec, "arg_ranges", None):            # round 12; absent elsewhere, so no other record changes
        state += (sorted(spec.arg_ranges.items()),)
    return hashlib.sha256(repr(state).encode()).hexdigest()


def load(path=None):
    path = Path(path or VALIDATIONS)
    if not path.is_file():
        return dict(target=catalog.TARGET, validations={})
    book = json.loads(path.read_text())
    if book.get("target") != catalog.TARGET:
        raise ValueError(f"{path} is not the {catalog.TARGET} validations file")
    return book


def record(book, spec, cases, kind, source, receipt, substitutions=None, wrong_c=None):
    """Add to `book` that `source` was accepted under the current fixture of `spec`."""
    if kind not in KINDS or receipt.get("outcome") != "accepted":
        raise ValueError("only an accepted grade of a known-correct source validates a fixture")
    if receipt.get("dual_engine") != "agree":
        # the dual-engine rule: an engine that is missing ("pending") or disagrees validates nothing
        raise ValueError(f"a validation needs both engines in agreement, not {receipt.get('dual_engine')!r}")
    if kind == "graded-source":
        if not wrong_c or not wrong_c.get("tried") or wrong_c.get("rejected") != wrong_c["tried"]:
            raise ValueError("a graded-source validation needs every wrong-C mutant of the source rejected")
    row = dict(kind=kind, source=str(source), source_sha256=receipt["source_sha256"], fixture=fixture_digest(spec, cases),
               engines=receipt["engines"], dual_engine=receipt["dual_engine"])
    if substitutions:
        row["substitutions"] = list(substitutions)          # names only: "C3 name -> S3 name"
    if wrong_c:
        row["wrong_c"] = dict(wrong_c)
    rows = [old for old in book["validations"].get(spec.name, []) if (old["kind"], old["source"]) != (kind, row["source"])]
    book["validations"][spec.name] = sorted(rows + [row], key=lambda r: (r["kind"], r["source"]))


def save(book, path=None):
    book["validations"] = dict(sorted(book["validations"].items()))
    Path(path or VALIDATIONS).write_text(json.dumps(book, indent=1) + "\n")


def status(spec, cases=None, path=None):
    """(validated, [records that count] or the reason it is not)."""
    cases = spec.cases() if cases is None else cases
    rows = load(path)["validations"].get(spec.name, [])
    digest = fixture_digest(spec, list(cases))
    good = [row for row in rows if row["fixture"] == digest and row.get("dual_engine") == "agree"]
    if good:
        return True, good
    return False, UNVALIDATED + (" (a recorded acceptance is for an earlier version of the fixture)" if rows else "")
