# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Integer a1 and a3 of the wave50/wave51 generic libmesh cases (libmesh-ints-01).

Until 2026-11-30 the generic loops of case_families/wave50.py and wave51.py passed
`v1 & 3` and `v3 & 3` from their twelve-row case tables, and every v1/v3 value there is a
multiple of 4 (0, 16, 32, 8, 20, 64, 12, 24, 100, 4, 48, 0). So a body whose catalog
prototype gives a1 or a3 an integer type saw that argument as 0 in every generic case
(and in every mesh_state_cases repeat of them): counts, lengths, flags and enums never
varied, and a path behind `count != 0` (mesh_add_option's record loop) was reachable only
through leftover registers.

These columns replace them, for integer parameters only: pointer parameters and the
per-body overrides that follow in each loop are untouched. The values follow a2's
pattern (0..3) and add a few lengths and boundary values: 0 (kept in rows 0, 4, 8 and 11
for a1, rows 0, 3, 6, 8 and 11 for a3, and both in rows 0, 8 and 11, so those cases keep
their old arguments), 1..3 (bools, small enums, counts), 6 (a MAC length), 16 and 64
(lengths), and 255 (u8 maximum: a length or count one past what a field or buffer
accepts). Rows pair different a1 and a3 values so bodies that read both see them vary
independently."""

A1 = (0, 1, 2, 3, 0, 6, 1, 16, 0, 255, 2, 0)
A3 = (0, 2, 1, 0, 3, 64, 0, 1, 0, 255, 2, 0)

# Bodies whose catalog prototype retail contradicts (libmesh-arity-01 deferred.json): a
# register the catalog calls an integer is a pointer there, so these keep main's
# zero until their retail prototypes are applied.
DEFERRED = frozenset({"esp_mesh_monitor_parent_ie", "mesh_find_root_competitor"})


def a1_a3(name, idx):
    """Integer a1 and a3 of generic case `idx` for body `name`."""
    if name in DEFERRED:
        return 0, 0
    return A1[idx], A3[idx]

# Bodies that call ieee80211_add_ie_esp_mesh_head(frm, ...) with their own a0 and store
# through its result, and reach the call only once a1 is nonzero. Retail returns frm + 7
# there; the generic cases give them that return (case_families/wave51.py).
# Value: the argument that holds frm.
HEAD_CALLERS = {"ieee80211_add_mesh_duty_signaling": 0, "ieee80211_add_mesh_ext_assoc_ie": 0,
                "ieee80211_add_mesh_ps_ie": 1}
