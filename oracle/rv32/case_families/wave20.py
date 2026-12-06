# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave20', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave20_callbacks as w20
    osi_tbl = arena + 0x2600
    menu_cfg = arena + 0x3740
    cfg_ptr = arena + 0x3f90
    cfg_arr = arena + 0x1800  # array of 52-byte cfg items (e.g. indices 0..10 fit easily)
    base_osi = [
        (arena + 0x840, pack("<I", osi_tbl)),
        (osi_tbl + 176, pack("<I", w20.cb_addr("osi_free_cb"))),
        (osi_tbl + 268, pack("<I", w20.cb_addr("osi_nvs_set_i8"))),
        (osi_tbl + 272, pack("<I", w20.cb_addr("osi_nvs_get_i8"))),
        (osi_tbl + 276, pack("<I", w20.cb_addr("osi_nvs_set_u8"))),
        (osi_tbl + 280, pack("<I", w20.cb_addr("osi_nvs_get_u8"))),
        (osi_tbl + 284, pack("<I", w20.cb_addr("osi_nvs_set_u16"))),
        (osi_tbl + 288, pack("<I", w20.cb_addr("osi_nvs_get_u16"))),
        (osi_tbl + 292, pack("<I", w20.cb_addr("osi_nvs_open"))),
        (osi_tbl + 296, pack("<I", w20.cb_addr("osi_nvs_close"))),
        (osi_tbl + 300, pack("<I", w20.cb_addr("osi_nvs_commit"))),
        (osi_tbl + 304, pack("<I", w20.cb_addr("osi_nvs_set_blob"))),
        (osi_tbl + 308, pack("<I", w20.cb_addr("osi_nvs_get_blob"))),
        (osi_tbl + 344, pack("<I", w20.cb_addr("osi_malloc_cb"))),
        (osi_tbl + 372, pack("<I", w20.cb_addr("osi_zalloc_cb"))),
    ]
    if name == "wifi_nvs_cfg_item_init":
        nm = arena + 0x1000
        dst = arena + 0x1100
        for idx, mn, mx in [(91, 0, 10), (90, 0, 10), (0, 5, 4), (3, -5, 100)]:
            yield case((nm, idx, 2, 4, mn, mx, 7, dst), [
                (nm, b"test_key_name\x00".ljust(32, b"\x00")),
                (cfg_ptr, pack("<I", cfg_arr if idx < 10 else arena + 0x100)),
            ])
        # max == min is accepted (kills `max < min` -> `max <= min`); signed min against a
        # zero-extended u16 max; 40-byte non-NUL name (exactly 32 copied); the target slot
        # and its neighbours prefilled so reserved_2a and the 52-byte stride are observed.
        long_nm = bytes(range(0x41, 0x41 + 40))
        for idx, typ, ln, mn, mx, dv in [
            (4, 6, 0x1234, 7, 7, 0x11223344),
            (5, 7, 0xfffe, -1, 0xffff, 0xdeadbeef),
            (6, 2, 2, 0x10000, 0xffff, 1),          # min > 65535 -> 258
            (7, 0, 1, -0x80000000, 0, 0x80000000),
            (8, 1, 1, 0, 0, 0),
            (9, 1, 1, 1, 0, 0),                     # min = max + 1 -> 258
        ]:
            yield case((nm, idx, typ, ln, mn, mx, dv, dst + idx), [
                (nm, long_nm),
                (cfg_ptr, pack("<I", cfg_arr)),
                (cfg_arr + (idx - 1) * 52, b"\xa5" * (3 * 52)),
            ])
        return
    if name in ("wifi_nvs_sta_restore", "wifi_nvs_ap_restore", "wifi_nvs_restore"):
        yield case((), [(w20.NVS_LOAD_RET, pack("<I", 0))])
        return
    if name == "ieee80211_nvs_set_default_ssid":
        mac = arena + 0x1000
        yield case((0,), [])
        for ssid_len in (0, 0xffffffff, 1, 10):
            yield case((mac,), [
                (mac, b"\xaa\xbb\xcc\x11\x22\x33"),
                (nvs + 872, pack("<I", ssid_len) + b"\xee" * 32),
            ])
        return
    if name == "wifi_nvs_commit":
        for mc36, ic533, nvs_p, hdl, ret in [
            (0, 0, nvs, 1, 0),
            (1, 1, nvs, 1, 0),
            (1, 0, 0, 1, 0),
            (1, 0, nvs, 0, 0),
            (1, 0, nvs, 0x55, 0),
            (1, 0, nvs, 0x55, 0x102),
        ]:
            yield case((), [
                *base_osi,
                (menu_cfg + 36, pack("<I", mc36)),
                (ic + 533, bytes([ic533])),
                (arena + 0x810, pack("<I", nvs_p)),
                (nvs + 1040, pack("<I", hdl)),
                (w20.NVS_OP_RET, pack("<I", ret)),
            ])
        return
    if name == "wifi_nvs_set":
        val_dst = arena + 0x1100
        src_buf = arena + 0x1200
        # id > 90 -> 258, id == 90 -> valid (use cfg_arr - 90*52? No, put cfg_arr at arena+0x1000 and test id=90 with base=arena+0x1000-90*52? Better: id=0..5, and id=90 with cfg_ptr = cfg_arr - 90*52!)
        yield case((91, 0, 1), [])
        # Test id=90 boundary (mutates 90 -> 89!)
        base90 = cfg_arr - 90 * 52
        yield case((90, 0x42, 0), [
            *base_osi, (menu_cfg + 36, pack("<I", 1)), (cfg_ptr, pack("<I", base90)),
            (cfg_arr, b"k90\x00".ljust(32, b"\x00") + pack("<BBHiHHII", 90, 0, 1, 0, 255, 0, 0, val_dst)),
        ])
        for typ, mc36, save, val, op_ret in [
            (0, 0, 1, 0xab, 0),          # u8, mc36=0 forces save=0
            (0, 1, 0, 0xab, 0),          # u8, save=0
            (0, 1, 1, 0xab, 0),          # u8, save=1 ok
            (0, 1, 1, 0xab, 0x105),      # u8, save=1 err
            (1, 1, 0, 0xfe, 0),          # i8, save=0
            (1, 1, 1, 0xfe, 0),          # i8, save=1 ok
            (2, 1, 0, 0x1234, 0),        # u16, save=0
            (2, 1, 1, 0x1234, 0),        # u16, save=1 ok
            (6, 1, 1, 0, 0),             # str, NULL val -> 258
            (6, 1, 0, src_buf, 0),       # str, save=0
            (6, 1, 1, src_buf, 0),       # str, save=1
            (7, 1, 1, 0, 0),             # blob, NULL val -> 258
            (7, 1, 0, src_buf, 0),       # blob, save=0
            (7, 1, 1, src_buf, 0),       # blob, save=1
            (3, 1, 1, 0, 0),             # invalid type in jump table (3..5)
            (8, 1, 1, 0, 0),             # invalid type > 7
        ]:
            yield case((2, val, save), [
                *base_osi,
                (menu_cfg + 36, pack("<I", mc36)),
                (cfg_ptr, pack("<I", cfg_arr)),
                (cfg_arr + 2 * 52, b"key2\x00".ljust(32, b"\x00") + pack("<BBHiHHII", 2, typ, 8, 0, 255, 0, 0, val_dst)),
                (val_dst, b"\xee" * 16),
                (src_buf, b"hello_world_123\x00"),
                (nvs + 1040, pack("<I", 0x77)),
                (w20.NVS_OP_RET, pack("<I", op_ret)),
            ])
        # Round-4 additions. The item's own index byte (0x55) differs from the
        # argument so the default-type and fail logs show which one they print;
        # values carry high bits so a mutant that skips the narrowing store, or
        # passes `value` instead of the stored byte, changes the callback args.
        def nvs_set_item(typ, length, dst, idx_byte=0x55):
            return (cfg_arr + 2 * 52, b"key2\x00".ljust(32, b"\x00")
                    + pack("<BBHiHHII", idx_byte, typ, length, 0, 255, 0, 0, dst))
        for typ, mc36, save, val, op_ret, src in [
            (0, 1, 1, 0x1ab, 0, None),       # u8, high bits in value
            (0, 1, 1, 0x1ab, 0xffffffff, None),  # u8, negative rc
            (1, 1, 1, 0x17f, 0x1101, None),  # i8, positive byte, high bits, rc fail
            (1, 1, 1, 0x80, 0, None),        # i8, most negative byte
            (2, 1, 1, 0x5abcd, 0x1102, None),  # u16, high bits, rc fail
            (2, 1, 1, 0xffff, 0, None),      # u16, all ones
            (6, 1, 1, src_buf, 0x1103, b"abc\x00XYZWVUTS\x00"),  # str short, rc fail
            (7, 1, 1, src_buf, 0x1104, b"ab\x00cdefghij\x00"),   # blob with NUL, rc fail
            (6, 1, 0, src_buf, 0, b"abc\x00XYZWVUTS\x00"),   # str short, save=0
            (7, 1, 0, src_buf, 0, b"ab\x00cdefghij\x00"),    # blob with NUL, save=0
            (0, 2, 1, 0x33, 0, None),        # nvs_enable = 2 still enables
            (0, 1, 2, 0x33, 0, None),        # persist = 2 still saves
            (7, 1, 0xff, src_buf, 0, None),  # persist = 0xff, blob saves
            (1, 0x100, 1, 0x33, 0, None),    # nvs_enable = 0x100
            (6, 0, 1, src_buf, 0, b"abc\x00XYZWVUTS\x00"),   # str, nvs disabled
            (7, 0, 1, src_buf, 0, b"ab\x00cdefghij\x00"),    # blob, nvs disabled
            (2, 0, 1, 0x4321, 0, None),      # u16, nvs disabled
            (5, 1, 1, 0, 0, None),           # invalid type 5 (jump-table top)
            (0xff, 1, 1, 0, 0, None),        # invalid type 0xff
        ]:
            yield case((2, val, save), [
                *base_osi,
                (menu_cfg + 36, pack("<I", mc36)),
                (cfg_ptr, pack("<I", cfg_arr)),
                nvs_set_item(typ, 8, val_dst),
                (val_dst - 4, b"\xdd" * 4),
                (val_dst, b"\xee" * 16),
                (src_buf, src or b"hello_world_123\x00"),
                (nvs + 1040, pack("<I", 0x77)),
                (w20.NVS_OP_RET, pack("<I", op_ret)),
            ])
        # Lengths: 0 (str writes dest[-1]), 1, and a 16-bit length above 255.
        big_dst = arena + 0x2800
        big_src = arena + 0x2c00
        for typ, length, save in [(6, 0, 1), (7, 0, 1), (6, 1, 1), (7, 1, 1),
                                  (6, 0x10c, 1), (7, 0x10c, 1), (6, 0x10c, 0)]:
            yield case((2, big_src, save), [
                *base_osi,
                (menu_cfg + 36, pack("<I", 1)),
                (cfg_ptr, pack("<I", cfg_arr)),
                nvs_set_item(typ, length, big_dst),
                (big_dst - 4, b"\xdd" * 4),
                (big_dst, b"\xee" * 0x120),
                (big_src, bytes(((i * 7 + 1) & 0xff) or 0x5a for i in range(0x120))),
                (nvs + 1040, pack("<I", 0x77)),
                (w20.NVS_OP_RET, pack("<I", 0)),
            ])
        return
    if name == "ieee80211_adjust_2nd_chan":
        for snd_mode, nvs1020, ic533 in [
            (0, 1, 0), (1, 1, 1), (0, 2, 0), (2, 2, 1), (3, 0, 0),
        ]:
            yield case((), [
                (nvs + 1011, bytes([6])), (nvs + 1020, bytes([nvs1020])),
                (ic + 533, bytes([ic533])),
                (w20.CHM_SND_RET, pack("<I", snd_mode)),
                (w20.NVS_SET_RET, pack("<I", 0)),
            ])
        return
    if name == "wifi_nvs_compare_cfg_diff":
        val_buf = arena + 0x1100
        tmp_buf = arena + 0x1200
        yield case((1, val_buf), [(ic + 533, bytes([1]))])  # ic[533] != 0 -> 0
        for typ, op_ret, get_val, in_val, zret in [
            # u8 (type 0): op_ret!=0, <min, >max, in-range equal, in-range diff
            (0, 1, 50, pack("<I", 42), 0),
            (0, 0, 5, pack("<I", 42), 0),
            (0, 0, 200, pack("<I", 42), 0),
            (0, 0, 50, pack("<I", 50), 0),
            (0, 0, 50, pack("<I", 51), 0),
            # i8 (type 1): op_ret!=0, <min, >max, in-range equal, in-range diff
            (1, 1, 50, pack("<I", 42), 0),
            (1, 0, 5, pack("<I", 42), 0),
            (1, 0, 120, pack("<I", 42), 0),
            (1, 0, 50, pack("<I", 50), 0),
            (1, 0, 50, pack("<I", 51), 0),
            # u16 (type 2): op_ret!=0, <min, >max, in-range equal, in-range diff
            (2, 1, 50, pack("<I", 42), 0),
            (2, 0, 5, pack("<I", 42), 0),
            (2, 0, 200, pack("<I", 42), 0),
            (2, 0, 50, pack("<I", 50), 0),
            (2, 0, 50, pack("<I", 51), 0),
            # type 3..5 -> returns 1
            (4, 0, 0, pack("<I", 0), 0),
            # blob/str (type 6, 7): zalloc NULL, op_ret!=0 (memcpy default), op_ret==0 match, op_ret==0 diff
            (6, 0, 0, pack("<I", 0), 0),
            (6, 1, 0, pack("<I", 42), tmp_buf),
            (7, 0, 0x12345678, pack("<I", 0x12345678), tmp_buf),
            (7, 0, 0x12345678, pack("<I", 0x99999999), tmp_buf),
        ]:
            yield case((1, val_buf), [
                *base_osi,
                (ic + 533, bytes([0])),
                (cfg_ptr, pack("<I", cfg_arr)),
                (cfg_arr + 52, b"k1\x00".ljust(32, b"\x00") + pack("<BBHiHII", 1, typ, 4, 10, 100, 42, 0)),
                (val_buf, in_val),
                (tmp_buf, b"\x00" * 16),
                (nvs + 1040, pack("<I", 0x88)),
                (w20.NVS_OP_RET, pack("<I", op_ret)),
                (w20.NVS_GET_VAL, pack("<I", get_val)),
                (w20.ZALLOC_RET, pack("<I", zret)),
            ])
        # Scalar range checks with the struct laid out as wifi_nvs_cfg_item
        # (default at +0x2c; the cases above pack it at +0x2a, so their default
        # reads as 0). Entry 0 is zeroed so an item-relative offset taken with
        # the wrong sign reads 0, not arena fill. The value passed usually equals
        # the default (42), so falling back to the default returns 0 and keeping
        # the stored value returns 1; boundaries sit at min-1/min/max/max+1.
        dflt = 0x7700002a  # high bytes catch a missing truncation
        for typ, mn, mx, op_ret, get_val, in_val in [
            *[(t, 10, 100, *c) for t in (0, 1, 2) for c in [
                (1, 50, 42), (1, 50, 50),        # get fails -> default, not the written value
                (0, 9, 42), (0, 10, 42), (0, 10, 10),
                (0, 100, 42), (0, 100, 100), (0, 101, 42),
                (0, 50, 50), (0, 50, 42),
            ]],
            (1, -5, 100, 0, 0xfa, 42), (1, -5, 100, 0, 0xfb, 0xfb),   # i8 signed min
            (1, -5, 100, 0, 0xfb, 42),
            (0, 0, 300, 0, 0xff, 0xff),                               # u8 max above 255
            (2, 0, 0xffff, 0, 0xfffe, 0xfffe), (2, 0x1000, 0xffff, 0, 0x0fff, 42),
        ]:
            yield case((1, val_buf), [
                *base_osi,
                (ic + 533, bytes([0])),
                (cfg_ptr, pack("<I", cfg_arr)),
                (cfg_arr, b"\x00" * 52),
                (cfg_arr + 52, b"k1\x00".ljust(32, b"\x00") + pack("<BBHiHHII", 1, typ, 4, mn, mx, 0, dflt, 0)),
                (val_buf, pack("<I", in_val)),
                (nvs + 1040, pack("<I", 0x88)),
                (w20.NVS_OP_RET, pack("<I", op_ret)),
                (w20.NVS_GET_VAL, pack("<I", get_val)),
            ])
        # Read succeeds without storing (w20.NVS_GET_SKIP; see wave20_callbacks
        # for why that is in the ABI domain). Retail zeroes each scalar output
        # before the call, so the compared value is 0: in range when min <= 0
        # (value 0 -> same, 1 -> different) and the default when min > 0. This
        # observes the `stored = 0` initializers. NVS_GET_VAL is 0x33, so a stub
        # that stored anyway would change the results. The blob cases leave the
        # zalloc buffer as prefilled and compare it with the value.
        for typ, mn, in_val in [
            *[(t, m, v) for t in (0, 1, 2) for m, v in ((0, 0), (0, 1), (1, 42), (1, 0))],
            (1, -5, 0), (1, -5, 0xff),
        ]:
            yield case((1, val_buf), [
                *base_osi,
                (ic + 533, bytes([0])),
                (cfg_ptr, pack("<I", cfg_arr)),
                (cfg_arr, b"\x00" * 52),
                (cfg_arr + 52, b"k1\x00".ljust(32, b"\x00") + pack("<BBHiHHII", 1, typ, 4, mn, 100, 0, dflt, 0)),
                (val_buf, pack("<I", in_val)),
                (nvs + 1040, pack("<I", 0x88)),
                (w20.NVS_OP_RET, pack("<I", 0)),
                (w20.NVS_GET_VAL, pack("<I", 0x33)),
                (w20.NVS_GET_SKIP, pack("<I", w20.NVS_GET_SKIP_MAGIC)),
            ])
        for typ, prefill in ((7, 0x12345678), (6, 0x99999999)):
            yield case((1, val_buf), [
                *base_osi,
                (ic + 533, bytes([0])),
                (cfg_ptr, pack("<I", cfg_arr)),
                (cfg_arr + 52, b"k1\x00".ljust(32, b"\x00") + pack("<BBHiHII", 1, typ, 4, 10, 100, 42, 0)),
                (val_buf, pack("<I", 0x12345678)),
                (tmp_buf, pack("<I", prefill) + b"\x00" * 12),
                (nvs + 1040, pack("<I", 0x88)),
                (w20.NVS_OP_RET, pack("<I", 0)),
                (w20.NVS_GET_VAL, pack("<I", 0x12345678 ^ 0xffffffff)),
                (w20.ZALLOC_RET, pack("<I", tmp_buf)),
                (w20.NVS_GET_SKIP, pack("<I", w20.NVS_GET_SKIP_MAGIC)),
            ])
        return
    if name == "wifi_set_default_ssid":
        yield case((), [
            (ic + 523, b"\xab\xcd\xef"),
            (nvs + 872, b"\xee" * 40),
        ])
        return
    if name == "wifi_nvs_validate_ap_ssid":
        for ln in (0, 0xffffffff, 1, 10):
            yield case((), [(nvs + 872, pack("<I", ln))])
        return
    if name == "wifi_nvs_validate_ap_password":
        yield case((), [(nvs + 914, b"\xff" * 64)])
        yield case((), [(nvs + 914, b"\xff" * 63 + b"\x00")])
        return
    if name == "wifi_nvs_validate_sta_password":
        yield case((), [(nvs + 47, b"\xff" * 64 + b"\xaa")])
        yield case((), [(nvs + 47, b"\xff" * 63 + b"\x00\xaa")])
        return
    if name == "wifi_nvs_validate_sta_sae_identifier":
        yield case((), [(nvs + 1149, b"\xff" * 32)])
        yield case((), [(nvs + 1149, b"\xff" * 31 + b"\x00")])
        return
    if name == "wifi_nvs_validate_country":
        for schan, nchan, pol in [(0, 11, 0), (15, 11, 0), (1, 0, 0), (1, 15, 0), (1, 11, 2), (1, 11, 0), (14, 14, 1)]:
            yield case((), [(nvs + 1028, pack("<3sBBBHI", b"US ", schan, nchan, 20, 0, pol))])
        # Corrupt policy words with only one high byte set (each must force the
        # reset and be cleared bytewise), and a third country character that the
        # reset must overwrite.
        for cc, pol in [(b"US ", 0x100), (b"US ", 0x10000), (b"US ", 0x1000000),
                        (b"US ", 0x80000000), (b"USO", 2)]:
            yield case((), [(nvs + 1028, pack("<3sBBBHI", cc, 1, 11, 20, 0, pol))])
        return
    if name == "wifi_nvs_validate_ap_chan":
        for chk, ic533 in [(1, 0), (0, 0), (0, 1)]:
            yield case((), [
                (nvs + 1011, bytes([6])), (ic + 533, bytes([ic533])),
                (w20.REG_CHK_AP_RET, pack("<I", chk)),
                (w20.REG_AP_MIN_RET, pack("<I", 1)),
                (w20.NVS_SET_RET, pack("<I", 0)),
            ])
        return
    if name == "wifi_nvs_reset_current_ap_info":
        for idx, ic533, sret in [(0, 0, 0), (1, 1, 0), (0, 0, 0x102)]:
            yield case((), [
                (nvs + 159, bytes([idx])),
                (nvs + 160 + idx * 140, b"\xaa" * 140),
                (ic + 533, bytes([ic533])), (ic + 514, b"\x00"),
                (w20.NVS_SET_RET, pack("<I", sret)),
                (w20.NVS_COMMIT_RET, pack("<I", 0)),
            ])
        return
    if name == "wifi_nvs_deinit":
        for cfg_v, mc36, hdl in [(0, 1, 0x55), (cfg_arr, 0, 0x55), (cfg_arr, 1, 0), (cfg_arr, 1, 0x55)]:
            yield case((), [
                *base_osi,
                (cfg_ptr, pack("<I", cfg_v)),
                (menu_cfg + 36, pack("<I", mc36)),
                (nvs + 1040, pack("<I", hdl)),
            ])
        return
    if name == "wifi_nvs_init":
        for c_ret, mc36, o_ret, l_ret in [
            (1, 1, 0, 0),
            (0, 0, 0, 0),
            (0, 1, 0x105, 0),
            (0, 1, 0, 0),
            (0, 1, 0, 0x102),
        ]:
            yield case((), [
                *base_osi,
                (menu_cfg + 36, pack("<I", mc36)),
                (nvs + 1040, pack("<I", 0)),
                (w20.CFG_INIT_RET, pack("<I", c_ret)),
                (w20.NVS_OPEN_RET, pack("<I", o_ret)),
                (w20.NVS_LOAD_RET, pack("<I", l_ret)),
            ])
        return
    if name == "wifi_nvs_load":
        cfg_big = arena + 0x1000  # 91 * 52 = 4732B -> 0x1000..0x227c
        tmp_buf = arena + 0x2800  # 1024B -> 0x2800..0x2c00
        dst_base = arena + 0x2c40
        def mk_cfg_table(items_spec, bad_id_at=None):
            buf = bytearray(91 * 52)
            for i in range(91):
                typ, sz, mn, mx, dv, dst = items_spec.get(i, (3, 1, 0, 0, 0, dst_base))
                item_id = (i ^ 1) if i == bad_id_at else i
                buf[i*52:i*52+32] = f"k{i}".encode().ljust(32, b"\x00")
                buf[i*52+32:i*52+52] = pack("<BBHiHHII", item_id, typ, sz, mn, mx, 0, dv, dst)
            return bytes(buf)
        # 1) malloc returns NULL -> 257
        yield case((0,), [*base_osi, (w20.MALLOC_RET, pack("<I", 0))])
        # 2) id mismatch -> free & -1
        yield case((0,), [
            *base_osi, (w20.MALLOC_RET, pack("<I", tmp_buf)),
            (cfg_ptr, pack("<I", cfg_big)),
            (cfg_big, mk_cfg_table({}, bad_id_at=0)),
        ])
        # 3) All 4 active types (0=u8, 1=i8, 2=u16, 6=blob) across restore=0/1, mc36=0/1, op_ret=0/1, bounds (in-range, <min, >max), and post-loop 863/1012/1023
        spec_all = {
            0: (0, 1, 10, 100, 42, dst_base + 0),
            1: (1, 1, 10, 100, 43, dst_base + 4),
            2: (2, 2, 10, 100, 44, dst_base + 8),
            3: (6, 4, 0, 0, 0, dst_base + 16),
        }
        tbl_all = mk_cfg_table(spec_all)
        for restore, mc36, op_ret, get_val, b863, b1012, b1023 in [
            (0, 1, 0, 50, 11, 11, 3),     # all in range, 863=11->6, 1012=11->6, 1023=3(keep)
            (0, 1, 0, 5, 12, 1, 8),       # < min, 863=12->6, 1012=1->1023=0
            (0, 1, 0, 50, 5, 5, 8),       # 1012=5, 1023=8(keep via 0x1c0)
            (0, 1, 0, 120, 5, 5, 1),      # > max, 863=5(keep), 1012=5(keep), 1023=1->5
            (0, 1, 1, 50, 5, 5, 5),       # nvs_get returns error -> defaults
            (0, 0, 0, 50, 5, 5, 5),       # mc36=0, restore=0 -> defaults
            (1, 0, 0, 50, 5, 5, 5),       # mc36=0, restore=1 -> defaults
            (1, 1, 0, 50, 5, 5, 5),       # mc36=1, restore=1, set ok -> defaults
        ]:
            yield case((restore,), [
                *base_osi, (w20.MALLOC_RET, pack("<I", tmp_buf)),
                (cfg_ptr, pack("<I", cfg_big)), (cfg_big, tbl_all),
                (menu_cfg + 36, pack("<I", mc36)),
                (nvs + 863, bytes([b863])), (nvs + 1012, bytes([b1012])), (nvs + 1023, bytes([b1023])),
                (nvs + 1040, pack("<I", 0x99)),
                (w20.NVS_OP_RET, pack("<I", op_ret)),
                (w20.NVS_GET_VAL, pack("<I", get_val)),
            ])
        # 4) restore=1, mc36=1, set fails for each of u8(0), i8(1), u16(2), blob(6) individually
        for typ in (0, 1, 2, 6):
            tbl1 = mk_cfg_table({0: (typ, 4 if typ == 6 else 1, 0, 100, 42, dst_base)})
            yield case((1,), [
                *base_osi, (w20.MALLOC_RET, pack("<I", tmp_buf)),
                (cfg_ptr, pack("<I", cfg_big)), (cfg_big, tbl1),
                (menu_cfg + 36, pack("<I", 1)), (nvs + 1040, pack("<I", 0x99)),
                (w20.NVS_OP_RET, pack("<I", 0x105)),
            ])
        # 5) Bounds edges (value == min, == max, min-1, max+1) for u8/i8/u16, each paired with
        #    a post-loop authmode/cipher edge: 12 -> 6 for both minauth and ap_authmode, 13 kept,
        #    ap_authmode 2 is the first mode with a cipher, cipher 2/6/10 normalised to 5, 9 kept.
        for get_val, b863, b1012, b1023 in [
            (10, 12, 12, 9),
            (100, 13, 13, 10),
            (9, 5, 2, 2),
            (101, 5, 2, 6),
            (10, 5, 2, 9),
            (100, 5, 1, 9),
            (10, 5, 0, 7),
            (100, 5, 12, 2),
        ]:
            yield case((0,), [
                *base_osi, (w20.MALLOC_RET, pack("<I", tmp_buf)),
                (cfg_ptr, pack("<I", cfg_big)), (cfg_big, tbl_all),
                (menu_cfg + 36, pack("<I", 1)),
                (nvs + 863, bytes([b863])), (nvs + 1012, bytes([b1012])), (nvs + 1023, bytes([b1023])),
                (nvs + 1040, pack("<I", 0x99)),
                (w20.NVS_OP_RET, pack("<I", 0)),
                (w20.NVS_GET_VAL, pack("<I", get_val)),
            ])
        # 6) Signed i8 against a negative min and a wide u16 range: the stub stores the low
        #    byte/halfword, so 0xf6 reads back as -10 for i8 and 0xfff6 as 65526 for u16.
        tbl_signed = mk_cfg_table({
            0: (1, 1, -10, 100, 7, dst_base + 0),
            1: (2, 2, -10, 0xfff7, 8, dst_base + 4),
            2: (0, 1, -10, 250, 9, dst_base + 8),
        })
        for get_val in (0xfff6, 0xfff5, 0xfff8, 0x0):
            yield case((0,), [
                *base_osi, (w20.MALLOC_RET, pack("<I", tmp_buf)),
                (cfg_ptr, pack("<I", cfg_big)), (cfg_big, tbl_signed),
                (menu_cfg + 36, pack("<I", 1)),
                (nvs + 863, bytes([5])), (nvs + 1012, bytes([5])), (nvs + 1023, bytes([4])),
                (nvs + 1040, pack("<I", 0x99)),
                (w20.NVS_OP_RET, pack("<I", 0)),
                (w20.NVS_GET_VAL, pack("<I", get_val)),
            ])
        return
    if name == "wifi_nvs_cfg_init":
        net_tbl = arena + 0x2400
        # 1) Already initialized (g_wifi_nvs_cfg != NULL) -> returns 0
        yield case((), [*base_osi, (cfg_ptr, pack("<I", arena + 0x1000))])
        # 2) zalloc returns NULL -> returns 257
        yield case((), [*base_osi, (cfg_ptr, pack("<I", 0)), (w20.ZALLOC_RET, pack("<I", 0))])
        # 3) net80211_funcs[132] == 0 path (.L11): success, fail at call 1, fail at call 2
        for fail_at in (0, 1, 2):
            yield case((), [
                *base_osi, (cfg_ptr, pack("<I", 0)), (w20.ZALLOC_RET, pack("<I", arena + 0x1000)),
                (arena + 0x848, pack("<I", net_tbl)), (net_tbl + 132, pack("<I", 0)),
                (w20.ITEM_INIT_COUNT, pack("<I", 0)), (w20.ITEM_INIT_FAIL_AT, pack("<I", fail_at)),
            ])
        # 4) net80211_funcs[132] != 0 path: success + fail at EVERY item 1..90 (covers all 90 bnez branches!)
        for fail_at in range(0, 91):
            yield case((), [
                *base_osi, (cfg_ptr, pack("<I", 0)), (w20.ZALLOC_RET, pack("<I", arena + 0x1000)),
                (arena + 0x848, pack("<I", net_tbl)), (net_tbl + 132, pack("<I", 1)),
                (w20.ITEM_INIT_COUNT, pack("<I", 0)), (w20.ITEM_INIT_FAIL_AT, pack("<I", fail_at)),
            ])
        return
    return FALLTHROUGH
