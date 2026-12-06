# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave46', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave46_callbacks as w46
    nargs = 0 if params == "void" else len(params.split(","))
    phy_p = arena + 0x2000
    phyfuns_ptr = arena + 0x2400
    phyfuns_tbl = arena + 0x2800
    pwr_arr = arena + 0x2500
    bufs = [arena + 0x3000 + i * 0x200 for i in range(4)]
    tbl_writes = [(phyfuns_ptr, pack("<I", phyfuns_tbl))] + [
        (phyfuns_tbl + i * 4, pack("<I", w46.ADDR_MAP[f"phyfun_slot_{i * 4}"])) for i in range(128)
    ]
    for idx_c, (v0, v1, v2, v3, mmio_seed, p_fill, ret_v) in enumerate((
        (0, 0, 0, 0, 0x00000000, 0x00, 0),
        (1, 1, 1, 1, 0xffffffff, 0xff, 1),
        (2, 3, 4, 5, 0x12345678, 0x55, 2),
        (0, 1, 0, 0, 0xa5a5a5a5, 0xaa, 0),
        (3, 0, 1, 2, 0x0000ffff, 0x01, 3),
        (7, 2, 0, 1, 0xffff0000, 0x02, 0),
        (15, 7, 3, 1, 0x55555555, 0x04, 1),
        (0xff, 0x10, 0x20, 0x30, 0x0f0f0f0f, 0x08, 0),
        (0xfffffffe, 0, 1, 0, 0x80000001, 0x10, 0xffffffff),
        (10, 20, 30, 40, 0x01020304, 0x20, 4),
        (4, 5, 6, 7, 0xdeadbeef, 0x33, 5),
        (8, 9, 10, 11, 0x00ff00ff, 0x77, 6),
    )):
        raw_list = [v0, v1, v2, v3, idx_c & 3, (idx_c + 1) & 3, (idx_c & 1), (idx_c >> 1) & 1, idx_c & 0xf, (idx_c + 3) & 0xf]
        if name in ("bt_bb_get_tx_pwr_table", "bt_bb_tx_pwr_table_get"):
            raw_list[0] = bufs[0]
        raw_args = tuple(raw_list[:nargs])
        phy_b = bytes([p_fill]) * 844 if idx_c < 6 else bytes(((i * 37 + idx_c * 53 + p_fill) & 0xff) for i in range(844))
        pwr_b = pack("<IIII", v0, v1, v2, v3)
        ret_writes = [(w46.RET_MAP[cb], pack("<I", ret_v)) for cb in w46.CALLBACKS if cb != "phy_printf"]
        yield case(raw_args, [
            *tbl_writes,
            (arena + 0x890, pack("<I", mmio_seed)),
            (phy_p, phy_b),
            (pwr_arr, pwr_b),
            (bufs[0], bytes([p_fill]) * 0x100),
            *ret_writes,
        ])
    return
    return FALLTHROUGH
