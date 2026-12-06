# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'scan_beacon', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    # scan_parse_beacon and its insertion clones: named profiles in scan_beacon_cases.py,
    # then any searched cases stored in scan_beacon_cases/<name>.json (case_search.py).
    import scan_beacon_cases
    base = list(scan_beacon_cases.cases(name, arena, nvs, ic, case))
    yield from base
    if not base_only:
        yield from searched_cases("scan_beacon_cases", name, base)
    return
    return FALLTHROUGH
