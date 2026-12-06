# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-function specifications: which pinned body, its recovered declaration, its fixture.

A family module in families/ holds the fixtures of related bodies (one archive member or one
subsystem) and exports
    ARCHIVE    pinned archive name
    CALLEES    {callee name: argument kinds} shared by the family (see below)
    TABLES     {symbol: dict(slots=N, prefix=..., kind="pointer"|"array", at=arena offset)} function tables
    TARGETS    {function: dict(member=..., ret=..., params=..., cases=callable, ...)}

Fields of a target (the C3 tuple was member, return type, parameters, family, mutation):
    member, ret, params   the recovered declaration; `ret` and `params` are C text
    cases                 callable returning the list of case dicts (machine.CASE_KEYS)
    contract              one line: the supported input domain
    callees               argument kinds of the callees this body reaches, merged over CALLEES
    tables, data_at, data_sizes, symbols, base_memory, extra_data   fixture layout (build.py, machine.py)
    exempt                {branch offset: (outcome, reviewed reason)}: an outcome no in-domain case can
                          produce (the C3 assert_hangs table).  Every other outcome must be taken.
    mutation              optional pinned retail mutation (offset, original hex, replacement hex);
                          without it the negative control is chosen automatically (insn.mutations)
    survivors             {offset: dict(mutant=<replacement hex>, cls="equivalent" | "outside-domain",
                          argument=..., limit=<domain_limits key>)}: the class of each automatic mutation
                          that survives (survivors.py); an unclassified survivor fails the preflight
    domain_limits         {key: text}: limits of the supported input domain, shown in the packet and
                          the receipt; an outside-domain survivor names the one it relies on
    return_domains        {callee: (domain_limits key, allowed values)}: what a stubbed callee really
                          returns.  A case in which such a callee returned anything else is beyond the
                          domain: it is still compared, but earns no branch coverage and kills no mutant
    declarations          C declarations the packet gives the worker, beyond the prototype
    ret_kind              "i" (default) compares the result register; "s" compares the C string it points
                          to, for a body that returns the address of a string in its own image
    held                  set by the loader for a family's HELD_TARGETS: a fixture whose stored search left
                          retail mutation survivors without a class.  Such a target is in HELD, never in
                          TARGETS; only `verify.py --held` grades it, every other preflight check still
                          applies, and the grade is labelled fixture-held (never strong)

Callee argument kinds, one per register argument: i integer, s C string, f printf format (its
variadic arguments follow, by conversion), pN the N bytes behind a pointer, sp an opaque stack
pointer, x not compared.  A callee the retail body reaches without declared kinds fails preflight:
an undeclared argument would be an unchecked one.
"""
import importlib
import json

from . import catalog, layout
from .families import argument_limits, decode_exact

FAMILIES = ("phy_demo", "coexist", "coexist_wrap", "coexist_state", "phy_auto", "phy_handmade")
PAIR_TYPES = ("uint64_t", "int64_t", "long long", "unsigned long long", "double")


class Target:
    def __init__(self, name, family, module, fields):
        self.name, self.family = name, family
        self.archive = fields.get("archive", module.ARCHIVE)
        self.member = fields["member"]
        self.body = catalog.find(name, self.archive, self.member)
        self.ret, self.params = fields["ret"], fields["params"]
        self.void = self.ret.strip() == "void"
        self.ret64 = self.ret.strip() in PAIR_TYPES
        self.ret_kind = fields.get("ret_kind", "i")       # "s": the result is compared as the C string it points to
        self.result_evidence = fields.get("result_evidence")      # the caller scan behind the result decision, for the packet
        self.cases = self.base_cases = fields["cases"]
        self.contract = fields.get("contract", "")
        self.callees = {**getattr(module, "CALLEES", {}), **fields.get("callees", {})}
        self.tables = {**getattr(module, "TABLES", {}), **fields.get("tables", {})}
        self.data_at = {**getattr(module, "DATA_AT", {}), **fields.get("data_at", {})}
        self.data_sizes = {**getattr(module, "DATA_SIZES", {}), **fields.get("data_sizes", {})}
        self.symbols = {**getattr(module, "SYMBOLS", {}), **fields.get("symbols", {})}
        self.extra_data = tuple(fields.get("extra_data", getattr(module, "EXTRA_DATA", ())))
        self.base_memory = {**getattr(module, "BASE_MEMORY", {}), **fields.get("base_memory", {})}
        self.exempt = fields.get("exempt", {})
        self.mutation = fields.get("mutation")
        self.survivors = self.base_survivors = fields.get("survivors", {})
        self.domain_limits = {**getattr(module, "DOMAIN_LIMITS", {}), **fields.get("domain_limits", {})}
        self.own_limits = tuple(fields.get("domain_limits", {}))
        # augment.py: cases and mechanical classifications added to a hand-written fixture for the mutation gate
        added = layout.HERE / "families" / "searched" / self.archive[:-2] / f"{name}.json"
        row = json.loads(added.read_text()) if family != "phy_auto" and added.is_file() else {}
        if "extra_cases" in row:
            extra, base = [decode_exact(case) for case in row["extra_cases"]], self.base_cases
            self.cases = lambda: list(base()) + extra
            merged = {offset: ([value] if isinstance(value, dict) else list(value)) for offset, value in self.base_survivors.items()}
            for offset, entries in row.get("survivors", {}).items():
                merged.setdefault(int(offset, 16), []).extend(entries)
            self.survivors = merged
            limits = argument_limits(row)
            self.domain_limits.update(limits)
            self.own_limits += tuple(limits)
            fields = dict(fields, arg_domains=row.get("arg_domains", {}))
        # {argument index: ("z" or "s", bits)}: an argument whose documented domain is its low bits (arg_basis)
        self.arg_domains = {int(position): tuple(domain) for position, domain in fields.get("arg_domains", {}).items()}
        # {argument index: (low, high)}: an argument range beyond which retail reads layout-dependent data (round 12)
        self.arg_ranges = {int(position): (row[0], row[1]) for position, row in fields.get("arg_ranges", {}).items()}
        self.return_domains = {**getattr(module, "RETURN_DOMAINS", {}), **fields.get("return_domains", {})}
        for callee, (key, allowed) in self.return_domains.items():
            if key not in self.domain_limits:
                raise ValueError(f"{name}: return domain of {callee} names the unknown limit {key!r}")
        self.declarations = fields.get("declarations", getattr(module, "DECLARATIONS", ""))
        self.notes = fields.get("notes", "")
        self.smoke = fields.get("smoke")
        self.c3_names = fields.get("c3_names", {})     # C3 name of a static -> its S3 section alias (c3trial.py)
        self.builtins = frozenset(fields.get("builtins", getattr(module, "BUILTINS", ())))   # callees the stub performs
        self.family_file = module.__file__
        self.held = bool(fields.get("held"))            # see HELD below; never set on a TARGETS entry
        for offset, entry in self.exempt.items():
            if not (isinstance(entry, tuple) and len(entry) == 2 and len(entry[1].strip()) >= 20):
                raise ValueError(f"{name}: exempt[{offset:#x}] needs (outcome, written reason)")

    @property
    def section(self):
        return self.body["section"]

    @property
    def offset(self):
        return self.body["offset"]

    def limits_for(self, callees):
        """The domain limits that apply to a body reaching these callees, plus the target's own."""
        keys = {key for callee, (key, _) in self.return_domains.items() if callee in callees}
        keys |= {entry["limit"] for value in self.survivors.values() for entry in ([value] if isinstance(value, dict) else value)
                 if "limit" in entry}
        keys |= set(self.own_limits)
        return {key: self.domain_limits[key] for key in sorted(keys)}

    def arity(self):
        text, depth, count = self.params.strip(), 0, 1
        if text in ("", "void"):
            return 0
        for char in text:                       # commas inside a function-pointer parameter do not separate parameters
            depth += char == "("
            depth -= char == ")"
            count += char == "," and depth == 0
        return count


def _load():
    out, held = {}, {}
    for family in FAMILIES:
        module = importlib.import_module(f".families.{family}", __package__)
        for name, fields in module.TARGETS.items():
            if name in out:
                raise ValueError(f"{name} is specified in two families")
            out[name] = Target(name, family, module, fields)
        for name, fields in getattr(module, "HELD_TARGETS", {}).items():
            if name in out or name in held:
                raise ValueError(f"{name} is specified twice (a held fixture is never also a ready target)")
            held[name] = Target(name, family, module, dict(fields, held=True))
    clash = sorted(set(out) & set(held))
    if clash:
        raise ValueError(f"held and ready at once: {clash}")
    return out, held


# TARGETS: fixtures that pass (or are expected to pass) the full preflight.  HELD: fixtures whose only stored
# problem is retail mutation survivors without a class (families/phy_auto.py, status "unclassified-survivors").
# Nothing that iterates TARGETS sees a held fixture; it is graded only on the explicit opt-in (verify.py --held).
TARGETS, HELD = _load()


def lookup(name, held=False):
    """The spec of `name`: a ready target, or with held=True a held one.  Fails closed: a held fixture without the
    opt-in, and the opt-in on a ready fixture, are refused (KeyError)."""
    if held:
        if name in HELD:
            return HELD[name]
        if name in TARGETS:
            raise KeyError(f"{name}: its fixture is ready, not held; grade it without --held")
        raise KeyError(f"{name}: no held fixture of that name")
    if name in TARGETS:
        return TARGETS[name]
    if name in HELD:
        raise KeyError(f"{name}: its fixture is held by unclassified mutation survivors; it is graded only with --held, "
                       f"and such a grade is labelled fixture-held, never strong")
    raise KeyError(f"{name}: no target of that name")
