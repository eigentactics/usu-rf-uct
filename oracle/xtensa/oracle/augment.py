#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Extend a hand-written fixture for the mutation gate (sweep.py).

The hand-written families (libcoexist) were written against the instruction mutants only.  For a
mutant of the gate that their cases do not catch, this tool
  1. keeps a classification the family already has (hand-written, reviewed);
  2. offers the mutant to the prover (equiv.py): class (a), or class (b) under an argument domain
     that rests on caller evidence (phy_prepare.narrow_arguments);
  3. looks for a case that kills it: an existing case of the fixture with one scalar input (an
     argument, a register read, a callee result) changed by one bit, flipped, added or subtracted.
     Every bit of an argument register is in the domain by default (integrator rule, 2026-12-04);
     a changed callee result must stay inside its return domain.
What is left is unclassified, and the fixture is not ready.

Before that it sweeps the family's cases for three holes no retail mutant stands for (found by wrong-C
mutants of the libphy smoke sources): a field the body loads again after a call that no case has the
callee change; two results of one callee that are the same in every case; bytes the body keeps across
a call that no case has the callee change.  It adds a case for each where the retail run stays inside
the domain, and lists what stays open in stats.hole_sweep (covered_fields() checks the fields it leaves
to a hand-written case).

The added cases and classifications go to families/searched/<archive>/<function>.json, which
targets.py appends to the family's own cases and survivors.

Usage: augment.py [--family F ...] [--jobs N] [NAME ...]
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import functools
import json
import os
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import build as builder
from . import catalog, engines, equiv, insn, layout, phy_prepare, sweep, targets
from .families import encode_exact
from .machine import Machine, digest, observe

FAMILIES = ("coexist", "coexist_wrap", "coexist_state")
SEARCH_STEPS = 20_000_000       # retail instructions spent per body on the directed search
BASES = 12                      # cases on the mutant's path that are varied
FIELD_BASES = 300               # hole sweep: cases that reload a field, tried as the base of a callee-changed case
FIELD_VALUES = 6                # ... and other values of the field tried in each
FIELD_CASES = 96                # ... and the most callee-changed cases added to one fixture
KEPT_CASES = 48                 # kept-value cases (bytes loaded before a call and never again) added to one fixture beyond those
#                                 that change a byte no earlier one has that callee change: every such byte gets a case


def path_for(spec):
    return layout.HERE / "families" / "searched" / spec.archive[:-2] / f"{spec.name}.json"


def augment(name):
    started = time.perf_counter()
    spec = targets.TARGETS[name]
    cases = list(spec.base_cases())                 # the family's own cases: earlier additions are searched again

    def listed(case):
        """The case with every callee result as a list (`returns` takes a value or a list of values)."""
        if not any(not isinstance(value, list) for value in case.get("returns", {}).values()):
            return case
        return dict(case, returns={callee: value if isinstance(value, list) else [value] for callee, value in case["returns"].items()})
    own = spec.base_survivors
    classified = {(offset, entry["mutant"]) for offset, value in own.items()
                  for entry in ([value] if isinstance(value, dict) else value)}
    declared = phy_prepare.narrow_arguments(name, len(phy_prepare._split(spec.params)))
    narrow = {position: (1 << row["bits"]) - 1 for position, row in sorted(declared.items()) if row["kind"] == "z"}
    limits = [(f"arg{position}", {2 + position: mask}, None) for position, mask in narrow.items()]
    engine = engines.get("xtemu")
    survivors, unclassified, extra = {}, [], []
    counts = {kind: dict(tried=0, caught=0, cases_added=0, equivalent=0, outside_domain=0, hand_classified=0, unclassified=0)
              for kind in sweep.KINDS}
    with tempfile.TemporaryDirectory() as work:
        built = builder.build(Path(work), spec)
        retail = Machine(built, "retail", engine, spec, track=True)
        retail.watch_rodata()
        image, entry = retail.image, retail.entry
        body = image.body()
        literal = lambda address: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
        indirect = [entry + target - spec.body["offset"] for target in catalog.branch_targets(spec.body)]
        budget = [SEARCH_STEPS]
        limits += [(key, None, calls) for key, calls in sorted(sweep.call_domains(spec, built, image).items())]

        def in_domain():
            return all(value in spec.return_domains[callee][1] for callee, value in retail.results if callee in spec.return_domains)

        def arguments_inside(case):
            """Every narrowed argument of the case is inside its documented domain (as verify.py labels cases)."""
            args = case.get("args", ())
            return all(position >= len(args) or (isinstance(args[position], int) and not args[position] & ~mask)
                       for position, mask in narrow.items())

        want, loads, reached, usable, seen_mmio = [], [], [], [], set()
        for index, case in enumerate(cases):
            retail.visited = set()
            seen = observe(retail, case, index)
            want.append(digest(seen))
            loads.append(frozenset(retail.rodata_reads))
            reached.append(frozenset(retail.visited))
            usable.append("fault" not in seen and not case.get("beyond_domain") and in_domain() and arguments_inside(case))
            seen_mmio.update(address & ~3 for _, address, _, _ in retail.loads + retail.stores)
        retail.visited = None

        # ---- The hole classes the libphy smoke mutants found, swept over the hand-written cases (round 8; by field,
        #      with whole values, and the third class: round 9).
        #  (1) a field the body loads again after a call, with no case in which that callee changes it: a candidate
        #      that reads it once before the call would pass.  A field is one load, its address and width, so two
        #      16-bit fields of one word are two fields.  A case is added that has the callee put there a value the
        #      field holds in another case of this fixture (the whole value, so inside the hand-written domain), if
        #      a candidate that kept the old value would then be seen (stale_shows: the retail body run again with
        #      its loads of the field answered by the kept value, Reach.observe_stale).  A pointer into the arena
        #      comes with the object the other case built behind it (phy_prepare.pointee, round 10): the callee never
        #      leaves the field pointing at memory no case set up.
        #  (2) a callee called several times whose results for two of the calls are the same in every case: a
        #      candidate that swaps the two reads would pass.  A case is added whose results differ, taken from the
        #      callee's return domain, or from the values the cases already return for it.
        #  (3) bytes the body loads before a call and never again, with no change by that callee: the retail run is
        #      the same whatever the callee does to them; a candidate that reads them after the call is not.  As
        #      phy_prepare does for libphy: one case per callee and set of such bytes, each byte changed by a pattern
        #      taken from its address while the body is inside the callee.
        wiring = set()
        for table in built.tables:
            wiring.update(range(table["table"], table["table"] + 4 * table["slots"]))
            if table.get("pointer") is not None:
                wiring.update(range(table["pointer"], table["pointer"] + 4))
        reach = phy_prepare.Reach(retail, wiring, indirect)
        holes = dict(reloaded_words=0, reloaded_fields=0, covered_by_a_case=0, no_other_value_in_the_cases=0, no_visible_effect=0,
                     not_tried_case_limit=0, callee_changed_cases=0, result_pairs_the_same_in_every_case=0, distinct_result_cases=0,
                     result_pairs_left=0, kept_value_sets=0, kept_value_bytes=0, kept_value_bytes_changed_in_a_case=0,
                     kept_value_cases=0, kept_value_not_admitted=0, kept_value_not_tried_case_limit=0, kept_value_pointer_fields=[],
                     closed=[], open=[], fields=[])

        def named(address):
            return phy_prepare.field_name(built, address)

        def keep(case, why):
            retail.visited = set()
            seen = observe(retail, case, len(cases) + len(extra))
            extra.append(dict(case, note=f"added by augment.py (hole sweep): {why}"))
            want.append(digest(seen))
            loads.append(frozenset(retail.rodata_reads))
            reached.append(frozenset(retail.visited))
            usable.append(True)
            retail.visited = None

        def shown(case):
            """The observation of the retail run of the case, with Reach's facts of it; None outside the domain."""
            retail.lint.clear()
            try:
                seen = reach.observe(case, len(cases) + len(extra))
            except ValueError:
                return None
            if "fault" in seen or retail.lint or not in_domain():
                retail.lint.clear()
                return None
            return seen

        def stale_shows(poked, callee, old):
            """Would a candidate that read the bytes at the addresses `old` before `callee` and kept them be seen in
            the case `poked`, in which `callee` changes them?  The retail body is run on the case twice: as it is,
            and with every load of those bytes after `callee` answered by the kept value (Reach.observe_stale).
            Where the two observations differ, in words; [] if they do not; None if the case is outside the domain."""
            fresh = shown(poked)
            if fresh is None:
                return None
            try:
                stale = reach.observe_stale(poked, len(cases) + len(extra), callee, old)
            except ValueError:
                stale = {"fault": "fixture"}
            retail.lint.clear()
            return phy_prepare.differences(fresh, stale)

        def poke(case, callee, change, memory=None):
            """`case` with `callee` storing `change` ({address: byte}) on each of its calls, and further memory entries."""
            return phy_prepare.with_models(case, callee, phy_prepare.poke_models(change), memory)

        runs = []
        for index, case in enumerate(cases):
            if not usable[index]:
                runs.append(None)
                continue
            reach.observe(case, index)
            runs.append(dict(results=list(retail.results), order=[call[0] for call in retail.calls], first=dict(reach.loads),
                             last=dict(reach.last), extents=dict(reach.extents),
                             reloads={address: value for address, (_, value) in reach.reloads.items()},
                             after={address: callee for address, (callee, _) in reach.reloads.items()}))
        # (1) reloaded fields
        fields, words = {}, set()
        for index, run in enumerate(runs):
            mine = {}
            for address, callee in sorted((run or {}).get("after", {}).items()):
                if address not in wiring:
                    mine.setdefault((callee, run["extents"][address]), []).append(address)
                    words.add((callee, address & ~3))
            for key, addresses in mine.items():
                fields.setdefault(key, []).append((index, tuple(addresses)))
        holes["reloaded_words"] = len(words)             # the round 8 count: by callee and aligned word

        def values_of(addresses):
            """Every value the cases hold in these bytes together, at a first load or at the last load after a call:
            {value: the first case that holds it}."""
            found = {}
            for index, run in enumerate(runs):
                for held in ((run or {}).get("first", {}), (run or {}).get("reloads", {})):
                    if all(address in held for address in addresses):
                        found.setdefault(tuple(held[address] for address in addresses), index)
            return found

        def changes(case, callee, addresses):
            """Does a model of the case have `callee` change one of these arena bytes?"""
            for model in case.get("calls", {}).get(callee, ()):
                if model[0] == "POKE" and not isinstance(model[1], (tuple, list)):
                    start = retail.resolve(model[1])
                    if any(start <= address < start + len(retail.blob(model[2])) for address in addresses):
                        return True
            return False
        for (callee, extent), rows in sorted(fields.items(), key=repr):
            holes["reloaded_fields"] += 1
            if any(changes(cases[index], callee, addresses) for index, addresses in rows):
                holes["covered_by_a_case"] += 1
                holes["fields"].append(dict(callee=callee, field=named(extent[0]), arena=extent[0] - layout.ARENA, width=extent[1],
                                            state="covered by a hand-written case"))
                continue
            done = other = False
            limit = holes["callee_changed_cases"] >= FIELD_CASES
            unbuilt = False                           # a pointer value was passed over: no case builds an object behind it
            for base, addresses in ([] if limit else rows[:FIELD_BASES]):
                now = tuple(runs[base]["reloads"][address] for address in addresses)
                donors = values_of(addresses)
                donors.pop(now, None)
                others = sorted(donors)[:FIELD_VALUES]
                other = other or bool(others)
                start = dict(cases[base])
                start.pop("note", None)
                for value in others:
                    change, memory, target = dict(zip(addresses, value)), None, int.from_bytes(bytes(value), "little")
                    if len(value) == 4 and phy_prepare.arena_pointer(target):
                        # a pointer: with the object the case that holds it built behind it, or not at all
                        memory = phy_prepare.pointee(retail, cases[donors[value]], start, target)
                        if memory is None:
                            unbuilt = True
                            continue
                    poked = poke(start, callee, change, memory)
                    where = stale_shows(poked, callee, addresses)
                    if where:
                        keep(poked, f"{callee} changes {named(extent[0])} ({extent[1]} byte(s) wide), which the body loads after the call"
                                    + (f"; the object it then points to is the one case {donors[value]} builds" if memory else ""))
                        holes["callee_changed_cases"] += 1
                        holes["closed"].append(f"{callee} changes {named(extent[0])}/{extent[1]} to {bytes(value).hex()} (case {base})")
                        done = (base, bytes(value).hex(), bytes(now).hex(), where,
                                dict(case=donors[value], entries={named(retail.resolve(key)): len(retail.blob(item)) for key, item in memory.items()})
                                if memory else None)
                        break
                if done:
                    break
            if not done:
                state = ("not tried: case limit" if limit else "no visible effect" if other else "no other value in the cases")
                if unbuilt:
                    state += " (a pointer value was passed over: no case builds an object behind it)"
                holes["not_tried_case_limit" if limit else "no_visible_effect" if other else "no_other_value_in_the_cases"] += 1
                # the field stays open, by name, with the values the cases hold in it (the notes rule on these one by
                # one; nothing here assumes a domain for the field)
                holes["open"].append(dict(callee=callee, field=named(extent[0]), width=extent[1], state=state,
                                          values=sorted({bytes(value).hex() for _, addresses in rows for value in values_of(addresses)})[:12],
                                          cases=[index for index, _ in rows][:12]))
            # every field, for the notes: where it is, and how it ended
            holes["fields"].append(dict(callee=callee, field=named(extent[0]), arena=extent[0] - layout.ARENA, width=extent[1],
                                        state=f"closed: case {done[0]} with {done[1]} for {done[2]}" if done else state,
                                        **(dict(a_stale_read_shows_in=done[3]) if done else {}),
                                        **(dict(pointee=done[4]) if done and done[4] else {})))
        # (2) results of a callee that is called several times
        per_callee = {}
        for index, run in enumerate(runs):
            mine = {}
            for callee, value in (run or {}).get("results", ()):
                mine.setdefault(callee, []).append(value)
            for callee, values in mine.items():
                per_callee.setdefault(callee, []).append((index, values))
        for callee, rows in sorted(per_callee.items()):
            most = min(max(len(values) for _, values in rows), phy_prepare.RESULT_SLOTS)
            same = {(i, j) for i in range(most) for j in range(i + 1, most)}
            for _, values in rows:
                same -= {(i, j) for i, j in same if j < len(values) and values[i] != values[j]}
            if not same:
                continue
            holes["result_pairs_the_same_in_every_case"] += len(same)
            domain = spec.return_domains.get(callee)
            if domain is None:
                allowed = sorted({value for _, values in rows for value in values})
                allowed = allowed if len(allowed) > 1 else [value for value in phy_prepare.PATTERN]
            elif hasattr(domain[1], "mask"):
                allowed = sorted({value & domain[1].mask for value in phy_prepare.PATTERN})
            else:
                allowed = sorted({value & 0xFFFFFFFF for value in domain[1]})[:16]
            base = max(rows, key=lambda row: len(row[1]))[0]
            # the values in rising and in falling order: a body that stops at the first zero result never makes the
            # second call of (0, 1), and makes it for (1, 0)
            for order, digit in ((order, digit) for order in (allowed, allowed[::-1]) for digit in range(4)):
                if not same or len(order) < 2:
                    break
                values = [order[(i // len(order) ** digit) % len(order)] for i in range(most)]
                start = listed(dict(cases[base]))
                start.pop("note", None)
                trial = dict(start, returns={**start.get("returns", {}), callee: values})
                if shown(trial) is None:
                    continue
                got = [value for name_, value in retail.results if name_ == callee]
                gained = {(i, j) for i, j in same if j < len(got) and got[i] != got[j]}
                if gained:
                    keep(trial, f"{callee} returns a different value to calls that got the same one in every other case")
                    holes["distinct_result_cases"] += 1
                    holes["closed"].append(f"{callee}: {len(gained)} pair(s) of calls now get different results (case {base})")
                    same -= gained
            holes["result_pairs_left"] += len(same)
        # (3) bytes loaded before a call and never again
        scramble = lambda address: ((address * 0x9E3779B1) >> 24 & 0xFF) or 0xFF
        sets = {}                                         # (callee, the bytes) -> (the first case with that set, their values)
        for index, run in enumerate(runs):
            first_call = {}
            for position, callee in enumerate((run or {}).get("order", ())):
                first_call.setdefault(callee, position)
            for callee, position in sorted(first_call.items()):
                kept_bytes = [(address, value) for address, value in sorted(run["first"].items())
                              if address not in wiring and run["last"][address] <= position]
                if kept_bytes:
                    sets.setdefault((callee, tuple(address for address, _ in kept_bytes)), (index, kept_bytes))
        holes["kept_value_sets"] = len(sets)
        pairs = {(callee, address) for callee, addresses in sets for address in addresses}
        holes["kept_value_bytes"] = len(pairs)            # by callee: each should be changed by that callee in some case
        changed, taken, pointers = set(), set(), set()
        # first the sets that bring a byte no kept case has that callee change yet, then the others up to the limit
        for novel in (True, False):
            for key, (index, kept_bytes) in sets.items():
                callee = key[0]
                fresh = {(callee, address) for address, _ in kept_bytes[:phy_prepare.MEMORY_BYTES]} - changed
                if key in taken or (novel and not fresh) or (not novel and holes["kept_value_cases"] >= KEPT_CASES):
                    continue
                taken.add(key)
                start = dict(cases[index])
                start.pop("note", None)
                poked = poke(start, callee, {address: value ^ scramble(address) for address, value in kept_bytes[:phy_prepare.MEMORY_BYTES]})
                if shown(start) is None or shown(poked) is None:
                    holes["kept_value_not_admitted"] += 1
                    continue
                keep(poked, f"{callee} changes {len(kept_bytes)} byte(s) the body loaded before the call and does not load again "
                            f"(from {named(kept_bytes[0][0])})")
                holes["kept_value_cases"] += 1
                changed |= fresh
                # for the notes: a kept field that held an address of fixture memory now holds the pattern (the retail
                # body never loads it again; round 10 models the pointee only where the body does load the field again)
                values = dict(kept_bytes[:phy_prepare.MEMORY_BYTES])
                for address in values:
                    if runs[index]["extents"].get(address) == (address, 4) and all(address + offset in values for offset in range(4)) and (
                            phy_prepare.arena_pointer(int.from_bytes(bytes(values[address + offset] for offset in range(4)), "little"))):
                        pointers.add((callee, named(address)))
        holes["kept_value_bytes_changed_in_a_case"] = len(changed)
        holes["kept_value_pointer_fields"] = sorted(f"{callee}: {field}" for callee, field in pointers)
        holes["kept_value_not_tried_case_limit"] = len(sets) - len(taken)

        def kills(case, patch, byte, index):
            """The retail digest of `case` at `index` if it is in the domain and the mutant differs from it there."""
            retail.mutation = None
            if not arguments_inside(case):
                return None
            try:
                seen = observe(retail, case, index)
                budget[0] -= retail.steps
                if "fault" in seen or retail.lint or not in_domain() or (byte is not None and byte not in retail.rodata_reads):
                    retail.lint.clear()
                    return None
                retail.mutation = patch
                other = digest(observe(retail, case, index))
                budget[0] -= retail.steps
                return digest(seen) if other != digest(seen) else None
            except ValueError:
                return None
            finally:
                retail.mutation = None

        outgoing = sweep.outgoing_bytes(spec, built, image)       # rule R5: the stack-argument words the callees can access

        def proof_of(mutation, entry_ones, call_ones=None):
            return equiv.prove_mutation(body, entry, mutation, literal, indirect, not spec.void, entry_ones, call_ones, outgoing)

        for mutation in ([] if spec.mutation else sweep.mutations(spec, image)):
            kind, count = mutation["kind"], counts[mutation["kind"]]
            count["tried"] += 1
            patch = (mutation["pc"], bytes.fromhex(mutation["original"]), bytes.fromhex(mutation["replacement"]))
            byte = mutation["pc"] if kind == "data" else None
            retail.mutation = patch
            every = cases + extra
            if any(digest(observe(retail, every[i], i)) != want[i] for i in range(len(every))
                   if usable[i] and (byte is None or byte in loads[i])):
                count["caught"] += 1
                continue
            retail.mutation = None
            if (mutation["at"], mutation["key"]) in classified:
                count["hand_classified"] += 1
                continue
            argument = proof_of(mutation, None)
            if argument:
                survivors.setdefault(mutation["at"], []).append(dict(mutant=mutation["key"], cls="equivalent", argument=argument))
                count["equivalent"] += 1
                continue
            for limit, ones, calls in limits:
                argument = proof_of(mutation, ones, calls)
                if argument:
                    under = (f"With the possible ones of the argument register at entry as the domain limit allows "
                             f"({', '.join(f'a{r} {m:#x}' for r, m in sorted(ones.items()))}): " if ones else
                             f"With the possible ones of a10 after the call(s) at "
                             f"{', '.join(f'{pc - entry:#x}' for pc in sorted(calls))} as the callee's result domain allows "
                             f"({', '.join(sorted({f'{mask:#x}' for mask in calls.values()}))}): ")
                    survivors.setdefault(mutation["at"], []).append(dict(mutant=mutation["key"], cls="outside-domain", limit=limit,
                                                                         argument=under + argument))
                    count["outside_domain"] += 1
                    break
            if argument:
                continue
            found = None
            for base in [i for i in range(len(every)) if usable[i] and mutation["use"] in reached[i]][:BASES]:
                retail.mutation = None
                observe(retail, every[base], base)
                start = listed(every[base])
                slots = [slot for slot in phy_prepare._slots(start, [call[0] for call in retail.calls], seen_mmio, ())
                         if phy_prepare._current(start, slot) is not None]
                # a state field the case sets (at most 8 bytes): its bits are varied like a register read
                fields = [("field", key, len(value) if isinstance(value, (bytes, bytearray)) else 4)
                          for key, value in start.get("memory", {}).items()
                          if (isinstance(value, (bytes, bytearray)) and 0 < len(value) <= 8) or (isinstance(value, int) and not isinstance(value, bool))]
                # the bits above an argument's low byte first: they are in the domain whatever the contract says of the value
                trials = [(slot, change, bit) for slot in slots if slot[0] == "args" for change in (int.__xor__,) for bit in range(31, 7, -1)]
                trials += [(slot, change, bit) for slot in slots if slot[0] != "args"
                           for change in (int.__xor__, int.__add__, int.__sub__) for bit in range(32)]
                trials += [(slot, change, bit) for slot in slots if slot[0] == "args"
                           for change in (int.__xor__, int.__add__, int.__sub__) for bit in range(8)]
                trials += [(slot, int.__xor__, bit) for slot in fields for bit in range(8 * slot[2])]
                for slot, change, bit in trials:
                    if budget[0] <= 0:
                        break
                    if slot[0] == "field":
                        held = start["memory"][slot[1]]
                        was = held & 0xFFFFFFFF if isinstance(held, int) else int.from_bytes(held, "little")
                        trial = dict(start, memory={**start["memory"], slot[1]: (was ^ 1 << bit).to_bytes(slot[2], "little")})
                    else:
                        was = phy_prepare._current(start, slot)
                        trial = phy_prepare._with(start, slot, change(was, 1 << bit) & 0xFFFFFFFF)
                    trial.pop("note", None)
                    digest_wanted = kills(trial, patch, byte, len(every)) if trial != start else None
                    if digest_wanted:
                        found = (dict(trial, note=f"added by augment.py: kills {mutation['at']:#x} [{kind}] {mutation['key']}"), digest_wanted)
                        break
                if found or budget[0] <= 0:
                    break
            if found:
                retail.visited = set()
                observe(retail, found[0], len(every))
                extra.append(found[0])
                want.append(found[1])
                loads.append(frozenset(retail.rodata_reads))
                reached.append(frozenset(retail.visited))
                usable.append(True)
                retail.visited = None
                count["cases_added"] += 1
            else:
                count["unclassified"] += 1
                unclassified.append(f"{mutation['at']:#x} [{kind}] `{mutation['was']}` -> `{mutation['now']}` ({mutation['key']})")
        retail.mutation = None
    row = dict(function=name, archive=spec.archive, extra_cases=[encode_exact(case) for case in extra],
               survivors={hex(offset): entries for offset, entries in sorted(survivors.items())}, unclassified=unclassified,
               arg_domains={str(position): [row["kind"], row["bits"]] for position, row in declared.items() if row["kind"] == "z"},
               arg_basis={str(position): row["basis"] for position, row in declared.items() if row["kind"] == "z"},
               stats=dict(base_cases=len(cases), sweep=counts, search_steps_left=budget[0], hole_sweep=holes),
               seconds=round(time.perf_counter() - started, 1))
    target = path_for(spec)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(row, separators=(",", ":")).replace('},{"', '},\n{"') + "\n")
    return name, len(extra), sum(len(v) for v in survivors.values()), len(unclassified), row["seconds"]


def covered_fields(name):
    """For each field the stored sweep of `name` counts as covered by a hand-written case: {(callee, field): the
    hand-written cases in which a candidate that kept the old value would be seen}.  The sweep takes a POKE of the
    field by that callee as cover; this checks the cover the way the sweep checks its own cases (Reach.observe_stale).
    An empty list is a field that is not covered."""
    spec = targets.TARGETS[name]
    stored = json.loads(path_for(spec).read_text())["stats"]["hole_sweep"]["fields"]
    cases, out = list(spec.base_cases()), {}
    with tempfile.TemporaryDirectory() as work:
        built = builder.build(Path(work), spec)
        retail = Machine(built, "retail", engines.get("xtemu"), spec, track=True)
        reach = phy_prepare.Reach(retail, (), [retail.entry + target - spec.body["offset"] for target in catalog.branch_targets(spec.body)])
        for field in stored:
            if not field["state"].startswith("covered"):
                continue
            callee, span = field["callee"], range(layout.ARENA + field["arena"], layout.ARENA + field["arena"] + field["width"])
            shows = out.setdefault((callee, field["field"]), [])
            for index, case in enumerate(cases):
                models = case.get("calls", {}).get(callee, ())
                pokes = [model for model in models if model[0] == "POKE" and not isinstance(model[1], (tuple, list))
                         and any(retail.resolve(model[1]) <= address < retail.resolve(model[1]) + len(retail.blob(model[2])) for address in span)]
                if not pokes:
                    continue
                retail.lint.clear()
                fresh = reach.observe(case, index)
                if "fault" in fresh or retail.lint or not all(reach.reloads.get(address, (None,))[0] == callee for address in span):
                    retail.lint.clear()
                    continue                      # not a case in which the body loads the field after this callee
                if phy_prepare.differences(fresh, reach.observe_stale(case, index, callee, span)):
                    shows.append(index)
                retail.lint.clear()
    return out


def unbuilt_pointers(name):
    """The cases the sweep added to `name` in which a callee leaves a field pointing at arena memory the case does not
    set (round 10: never).  Checked for every 4-byte POKE of an address in the arena: [(case, key, target)]."""
    spec = targets.TARGETS[name]
    out = []
    with tempfile.TemporaryDirectory() as work:
        retail = Machine(builder.build(Path(work), spec), "retail", engines.get("xtemu"), spec)
        for index, case in enumerate(spec.cases()):
            if "which the body loads after the call" not in case.get("note", ""):
                continue
            spans = [(retail.resolve(key), len(retail.blob(value))) for key, value in case.get("memory", {}).items()]
            for models in case.get("calls", {}).values():
                for model in models:
                    if model[0] == "POKE" and not isinstance(model[1], (tuple, list)) and len(retail.blob(model[2])) == 4:
                        target = int.from_bytes(retail.blob(model[2]), "little")
                        if phy_prepare.arena_pointer(target) and not any(start <= target < start + size for start, size in spans):
                            out.append((index, model[1], hex(target)))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--family", action="append")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    args = parser.parse_args()
    families = args.family or FAMILIES
    names = args.names or [name for name, spec in targets.TARGETS.items() if spec.family in families]
    totals = dict(bodies=0, cases_added=0, classified=0, unclassified=0, bodies_unclassified=0)
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        for name, added, classified, left, seconds in pool.map(augment, names):
            totals["bodies"] += 1
            totals["cases_added"] += added
            totals["classified"] += classified
            totals["unclassified"] += left
            totals["bodies_unclassified"] += bool(left)
            if added or classified or left:
                print(f"{name:40s} +{added} cases, {classified} classified, {left} unclassified {seconds:6.1f}s", flush=True)
    print(totals)


if __name__ == "__main__":
    main()
