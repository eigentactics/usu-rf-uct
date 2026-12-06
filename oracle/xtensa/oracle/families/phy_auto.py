# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libphy.a bodies whose fixtures were prepared automatically (phy_prepare.py): declaration, callee
kinds, searched cases and mechanically argued survivors, all derived from the pinned code and kept
in families/searched/libphy/<name>.json.  Only bodies whose preflight passes are targets here.
Layout as families/phy_demo.py: phy_param and the g_phyFuns pointer and table at fixed arena offsets.
"""
import json

from . import argument_limits, decode_case
from . import phy_smoke
from .. import layout, rom

ARCHIVE = "libphy.a"
DATA_AT = {"phy_param": 0x2000, "g_phyFuns": 0x2400}
DATA_SIZES = {"phy_param": 0x400, "g_phyFuns": 16}
TABLES = {"g_phyFuns": dict(slots=0x200, prefix="phyfun_slot", at=0x2800)}
SEARCHED = layout.HERE / "families" / "searched" / "libphy"


BUILTINS = ("memcpy", "memmove", "memset")
CONTRACT = "Any register arguments and state for which the retail body runs to its return (searched cases)."
CALLEES, RETURN_DOMAINS, DOMAIN_LIMITS, BLOCKED = {}, {}, {}, {}


def fill():
    """Callee argument kinds and result domains, derived from the callees' own code (rom.py)."""
    if not CALLEES:
        kinds, blocked, domains, limits = rom.kinds_and_domains(ARCHIVE)
        CALLEES.update(kinds)
        BLOCKED.update(blocked)
        RETURN_DOMAINS.update(domains)
        DOMAIN_LIMITS.update(limits)


def _target(row):
    cases = [decode_case(case) for case in row["cases"]]
    for case in cases:                      # JSON has lists where a case has tuples
        case["args"] = tuple(tuple(a) if isinstance(a, list) else a for a in case.get("args", ()))
        if "stack" in case:                 # a stack word may be a pointer too (phy_prepare.POINTER_ARGS)
            case["stack"] = tuple(tuple(a) if isinstance(a, list) else a for a in case["stack"])
        for address, model in list(case.get("reads", {}).items()):
            if isinstance(model, list) and model and isinstance(model[0], str):
                case["reads"][address] = tuple(model)
        for callee, entries in case.get("calls", {}).items():
            case["calls"][callee] = [tuple(entry) for entry in entries]
    survivors = {int(offset, 16): entries for offset, entries in row.get("survivors", {}).items()}
    spec = row["spec"]
    generic = spec["proto_source"].startswith("generic")
    remarks = "".join(f"\n/* {rom.NOTES[callee]} */" for callee in row.get("stats", {}).get("callees", ()) if callee in rom.NOTES)
    remarks += "".join(f"\n/* argument {position}: {basis} */" for position, basis in sorted(spec.get("arg_basis", {}).items()))
    if spec.get("proto_mismatch"):        # issue 3 (s3-oracle-fix): the prototype above is the S3 arity, not that declaration
        remarks += f"\n/* PROTOTYPE: {spec['proto_mismatch']}; the prototype above follows the S3 code */"
    remarks += "".join(f"\n/* pointer argument {key}: {text} */"          # issue 1: what a frame pointer to a callee compares
                       for key, text in sorted(row.get("stats", {}).get("pointer_extents", {}).items()))
    return dict(member=spec["member"], ret=spec["ret"], params=spec["params"], cases=lambda: cases, survivors=survivors,
                smoke=phy_smoke.SMOKE.get(row["function"]),
                callees=spec.get("callees", {}), contract=CONTRACT, result_evidence=spec.get("ret_evidence"),
                arg_domains=spec.get("arg_domains", {}), arg_ranges=spec.get("arg_ranges", {}), domain_limits=argument_limits(spec),
                declarations=f"/* result: {spec['ret_basis']} */" + remarks,     # blind: never name the declaration's source file (a C3 path)
                notes=f"Prepared by phy_prepare.py. Declaration: {spec['proto_source']}"
                      + (" (GENERIC)" if generic else "") + f". Result: {spec['ret_basis']}.")


MUTANTS = phy_smoke.mutants()       # with any retired mutant whose argument domain no longer holds
TARGETS, HELD_TARGETS, STALE, STALE_HELD = {}, {}, [], []
HELD_STATUS = "unclassified-survivors"
if SEARCHED.is_dir() and any(SEARCHED.glob("*.json")):
    fill()
if SEARCHED.is_dir():
    import hashlib
    from .. import catalog
    _now = hashlib.sha256(catalog.PINS.read_bytes() + catalog.CATALOG.read_bytes()).hexdigest()
    for _path in sorted(SEARCHED.glob("*.json")):
        _row = json.loads(_path.read_text())
        if _row.get("status") not in ("ready", HELD_STATUS):
            continue
        if _row["spec"].get("evidence_catalog") != _now:
            # the caller scan behind the result decision was made over other archives: reopen it
            (STALE if _row["status"] == "ready" else STALE_HELD).append(_row["function"])
            continue
        (TARGETS if _row["status"] == "ready" else HELD_TARGETS)[_row["function"]] = _target(_row)
