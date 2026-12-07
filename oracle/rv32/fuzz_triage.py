#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""How fuzz_rust.py files a fault that both retail and the Rust port take (no dependencies).

  matched-fault  retail faulted within NEAR of the arena: a frame or record overrun candidate.
  matched-wild   retail faulted at a wild address within one page of a region the fixture maps
                 (arena, code, stack): typically a garbage pointer into fixture state.
  needs-triage   retail faulted at a wild address farther than a page from every fixture region.
                 Such a fault is not assumed to be fixture noise: it may be a real defect both
                 bodies share (rule of 2026-12-06, after a shared fault far from the arena was
                 found filed as matched-wild).
"""

NEAR = 0x10000
PAGE = 0x1000


def matched_class(fault, regions, arena, arena_bytes, near=NEAR, page=PAGE):
    """Class of a matched fault at retail's fault address `fault` (None: not a memory fault)."""
    if fault is not None and arena - near <= fault < arena + arena_bytes + near:
        return "matched-fault"
    if fault is not None and not any(low - page <= fault < high + page for low, high in regions):
        return "needs-triage"
    return "matched-wild"
