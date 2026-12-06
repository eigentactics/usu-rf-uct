# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'regdomain', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    reg_tbl = arena + 0x3400
    reg_data = arena + 0x3500
    cc_buf = arena + 0x2c00
    if name == "ieee80211_regdomain_get_country_info":
        out = arena + 0x2d00
        max_ch = arena + 0x2d40
        table_bytes = b"US\x00JP\x01EU\x02#"
        # 10-byte regulatory_data records: [nrules, 0, s0, e0, flag0(u16), s1, e1, flag1(u16)]
        # Include a 5GHz rule (end=36) to cover chm_get_band_from_chan(end) != 1 branch!
        data_bytes = (
            pack("<BBBBHBBH", 2, 0, 1, 11, (20 << 3) | 2, 36, 48, (23 << 3) | 2) +
            pack("<BBBBHBBH", 2, 0, 1, 11, (17 << 3) | 1, 12, 14, (15 << 3) | 1) +
            pack("<BBBBHBBH", 1, 0, 1, 13, (20 << 3) | 2, 0, 0, 0)
        )
        for cc, init_first in product((b"US ", b"JP ", b"EU ", b"ZZ "), (0, 2)):
            yield case((cc_buf, out, max_ch), [
                (reg_tbl, table_bytes), (reg_data, data_bytes),
                (cc_buf, cc + b"\x00"),
                (out, bytes([0, 0, 0, init_first, 0, 0, 0, 0])),
                (max_ch, bytes([0xff])),
            ])
        return
    table_bytes = b"US\x00JP\x02DE\x05CN\x07#"
    for cc in (b"US", b"JP", b"DE", b"CN", b"ZZ", b"01", b"#X"):
        yield case((cc_buf,), [(reg_tbl, table_bytes), (cc_buf, cc + b"\x00")])
    return
    return FALLTHROUGH
