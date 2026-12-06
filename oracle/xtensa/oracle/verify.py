#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Preflight a retail fixture or grade a candidate independently on ESP32-S3 (Xtensa LX7).

Usage: verify.py NAME [CANDIDATE.c] [--receipt FILE] [--engines xtemu,unicorn] [--held]

Exit status and receipt["outcome"], as oracle/rv32/verify.py:
   0  accepted (preflight_pass without a candidate)
   1  infrastructure_failure: the fixture, the toolchain, the decode gate or an engine disagreement
  20  compile_failure        21  link_failure        22  behavior_failure

Without a candidate this is the preflight: the pinned retail body must run every case without a
fault in the clean, deep and forced window passes and at every preemption point, take every
outcome of every conditional branch (or carry a reviewed exemption), and the cases must catch an
automatically chosen retail byte mutation.  With a candidate, its observations must equal the
retail body's on every case in every pass.

--held grades a HELD fixture (targets.HELD: its stored search left retail mutation survivors without a
class) and nothing else.  Every other preflight check applies unchanged: cases, declaration, callee
kinds, faults, preemption, window passes, branch outcomes, a caught negative control, stale classes.
The unclassified survivors are listed in the receipt instead of failing it, and the receipt says
fixture_held: true, outcome "preflight_pass_held" / "accepted_held", evidence_ceiling "fixture-held":
ledger.entry_from_receipt makes such a grade a 'fixture-held' entry with the fixture-not-ready
blocker, never 'strong'.  A held name without --held, or --held on a ready name, is refused.
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

from . import build as builder
from . import catalog, engines, insn, layout, sweep, validations
from . import survivors as survivor_rules
from .machine import KIND, LAYOUT_FILLS, Machine, difference, digest, observe, ram_mismatch
from .targets import HELD, TARGETS, lookup

OUTCOMES = {0: "accepted", 1: "infrastructure_failure", 20: "compile_failure", 21: "link_failure", 22: "behavior_failure"}
HELD_OUTCOMES = {"accepted": "accepted_held", "preflight_pass": "preflight_pass_held"}     # code 0 under a held fixture
HELD_CEILING = "fixture-held"
PREEMPT_ALL, PREEMPT_BUDGET, PREEMPT_MAX, PREEMPT_MIN = 48, 20000, 48, 4
ORACLE_FILES = ("verify.py", "survivors.py", "sweep.py", "machine.py", "build.py", "engines.py", "insn.py", "models.py", "catalog.py", "objfile.py",
                "layout.py", "targets.py", "s3-catalog.json", "families/__init__.py")


def preempt_points(steps):
    """Where the forced pass also preempts a run of `steps` instructions: before every instruction
    of a short run, else an even spread sized to a per-case instruction budget."""
    if steps <= PREEMPT_ALL:
        return list(range(steps))
    count = max(PREEMPT_MIN, min(PREEMPT_MAX, PREEMPT_BUDGET // steps))
    return sorted({round(i * (steps - 1) / (count - 1)) for i in range(count)})


def check_cases(spec):
    cases = list(spec.cases())
    if not cases:
        raise ValueError("fixture has no cases")
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            raise ValueError(f"case {index} is not a dict")
        if len(case.get("args", ())) != min(spec.arity(), 6) and "stack" not in case:
            raise ValueError(f"case {index} passes {len(case.get('args', ()))} register arguments; the declaration has {spec.arity()}")
    return cases


def check_declaration(spec):
    """The declaration must cover every argument register the pinned body reads."""
    reads, _ = catalog.args_read(spec.body)
    if reads and max(reads) - 1 > spec.arity():
        raise ValueError(f"the declaration has {spec.arity()} parameter(s) but the body reads a{max(reads)} before writing it")


def check_callee_kinds(spec, callees):
    """Each reached callee's argument kinds must cover the registers that callee's body reads,
    where a pinned archive has the body.  An argument nobody declared would go unchecked."""
    short = []
    for name in sorted(callees):
        kinds = spec.callees.get(name, "")
        try:
            callee = catalog.find(name, spec.archive)
        except KeyError:
            continue
        if "f" in kinds:
            continue
        reads, _ = catalog.args_read(callee)
        declared = len([kind for kind in KIND.findall(kinds) if kind != "f"])
        if reads and max(reads) - 1 > declared:
            short.append(f"{name} reads a{max(reads)} but {declared} argument kind(s) are declared")
    if short:
        raise ValueError("callee argument kinds are too short: " + "; ".join(short))


_PREFLIGHTS = {}


def _preflight_key(built, spec, cases, engine):
    state = (spec.name, engine.name, engine.version, built.retail.sha256, cases, sorted(spec.callees.items()), sorted(spec.exempt.items()),
             repr(spec.survivors), spec.mutation, spec.params, spec.ret, spec.ret_kind, sorted(spec.domain_limits.items()),
             sorted(spec.arg_domains.items()), sorted(getattr(spec, "arg_ranges", {}).items()),
             sorted((name, key, tuple(allowed)) for name, (key, allowed) in spec.return_domains.items()),
             sorted((key, repr(value)) for key, value in spec.base_memory.items()), repr(survivor_rules.load_approvals()["approvals"]),
             getattr(spec, "held", False))
    return hashlib.sha256(repr(state).encode()).hexdigest()


def preflight(built, spec, cases, engine):
    """Everything the grade needs from the pinned retail body on one engine: (receipt fields,
    expected observations per pass, digest table, mnemonics executed, unaligned seen, body).
    The result depends only on the retail image, the fixture and the engine, so one process
    keeps it (a mutant run grades many candidates against the same body)."""
    key = _preflight_key(built, spec, cases, engine)
    if key not in _PREFLIGHTS:
        receipt = {}
        _PREFLIGHTS[key] = (receipt,) + _preflight(built, spec, cases, engine, receipt)
    receipt, expected, table, executed, unaligned, body = _PREFLIGHTS[key]
    return json.loads(json.dumps(receipt, default=_receipt_json)), expected, dict(table), set(executed), unaligned, body


def _preflight(built, spec, cases, engine, receipt):
    table = {}
    retail = Machine(built, "retail", engine, spec, track=True)
    expected = {mode: [] for mode in layout.MODES}
    steps, beyond = [], {index: case["beyond_domain"] for index, case in enumerate(cases) if case.get("beyond_domain")}
    for index, case in enumerate(cases):          # argument-domain rule: a narrowed argument outside its low bits
        for position, (kind, bits) in sorted(spec.arg_domains.items()):
            value = case.get("args", ())[position] if position < len(case.get("args", ())) else 0
            low = value & ((1 << bits) - 1) if isinstance(value, int) else None
            inside = low is not None and value == (low | (0xFFFFFFFF & ~((1 << bits) - 1)) if kind == "s" and low >> (bits - 1) else low)
            if not inside and index not in beyond:
                beyond[index] = f"argument {position} = {value!r} is outside the domain limit 'arg{position}'"
    # Issue 2 (s3-oracle-fix): a case whose retail observation depends on stack bytes the body never wrote (its own
    # frame, a save area, the caller's frame) is layout-dependent: outside the domain, neither compared nor counted.
    dependent, ram = {}, {}
    expected["ram"] = ram                       # round 12: retail's RAM access widths per case (machine.ram_widths)
    for index, case in enumerate(cases):
        # round 12: an argument outside its documented range (arg_ranges) is beyond the domain the same way
        outside = [(position, case.get("args", ())[position]) for position, (low, high) in sorted(getattr(spec, "arg_ranges", {}).items())
                   if position < len(case.get("args", ())) and isinstance(case["args"][position], int)
                   and not low <= case["args"][position] <= high]
        if outside:
            dependent[index] = (f"argument {outside[0][0]} = {outside[0][1]} is outside the domain limit 'range{outside[0][0]}' "
                                f"(the retail body reads layout-dependent data there)")
            continue
        seen = observe(retail, case, index, "clean")
        if "fault" not in seen:
            why = retail.layout_dependence(case, index, seen)
            if why:
                dependent[index] = why
    counted = {pc: set() for pc in retail.edges}
    jumps = {pc: set() for pc in retail.jumps}
    for mode in layout.MODES:
        for index, case in enumerate(cases):
            if index in dependent:
                expected[mode].append(None)
                if mode == "clean":
                    steps.append(0)
                continue
            for visited in list(retail.edges.values()) + list(retail.jumps.values()):
                visited.clear()
            seen = observe(retail, case, index, mode)
            if "fault" in seen:
                raise ValueError(f"retail faulted on case {index} ({mode} pass): {seen['fault']}")
            expected[mode].append(seen)
            if mode == "clean":
                ram[index] = retail.ram_widths
            table[f"retail/{mode}/{index}"] = digest(seen)
            if mode == "clean":
                steps.append(retail.steps)
                # return-domain rule: a stubbed callee answered with a value it never really returns
                for callee, value in retail.results:
                    if callee in spec.return_domains and value not in spec.return_domains[callee][1] and index not in beyond:
                        beyond[index] = f"{callee} returned {value:#x}, outside the domain limit {spec.return_domains[callee][0]!r}"
            if index not in beyond:                    # beyond-domain cases compare but earn no coverage
                for pc, edges in retail.edges.items():
                    counted[pc] |= edges
                for pc, targets in retail.jumps.items():
                    jumps[pc] |= targets
    in_domain = [index for index in range(len(cases)) if index not in beyond and index not in dependent]
    # `counted` is final here: later runs (preemption sweep, mutants) earn no coverage
    edges_seen = {pc: frozenset(edges) for pc, edges in counted.items()}
    if retail.undeclared:
        raise ValueError(f"retail reaches callees without declared argument kinds: {sorted(retail.undeclared)}")
    if retail.lint:
        raise ValueError("fixture must say how to compare: " + "; ".join(sorted(retail.lint)))
    check_callee_kinds(spec, {call[0] for mode in layout.MODES for seen in expected[mode] if seen for call in seen["calls"]})
    preempted = 0
    for index, case in enumerate(cases):
        for point in preempt_points(steps[index]) if index not in dependent else ():
            seen = observe(retail, case, index, "forced", point)
            preempted += 1
            if seen != expected["forced"][index]:
                raise ValueError(f"retail observation changes when preempted before instruction {point} of case {index}: "
                                 f"{seen.get('fault') or difference(expected['forced'][index], seen)[0]}")
    windows = {mode: dict(zip(("overflows", "underflows", "forced_spills"), counts)) for mode, counts in retail.windows.items()}
    # A body that only touches a0..a7 and calls nothing cannot overflow into an older frame; any
    # other body must have done so in the deep pass.  Every body is spilled in the forced pass.
    reaches_older = any(i.name in insn.CALLS or any(kind == "r" and op >= 8 for kind, op in
                                                    zip(engines.xtemu().FORMAT.get(i.name, "r"), i.ops))
                        for i in retail.image.body() if i.name)
    if (reaches_older and not windows["deep"]["overflows"]) or not windows["forced"]["forced_spills"]:
        raise ValueError(f"window passes did not exercise overflow or forced spills: {windows}")

    # Conditional-branch outcomes (the C3 "both edges"), with reviewed exemptions.
    entry = retail.entry
    outcomes, unreached = {}, []
    for pc, site in sorted(retail.sites.items()):
        seen = sorted({insn.outcome(site, nxt) for nxt in edges_seen[pc]} - {None})
        offset = pc - entry
        exempt = spec.exempt.get(offset)
        missing = [need for need in site["need"] if need not in seen and not (exempt and exempt[0] == need)]
        outcomes[hex(offset)] = dict(kind=site["kind"], insn=site["text"], need=list(site["need"]), seen=seen)
        if exempt:
            outcomes[hex(offset)]["exempt"] = list(exempt)
        if missing:
            unreached.append(f"{offset:#x} ({site['text']}): {', '.join(missing)} not taken")
    stale = sorted(hex(offset) for offset in spec.exempt if entry + offset not in retail.sites)
    if stale:
        raise ValueError(f"exempt offsets that are not conditional branches of the body: {stale}")

    executed = set(retail.xt.seen)           # before the mutants run: they execute other instructions
    # Negative control: retail byte mutations the cases must catch.
    body = retail.image.body()
    if spec.mutation:
        offset, original, replacement = spec.mutation
        chosen = [dict(kind="instruction", pc=entry + offset, original=original, replacement=replacement, was="pinned", now="pinned",
                       at=offset, key=replacement)]
    else:
        chosen = sweep.mutations(spec, retail.image)          # instruction, immediate, literal and data mutants: the gate
        if not chosen:
            # nothing to mutate (entry; retw.n and the like): the control is the return itself, retw.n -> ret.n,
            # which must fail the caller-window check
            chosen = [dict(kind="instruction", pc=i.pc, original=i.raw.hex(), replacement="0df0", was=i.text, now="ret.n",
                           at=i.pc - entry, key="0df0") for i in body if i.name == "retw.n"][:1]
    # A data mutant can only change a case whose retail run loads that byte (or hands read-only data to a
    # callee): until the load both runs are the same.  The loads are taken from xtemu, which both engines match.
    loads = {}
    if any(mutation["kind"] == "data" for mutation in chosen):
        tracker = retail if engine.name == "xtemu" else Machine(built, "retail", engines.get("xtemu"), spec)
        tracker.watch_rodata()
        for index in in_domain:
            observe(tracker, cases[index], index, "clean")
            loads[index] = (frozenset(tracker.rodata_reads), tracker.rodata_all)
    retail.bound = min(layout.INSN_BOUND, 8 * max(steps) + 4096)
    caught, survivors, control = 0, [], None
    by_kind = {kind: dict(tried=0, caught=0, survivors=0) for kind in sweep.KINDS}
    for mutation in chosen:
        retail.mutation = (mutation["pc"], bytes.fromhex(mutation["original"]), bytes.fromhex(mutation["replacement"]))
        where = None
        for index in in_domain:
            if mutation["kind"] == "data" and not loads[index][1] and mutation["pc"] not in loads[index][0]:
                continue
            retail.expect = expected["clean"][index]         # the run may stop at its first departing event
            try:
                differs = observe(retail, cases[index], index, "clean") != expected["clean"][index]
            finally:
                retail.expect = None
            if differs:
                where = index
                break
        row = dict(offset=hex(mutation["at"]), original=mutation["original"], replacement=mutation["key"],
                   was=mutation["was"], now=mutation["now"], kind=mutation["kind"])
        by_kind[mutation["kind"]]["tried"] += 1
        if where is None:
            survivors.append(survivor_rules.classify(spec, mutation["at"], row) or row)
            by_kind[mutation["kind"]]["survivors"] += 1
        else:
            caught += 1
            by_kind[mutation["kind"]]["caught"] += 1
            if control is None:
                control = dict(row, case=where)
    retail.mutation, retail.bound = None, layout.INSN_BOUND
    if not in_domain or control is None or unreached:
        raise ValueError("fixture lacks cases, mutant detection, or outcomes of retail branch(es): "
                         + ("; ".join(unreached) or ("no mutation caught" if control is None else "no in-domain case")))

    # Integrator rule: a survivor is (a) equivalent or (b) outside the documented domain, with its
    # argument; anything else is a fixture gap and fails here until a case kills it.
    unclassified = [row for row in survivors if "class" not in row]
    swept = dict(tried=len(chosen), caught=caught, by_kind=by_kind, survivors=survivors, unreviewed_survivors=len(unclassified),
                 survivor_classes={name: sum(row.get("class") == name for row in survivors) for name in survivor_rules.CLASSES},
                 survivor_approval=survivor_rules.status([row for row in survivors if "class" in row]))
    if unclassified and getattr(spec, "held", False):
        # a held fixture (targets.HELD, reached only through `--held`): the survivors are listed, and the grade
        # is labelled so that nothing can take it for a strong one.  Every check above and below still applies.
        receipt.update(fixture_held=True, evidence_ceiling=HELD_CEILING,
                       unclassified_survivors=[dict(offset=row["offset"], kind=row["kind"], was=row["was"], now=row["now"],
                                                    mutant=row["replacement"]) for row in unclassified])
    elif unclassified:
        error = ValueError("mutation survivor(s) without a class (add a case that kills it, or classify it in the target's "
                           "`survivors`): " + "; ".join(f"{row['offset']} [{row['kind']}] `{row['was']}` -> `{row['now']}` "
                                                         f"(mutant {row['replacement']})" for row in unclassified[:40])
                           + (f"; and {len(unclassified) - 40} more" if len(unclassified) > 40 else ""))
        error.sweep = swept                  # the failed receipt still shows what was tried and what survived
        raise error
    stale = survivor_rules.stale(spec, survivors)
    if stale:
        raise ValueError(f"`survivors` classifies mutants that did not survive: {stale}")
    receipt.update(
        cases=len(cases), negative_control_case=control["case"], negative_control=control,
        mutation_sweep=swept,
        conditional_branch_edges={hex(pc - entry): sorted(hex(edge - entry) for edge in edges)
                                  for pc, edges in sorted(edges_seen.items())},
        branch_outcomes=outcomes, indirect_jumps={hex(pc - entry): sorted(hex(t - entry) for t in targets)
                                                  for pc, targets in sorted(jumps.items())},
        body_size=retail.size, window_passes=windows, preempt_points=preempted,
        retail_instructions=sum(steps), mnemonics_executed=sorted(executed))
    if beyond:
        receipt["beyond_domain_cases"] = {str(index): reason for index, reason in sorted(beyond.items())}
    if dependent:
        receipt["layout_dependent_cases"] = {str(index): reason for index, reason in sorted(dependent.items())}
    scope = [] if spec.mutation else sweep.data_scope(spec, built, retail.image)
    if scope:                   # read-only storage whose address the body takes without reading it: who owns its reads
        receipt["data_scope"] = scope
    reached = {call[0] for mode in layout.MODES for seen in expected[mode] if seen for call in seen["calls"]}
    limits = spec.limits_for(reached)
    if limits:
        receipt["domain_limits"] = limits
    unaligned = unaligned_evidence(expected)

    return expected, table, executed, unaligned, body


def unaligned_evidence(expected):
    """Whether retail's unaligned accesses still make the grade provisional (ruling of 2026-12-06).

    Silicon settled what an unaligned DRAM access does (xtemu.SILICON_ANSWERS["unaligned"]), but a region the
    fixture chose is no proof of where real callers point: through an IRAM pointer retail would fault.  The question
    is dropped only for accesses whose region the code fixes.  This proves one such region, the stack: in every
    case, each unaligned access of the clean pass reappears in the deep and the forced pass moved by exactly the
    caller's stack-pointer difference (SPD - SP0), and all of them lie inside the stack.  Any other access (an
    arena or table address, a DRAM global, a caller-supplied pointer) keeps the question open.
    Returns (provisional, evidence): evidence is None, or a dict for the receipt."""
    shift = layout.SPD - layout.SP0
    accesses = 0
    for index, clean in enumerate(expected["clean"]):
        base = sorted((clean or {}).get("unaligned") or ())
        if not all(layout.STACK_LO <= address and address + size <= layout.STACK_HI for address, size in base):
            return True, None
        for mode in layout.MODES:
            if mode == "clean":
                continue
            seen = expected[mode][index] or {}
            if sorted(seen.get("unaligned") or ()) != sorted((address + shift, size) for address, size in base):
                return True, None
        accesses += len(base)
    if not accesses:
        return False, None
    return False, {"region": "stack", "basis": f"each access moves with the caller's stack pointer ({shift:+#x}) "
                   f"in the deep and forced passes", "accesses": accesses}


def grade(built, spec, cases, engine, receipt):
    """Preflight retail and, if there is a candidate image, grade it, on one engine.
    Returns (outcome code, {observation key: digest}); fills `receipt`."""
    fragment, expected, table, executed, unaligned, body = preflight(built, spec, cases, engine)
    receipt.update(fragment)
    code = 0
    if built.candidate is not None:
        candidate = Machine(built, "candidate", engine, spec)
        code = _grade_candidate(candidate, cases, expected, table, receipt)
        if code == 0:
            code = _grade_fills(built, spec, engine, candidate, cases, expected, table, receipt)
        executed |= set(candidate.xt.seen)
        receipt["candidate_mnemonics_executed"] = sorted(candidate.xt.seen)
    fp = insn.uses_fp(executed)
    if fp and "unicorn" not in receipt["engines"]:
        raise ValueError(f"FP instructions executed ({', '.join(fp)}); integrator rule: FP bodies wait for dual-engine grading")
    questions = set(insn.caveats(executed)) | set(insn.caveats({i.name for i in body if i.name}))
    provisional, evidence = unaligned
    if provisional:
        questions.add("unaligned")
    elif evidence:
        receipt["unaligned_basis"] = evidence
    receipt["provisional_questions"] = sorted(questions)
    if spec.void:               # what the void decision rests on (review 01): the caller scan, or the declaration alone
        receipt["result_evidence"] = spec.result_evidence or {"basis": "declared-void"}
    table["verdict"] = str(code)
    return code, table


def _grade_candidate(candidate, cases, expected, table, receipt):
    steps = []
    for mode in layout.MODES:
        for index, case in enumerate(cases):
            if expected[mode][index] is None:            # a layout-dependent case (issue 2): not compared
                if mode == "clean":
                    steps.append(0)
                continue
            got = observe(candidate, case, index, mode)
            table[f"candidate/{mode}/{index}"] = digest(got)
            if mode == "clean":
                steps.append(candidate.steps)
            found = difference(expected[mode][index], got)
            if found:
                return _reject(receipt, index, mode, None, found, candidate, case, expected[mode][index], got)
            if mode == "clean" and "fault" not in got:
                split = ram_mismatch(expected["ram"][index], candidate.ram_widths)
                if split:
                    table[f"candidate/ram/{index}"] = digest({"ram": split})
                    return _reject(receipt, index, mode, None, ("ram", split[0][1], split[0][2]), candidate, case,
                                   {"ram": split}, None)
    if candidate.undeclared:
        raise ValueError(f"candidate accepted while reaching undeclared callees {sorted(candidate.undeclared)}")
    points = 0
    for index, case in enumerate(cases):
        for point in preempt_points(steps[index]) if expected["forced"][index] is not None else ():
            got = observe(candidate, case, index, "forced", point)
            points += 1
            found = difference(expected["forced"][index], got)
            if found:
                table[f"candidate/preempt/{index}"] = digest(got)
                return _reject(receipt, index, "forced", point, found, candidate, case, expected["forced"][index], got)
    receipt["candidate_preempt_points"] = points
    receipt["candidate_window_passes"] = {mode: dict(zip(("overflows", "underflows", "forced_spills"), counts))
                                          for mode, counts in candidate.windows.items()}
    return 0


# s3-cal-anomaly: the same case under other starting memory.  The stack fills are the layout_dependence ones; the
# arena seeds re-draw every global and BSS byte the case does not set (and the MMIO default and dead registers).
FILL_SEEDS = (0x2545F491, 0x6C8E9CF5)


def _grade_fills(built, spec, engine, candidate, cases, expected, table, receipt):
    """s3-cal-anomaly (stricter only).  Retail's compared cases are, by construction, independent of the stack bytes
    nobody wrote (layout_dependence), but the candidate ran each case on one stack fill and one arena, so a candidate
    that reads a stack byte, a global or a BSS byte that neither it nor the case defined could pass by the luck of that
    one fill.  Each compared clean case is run again on the candidate with the stack holding the two other fills (the
    observation must stay retail's), and, for two other arena seeds, on retail and on the candidate (the observations
    must agree; a case that faults or turns layout-dependent on retail under a seed is skipped for that seed)."""
    retail = Machine(built, "retail", engine, spec)
    stack = arena = skipped = 0
    for index, case in enumerate(cases):
        want = expected["clean"][index]
        if want is None or "fault" in want:
            continue
        base = index & 255
        for flip in LAYOUT_FILLS:
            candidate.stack_fill = base ^ flip
            try:
                got = observe(candidate, case, index, "clean")
            finally:
                candidate.stack_fill = None
            stack += 1
            found = difference(want, got)
            if found:
                table[f"candidate/stack-fill/{index}"] = digest(got)
                receipt["fill_variant"] = dict(kind="stack", fill=base ^ flip)
                return _reject(receipt, index, "clean", None, found, candidate, case, want, got)
        for salt in FILL_SEEDS:
            other = dict(case, seed=(case.get("seed", index) ^ salt) & 0x7FFFFFFF)
            seen = observe(retail, other, index, "clean")
            outside = any(callee in spec.return_domains and value not in spec.return_domains[callee][1]
                          for callee, value in retail.results)      # a stub answered outside its domain (as in preflight)
            if "fault" in seen or outside or retail.layout_dependence(other, index, seen):
                skipped += 1
                continue
            got = observe(candidate, other, index, "clean")
            arena += 1
            found = difference(seen, got)
            if found:
                table[f"candidate/arena-seed/{index}"] = digest(got)
                receipt["fill_variant"] = dict(kind="arena", seed=other["seed"])
                return _reject(receipt, index, "clean", None, found, candidate, other, seen, got)
    receipt["fill_variants"] = dict(stack_runs=stack, arena_runs=arena, arena_skipped=skipped)
    return 0


def _reject(receipt, index, mode, point, found, candidate=None, case=None, want_seen=None, got_seen=None):
    key, want, got = found
    diagnostic = {"pass": mode, "key": key, "retail": want, "candidate": got}
    if point is not None:
        diagnostic["preempted_before_instruction"] = point
    if candidate is not None:
        try:
            diagnostic["detail"] = _detail(candidate, case, index, mode, point, key, want_seen, got_seen)
        except Exception as exc:          # a diagnostic only: never changes the outcome
            diagnostic["detail"] = [f"(no detail: {type(exc).__name__}: {exc})"]
    receipt.update(case=index, diagnostic=diagnostic)
    return 22


def _arena_runs(build, retail, mine, most=8):
    """The differing byte runs of two arena images, named by fixture symbol where one covers them (issue 4)."""
    symbols = sorted((address, name) for name, address in build.data.items() if layout.ARENA <= address < layout.ARENA + layout.ARENA_BYTES)
    runs, at = [], 0
    while at < len(retail) and len(runs) < most:
        if retail[at] == mine[at]:
            at += 1
            continue
        end = at
        while end < len(retail) and end - at < 32 and (retail[end] != mine[end] or (end + 1 < len(retail) and retail[end + 1] != mine[end + 1])):
            end += 1
        address = layout.ARENA + at
        owner = [(a, n) for a, n in symbols if a <= address]
        where = f"{owner[-1][1]}+{address - owner[-1][0]:#x}" if owner and address - owner[-1][0] < 0x1000 else f"arena+{at:#x}"
        runs.append(f"{where}: retail {retail[at:end].hex()} candidate {mine[at:end].hex()}")
        at = end
    return runs


def _detail(candidate, case, index, mode, point, key, want_seen, got_seen):
    """Issue 4 (s3-oracle-fix): the field that differs, not a digest or an excerpt cut after two arguments: for a call,
    the call and the first differing argument (or the arena bytes at the call); for the arena, the differing bytes."""
    lines = []
    if key == "calls":
        mine, theirs = list(got_seen.get("calls", ())), list(want_seen.get("calls", ()))
        n = next((i for i, (a, b) in enumerate(zip(theirs, mine)) if a != b), min(len(theirs), len(mine)))
        if n >= len(theirs) or n >= len(mine):
            lines.append(f"call #{n}: retail {'makes no such call' if n >= len(theirs) else theirs[n]!r}; "
                         f"candidate {'makes no such call' if n >= len(mine) else mine[n]!r}")
            return lines
        a, b = theirs[n], mine[n]
        if a[0] != b[0]:
            lines.append(f"call #{n}: retail calls {a[0]}, candidate calls {b[0]}")
            return lines
        lines.append(f"call #{n} ({a[0]}): retail {a!r}")
        lines.append(f"call #{n} ({a[0]}): candidate {b!r}")
        for i, (x, y) in enumerate(zip(a[1:-1], b[1:-1])):
            if x != y:
                lines.append(f"argument {i}: retail {x!r} candidate {y!r}")
        if len(a) != len(b):
            lines.append(f"record lengths differ: retail {len(a)}, candidate {len(b)}")
        if a[-1] != b[-1]:
            # the arena digest taken at the call: run both again keeping the arena at each call
            images = []
            for machine in (Machine(candidate.build, "retail", candidate.engine, candidate.spec), candidate):
                machine.arena_at_calls = []
                try:
                    observe(machine, case, index, mode, point)
                finally:
                    kept, machine.arena_at_calls = machine.arena_at_calls, None
                images.append(kept[n] if n < len(kept) else None)
            if None not in images:
                lines.append(f"memory at call #{n} differs:")
                lines += ["  " + run for run in _arena_runs(candidate.build, images[0], images[1])]
    elif key == "arena":
        images = []
        for machine in (Machine(candidate.build, "retail", candidate.engine, candidate.spec), candidate):
            observe(machine, case, index, mode, point)
            images.append(machine.xt.mem_read(layout.ARENA, layout.ARENA_BYTES))
        lines.append("memory after the return differs:")
        lines += ["  " + run for run in _arena_runs(candidate.build, images[0], images[1])]
    elif key == "ram":
        symbols = sorted((address - layout.ARENA, name) for name, address in candidate.build.data.items()
                         if layout.ARENA <= address < layout.ARENA + layout.ARENA_BYTES)

        def named(offset):
            owner = [(a, n) for a, n in symbols if a <= offset]
            return f"{owner[-1][1]}+{offset - owner[-1][0]:#x}" if owner and offset - owner[-1][0] < 0x1000 else f"arena+{offset:#x}"
        for byte, theirs, mine in want_seen["ram"][:8]:
            lines.append(f"RAM byte {named(byte)}: retail accesses it {theirs} byte(s) wide, the candidate {mine}")
    elif key in ("stores", "loads"):
        mine, theirs = list(got_seen.get(key, ())), list(want_seen.get(key, ()))
        n = next((i for i, (a, b) in enumerate(zip(theirs, mine)) if a != b), min(len(theirs), len(mine)))
        show = lambda row: "none" if row is None else f"(after {row[0]} call(s)) {row[1]:#x} size {row[2]} value {row[3]:#x}"
        lines.append(f"MMIO {key[:-1]} #{n}: retail {show(theirs[n] if n < len(theirs) else None)}; "
                     f"candidate {show(mine[n] if n < len(mine) else None)}")
    return lines


def evaluate(directory, name, candidate, receipt, engine_names=None, spec=None):
    spec = TARGETS[name] if spec is None else spec
    started = time.perf_counter()
    try:
        built = builder.build(directory, spec, candidate)
    except builder.CandidateError as error:
        receipt["diagnostic"] = str(error)
        return error.code
    receipt["build_seconds"] = round(time.perf_counter() - started, 3)
    receipt["retail_elf_sha256"] = built.retail.sha256
    receipt["body_sha256"] = hashlib.sha256(built.pinned["bytes"]).hexdigest()
    receipt["decode_gate"] = dict(retail_instructions=built.retail.decoded,
                                  **({"candidate_instructions": built.candidate.decoded} if built.candidate else {}))
    check_declaration(spec)
    survivor_rules.check_spec(spec)
    cases = check_cases(spec)
    chosen, dual = engines.select(engine_names)
    receipt["engines"] = [engine.name for engine in chosen]
    receipt["dual_engine"] = dual
    receipt["emulator"] = "; ".join(engine.version for engine in chosen)
    started = time.perf_counter()
    tables, codes, first = {}, {}, None
    for engine in chosen:
        fragment = dict(engines=receipt["engines"])
        codes[engine.name], tables[engine.name] = grade(built, spec, cases, engine, fragment)
        if first is None:
            first = fragment
    receipt.update(first)
    receipt["grade_seconds"] = round(time.perf_counter() - started, 3)
    receipt["observation_digests"] = {name: hashlib.sha256(json.dumps(table, sort_keys=True).encode()).hexdigest()
                                      for name, table in tables.items()}
    if len(chosen) > 1:
        disagreement = engines.compare_digests(tables)
        if disagreement:
            receipt["dual_engine"] = "disagreement"
            raise ValueError(f"engines disagree: {json.dumps(disagreement)}")
        receipt["dual_engine"] = "agree" if dual == "required" else dual
    return codes[chosen[0].name]


def oracle_files(spec):
    paths = [layout.HERE / name for name in ORACLE_FILES] + [Path(spec.family_file), layout.PROTO / "xtemu.py",
                                                              layout.PROTO / "inputs.sha256"]
    for searched in (layout.HERE / "families" / "searched" / f"{spec.name}.json",
                     layout.HERE / "families" / "searched" / spec.archive[:-2] / f"{spec.name}.json"):
        if searched.is_file():
            paths.append(searched)                   # this target's searched cases (case_search.py, phy_prepare.py)
    if spec.family == "phy_auto":
        paths.append(layout.HERE / "rom.py")         # its callee kinds come from the callees' own code
    paths.append(survivor_rules.APPROVALS)
    return {str(path.relative_to(layout.REPO)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def run(name, candidate=None, engine_names=None, directory=None, held=False):
    """Preflight or grade; returns (code, receipt).  held=True is the explicit opt-in for a held fixture
    (targets.HELD); it refuses a ready one, and without it a held one is refused (targets.lookup)."""
    if name not in TARGETS and name not in HELD:
        from .families import phy_auto
        if name in phy_auto.STALE or name in phy_auto.STALE_HELD:
            raise KeyError(f"{name}: its fixture was prepared against another catalog; run phy_prepare.py --recheck (or ready.py)")
    spec = lookup(name, held)
    receipt = dict(function=name, target=catalog.TARGET, archive=spec.archive,
                   archive_sha256=catalog.PINNED_ARCHIVES[spec.archive][1], member=spec.member, section=spec.section,
                   offset=spec.offset, aliases=spec.body["names"], family=spec.family, oracle_files=oracle_files(spec))
    if candidate:
        receipt["source_sha256"] = hashlib.sha256(Path(candidate).read_bytes()).hexdigest()
        try:                                  # round 12: the bytes with their quoted-include closure (bundle.py)
            from . import bundle
            receipt["source_closure_sha256"] = bundle.closure_sha256(candidate)
        except Exception as exc:              # an include the bundle refuses: the compile will say so
            receipt["source_closure_sha256"] = None
            receipt["source_closure_note"] = str(exc)[:200]
    with tempfile.TemporaryDirectory() as work:
        try:
            code = evaluate(Path(directory or work), name, candidate, receipt, engine_names, spec)
        except (ValueError, OSError, KeyError, subprocess.SubprocessError, engines.EngineUnavailable) as exc:
            receipt["diagnostic"] = f"{type(exc).__name__}: {exc}"
            if hasattr(exc, "sweep"):
                receipt["mutation_sweep"] = exc.sweep
            code = 1
    receipt["outcome"] = "preflight_pass" if code == 0 and candidate is None else OUTCOMES[code]
    if spec.held:
        # labelled on every outcome, so that no receipt made under a held fixture reads as a strong one
        receipt["fixture_held"] = True
        receipt["evidence_ceiling"] = HELD_CEILING
        receipt.setdefault("unclassified_survivors", None)        # None: the preflight stopped before the sweep finished
        receipt["outcome"] = HELD_OUTCOMES.get(receipt["outcome"], receipt["outcome"])
        receipt["held_notice"] = ("FIXTURE HELD: graded with --held under a fixture whose retail mutation survivors are not all "
                                  "classified. This grade is never strong: it records as evidence_strength 'fixture-held' with "
                                  "the blocker 'fixture-not-ready'.")
    try:                                    # has any known-correct implementation been accepted under this fixture?
        validated, detail = validations.status(spec)
    except (ValueError, OSError, KeyError) as exc:
        validated, detail = False, f"fixture error: {exc}"
    receipt["fixture_validated"] = validated
    receipt["fixture_validation"] = detail
    return code, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", choices=sorted(TARGETS) + sorted(HELD), metavar="NAME")
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--engines", help="comma-separated; default: every required engine that is available")
    parser.add_argument("--keep", type=Path, help="build in this directory and keep it")
    parser.add_argument("--held", action="store_true",
                        help="grade a held fixture (unclassified mutation survivors); the grade is labelled fixture-held")
    args = parser.parse_args()
    try:
        lookup(args.name, args.held)
    except KeyError as error:
        parser.error(str(error.args[0]))
    code, receipt = run(args.name, args.candidate, args.engines.split(",") if args.engines else None, args.keep, held=args.held)
    content = json.dumps(receipt, indent=2, default=_receipt_json) + "\n"
    if args.receipt:
        args.receipt.write_text(content)
    else:
        print(content, end="")
    raise SystemExit(code)


def _receipt_json(value):
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).hex()
    if isinstance(value, (set, frozenset, tuple)):
        return sorted(value) if isinstance(value, (set, frozenset)) else list(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


if __name__ == "__main__":
    main()
