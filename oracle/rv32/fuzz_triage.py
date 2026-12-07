#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""How fuzz_rust.py files a fault that both retail and the Rust port take (no dependencies).

  matched-fault  retail faulted within NEAR of the arena: a frame or record overrun candidate.
  matched-wild   retail faulted at a wild address within one page of a region the fixture maps
                 (arena, code, stack): typically a garbage pointer into fixture state.
  matched-null   retail faulted in the null page (below PAGE): a null pointer plus a small offset,
                 reported separately (coordinator, 2026-12-06).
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
    if fault is not None and fault < page:
        return "matched-null"
    if fault is not None and not any(low - page <= fault < high + page for low, high in regions):
        return "needs-triage"
    return "matched-wild"


# Typed fixture fields: arena words that stand for a callee's return value, with the values that
# callee can return. The fuzzer writes only these values there (never arbitrary bytes), so a
# mutation cannot hand a body a result its real callee never produces.
#
# ieee80211_gettid (graded C reconstruction, rate_helpers/ieee80211_gettid.c) returns, as a u8:
# 17 for a management frame, 16 for a non-QoS frame, else the QoS control's TID (0..15). The four
# cipher decap bodies call it on the received frame, and their wave5/wave6 fixtures stub it with the
# word at arena +0x864 (every seed case holds 0..15 there). Other targets of those families use
# +0x864 for unrelated data (wep_decap, two ieee80211_ccmp_decrypt cases), so the field is typed
# per target, not per family.
GETTID_VALUES = tuple(range(18))
TYPED_FIELDS = {name: {0x864: GETTID_VALUES} for name in ("ccmp_decap", "gcmp_decap", "sms4_decap", "tkip_decap")}


def typed_fields(target):
    """{arena offset of a 32-bit word: allowed values} for a fuzz target."""
    return TYPED_FIELDS.get(target, {})
