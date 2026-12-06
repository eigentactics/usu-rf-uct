# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'scan_timing', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    scan, timing, args_address = arena + 0x1800, arena + 0x3100, arena + 0x2400
    fixed_writes = [(arena + 0x824, pack("<I", scan)), (timing, pack("<III", 3, 120, 360))]
    if name == "scan_set_current_scan_times":
        for (lo, hi, passive), dwell in product(
                product((0, 4, 401, 1500, 1501), (0, 120, 1500, 1501), (0, 1, 1500, 1501)),
                (0, 29, 30, 150, 151)):
            yield case((args_address, dwell), [*fixed_writes, (args_address, pack("<III", lo, hi, passive))])
    else:
        for duration in (0, 1, 119, 120, 4499, 4500, 4501, 0xffffffff):
            yield case(() if params == "void" else (duration,), [
                *fixed_writes, (arena + 0x3114, pack("<I", duration ^ 120))])
    return
    return FALLTHROUGH
