# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'ht', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    if name == "ieee80211_ampdu_enable":
        for ptr, tid in product((0, arena + 0x1000), (0, 1, 5, 6, 7, 15, 0xffffffff)):
            yield case((ptr, tid), [])
        return
    if name == "addba_get_rap_from_private":
        priv = arena + 0x1000
        out = arena + 0x2000
        target = arena + 0x2800
        other = arena + 0x2900
        # NULL priv and NULL target cases
        yield case((0, target, out), [(out, pack("<I", 0xdeadbeef))])
        yield case((priv, 0, out), [(out, pack("<I", 0xdeadbeef))])
        # All 8 slots NULL
        yield case((priv, target, out), [(priv + 616, b"\x00" * 32), (out, pack("<I", 0xdeadbeef))])
        # Non-matching entries in all 8 slots
        writes = [(out, pack("<I", 0xdeadbeef))]
        for i in range(8):
            node = arena + 0x2200 + i * 64
            writes.append((priv + 616 + 4 * i, pack("<I", node)))
            writes.append((node + 28, pack("<I", other + i)))
        yield case((priv, target, out), writes)
        # Match at slots 0, 3, 7 with mixed NULL and non-matching predecessors
        for hit in (0, 3, 7):
            writes = [(out, pack("<I", 0xdeadbeef)), (priv + 616, b"\x00" * 32)]
            for i in range(8):
                if i == hit:
                    node = arena + 0x2200 + i * 64
                    writes.append((priv + 616 + 4 * i, pack("<I", node)))
                    writes.append((node + 28, pack("<I", target)))
                elif i % 2 == 1:
                    node = arena + 0x2200 + i * 64
                    writes.append((priv + 616 + 4 * i, pack("<I", node)))
                    writes.append((node + 28, pack("<I", other)))
            yield case((priv, target, out), writes)
        return
    return FALLTHROUGH
