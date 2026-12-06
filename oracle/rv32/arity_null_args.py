# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""NULL pointer arguments for generic cases outside libmesh (arity-crossarchive-01).

The sibling of mesh_null_args.py (libmesh-arity-01), for the catalog prototypes corrected
against retail in the other archives. Retyping a parameter from an integer to a pointer gives it
a buffer in every generic case, so it loses the zero that some cases used to pass, and with it
one outcome of retail's own NULL check. A body's registry lists the pointer parameters that retail
tests against zero (a beqz/bnez on the entry register or a mv/addi copy of it:
extern_arity_audit --catalog-retail's "nullchecks"). Retail checks them, so NULL is a handled
input there. Leave out a parameter that retail checks on one path but stores through unchecked on
another (it faults retail when NULL), and say why in the registry module.

Opt-in per body: a family's case code calls apply()/fill(), and a body not listed in any registry
is left exactly as before, so its case stream does not change (prove it with stream_hashes.py).

Registries are one module per lane, so that parallel lanes never edit the same file:
REGISTRIES names them, and a missing module is simply skipped. Each module may define
  NULL_ARGS          {body: (parameter index, ...)}
  NULL_CASES_BY_BODY {body: ((case, case), ...)}  overrides NULL_CASES for that body
  PTR_FILL           frozenset of bodies whose argument buffers 0..3 get the pointer fill
A body listed in two registries is an error.
"""
import importlib

# The j-th listed parameter of a body is NULL in the two generic cases NULL_CASES[j] (one NULL per
# case), as in mesh_null_args.py.
NULL_CASES = ((0, 3), (4, 7), (8, 11), (1, 10))
REGISTRIES = ("arity_null_wifi", "arity_null_phy", "arity_null_btdm", "arity_null_bttyped")


def _load(modules=REGISTRIES):
    null_args, cases_by_body, ptr_fill, owner = {}, {}, set(), {}
    for module_name in modules:
        try:
            module = importlib.import_module(module_name)
        except ModuleNotFoundError as exc:
            if exc.name != module_name:
                raise
            continue
        names = (set(getattr(module, "NULL_ARGS", {})) | set(getattr(module, "NULL_CASES_BY_BODY", {}))
                 | set(getattr(module, "PTR_FILL", ())))
        for name in names:
            if name in owner:
                raise ValueError(f"{name} is listed in {owner[name]} and {module_name}")
            owner[name] = module_name
        null_args.update(getattr(module, "NULL_ARGS", {}))
        cases_by_body.update(getattr(module, "NULL_CASES_BY_BODY", {}))
        ptr_fill |= set(getattr(module, "PTR_FILL", ()))
    return null_args, cases_by_body, frozenset(ptr_fill)


NULL_ARGS, NULL_CASES_BY_BODY, PTR_FILL = _load()


def listed(name):
    return name in NULL_ARGS or name in PTR_FILL


def apply(name, idx_c, raw_list):
    """Set the NULL arguments of generic case IDX_C of NAME in RAW_LIST (in place)."""
    pairs = NULL_CASES_BY_BODY.get(name, NULL_CASES)
    for j, pos in enumerate(NULL_ARGS.get(name, ())):
        if idx_c in pairs[j % len(pairs)] and pos < len(raw_list):
            raw_list[pos] = 0


def fill(name, bi2, ba, bufs):
    """Argument buffer BI2 of NAME's generic case: BA, or for a PTR_FILL body a buffer whose first
    128 bytes hold words pointing at bufs[5] (so a struct's pointer fields point into the arena)."""
    if name not in PTR_FILL or bi2 > 3:
        return ba
    from struct import pack
    ba = bytearray(max(len(ba), 0x160))
    for k in range(0, 128, 4):
        ba[k:k + 4] = pack("<I", bufs[5])
    return ba
