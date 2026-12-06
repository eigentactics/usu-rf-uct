#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Search a pool of candidate cases for a small set that covers a body: the S3 counterpart of
oracle/rv32/case_search.py, for bodies with too many branches to write cases by hand.

A family lists searchable targets as SEARCH = {function: pool}, where pool() yields case dicts.
The search keeps, in pool order,
  1. one case for every distinct path through the body (the set of branch outcomes it takes), and
  2. for every automatic retail mutation those cases do not catch, a pool case on the mutated
     instruction's path that does (up to N such cases are tried, spread evenly over the pool).
It writes families/searched/<function>.json: the kept cases (JSON forms of the case dicts) and the
mutations no pool case caught.  The search only proposes cases: verify.py preflights them like any
others, and a mutation that survives still needs a class (survivors.py) or a case.

Usage: case_search.py NAME [--try N]      (N: pool cases tried per uncaught mutation, default 3000)
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import importlib
import json
import tempfile
import time
from pathlib import Path

from . import build as builder
from . import engines, insn, layout
from .machine import Machine, digest, observe
from .targets import TARGETS

SEARCHED = layout.HERE / "families" / "searched"


from .families import decode_case as decode, encode_case as encode   # noqa: E402 (kept here for callers)


def load(name):
    """The searched cases of a target (empty if it has none)."""
    path = SEARCHED / f"{name}.json"
    return [decode(case) for case in json.loads(path.read_text())["cases"]] if path.is_file() else []


def search(name, tries=3000):
    spec = TARGETS[name]
    module = importlib.import_module(f".families.{spec.family}", __package__)
    pool = list(module.SEARCH[name]())
    engine = engines.get("xtemu")
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as work:
        built = builder.build(Path(work), spec)
        retail = Machine(built, "retail", engine, spec, track=True)
        kept, paths, expected, on_path = [], {}, [], {}
        for number, case in enumerate(pool):
            for visited in retail.edges.values():
                visited.clear()
            retail.visited = set()
            seen = observe(retail, case, 0)
            if "fault" in seen:
                raise ValueError(f"retail faulted on pool case {number}: {seen['fault']}")
            expected.append(digest(seen))
            path = tuple(sorted((pc, tuple(sorted(edges))) for pc, edges in retail.edges.items() if edges))
            for pc in retail.visited:
                on_path.setdefault(pc, []).append(number)
            if path not in paths:
                paths[path] = number
                kept.append(number)
        retail.visited = None
        # A case's index sets the register garbage it starts from, and a mutant may read a register
        # the body never writes: every comparison below is made at the index the case has (or will
        # have) in the kept list, which is the order verify.py runs them in.
        at_index = [digest(observe(retail, pool[n], i)) for i, n in enumerate(kept)]
        body = retail.image.body()
        uncaught, added = [], 0
        retail.bound = 20000
        for mutation in insn.mutations(body):
            patch = (mutation["pc"], bytes.fromhex(mutation["original"]), bytes.fromhex(mutation["replacement"]))
            retail.mutation = patch
            if any(digest(observe(retail, pool[n], i)) != at_index[i] for i, n in enumerate(kept)):
                continue
            candidates = [n for n in on_path.get(mutation["pc"], ()) if n not in kept]
            if len(candidates) > tries:          # spread over the pool, not its first cases
                candidates = [candidates[i * len(candidates) // tries] for i in range(tries)]
            for n in candidates:
                retail.mutation = None
                want = digest(observe(retail, pool[n], len(kept)))
                retail.mutation = patch
                if digest(observe(retail, pool[n], len(kept))) != want:
                    kept.append(n)
                    at_index.append(want)
                    added += 1
                    break
            else:
                uncaught.append(dict(offset=hex(mutation["pc"] - retail.entry), was=mutation["was"], now=mutation["now"],
                                     replacement=mutation["replacement"]))
        retail.mutation = None
    SEARCHED.mkdir(exist_ok=True)
    result = dict(function=name, pool=len(pool), paths=len(paths), kept=len(kept), added_for_mutations=added,
                  uncaught_mutations=uncaught, cases=[encode(pool[n]) for n in kept])
    (SEARCHED / f"{name}.json").write_text(json.dumps(result, indent=None, separators=(",", ":")).replace('},{"', '},\n{"') + "\n")
    print(f"{name}: pool {len(pool)}, {len(paths)} distinct paths, {len(kept)} cases kept ({added} for mutations), "
          f"{len(uncaught)} mutations uncaught, {time.perf_counter() - started:.0f} s")
    for row in uncaught:
        print(f"   uncaught {row['offset']} `{row['was']}` -> `{row['now']}` ({row['replacement']})")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", choices=sorted(TARGETS))
    parser.add_argument("--try", dest="tries", type=int, default=3000)
    args = parser.parse_args()
    search(args.name, args.tries)


if __name__ == "__main__":
    main()
