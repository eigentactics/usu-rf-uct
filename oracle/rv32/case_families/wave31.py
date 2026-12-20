# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave31', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


# Pointer positions of the if_hwctrl.o tail-call wrappers whose retail callee dereferences
# (or keeps) them, and ic_set_ac_param's fifth register (lmacSetAcParam reads a4).
ARITY_WRAPPER_PTRS = {
    "esp_wifi_internal_free_rx_buffer": (0,), "ic_beacon_monitor_configure": (0,),
    "ic_ebuf_alloc": (0,), "ic_ebuf_recycle_rx": (0,), "ic_ebuf_recycle_tx": (0,),
    "ic_get_80211_tx_rate_config": (1,), "ic_get_fix_rate": (1, 2),
    "ic_get_promis_ctrl_filter": (0,), "ic_get_promis_filter": (0,),
    "ic_register_ftm_callbacks": (0, 1, 2), "ic_register_michael_mic_failure_cb": (0,),
    "ic_register_timer_post_cb": (0,), "ic_set_80211_tx_rate_config": (1,),
    "ic_set_bssid": (1,), "ic_set_promis_ctrl_filter": (0,), "ic_set_promis_filter": (0,),
    "ic_trc_set_per_pkt_rate": (0,), "ic_set_ac_param": (),
}


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave31_callbacks as w31
    osi = arena + 0x3900
    misc_buf = arena + 0x1000
    def _cb(cb_name):
        return w31.CALLBACK_BASE + w31.STUB_STRIDE * w31.CALLBACKS.index(cb_name)
    base = [
        (arena + 0x840, pack("<I", osi)),
        (arena + 0x844, pack("<I", 0x77770001)),
        (osi + 8, pack("<I", _cb("osi_slot_8"))),
        (osi + 12, pack("<I", _cb("osi_slot_12"))),
        (osi + 16, pack("<I", _cb("osi_slot_16"))),
        (osi + 20, pack("<I", _cb("osi_slot_20"))),
        (osi + 24, pack("<I", _cb("osi_slot_24"))),
        (osi + 84, pack("<I", _cb("osi_lock"))),
        (osi + 88, pack("<I", _cb("osi_unlock"))),
        (osi + 120, pack("<I", _cb("osi_slot_120"))),
        (osi + 124, pack("<I", _cb("osi_slot_124"))),
        (osi + 172, pack("<I", _cb("osi_slot_172"))),
        (osi + 176, pack("<I", _cb("osi_free"))),
        (osi + 224, pack("<I", _cb("osi_slot_224"))),
        (osi + 228, pack("<I", _cb("osi_slot_228"))),
        (osi + 232, pack("<I", _cb("osi_slot_232"))),
        (osi + 236, pack("<I", _cb("osi_slot_236"))),
        (osi + 240, pack("<I", _cb("osi_slot_240"))),
        (osi + 264, pack("<I", _cb("osi_slot_264"))),
        (osi + 292, pack("<I", _cb("osi_nvs_open"))),
        (osi + 296, pack("<I", _cb("osi_nvs_close"))),
        (osi + 328, pack("<I", _cb("osi_slot_328"))),
        (osi + 344, pack("<I", _cb("osi_malloc_internal"))),
        (osi + 352, pack("<I", _cb("osi_slot_352"))),
        (osi + 360, pack("<I", _cb("osi_malloc"))),
        (osi + 372, pack("<I", _cb("osi_slot_372"))),
        (osi + 400, pack("<I", _cb("osi_slot_400"))),
        (osi + 408, pack("<I", _cb("osi_slot_408"))),
        (osi + 412, pack("<I", _cb("osi_slot_412"))),
        (osi + 424, pack("<I", _cb("osi_slot_424"))),
        (osi + 440, pack("<I", _cb("osi_slot_440"))),
        (osi + 444, pack("<I", _cb("osi_slot_444"))),
        (osi + 456, pack("<I", _cb("osi_slot_456"))),
        (osi + 460, pack("<I", _cb("osi_slot_460"))),
        (osi + 464, pack("<I", _cb("osi_slot_464"))),
        (osi + 468, pack("<I", _cb("osi_slot_468"))),
        (osi + 472, pack("<I", _cb("osi_slot_472"))),
    ]
    if name == "misc_nvs_restore":
        for v in (0, 1, 0xdeadbeef):
            yield case((), [
                *base,
                (arena + 0x84c, pack("<I", misc_buf)),
                (misc_buf + 8, pack("<I", v)),
            ])
        return
    if name == "misc_nvs_init":
        for inited, load_rc in ((0, 0), (0, 257), (1, 0)):
            yield case((), [
                *base,
                (arena + 0x3404, bytes([inited])),
                (w31.RET_MAP["misc_nvs_load"], pack("<I", load_rc)),
                (w31.RET_MAP["misc_nvs_deinit"], pack("<I", 0)),
            ])
        return
    if name == "misc_nvs_deinit":
        for has_ptr, cfg36, hdl in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 0x1234)):
            yield case((), [
                *base,
                (arena + 0x84c, pack("<I", misc_buf if has_ptr else 0)),
                (arena + 0x3404, b"\x01"),
                (arena + 0x3740 + 36, pack("<I", cfg36)),
                (misc_buf + 56, pack("<I", hdl)),
            ])
        return
    if name == "misc_nvs_load":
        for reset, alloc_ptr, cfg36, open_rc in (
            (1, 0, 0, 0),
            (0, 0, 0, 0),
            (0, misc_buf, 0, 0),
            (0, misc_buf, 1, 0),
            (0, misc_buf, 1, 0x1102),
        ):
            yield case((reset,), [
                *base,
                (arena + 0x84c, pack("<I", misc_buf)),
                (misc_buf + 8, pack("<I", 0x9999)),
                (arena + 0x3740 + 36, pack("<I", cfg36)),
                (w31.RET_MAP["osi_malloc_internal"], pack("<I", alloc_ptr)),
                (w31.RET_MAP["osi_nvs_open"], pack("<I", open_rc)),
            ])
        return
    # Wave 32: libpp.a (hal_mac_rx, hal_sniffer, hal_ampdu, rate_control, hal_coex, hal_crypto)
    if name in ("hal_mac_rx_get_end_state", "hal_mac_rx_get_last_dscr", "hal_mac_rx_is_dscr_reload",
                "hal_mac_rx_set_dscr_reload", "hal_sniffer_enable", "hal_sniffer_disable",
                "hal_sniffer_rx_clr_statistics", "hal_coex_pti_init", "hal_clear_rx_beacon_pti",
                "hal_crypto_get_using_key_idx", "hal_crypto_init", "RC_SetBasicRate"):
        for seed in (0x00000000, 0xffffffff, 0x12345678, 0x80000055):
            yield case((), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_mac_rx_get_end_info":
        for seed in (0x00000000, 0xffffffff, 0x12345678):
            yield case((arena + 0x1000, arena + 0x1004, arena + 0x1008, arena + 0x100c, arena + 0x1010, arena + 0x1014),
                       [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_sniffer_rx_set_promis":
        for mode, en, mask, seed in (
            (0, 0, 0, 0xffffffff), (0, 1, 0, 0),
            (1, 0, 0x0f0f, 0xffffffff), (1, 1, 0x0f0f, 0),
            (2, 0, 0, 0x12345678),
        ):
            yield case((mode, en, mask), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_sniffer_set_promis_misc_pkt":
        for en, filt, seed in ((0, 0, 0xffffffff), (1, 0, 0x12345678), (1, 64, 0x12345678)):
            yield case((en, filt), [*base, (arena + 0x890, pack("<I", seed))])
        # Zero and all-ones-low-byte registers (every OR and mask shows), flag
        # bit 0 beside the 0x40 test.
        for en, filt, seed in ((1, 1, 0), (1, 0x41, 0), (0, 0, 0), (1, 0, 0xffffff01), (0, 1, 0x000001fe)):
            yield case((en, filt), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_agreement_add_rx_ba":
        mac = arena + 0x1000
        for idx, vif, tid, ssn, win, seed in (
            (0, 0, 3, 0x123, 16, 0x80000000),
            (2, 1, 7, 0xabc, 32, 0xffffffff),
        ):
            yield case((idx, vif, mac, tid, ssn, win),
                       [*base, (arena + 0x890, pack("<I", seed)), (mac, b"\x11\x22\x33\x44\x55\x66")])
        return
    if name == "hal_agreement_clr_rx_ba":
        for idx, tid, ssn, win, seed in ((0, 3, 0x123, 16, 0xffffffff), (3, 7, 0xfff, 64, 0)):
            yield case((idx, tid, ssn, win), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_agreement_del_rx_ba":
        for idx, seed in ((0, 0xffffffff), (2, 0x80003000)):
            yield case((idx,), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name in ("hal_ba_session_store", "hal_ba_session_restore"):
        a0, a1, a2 = arena + 0x1000, arena + 0x1100, arena + 0x1200
        for seed in (0x00000000, 0x80123456, 0xffffffff):
            yield case((a0, a1, a2), [
                *base, (arena + 0x890, pack("<I", seed)),
                (a0, pack("<8I", *range(10, 18))),
                (a1, pack("<8I", *range(20, 28))),
                (a2, pack("<8I", *range(30, 38))),
            ])
        return
    if name == "hal_ba_session_restore_by_hw_index":
        a1, a2, a3 = arena + 0x1000, arena + 0x1100, arena + 0x1200
        for idx, seed in ((0, 0x00000000), (2, 0x80123456), (4, 0xffffffff)):
            yield case((idx, a1, a2, a3), [
                *base, (arena + 0x890, pack("<I", seed)),
                (a1, pack("<8I", *range(10, 18))),
                (a2, pack("<8I", *range(20, 28))),
                (a3, pack("<8I", *range(30, 38))),
            ])
        return
    if name == "RC_GetDuration":
        tbl = arena + 0x1000
        entries = bytearray(64 * 8)
        for i in range(64):
            entries[i * 8:i * 8 + 8] = pack("<IHBB", 0x10000 + i * 0x1234, 100 + i, i % 12, 0)
        for rate, length in ((0, 14), (7, 1500), (8, 100), (15, 2500), (8, 3000)):
            yield case((rate, length), [*base, (arena + 0x3420, pack("<I", tbl)), (tbl, bytes(entries))])
        # Factors of the scale retail uses (2**18 per microsecond per bit: 1 Mbps is 0x40000)
        # plus wide factors whose split-product sum reaches bit 31, so the long-frame path's
        # pieces, its arithmetic-shift emulation and the 0x4000-bit switch are all observable.
        # Lengths straddle the switch (2047/2048 bytes = 0x3ff8/0x4000 bits) and run to 65535.
        factors = (0x40000, 0x20000, 0xba2e, 0x5d17, 0x3fffffff, 0xfffffe01, 0x8000ffff, 0x7fffffff,
                   0xaaaa, 0x5555, 0x2aaab, 0x15555, 0x1c71c, 0xe38e, 0x9d89, 0x80000)
        wide = bytearray(64 * 8)
        for i in range(64):
            wide[i * 8:i * 8 + 8] = pack("<IHBB", factors[i % 16], 0, 0, 0)
        for rate, length in ((0, 2047), (0, 2048), (0, 2049), (1, 2048), (4, 2048), (5, 2048), (5, 65535),
                             (6, 2048), (7, 40000), (8, 2045), (8, 2046), (9, 2048), (10, 4095),
                             (12, 1500), (13, 65535), (14, 30001), (15, 12345), (11, 2048), (3, 1),
                             (5, 0), (6, 65535), (7, 32768), (21, 2048), (22, 65535), (23, 8191),
                             # 2 us/bit OFDM entry: one extra tail bit crosses a 4 us symbol
                             (15, 100), (31, 1)):
            yield case((rate, length), [*base, (arena + 0x3420, pack("<I", tbl)), (tbl, bytes(wide))])
        return
    if name in ("RC_GetAckRate", "RC_GetRtsRate", "RC_GetAckTime"):
        tbl = arena + 0x1000
        entries = bytearray(32 * 8)
        for i in range(32):
            entries[i * 8:i * 8 + 8] = pack("<IHBB", 0x20000 + i * 100, 100 + i * 7, (i + 3) % 16, 0)
        for rate in (0, 1, 7, 15, 20):
            yield case((rate,), [*base, (arena + 0x3420, pack("<I", tbl)), (tbl, bytes(entries))])
        return
    if name == "RC_GetCtsTime":
        for rate, length, sifs in ((0, 14, 10), (5, 14, 10), (8, 14, 16), (16, 14, 16), (41, 14, 16), (42, 14, 16),
                                   # overhead-class boundaries: last CCK-long (4), last CCK (7),
                                   # last legacy OFDM (15), either side of the 41/42 class (40, 43)
                                   (4, 14, 10), (7, 14, 10), (15, 14, 16), (40, 14, 16), (43, 14, 16)):
            yield case((rate, length, sifs), [*base, (w31.RET_MAP["RC_GetDuration"], pack("<I", 44))])
        return
    if name == "RC_GetBlockAckTime":
        tbl = arena + 0x1000
        entries = bytearray(64 * 8)
        # 4, 7 and 15 are the last rate of each overhead class; 40 and 43 bracket 41/42
        ack_rates = (0, 5, 8, 16, 41, 42, 4, 7, 15, 40, 43)
        for i, ar in enumerate(ack_rates):
            entries[i * 8:i * 8 + 8] = pack("<IHBB", 0, 0, ar, 0)
        for idx in range(len(ack_rates)):
            yield case((idx,), [*base, (arena + 0x3420, pack("<I", tbl)), (tbl, bytes(entries)),
                                (w31.RET_MAP["RC_GetDuration"], pack("<I", 32))])
        return
    if name in ("hal_set_rx_beacon_pti", "hal_set_rx_beacon_time"):
        for a0, a1, seed in ((0, 0, 0xffffffff), (5, 0x1234, 0x12345678), (15, 0xffff, 0)):
            yield case((a0, a1), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_set_tx_pti":
        for a0, seed in ((0, 0xffffffff), (2, 0x12345678), (4, 0)):
            yield case((a0, 3, 5, 7, 9, 11, 13), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name in ("hal_set_rx_active_pti", "hal_set_rx_ack_pti", "hal_set_wifi_default_pti",
                "hal_crypto_clr_key_entry", "hal_crypto_is_key_valid", "hal_crypto_mgmt_rx_enabled"):
        for a0, seed in ((0, 0), (1, 0xffffffff), (3, 0x12345678), (15, 0x000200aa)):
            yield case((a0,), [*base, (arena + 0x890, pack("<I", seed))])
        if name == "hal_crypto_mgmt_rx_enabled":
            # Per-address MMIO ("MMIO" opt-in), so interface 0's and 1's control
            # registers differ in bit 17 for at least one seed.
            for a0, seed in ((0, 0), (1, 0), (2, 0), (0, 0x00020000), (1, 0x00020000), (2, 0x00020000)):
                yield case((a0,), [*base, (arena + 0x890, pack("<I", seed)), (arena + 0x898, b"MMIO")])
        return
    if name == "hal_crypto_set_key_entry":
        # Conservative label (C3 snowball 07; only under-counts): under the default sdkconfig every
        # key buffer that reaches this body is 4-byte aligned (strength/keyalign/PROOF-keyalign.md,
        # independent review 18), so cases with an unaligned key are beyond the domain.
        import domain_label
        KEYALIGN = "key not 4-byte aligned: infeasible under default sdkconfig; keyalign proof"

        def keyalign_case(item, key_ptr):
            return (item[0], domain_label.label(item[1], KEYALIGN)) if key_ptr & 3 else item
        key_al = arena + 0x1000
        key_un = arena + 0x1001
        tmp_buf = arena + 0x1100
        info = arena + 0x1200
        for idx, key_ptr, klen, algo, ktype, alloc_ret in (
            (0, key_al, 16, 5, 0, 0),
            (5, key_al, 32, 9, 3, 0),
            (1, key_al, 16, 9, 1, 0),
            (2, key_al, 16, 1, 2, 0),
            (4, key_un, 16, 2, 0, tmp_buf),
            (2, key_un, 16, 2, 0, tmp_buf + 1),
        ):
            ibuf = bytes([1, algo, ktype, 0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff])
            item = case((idx, key_ptr, klen, info), [
                *base,
                (arena + 0x890, pack("<I", 0)),
                (osi + 360, pack("<I", _cb("osi_malloc"))),
                (w31.RET_MAP["osi_malloc"], pack("<I", alloc_ret)),
                (key_al, bytes(range(32))),
                (info, ibuf),
            ])
            yield keyalign_case(item, key_ptr)
        # WEP-40/104 key lengths (5 and 13: the rounding to whole words and the
        # zero padding of the aligned copy show), entry 3 at the 3/4 mode split,
        # odd params[7] (bit 0 beside the 0x1c0000 test and the 0xffff keep mask),
        # and a dirty temporary buffer.
        for idx, key_ptr, klen, algo, ktype, alloc_ret, p7 in (
            (3, key_un, 5, 1, 0, tmp_buf, 0xef),
            (3, key_al, 13, 1, 2, 0, 0xef),
            (4, key_un, 13, 1, 3, tmp_buf, 0x01),
            (3, key_al, 16, 2, 1, 0, 0x01),
            (6, key_un, 7, 4, 0, tmp_buf, 0x33),
        ):
            ibuf = bytes([2, algo, ktype, 0xaa, 0xbb, 0xcc, 0xdd, p7, 0x9e])
            item = case((idx, key_ptr, klen, info), [
                *base,
                (arena + 0x890, pack("<I", 0)),
                (osi + 360, pack("<I", _cb("osi_malloc"))),
                (w31.RET_MAP["osi_malloc"], pack("<I", alloc_ret)),
                (key_al, bytes(range(0x40, 0x60))),
                (tmp_buf, b"\xa5" * 32),
                (info, ibuf),
            ])
            yield keyalign_case(item, key_ptr)
        return
    if name == "hal_crypto_get_key_entry":
        out_al = arena + 0x1000
        out_un = arena + 0x1001
        info = arena + 0x1200
        for idx, out_ptr, klen, seed in (
            (0, out_al, 16, 0x00051234),
            (1, out_un, 16, 0x00141234),
            (2, out_al, 32, 0x01081234),
        ):
            yield case((idx, out_ptr, klen, info), [*base, (arena + 0x890, pack("<I", seed))])
        # Uniform seeds that pick each type decode with a neighbour bit set (bit 0
        # beside 0x1f0000, bit 18 alone, bits 29..31), a 13-byte (WEP-104) key
        # length, and per-address MMIO words (opt-in "MMIO") so word0, word1 and
        # the key data come from distinct registers.
        for idx, out_ptr, klen, seed, per_addr in (
            (0, out_al, 16, 0x00050001, 0), (1, out_al, 13, 0x00041234, 0), (3, out_al, 16, 0xa0001234, 0),
            (2, out_al, 16, 0x60140000, 0), (0, out_al, 16, 0x5a5a5a5a, 1), (5, out_al, 32, 0x00000000, 1),
            (9, out_al, 13, 0x12345678, 1),
        ):
            yield case((idx, out_ptr, klen, info), [
                *base,
                (arena + 0x890, pack("<I", seed)),
                (arena + 0x898, b"MMIO" if per_addr else b"\x00" * 4),
                (info, b"\xcc" * 12),
            ])
        return
    if name == "hal_crypto_enable":
        for vif, algo, a2, a3, seed in (
            (0, 1, 0, 0, 0), (0, 4, 0, 1, 0xffffffff),
            (1, 2, 0, 0, 0xffffffff), (1, 5, 0, 1, 0),
            # pp-round4: algorithm 4 over a config register with clear and mixed bits,
            # so each bit of the 0x003fffc0 OR mask shows; the other arm over set bits.
            (0, 4, 0, 0, 0), (1, 4, 0, 1, 0), (0, 4, 0, 1, 0x5a5a5a5a),
            (1, 4, 0, 0, 0xc000003f), (0, 3, 0, 1, 0xa5a5a5a5), (1, 1, 0, 0, 0x0040ffbf),
        ):
            yield case((vif, algo, a2, a3), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_crypto_disable":
        for vif, mask, seed in ((0, 0x5, 0xffffffff), (1, 0xa, 0xffffffff), (2, 0x3, 0xffffffff)):
            yield case((vif, mask), [*base, (arena + 0x890, pack("<I", seed))])
        return
    # Wave 33: pp_timer.o (17 fns)
    if name == "pp_timer_resample":
        vtbl = arena + 0x1000
        msg = arena + 0x1080
        for has_fn, payload in ((0, 0x111), (1, 0x222)):
            yield case((msg,), [
                *base,
                (arena + 0x3430, pack("<I", vtbl)),
                (vtbl + 24, pack("<I", _cb("bcn_off_resample_cb") if has_fn else 0)),
                (msg, pack("<II", 12, payload)),
            ])
        return
    if name in (
        "pp_timer_coex_restart", "pp_timer_keep_alive", "pp_timer_beacon_monitor_tbtt",
        "pp_timer_beacon_monitor", "pp_timer_connectionless_wake_window",
        "pp_timer_connectionless_wake_interval", "pp_timer_disconnected_sleep_delay",
        "pp_timer_sleep_delay", "pp_timer_coex_slice", "pp_timer_active",
        "pp_timer_dream", "pp_timer_tbtt", "pp_timer_noise_check",
    ):
        msg = arena + 0x1040
        for payload in (0, 0x12345678):
            yield case((msg,), [*base, (msg, pack("<II", 1, payload))])
        return
    if name == "pp_timer_do_process":
        msg = arena + 0x1000
        tbl = arena + 0x3440
        entries = bytearray(15 * 8)
        for i in range(15):
            entries[i * 8:i * 8 + 8] = pack("<II", i, _cb("timer_handler_cb") if i != 2 else 0)
        # Also a shuffled table where entry 0 has id=99 and entry 1 has id=0 (hits linear scan 0x58)
        entries_shuf = bytearray(entries)
        entries_shuf[0:8] = pack("<II", 99, _cb("timer_handler_cb"))
        entries_shuf[8:16] = pack("<II", 0, _cb("timer_handler_cb"))
        for ptr, tid, ret_v, use_shuf in (
            (0, 0, 0, False),
            (msg, 0, 0, False),
            (msg, 0, 1, True),
            (msg, 2, 0, False),
            (msg, 5, 1, False),
            (msg, 14, 0, False),
            (msg, 15, 0, False),
        ):
            yield case((ptr,), [
                *base,
                (tbl, bytes(entries_shuf if use_shuf else entries)),
                (msg, pack("<II", tid, 0xabcdef01)),
                (w31.RET_MAP["timer_handler_cb"], pack("<I", ret_v)),
            ])
        return
    if name == "pp_timer_register_post_cb":
        for cb in (0, 0x40012340):
            yield case((cb,), [*base, (arena + 0x3434, pack("<I", 0xdeadbeef))])
        return
    if name == "pp_timer_process":
        for timer_id, arg, has_cb, rc in (
            (0x12345678, 0x89abcdef, 0, 0),
            (0x12345678, 0x89abcdef, 1, 0),
            (0x87654321, 0x10203040, 1, 5),
        ):
            yield case((timer_id, arg), [
                *base,
                (arena + 0x3434, pack("<I", _cb("timer_post_cb") if has_cb else 0)),
                (w31.RET_MAP["timer_post_cb"], pack("<I", rc)),
            ])
        return
    # Wave 33: hal_mac_tx.o (11 fns)
    if name == "mac_tx_set_plcp1":
        txq, eb, cb = arena + 0x1000, arena + 0x1040, arena + 0x10c0
        for rate, flags, w16 in (
            (0, 0, 0),
            (10, 0x4000, 0),
            (16, 0x4000, 0x40000),
            (20, 0, 0x80000),
            (35, 0x4000, 0xc0000),
        ):
            yield case((txq,), [
                *base,
                (arena + 0x890, pack("<I", 0x12345678)),
                (txq, pack("<IB", eb, 2)),
                (eb + 20, pack("<HH", 10, 120)),
                (eb + 44, pack("<I", cb)),
                (cb, pack("<I", flags)),
                (cb + 12, bytes([rate, 0, 0, 0])),
                (cb + 16, pack("<I", w16)),
            ])
        # Every rate boundary (7/8, 15/16, subrate 2/3 with and without bit 3,
        # 31/32), an MMIO seed with all bits set so the rate-register mask shows,
        # a nonzero desc[16] byte, lengths whose sum crosses 0xfff with bit 0 set,
        # and each half of the 0x4000/0x40000 test alone or beside a neighbour bit.
        for rate, flags, w16, seed, l20, l22, q in (
            (7, 0x4000, 0x0004005b, 0xffffffff, 0x0801, 0x0800, 0),
            (8, 0x0001, 0x00040001, 0xffffffff, 0x0fff, 0x0002, 1),
            (15, 0x0000, 0x000400a7, 0xa5a5a5a5, 0x0123, 0x0001, 2),
            (16, 0x4000, 0x00000001, 0xffffffff, 0x0000, 0x0fff, 3),
            (17, 0x4001, 0x0008003c, 0x5a5a5a5a, 0x0003, 0x0004, 0),
            (18, 0x4000, 0x00040081, 0xffffffff, 0x1000, 0x0001, 1),
            (19, 0x0000, 0x000c00ff, 0xffffffff, 0x0010, 0x0020, 2),
            (26, 0x4000, 0x00040002, 0xffffffff, 0x0100, 0x0200, 3),
            (27, 0x0000, 0x00000000, 0xffffffff, 0x0300, 0x0400, 0),
            (24, 0x4000, 0x0004007f, 0xffffffff, 0x0001, 0x0001, 1),
            (31, 0x0000, 0x00080011, 0xffffffff, 0x0abc, 0x0def, 2),
            (32, 0x4000, 0x00040022, 0xffffffff, 0x0001, 0x0000, 3),
            (255, 0x4000, 0x00040033, 0xffffffff, 0x0002, 0x0003, 0),
        ):
            yield case((txq,), [
                *base,
                (arena + 0x890, pack("<I", seed)),
                (txq, pack("<IB", eb, q)),
                (eb + 20, pack("<HH", l20, l22)),
                (eb + 44, pack("<I", cb)),
                (cb, pack("<I", flags)),
                (cb + 12, bytes([rate, 0xee, 0xdd, 0xcc])),
                (cb + 16, pack("<I", w16)),
            ])
        return
    if name == "mac_tx_set_plcp2":
        txq, eb, cb = arena + 0x1000, arena + 0x1040, arena + 0x10c0
        for w16 in (0x00001000, 0x00002000):
            yield case((txq,), [
                *base,
                (arena + 0x890, pack("<I", 0xffffffff)),
                (txq, pack("<IB", eb, 1)),
                (eb + 44, pack("<I", cb)),
                (cb + 16, pack("<I", w16)),
            ])
        return
    if name == "mac_tx_set_htsig":
        txq, eb, cb, ni, ampdu = arena + 0x1000, arena + 0x1040, arena + 0x10c0, arena + 0x1140, arena + 0x1240
        for flags, rate, w16, has_ni, ni130, len_eq in (
            (0x00400000, 18, 0x00100000, 0, 0, True),
            (0x00404000, 25, 0x00040000, 1, 4, False),
            (0x00404000, 5, 0x00000000, 1, 2, False),
            (0x00000000, 18, 0x00000000, 0, 0, False),
            (0x00000000, 25, 0x00000000, 1, 5, False),
            (0x00000000, 5, 0x00000000, 0, 0, False),
        ):
            tot = 130
            yield case((txq, ampdu), [
                *base,
                (arena + 0x890, pack("<I", 0x12345678)),
                (txq, pack("<IB", eb, 1)),
                (eb + 20, pack("<HH", 10, 120)),
                (eb + 36, pack("<I", ni if has_ni else 0)),
                (eb + 44, pack("<I", cb)),
                (cb, pack("<I", flags)),
                (cb + 12, bytes([rate, 0, 0, 0])),
                (cb + 16, pack("<I", w16)),
                (ni + 130, bytes([ni130])),
                (ampdu + 64, pack("<BBHI", 2, 3, 0, tot if len_eq else 999)),
                (ampdu + 48 + 64, pack("<BBHI", 1, 2, 0, tot if len_eq else 999)),
            ])
        def _htsig_case(seed, flags, rate, w16, has_ni, ni130, len_lo, len_hi, len_eq):
            tot = (len_lo + len_hi) & 0xFFFF
            return case((txq, ampdu), [
                *base,
                (arena + 0x890, pack("<I", seed)),
                (txq, pack("<IB", eb, 1)),
                (eb + 20, pack("<HH", len_lo, len_hi)),
                (eb + 36, pack("<I", ni if has_ni else 0)),
                (eb + 44, pack("<I", cb)),
                (cb, pack("<I", flags)),
                (cb + 12, bytes([rate, 0, 0, 0])),
                (cb + 16, pack("<I", w16)),
                (ni + 130, bytes([ni130])),
                (ampdu + 64, pack("<BBHI", 2, 3, 0, tot if len_eq else 999)),
                (ampdu + 48 + 64, pack("<BBHI", 1, 2, 0, tot if len_eq else 999)),
            ])
        # Peer phy mode alone sets the HT-SIG 0x80 bit (rate 24: rate & 7 == 0).
        for has_ni, ni130 in ((0, 4), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6)):
            yield _htsig_case(0xffffffff, 0, 24, 0, has_ni, ni130, 10, 120, False)
        # The desc0 bit 14 / desc16 bit 18 pair, each alone, with neighbouring bits.
        for flags, w16 in (
            (0x00004000, 0), (0, 0x00040000), (0x00004000, 0x00040000), (0x00000001, 0x00040000),
            (0x00004000, 0x00000001), (0x00003fff, 0x00040000), (0x00004000, 0x0003ffff),
        ):
            yield _htsig_case(0xffffffff, flags, 24, w16, 0, 0, 10, 120, False)
        # HT rate bounds 16..31 and the > 23 flag, table and direct, all-ones and zero registers.
        for rate, flags, seed in product((15, 16, 23, 24, 31, 32), (0x00400000, 0), (0xffffffff, 0)):
            yield _htsig_case(seed, flags, rate, 0x00100000, 0, 0, 10, 120, flags != 0)
        # Odd length: bit 0 of the length field survives the rate-field merge.
        for flags, seed, len_eq in product((0x00400000, 0), (0xffffffff, 0), (False, True)):
            yield _htsig_case(seed, flags, 18, 0x00100000, 0, 0, 10, 121, len_eq)
        return
    if name == "hal_mac_fill_hwtxop":
        eb = arena + 0x1000
        for q, sub, seed in ((0, 1, 0), (1, 2, 0xffffffff)):
            yield case((eb, q, sub), [
                *base,
                (arena + 0x890, pack("<I", seed)),
                (eb + 4, pack("<I", 0x3fc12345)),
                (eb + 20, pack("<HH", 12, 100)),
            ])
        return
    if name == "mac_tx_set_txop_q":
        txq, eb1, eb2, eb3, cb = arena + 0x1000, arena + 0x1040, arena + 0x10c0, arena + 0x1140, arena + 0x11c0
        for txop_idx, cnt, flags, has_chain in (
            (3, 1, 0, False),        # > 2 -> early clear
            (1, 2, 0x080, True),     # !256, (flags&192)==128, chain len 2
            (1, 1, 0x100, True),     # 256 set, (flags&192)!=128, stop at s3==s1
            (0, 3, 0x100, False),    # empty next chain
        ):
            yield case((txq,), [
                *base,
                (arena + 0x890, pack("<I", 0x12345678)),
                (txq, pack("<IB", eb1, 1)),
                (txq + 28, bytes([cnt, txop_idx])),
                (eb1 + 40, pack("<II", eb2 if has_chain else 0, cb)),
                (eb2 + 40, pack("<II", eb3 if cnt > 1 else 0, cb)),
                (eb3 + 40, pack("<II", 0, cb)),
                (cb, pack("<I", flags)),
            ])
        # All-ones MMIO (every register mask shows), modes 2 and 3 at the bound,
        # and status words one bit off the 0x100 and 0xc0/0x80 tests.
        for txop_idx, cnt, flags, q in ((2, 1, 0x081, 1), (3, 1, 0x000, 2), (2, 2, 0x0c0, 0), (1, 1, 0x001, 3),
                                         (0, 1, 0x1bf, 1), (2, 1, 0x101, 2)):
            yield case((txq,), [
                *base,
                (arena + 0x890, pack("<I", 0xffffffff)),
                (txq, pack("<IB", eb1, q)),
                (txq + 28, bytes([cnt, txop_idx])),
                (eb1 + 40, pack("<II", eb2, cb)),
                (eb2 + 40, pack("<II", 0, cb)),
                (cb, pack("<I", flags)),
            ])
        return
    if name == "hal_mac_tx_is_cbw40":
        for q, seed in ((0, 0), (2, 0xffffffff), (5, 0x02000000)):
            yield case((q,), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_mac_get_txq_state":
        for t, seed in ((0, 0x12345678), (1, 0x12345678), (2, 0x12345678), (3, 0x12345678)):
            yield case((t,), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_mac_clr_txq_state":
        for t, mask, seed in ((0, 0x55, 0xffffffff), (1, 0xaa, 0xffffffff), (2, 0x0f, 0), (3, 0x11, 0)):
            yield case((t, mask), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_mac_get_txq_pmd":
        out = arena + 0x1000
        for q, seed in ((0, 0x00ab1234), (2, 0xffffffff)):
            yield case((q, out), [*base, (arena + 0x890, pack("<I", seed)), (out, pack("<I", 0))])
        return
    if name in ("hal_attenna_init", "hal_mac_rate_autoack_init"):
        for seed in (0, 0xffffffff, 0x12345678):
            yield case((), [*base, (arena + 0x890, pack("<I", seed))])
        return
    # Wave 33: pm_coex.o (10 fns)
    if name == "pm_coex_reconnect_policy":
        for v in (0, 1, 2, 0xff):
            yield case((), [*base, (arena + 0x2000 + 457, bytes([v]))])
        return
    if name == "pm_coex_set_reconnect_policy":
        for s400 in (0, 1):
            yield case((), [
                *base,
                (arena + 0x2000 + 457, b"\x05"),
                (w31.RET_MAP["osi_slot_400"], pack("<I", s400)),
            ])
        return
    if name == "pm_coex_schm_overall_period_get":
        for s444, s468 in ((10, 20), (30, 15), (0, 0)):
            yield case((), [
                *base,
                (w31.RET_MAP["osi_slot_444"], pack("<I", s444)),
                (w31.RET_MAP["osi_slot_468"], pack("<I", s468)),
            ])
        return
    if name == "pm_get_null_max_tx_time":
        for s400, g12, a0, a1, b543, s264, per, g120, g52, g432, tnow in (
            (0, 0, 0, 0, 0, 0, 2, 1000, 500, 100, 1000),                # s400 == 0
            (1, 0x00000000, 0, 0, 0, 0, 2, 1000, 500, 100, 1000),       # g12 mismatch
            (1, 0x01010000, 1, 0, 1, 0, 2, 1000, 500, 100, 1000),       # a0!=0, b543!=0 -> 5000
            (1, 0x01010000, 1, 0, 0, 0, 2, 1000, 500, 100, 1000),       # a0!=0, b543==0 -> g_pm+432
            (1, 0x01010000, 0, 100, 0, 1500, 2, 1000, 500, 100, 500),   # a0==0, s264 >= g120
            (1, 0x01010000, 0, 100, 0, 200, 2, 1000, 500, 100, 1200),   # a0==0, s0 >= s2
            (1, 0x01010000, 0, 100, 0, 200, 2, 1000, 500, 100, 300),    # a0==0, s0 < s2 -> s0 + g120 - s264
        ):
            yield case((a0, a1), [
                *base,
                (arena + 0x890, pack("<I", tnow)),
                (arena + 0x2000 + 12, pack("<I", g12)),
                (arena + 0x2000 + 52, pack("<I", g52)),
                (arena + 0x2000 + 120, pack("<I", g120)),
                (arena + 0x2000 + 432, pack("<I", g432)),
                (arena + 0x2000 + 543, bytes([b543])),
                (w31.RET_MAP["osi_slot_400"], pack("<I", s400)),
                (w31.RET_MAP["osi_slot_264"], pack("<I", s264)),
                (w31.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", per)),
            ])
        # pp-round4: coex off with started and on_channel both 1; started or on_channel
        # alone; then the mode-0 window with phase (osi_slot_264) equal to the slice
        # deadline (1000), elapsed equal to period * unit - rest (2 * 500 - 100 = 900),
        # and elapsed 1000, inside period * unit + rest.
        for s400, g12, s264, tnow in (
            (0, 0x01010000, 200, 300), (1, 0x00010000, 200, 300), (1, 0x01000000, 200, 300),
            (1, 0x01010000, 1000, 300), (1, 0x01010000, 999, 300),
            (1, 0x01010000, 200, 1000), (1, 0x01010000, 200, 999), (1, 0x01010000, 200, 1100),
        ):
            yield case((0, 100), [
                *base,
                (arena + 0x890, pack("<I", tnow)),
                (arena + 0x2000 + 12, pack("<I", g12)),
                (arena + 0x2000 + 52, pack("<I", 500)),
                (arena + 0x2000 + 120, pack("<I", 1000)),
                (arena + 0x2000 + 432, pack("<I", 100)),
                (arena + 0x2000 + 543, bytes([0])),
                (w31.RET_MAP["osi_slot_400"], pack("<I", s400)),
                (w31.RET_MAP["osi_slot_264"], pack("<I", s264)),
                (w31.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", 2)),
            ])
        return
    if name == "pm_coex_pwr_update":
        for g36, b14, cfg74, s400 in (
            (0, 0, 0, 0),
            (1, 0, 1, 0),
            (1, 1, 0, 1),
            (1, 1, 1, 0),
            (2, 1, 1, 1),
            (3, 1, 1, 1),
        ):
            yield case((), [
                *base,
                (arena + 0x2000 + 11, b"\x07"),
                (arena + 0x2000 + 14, bytes([b14])),
                (arena + 0x2000 + 34, b"\x09"),
                (arena + 0x2000 + 36, pack("<I", g36)),
                (arena + 0x2400 + 74, bytes([cfg74])),
                (w31.RET_MAP["osi_slot_400"], pack("<I", s400)),
                (w31.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", 4)),
            ])
        return
    if name == "pm_coex_pwr_configure":
        for v in (0, 1, 0x5a):
            yield case((v,), [*base, (arena + 0x2400 + 74, b"\xff")])
        return
    if name == "pm_coex_recalculate_wifi_time_slice":
        slot_byte = arena + 0x1000
        # Domain (C3 snowball 07 audit): the only caller chain is scan_op_end ->
        # pm_coex_update_wifi_time_slice_state, which passes a2 = 1 (scan_op_end 0x30c) through
        # unchanged; the body is in neither the wdev_funcs_init table nor rom.ld. Cases with
        # force != 1 are labelled beyond-domain.
        import domain_label
        not_forced = "force (a2) != 1: scan_op_end passes 1 through pm_coex_update_wifi_time_slice_state"
        for s400, now_lo, now_hi, force, g112, g116, g432, g436, b14, tnow in (
            (0, 1000, 0, 0, 0, 0, 0, 0, 0, 5000),                 # s400 == 0
            (1, 500, 0, 0, 1000, 1, 0, 0, 0, 5000),               # !force, now_hi < a5
            (1, 500, 1, 0, 1000, 1, 0, 0, 0, 5000),               # !force, now_hi == a5, now_lo < a4
            (1, 2000, 2, 0, 1000, 1, 0, 0, 0, 5000),              # !force, now_hi > a5 -> proceed
            (1, 2000, 1, 0, 1000, 1, 0, 0, 1, 5000),              # !force, now_hi == a5, now_lo >= a4, b14=1
            (1, 1000, 0, 1, 0, 0, 0, 0, 0, 5000),                 # force=1, b14=0, arm timer (s4 < a5 or s3 < a1)
            (1, 100000, 0, 1, 0, 0, 0, 0, 1, 5000),               # force=1, b14=1, s3 >= a1 -> no arm
            (1, 10000, 0, 1, 0, 0, 0, 0, 0, 100),                 # force=1, s4 == a5 and s3 < a1 -> arm
            (1, 1000, 2, 1, 0, 0, 0, 0, 0, 5000),                 # force=1, s4 > a5 -> no arm
            (0, 1000, 0, 1, 0, 0, 0, 0, 0, 5000),                 # force=1, s400 == 0 (in domain)
        ):
            item = case((now_lo, now_hi, force), [
                *base,
                (arena + 0x890, pack("<I", tnow)),
                (slot_byte, b"\x02"),
                (arena + 0x2000 + 14, bytes([b14])),
                (arena + 0x2000 + 64, pack("<I", 2000)),
                (arena + 0x2000 + 96, pack("<II", 100, 0)),
                (arena + 0x2000 + 112, pack("<II", g112, g116)),
                (arena + 0x2000 + 432, pack("<II", g432, g436)),
                (w31.RET_MAP["osi_slot_400"], pack("<I", s400)),
                (w31.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", 2)),
                (w31.RET_MAP["osi_slot_440"], pack("<I", 5000 if tnow == 100 else 50)),
                (w31.RET_MAP["osi_slot_444"], pack("<I", 2)),
                (w31.RET_MAP["osi_slot_472"], pack("<I", slot_byte)),
            ])
            yield item if force == 1 else (item[0], domain_label.label(item[1], not_forced))
        # Edges the table above leaves flat: a nonzero coex_period_rest (end =
        # slice_end + rest, now == end and one before), nonzero bytes in the top
        # of each 32-bit half (a word read one byte off differs), a scheme offset
        # past the period (rest's high word 0xffffffff), a deadline whose low word
        # borrows from wifi_slice_end's high word, and now exactly at the deadline.
        for force, now_lo, now_hi, b14, g112, g116, g432, g436, g96, g100, tnow, sbyte, factor in (
            (0, 1500, 0, 0, 1000, 0, 500, 0, 100, 0, 5000, 2, 2),           # now == end
            (0, 1499, 0, 0, 1000, 0, 500, 0, 100, 0, 5000, 2, 2),           # now == end - 1
            (0, 0, 1, 0, 0, 0, 0x11000000, 0, 100, 0, 5000, 2, 2),          # rest top byte set
            (0, 0x22000000, 0, 0, 0x11000000, 0, 0x01000000, 0, 100, 0, 5000, 2, 2),
            (1, 1000, 0, 0, 0, 0, 0, 0, 100, 1, 5000, 2, 2),                # last_tbtt high word 1
            (1, 1000, 0, 0, 0, 0, 0, 0, 0x01000064, 0, 5000, 2, 2),         # last_tbtt top byte
            (1, 1000, 0, 0, 0, 0, 0, 0, 100, 0, 5000, 0xff, 1000),          # offset > period
            (1, 1000, 0, 0, 0, 0, 0, 0, 100, 0, 5000, 0xff, 200000),        # rest low word bit 31 clear
            (1, 0x100, 1, 0, 0, 0, 0, 0, 100, 0, 100, 2, 2),                # deadline borrows
            (1, 5000, 0, 0, 0, 0, 0, 0, 100, 0, 100, 2, 10),                # now == deadline
            (1, 4999, 0, 0, 0, 0, 0, 0, 100, 0, 100, 2, 10),                # now == deadline - 1
        ):
            item = case((now_lo, now_hi, force), [
                *base,
                (arena + 0x890, pack("<I", tnow)),
                (slot_byte, bytes([sbyte])),
                (arena + 0x2000 + 14, bytes([b14])),
                (arena + 0x2000 + 64, pack("<I", 2000)),
                (arena + 0x2000 + 96, pack("<II", g96, g100)),
                (arena + 0x2000 + 112, pack("<II", g112, g116)),
                (arena + 0x2000 + 120, pack("<II", 0, 0)),
                (arena + 0x2000 + 432, pack("<II", g432, g436)),
                (w31.RET_MAP["osi_slot_400"], pack("<I", 1)),
                (w31.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", 2)),
                (w31.RET_MAP["osi_slot_440"], pack("<I", 50)),
                (w31.RET_MAP["osi_slot_444"], pack("<I", factor)),
                (w31.RET_MAP["osi_slot_472"], pack("<I", slot_byte)),
            ])
            yield item if force == 1 else (item[0], domain_label.label(item[1], not_forced))
        # 0xae's fall-through: osi+472 (_coex_schm_get_phase_by_idx) returns NULL after osi+400
        # (_coex_status_get) returned non-zero. In domain (review 21): the scan task's portMAX_DELAY
        # take in coex_schm_lock can be aborted by xTaskAbortDelay, the lock fails and the lookup
        # returns NULL. The body logs line 89 and spins at `j .`; verify.py HANG_TARGETS ends the run
        # there as a hang outcome.
        yield case((1000, 0, 1), [
            *base,
            (arena + 0x890, pack("<I", 5000)),
            (slot_byte, b"\x02"),
            (arena + 0x2000 + 14, bytes([0])),
            (arena + 0x2000 + 64, pack("<I", 2000)),
            (arena + 0x2000 + 96, pack("<II", 100, 0)),
            (w31.RET_MAP["osi_slot_400"], pack("<I", 1)),
            (w31.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", 2)),
            (w31.RET_MAP["osi_slot_440"], pack("<I", 50)),
            (w31.RET_MAP["osi_slot_444"], pack("<I", 2)),
            (w31.RET_MAP["osi_slot_472"], pack("<I", 0)),
        ])
        return
    if name == "pm_coex_update_wifi_time_slice_state":
        for s400, now_lo, now_hi, force, g120, g124, b543, g568, g572 in (
            (0, 1000, 0, 0, 2000, 0, 0, 0, 0),            # s400==0 -> .L53
            (1, 1000, 1, 0, 2000, 0, 0, 0, 0),            # s1 > a3 -> .L54
            (1, 3000, 0, 0, 2000, 0, 0, 0, 0),            # s1==a3, s0>=a4 -> .L54
            (1, 2000, 0, 0, 2000, 0, 0, 0, 0),            # now == deadline -> .L54
            (1, 1000, 0, 0, 5999, 0, 0, 0, 0),            # diff == 4999 -> .L54
            (1, 1000, 0, 0, 6000, 0, 0, 0, 0),            # diff == 5000 -> .L53
            (1, 1000, 0, 0, 5500, 0, 0, 0, 0),            # diff=4500 <= 4999 (> 4096!) -> .L54
            (1, 1000, 0, 0, 20000, 0, 0, 0, 0),           # diff > 4999, b543==0 -> .L53
            (1, 1000, 0, 0, 20000, 1, 1, 500, 0),         # a3!=a4 -> .L60, b543==1, g572==0, s0>=g568 -> .L54
            (1, 1000, 0, 0, 20000, 0, 1, 1000, 0),        # now == secondary deadline -> .L54
            (1, 1000, 0, 0, 20000, 0, 1, 5999, 0),        # secondary diff == 4999 -> .L54
            (1, 1000, 0, 0, 20000, 0, 1, 6000, 0),        # secondary diff == 5000 -> .L53
            (1, 1000, 0, 0, 20000, 0, 1, 5500, 0),        # .L60, g572==0, s0<g568, diff=4500<=4999 -> .L54
            (1, 1000, 0, 0, 20000, 0, 1, 20000, 0),       # .L60, diff>4999 -> .L53
            (1, 1000, 0, 0, 20000, 0, 1, 20000, 2),       # .L60, g572!=0 -> .L61 -> .L53
        ):
            yield case((now_lo, now_hi, force), [
                *base,
                (arena + 0x2000 + 112, pack("<I", 50000)),
                (arena + 0x2000 + 120, pack("<II", g120, g124)),
                (arena + 0x2000 + 543, bytes([b543])),
                (arena + 0x2000 + 568, pack("<II", g568, g572)),
                (w31.RET_MAP["osi_slot_400"], pack("<I", s400)),
            ])
        return
    if name == "pm_coex_customized_wifi_time_slice":
        for b14, now_lo, now_hi, dur_lo, dur_hi in (
            (0, 1000, 0, 5000, 0),
            (1, 0xfffff000, 0, 0x2000, 0),
        ):
            yield case((now_lo, now_hi, dur_lo, dur_hi), [
                *base,
                (arena + 0x2000 + 14, bytes([b14])),
                (arena + 0x2000 + 64, pack("<I", 1500)),
            ])
        return
    if name == "pm_coex_update_rx_beacon_pti":
        for en, b543, b471, b470 in (
            (0, 0, 0, 0),
            (1, 0, 0, 0),
            (1, 1, 0, 0),
            (1, 1, 1, 0),
            (1, 1, 1, 1),
        ):
            yield case((en,), [
                *base,
                (arena + 0x2000 + 543, bytes([b543])),
                (arena + 0x2000 + 471, bytes([b471])),
                (arena + 0x2000 + 470, bytes([b470])),
            ])
        # The arena background is random, so the neighbours of each flag were
        # nonzero: write them explicitly. All three set with zero neighbours,
        # then each flag clear with its neighbours set.
        for b542_4, b543, b469_72, b471, b470 in (
            (0, 1, 0, 1, 1),
            (1, 0, 0, 1, 1),
            (0, 1, 1, 0, 1),
            (0, 1, 1, 1, 0),
        ):
            yield case((1,), [
                *base,
                (arena + 0x2000 + 469, bytes([b469_72, b470, b471, b469_72])),
                (arena + 0x2000 + 542, bytes([b542_4, b543, b542_4])),
            ])
        return
    # Wave 33: esf_buf.o (12 fns)
    if name in ("esf_buf_alloc_dynamic_default_handler", "esf_buf_alloc_default_handler", "esf_buf_recycle_default_handler"):
        for t in (0, 11, 255):
            yield case((t,), [*base])
        return
    if name == "esf_buf_alloc_dynamic":
        desc = arena + 0x1000
        alloc_buf = arena + 0x1100
        src_buf = arena + 0x1500
        # Domain (C3 snowball 07 audit, strength/audit-B.md; checked against libpp esf_buf.o):
        # callers are esf_buf_alloc (jump table: types 2/3/4/7 dynamic, 1 and 8 by config, 5/6/9/10
        # static; 0 and >10 go to esf_buf_alloc_default_handler, which always returns 0) and
        # esf_buf_setup_static (types 1/8/9/10, src 0). The descriptor is g_eb_list_desc[type]:
        # pad 36 for types 1/9/10, else 0; limit 32 for types 2/3/4, a config value (or 64) for 7,
        # (or 10) for 8, a config value (or 32) for 1, 2 for 10, 0 for 9 (with the cache-tx feature
        # cap, which an application may set in wifi_init_config_t: in domain by the coordinator's
        # 2026-12-18 ruling). Cases outside that are labelled beyond-domain.
        import domain_label

        def in_domain(btype, lim, pad):
            if btype in (2, 3, 4):
                return lim == 32 and pad == 0
            if btype in (1, 7, 8):
                return lim > 0 and pad == (36 if btype == 1 else 0)
            if btype == 10:
                return lim == 2 and pad == 36
            if btype == 9:
                # Coordinator ruling 2026-12-18: a hand-written wifi_init_config_t may set the
                # cache-tx feature cap, so esf_buf_setup_static allocates type 9 (limit 0, pad 36).
                return lim == 0 and pad == 36
            return False

        def dom(item, btype, lim, pad):
            if in_domain(btype, lim, pad):
                return item
            return item[0], domain_label.label(item[1], "type/limit/pad not a g_eb_list_desc entry reaching this function")
        for btype, cur, lim, pad, length, src, alloc_ret in (
            (1, 5, 5, 36, 64, 0, alloc_buf),        # limit reached
            (1, 0, 10, 36, 64, src_buf, alloc_buf), # normal internal + memcpy + deadbeef
            (7, 0, 0, 0, 32, 0, alloc_buf),         # type 7 -> osi_malloc (+360), no limit
            (10, 0, 10, 36, 4092, 0, alloc_buf),    # type 10 -> internal, len+pad > 0xffb
            (11, 0, 0, 0, 32, 0, 0),                # type 11 -> default handler, lim==0 fail
            (0, 1, 10, 0, 32, 0, 0),                # invalid type -> default handler returns 0 -> fail rollback (cur>0)
            (2, 0, 10, 0, 32, 0, 0),                # alloc returns NULL with cur==0 -> wait: after inc cur==1!
            (2, 0xffff, 0xffff, 0, 32, 0, 0),       # limit reached edge
        ):
            d = pack("<IIBBHHHHI", 0, 0x00002000, btype, 0, 0, pad, cur, lim, 0)[:20]
            yield dom(case((desc, length, src), [
                *base,
                (desc, d),
                (src_buf, bytes(range(64))),
                (w31.RET_MAP["osi_malloc_internal"], pack("<I", alloc_ret)),
                (w31.RET_MAP["osi_malloc"], pack("<I", alloc_ret)),
                (w31.RET_MAP["esf_buf_alloc_dynamic_default_handler"], pack("<I", 0)),
            ]), btype, lim, pad)
        # Type boundaries 4/5, 6/7 and 9 (with headroom on the +360 path), a used
        # count whose high byte is set while the limit is zero (both limit loads),
        # a descriptor word with its top byte set (the flags load at +64 sits next
        # to it), an odd span, and spans 0xffa/0xffb/0xffc around the guard write.
        for btype, cur, lim, pad, length, src, alloc_ret in (
            (4, 0, 10, 3, 61, src_buf, alloc_buf),
            (5, 0, 0, 2, 30, 0, alloc_buf),
            (6, 0, 0, 2, 30, 0, alloc_buf),
            (9, 0, 10, 5, 40, 0, alloc_buf),
            (8, 0x0100, 0, 1, 20, 0, alloc_buf),
            (1, 0x0100, 0, 1, 20, 0, 0),
            (1, 0, 10, 0x0a, 0xff0, 0, alloc_buf),
            (1, 0, 10, 0x0b, 0xff0, 0, alloc_buf),
            (1, 0, 10, 0x0c, 0xff0, 0, alloc_buf),
        ):
            d = pack("<IIBBHHHHI", 0, 0xa5002000, btype, 0, 0, pad, cur, lim, 0)[:20]
            yield dom(case((desc, length, src), [
                *base,
                (desc, d),
                (src_buf, bytes(range(64))),
                (w31.RET_MAP["osi_malloc_internal"], pack("<I", alloc_ret)),
                (w31.RET_MAP["osi_malloc"], pack("<I", alloc_ret)),
                (w31.RET_MAP["esf_buf_alloc_dynamic_default_handler"], pack("<I", 0)),
            ]), btype, lim, pad)
        # In-domain witnesses (descriptor word +4 as in g_eb_list_desc): wDev_IndicateFrame's type-7
        # RX buffer (src 0, limit 32 = the default dynamic RX buffer count) allocated and failing;
        # a type-2 allocation failing; type 10 from esf_buf_setup_static (2 x 600 bytes, src 0).
        for btype, word1, cur, lim, pad, length, src, alloc_ret in (
            (7, 0, 0, 32, 0, 600, 0, alloc_buf),
            (7, 0, 0, 32, 0, 600, 0, 0),
            (2, 0, 0, 32, 0, 64, src_buf, 0),
            (10, 0x00002000, 0, 2, 36, 600, 0, alloc_buf),
            (10, 0x00002000, 1, 2, 36, 600, 0, alloc_buf),
            # Type 9 from esf_buf_setup_static with the cache-tx cap (limit 0, pad 36, src 0,
            # length 1600 less the header room), allocated and failing.
            (9, 0x00002000, 0, 0, 36, 1564, 0, alloc_buf),
            (9, 0x00002000, 3, 0, 36, 1564, 0, 0),
            # wDev_IndicateFrame's type-7 copy of a frame spanning 3 RX descriptors:
            # esf_buf_alloc(NULL, 7, ndesc * pTxRx[952]) with pTxRx[952] = 1600 (pp_attach), so
            # len 4800 > 0xffb and 0x124 falls through to 0x128 (no guard word).
            (7, 0, 0, 32, 0, 4800, 0, alloc_buf),
        ):
            d = pack("<IIBBHHHHI", 0, word1, btype, 0, 0, pad, cur, lim, 0)[:20]
            yield case((desc, length, src), [
                *base,
                (desc, d),
                (src_buf, bytes(range(64))),
                (w31.RET_MAP["osi_malloc_internal"], pack("<I", alloc_ret)),
                (w31.RET_MAP["osi_malloc"], pack("<I", alloc_ret)),
                (w31.RET_MAP["esf_buf_alloc_dynamic_default_handler"], pack("<I", 0)),
            ])
        # 0x1d6's zero arm (C3 snowball 08, coordinator ruling 2026-12-19, in domain): an application
        # task's socket TX allocates a type-2 buffer (limit 32, used 0 -> 1 under g_wifi_global_lock)
        # while another task's esp_wifi_stop + esp_wifi_deinit runs esf_buf_free_static, which stores 0
        # to the used counter; the allocation then fails (in domain) and the undo finds 0. read_seq:
        # the counter reads 0 at 0x3c and 0 again at 0x1ca. Outcome: a skipped decrement only.
        d = pack("<IIBBHHHHI", 0, 0, 2, 0, 0, 0, 0, 32, 0)[:20]
        yield _targets.with_read_seq(case((desc, 64, 0), [
            *base,
            (desc, d),
            (src_buf, bytes(range(64))),
            (w31.RET_MAP["osi_malloc_internal"], pack("<I", 0)),
            (w31.RET_MAP["osi_malloc"], pack("<I", 0)),
            (w31.RET_MAP["esf_buf_alloc_dynamic_default_handler"], pack("<I", 0)),
        ]), {desc + 14: [0, 0]})
        return
    if name == "esf_buf_alloc":
        eb = arena + 0x1000
        in_desc = arena + 0x1080
        cb = arena + 0x10a0
        data_buf = arena + 0x1100
        src_buf = arena + 0x1200
        for btype, cfg8, cfg84, has_eb, src, def_ret in (
            (1, 1, 0, 0, src_buf, 0),  # type 1 dynamic
            (1, 0, 0, 1, src_buf, 0),  # type 1 static hit
            (1, 0, 0, 0, 0, 0),        # type 1 static empty
            (2, 0, 0, 0, 0, 0),        # type 2 dynamic
            (5, 0, 0, 1, 0, 0),        # type 5 static hit (in_desc=0)
            (8, 0, 1, 0, 0, 0),        # type 8 dynamic
            (8, 0, 0, 1, src_buf, 0),  # type 8 static hit
            (0, 0, 0, 0, 0, 0),        # invalid -> default returns 0
            (0, 0, 0, 0, 0, 1),        # invalid -> default returns 1 (dynamic)
            (0, 0, 0, 1, 0, 2),        # invalid -> default returns 2 (static)
        ):
            eb_list = bytearray(220)
            for i in range(11):
                head = eb if (has_eb and i == (btype if btype < 11 else 0)) else 0
                eb_list[i * 20:i * 20 + 20] = pack("<IIBBHHHHI", head, 0x2000, i, 0, 0, 36, 0, 10, 0)[:20]
            yield case((src, btype, 32), [
                *base,
                (arena + 0x2600, bytes(eb_list)),
                (arena + 0x3740 + 8, pack("<I", cfg8)),
                (arena + 0x3740 + 84, pack("<I", cfg84)),
                (eb + 4, pack("<I", in_desc if btype != 5 else 0)),
                (eb + 16, pack("<I", data_buf)),
                (eb + 40, pack("<II", 0, cb)),
                (in_desc, pack("<II", 0xabcd0000, data_buf)),
                (cb, pack("<II", 0x10, 0x20)),
                (src_buf, bytes(range(32))),
                (w31.RET_MAP["esf_buf_alloc_dynamic"], pack("<I", 0x40001234)),
                (w31.RET_MAP["esf_buf_alloc_default_handler"], pack("<I", def_ret)),
            ])
        return
    if name == "esf_buf_recycle":
        eb = arena + 0x1000
        cb = arena + 0x10a0
        yield case((0,), [*base])
        for btype, cfg8, cfg84, lim, cur, def_ret in (
            (1, 1, 0, 10, 2, 0), # type 1 dynamic with limit & cur>0
            (1, 1, 0, 0, 0, 0),  # type 1 dynamic no limit
            (1, 0, 0, 10, 2, 0), # type 1 static
            (2, 0, 0, 10, 0, 0), # type 2 dynamic cur==0
            (5, 0, 0, 0, 0, 0),  # type 5 static
            (8, 0, 1, 10, 1, 0), # type 8 dynamic
            (8, 0, 0, 10, 1, 0), # type 8 static
            (0, 0, 0, 0, 0, 0),  # invalid -> 0
            (11, 0, 0, 0, 0, 1), # invalid -> 1 (dynamic)
            (11, 0, 0, 0, 0, 2), # invalid -> 2 (static)
        ):
            eb_list = bytearray(220)
            for i in range(11):
                eb_list[i * 20:i * 20 + 20] = pack("<IIBBHHHHI", 0x40002220, 0, i, 0, 0, 36, cur, lim, 0)[:20]
            yield case((eb,), [
                *base,
                (arena + 0x2600, bytes(eb_list)),
                (arena + 0x3740 + 8, pack("<I", cfg8)),
                (arena + 0x3740 + 84, pack("<I", cfg84)),
                (eb + 20, pack("<H", 0x1234)),
                (eb + 26, bytes([btype])),
                (eb + 44, pack("<I", cb)),
                (cb, b"\xaa" * 36),
                (w31.RET_MAP["esf_buf_recycle_default_handler"], pack("<I", def_ret)),
            ])
        return
    if name == "esf_buf_setup_for_mesh":
        yield case((), [*base])
        return
    if name == "esf_buf_setup_static":
        for btype, cnt, size, alloc_ret in ((1, 0, 100, 0), (1, 2, 100, 0x40001000), (2, 1, 200, 0)):
            yield case((btype, cnt, size), [
                *base,
                (w31.RET_MAP["esf_buf_alloc_dynamic"], pack("<I", alloc_ret)),
            ])
        return
    if name == "esf_buf_free_static":
        eb1 = arena + 0x1000
        eb2 = arena + 0x1060
        cb1 = arena + 0x10c0
        for btype, has_list in ((11, 0), (1, 0), (1, 1), (5, 1)):
            eb_list = bytearray(220)
            if btype <= 10:
                eb_list[btype * 20:btype * 20 + 20] = pack("<IIBBHHHHI", eb1 if has_list else 0, 0, btype, 0, 0, 0, 3, 10, 0)[:20]
            yield case((btype,), [
                *base,
                (arena + 0x2600, bytes(eb_list)),
                (eb1 + 40, pack("<II", eb2, cb1)),
                (eb2 + 40, pack("<II", 0, cb1)),
                (cb1, b"\x55" * 36),
            ])
        return
    if name == "esf_buf_setdown":
        yield case((), [*base])
        return
    if name == "esf_buf_setup":
        for cfg4, cfg8, cfg12, cfg16, cfg20, cfg60, cfg84, cfg88, cache_en, st_rc in (
            (0, 0, 0, 0, 8, 0, 0, 0, 0, 0),       # all defaults, no cache, all succeed
            (32, 1, 16, 20, 8, 16, 1, 12, 1, 0),  # all non-default, dynamic tx/rx, cache on, all succeed
            (32, 1, 16, 0, 8, 16, 1, 0, 0, 0),    # dynamic tx/rx with cfg16==0, cfg88==0
            (32, 0, 16, 0, 8, 16, 0, 12, 1, 8),   # fail on btype=8
            (32, 0, 16, 0, 8, 16, 0, 12, 1, 1),   # fail on btype=1
            (32, 0, 16, 0, 8, 16, 0, 12, 1, 9),   # fail on btype=9
            (32, 0, 16, 0, 8, 16, 0, 12, 1, 10),  # fail on btype=10
        ):
            yield case((6,), [
                *base,
                (arena + 0x3740 + 4, pack("<H", cfg4)),
                (arena + 0x3740 + 8, pack("<I", cfg8)),
                (arena + 0x3740 + 12, pack("<H", cfg12)),
                (arena + 0x3740 + 16, pack("<H", cfg16)),
                (arena + 0x3740 + 20, pack("<I", cfg20)),
                (arena + 0x3740 + 60, pack("<H", cfg60)),
                (arena + 0x3740 + 84, pack("<I", cfg84)),
                (arena + 0x3740 + 88, pack("<I", cfg88)),
                (w31.RET_MAP["config_is_cache_tx_buf_enabled"], pack("<I", cache_en)),
                (w31.RET_MAP["esf_buf_setup_static"], pack("<I", st_rc)),
            ])
        return
    if name == "esf_buf_statis_dump":
        yield case((), [
            *base,
            (arena + 0x2900, bytes((i * 7 + 3) & 0xff for i in range(192))),
            (arena + 0x2600, bytes((i * 5 + 1) & 0xff for i in range(220))),
        ])
        return
    # Wave 33: pp_debug.o (19 fns)
    if name == "wifi_gpio_debug":
        for has_cb, a0, a1 in ((0, 1, 2), (1, 3, 4)):
            yield case((a0, a1), [
                *base,
                (arena + 0x2a88, pack("<I", _cb("wifi_gpio_debug_cb") if has_cb else 0)),
            ])
        return
    if name == "wifi_set_gpio_debug_cb":
        for cb in (0, 0x40012340):
            yield case((cb,), [*base, (arena + 0x2a88, pack("<I", 0xdeadbeef))])
        return
    if name in (
        "wifi_gpio_debug_max_event_get", "dbg_his_lmac_eb_show", "dbg_his_lmac_event_show",
        "dbg_his_lmac_int_show", "dbg_his_lmac_rx_show", "dbg_his_lmac_tx_show",
        "dbg_ebuf_loc_show", "dbg_perf_path_show", "dbg_perf_path_set", "dbg_lmac_init",
    ):
        yield case((), [*base])
        return
    if name in ("dbg_lmac_rxtx_statis_dump", "dbg_lmac_hw_statis_dump", "dbg_lmac_diag_statis_dump"):
        for seed in (0x12345678, 0x00000042):
            yield case((), [
                *base,
                (arena + 0x890, pack("<I", seed)),
                (arena + 0x2900, bytes((i * 11 + 5) & 0xff for i in range(192))),
            ])
        return
    if name == "dbg_lmac_ps_statis_dump":
        for num, den in ((500, 1000), (12345, 50000)):
            pm_cnt = bytearray(72)
            for i in range(0, 48, 4):
                pm_cnt[i:i + 4] = pack("<I", 10 + i)
            pm_cnt[48:56] = pack("<Q", num)
            pm_cnt[56:64] = pack("<Q", 77)
            pm_cnt[64:72] = pack("<Q", den)
            yield case((), [*base, (arena + 0x2a00, bytes(pm_cnt))])
        return
    if name == "dbg_lmac_ps_statis_reset":
        yield case((), [*base, (arena + 0x2a00, b"\xaa" * 72)])
        return
    if name == "dbg_lmac_statis_dump":
        for mask in (0, 1, 2, 4, 8, 16, 31):
            yield case((mask,), [*base])
        return
    if name == "dbg_perf_throughput_cal":
        for add_b, prev_tot, t_old, t_now in (
            (100, 50, 1000, 2000),       # elapsed < 8000000
            (250, 500, 1000, 9000000),   # elapsed >= 8000000 -> log + reset
        ):
            yield case((add_b,), [
                *base,
                (arena + 0x890, pack("<I", t_now)),
                (arena + 0x2a84, pack("<I", prev_tot)),
                (arena + 0x2a80, pack("<I", t_old)),
            ])
        return
    # Wave 34: hal_mac.o (57 fns)
    if name == "mac_tx_set_plcp0":
        txq, eb, cb = arena + 0x1000, arena + 0x1040, arena + 0x10c0
        for t20, flags, rate in (
            (1, 0x00000400, 5),         # t20 > 0, (flags & 1026) != 0
            (0, 0x00000080, 5),         # t20 <= 0, (flags&192)==128, (flags&1026)==0, !0x400000, !0x100000, !0x80000
            (0, 0x00000000, 20),        # rate in 16..31
            (0, 0x00400000, 5),         # rate < 16, (flags & 0x480000) == 0x400000
            (0, 0x00100000, 5),         # flags & 0x100000
            (0, 0x00080000, 5),         # flags & 0x80000
        ):
            yield case((txq,), [
                *base,
                (txq, pack("<IB", eb, 2)),
                (txq + 20, pack("<h", t20)),
                (eb + 4, pack("<I", 0x3fc12345)),
                (eb + 44, pack("<I", cb)),
                (cb, pack("<I", flags)),
                (cb + 12, bytes([rate])),
            ])
        # An incoming PLCP word with bit 0 clear and high bits set, flag words with
        # bit 0 (the neighbour of every tested mask), bits 5/8/9 (the 0x18 << 24
        # field), 0xc0/0x81 against the 0x80 test, the 0x480000 pair one bit at a
        # time, and rates 15/16/31/32 with field20 at 0 and -1.
        for t20, flags, rate, plcp_in, q in (
            (0, 0x00000001, 15, 0xfffffffe, 0),
            (-1, 0x00000081, 16, 0xfffffffe, 1),
            (0, 0x000000c0, 31, 0x7ffffff0, 2),
            (-1, 0x00000320, 32, 0xfffffffe, 3),
            (0, 0x00000121, 5, 0x00000000, 0),
            (0, 0x00480001, 5, 0xfffffffe, 1),
            (0, 0x00400001, 40, 0xfffffffe, 2),
            (0, 0x000c0201, 16, 0xfffffffe, 3),
            (0, 0x00380000, 15, 0xfffffffe, 0),
            (0, 0x00000003, 200, 0xfffffffe, 1),
            (2, 0x003ffffe, 15, 0xfffffffe, 2),
            (-32768, 0x0047ffff, 255, 0x12345670, 3),
            (0, 0x00000081, 5, 0xfffffffe, 0),
            (-1, 0x000000c0, 40, 0xfffffffe, 1),
        ):
            yield case((txq,), [
                *base,
                (txq, pack("<IB", eb, q)),
                (txq + 20, pack("<h", t20)),
                (eb + 4, pack("<I", plcp_in)),
                (eb + 44, pack("<I", cb)),
                (cb, pack("<I", flags)),
                (cb + 12, bytes([rate])),
            ])
        return
    if name == "mac_tx_set_duration":
        txq, eb, in_d, hdr, cb = arena + 0x1000, arena + 0x1040, arena + 0x10c0, arena + 0x1100, arena + 0x1140
        for flags in (0, 0x40000):
            yield case((txq,), [
                *base,
                (txq, pack("<IB", eb, 1)),
                (eb + 4, pack("<I", in_d)),
                (eb + 44, pack("<I", cb)),
                (in_d + 4, pack("<I", hdr)),
                (hdr, pack("<HHHHHH", 0, 0x1234, 0, 0, 0, 0x5678)),
                (cb, pack("<I", flags)),
            ])
        return
    if name == "mac_tx_set_pti":
        txq, eb, cb = arena + 0x1000, arena + 0x1040, arena + 0x10c0
        for pti in (2, 10):
            yield case((txq,), [
                *base,
                (txq, pack("<IB", eb, 1)),
                (eb + 44, pack("<I", cb)),
                (cb + 32, pack("<BBH", pti, 0, 0x123)),
            ])
        return
    if name == "hal_mac_tx_set_ppdu":
        yield case((arena + 0x1000, arena + 0x1100), [*base])
        return
    if name == "hal_mac_tx_config_timeout":
        txq = arena + 0x1000
        for q, to in ((0, 0x123), (2, 0xfff)):
            yield case((txq, to), [*base, (arena + 0x890, pack("<I", 0xabcd0000)), (txq + 4, bytes([q]))])
        return
    if name == "hal_mac_tx_config_edca":
        txq = arena + 0x1000
        for q, aifs, cw in ((0, 3, 15), (3, 7, 1023)):
            yield case((txq,), [*base, (arena + 0x890, pack("<I", 0x12345678)), (txq + 4, pack("<BBH", q, aifs, cw))])
        return
    if name in ("hal_mac_txq_enable", "hal_mac_txq_disable", "hal_mac_set_txq_invalid",
                "hal_mac_is_txq_valid", "hal_mac_is_txq_enabled", "hal_mac_tx_set_cca",
                "hal_mac_rx_set_base", "hal_mac_interrupt_clr_event", "hal_mac_clr_bssid",
                "hal_set_sta_beacon_filter", "hal_beacon_ie_crc_set",
                "hal_rx_disable_bssid_check", "hal_rx_enable_bssid_check"):
        for a0, seed in ((0, 0x00000000), (1, 0xffffffff), (2, 0xc00055aa)):
            yield case((a0,), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_mac_tx_get_blockack":
        out = arena + 0x1000
        for q, seed in ((0, 0x12345678), (2, 0xffffffff)):
            yield case((q, out), [*base, (arena + 0x890, pack("<I", seed))])
        # Per-address MMIO ("MMIO" opt-in), so the status and two bitmap words of
        # each queue come from distinct registers; a dirty output record.
        for q, seed in ((0, 0x12345678), (1, 0), (3, 0xa5a5a5a5), (4, 0x0f0f0f0f)):
            yield case((q, out), [
                *base,
                (arena + 0x890, pack("<I", seed)),
                (arena + 0x898, b"MMIO"),
                (out, b"\xcc" * 16),
            ])
        return
    if name in ("hal_random", "hal_now", "hal_mac_disable_low_rate", "hal_mac_enable_low_rate",
                "mac_rxbuf_init", "hal_disable_mac", "hal_mac_rx_read_rxdscrlast",
                "hal_mac_rx_read_rxdscrnext", "mac_txrx_init", "mac_last_rxbuf_init",
                "mac_rxbuf_disable", "hal_mac_is_dma_enable", "hal_mac_interrupt_get_event",
                "hal_mac_interrupt_clr_watchdog", "wDev_Mesh_Disable_Tsf", "hal_mac_init",
                "hal_mac_rx_enable", "hal_mac_rx_disable", "hal_enable_sta_beacon_filter",
                "hal_disable_sta_beacon_filter", "hal_enable_sta_dump_beacon"):
        for seed in (0x00000000, 0xffffffff, 0x12345678):
            yield case((), [
                *base,
                (arena + 0x890, pack("<I", seed)),
                (arena + 0x2a90, pack("<I", 0x3fc01234)),
                (w31.RET_MAP["pm_get_tx_blocks_retention_mask"], pack("<I", 0x00aa0000)),
            ])
        return
    if name == "hal_mac_is_low_rate_enabled":
        for seed in (0x00000000, 0x00000c00, 0x00000400, 0x00000fff):
            yield case((), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_enable_mac":
        for a0, a1, seed in ((0x1111, 0x2222, 0xffffffff), (0xaaaa, 0xbbbb, 0)):
            yield case((a0, a1), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_mac_set_rxq_policy":
        for q, en, seed in ((0, 0, 0xffffffff), (1, 1, 0)):
            yield case((q, en), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name in ("hal_deinit", "hal_init"):
        for seed in (0x00000001, 0xffffffff):
            yield case((), [
                *base,
                (arena + 0x890, pack("<I", seed)),
                (w31.RET_MAP["osi_slot_328"], pack("<I", 0x1234)),
            ])
        # The MAC-ready poll on 0x60033d14 bit 0 (hal_init 0x22..0x2a, hal_deinit 0x64..0x6c): the
        # body reads the register once for its read-modify-write, then polls; the first poll
        # finds the bit clear and the second set, so the loop runs once (verify.py read_seq).
        yield _targets.with_read_seq(case((), [
            *base,
            (arena + 0x890, pack("<I", 0x00000001)),
            (w31.RET_MAP["osi_slot_328"], pack("<I", 0x1234)),
        ]), {0x60033d14: [0x00000000, 0x00000000, 0x00000001]})
        if name == "hal_init":
            # _coex_pti_get stores a per-id priority (opt-in word), so the two PTI
            # bytes and which setter each reaches are observed; seeds with bit 0
            # set (the MAC-ready poll) and the other low bytes varied.
            # The last two use per-address MMIO words (seeds with bit 0 clear keep
            # bit 0 of 0x60033d14 set, so the poll ends, while 0x60033c6c and
            # 0x600330dc start with bit 0 clear), so each register
            # read-modify-write starts from a different word.
            for seed, per_addr in ((0x00000001, 0), (0x5a5a5a5b, 0), (0xfffffeff, 0), (0x10000001, 0),
                                   (0x00000000, 1), (0xa5a5a5a4, 1)):
                yield case((), [
                    *base,
                    (arena + 0x890, pack("<I", seed)),
                    (arena + 0x894, pack("<I", 0x50544921)),
                    (arena + 0x898, b"MMIO" if per_addr else b"\x00" * 4),
                    (w31.RET_MAP["osi_slot_328"], pack("<I", 0x1234)),
                ])
        return
    if name == "hal_mac_deinit":
        for seed in (0x00000000, 0x12340000):
            yield case((), [*base, (arena + 0x890, pack("<I", seed))])
        # The busy poll on 0x60033ca0 & 0x6000 (0x26..0x2e): one read for the read-modify-write,
        # then busy once and idle (verify.py read_seq).
        yield _targets.with_read_seq(case((), [*base, (arena + 0x890, pack("<I", 0x00000000))]),
                                     {0x60033ca0: [0x00000000, 0x00006000, 0x00000000]})
        return
    if name in ("hal_mac_set_addr", "hal_mac_set_bssid"):
        mac = arena + 0x1000
        for idx, seed in ((0, 0), (1, 0xffffffff)):
            yield case((idx, mac), [*base, (arena + 0x890, pack("<I", seed)), (mac, b"\x11\x22\x33\x44\x55\x66")])
        return
    if name == "hal_mac_rx_set_policy":
        for a0, a1, a2, a3 in (
            (3, 0, 0, 0),
            (0, 0, 0, 0),
            (1, 2, 1, 1),
            (2, 1, 2, 0),
        ):
            yield case((a0, a1, a2, a3), [*base, (arena + 0x890, pack("<I", 0x12345678))])
        # All-ones and all-zeros register seeds (so bit 0 beside each 0x110/0x10000
        # mask shows), every index, and the broadcast-BSSID path.
        for a0, a1, a2, a3, seed in (
            (0, 0, 0, 0, 0xffffffff), (1, 1, 0, 1, 0xffffffff), (2, 0, 1, 0, 0xffffffff),
            (0, 2, 1, 2, 0x00000000), (2, 5, 2, 0, 0xfffeffff), (1, 0, 3, 1, 0x00010001),
        ):
            yield case((a0, a1, a2, a3), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name in ("hal_mac_tsf_get_time", "hal_mac_tsf_reset"):
        for idx, seed in ((0, 0x12345678), (1, 0xffffffff), (2, 0)):
            yield case((idx,), [*base, (arena + 0x890, pack("<I", seed))])
        if name == "hal_mac_tsf_reset":
            # Zero and per-address register words for interfaces 0 and 1, so each
            # LOAD bit and the 0x3fffffff mask show.
            for idx, seed, per_addr in ((0, 0, 0), (1, 0, 0), (0, 0x5a5a5a5b, 1), (1, 0, 1), (0, 0xffffffff, 1)):
                yield case((idx,), [*base, (arena + 0x890, pack("<I", seed)),
                                    (arena + 0x898, b"MMIO" if per_addr else b"\x00" * 4)])
        if name == "hal_mac_tsf_get_time":
            # Per-address MMIO ("MMIO" opt-in): the TSF low and high words differ,
            # so the 64-bit result (a0:a1) shows which word lands where.
            for idx, seed in ((0, 0x12345678), (1, 0x12345678), (1, 0), (2, 0xffffffff), (3, 0)):
                yield case((idx,), [*base, (arena + 0x890, pack("<I", seed)), (arena + 0x898, b"MMIO")])
        return
    if name == "hal_get_tsf_time":
        for idx, seed in ((0, 0x12345678), (1, 0xffffffff)):
            yield case((idx,), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_mac_tsf_set_time":
        for idx in (0, 1, 2):
            yield case((idx, 0x11223344, 0x55667788), [*base, (arena + 0x890, pack("<I", 0))])
        return
    if name == "hal_mac_set_csi":
        for cfg24, en in ((0, 1), (1, 0), (1, 1)):
            yield case((en,), [
                *base,
                (arena + 0x890, pack("<I", 0x12345678)),
                (arena + 0x3740 + 24, pack("<I", cfg24)),
            ])
        return
    if name == "hal_beacon_ie_crc_get":
        out = arena + 0x1000
        for seed in (0x12345678, 0xdeadbeef):
            yield case((out,), [*base, (arena + 0x890, pack("<I", seed))])
        return
    if name == "hal_mac_ftm_get_t3":
        info = arena + 0x1000
        for w36, w40 in ((100, 10), (0x12345678, 0x55)):
            yield case((info,), [*base, (info + 36, pack("<II", w36, w40))])
        return
    # Wave 35: hal_tsf.o (80 fns)
    if name in (
        "hal_enable_sta_tsf", "hal_disable_sta_tsf", "hal_disable_softap_tsf",
        "hal_pwr_interrupt_get_event", "hal_tsf_timer_get_target", "hal_enable_sta_tbtt",
        "hal_disable_sta_tbtt", "hal_get_sta_next_tbtt", "hal_tsf_clear_soc_wakeup_request",
        "tsf_hal_set_tbtt_rf_ctrl_wait_cycles", "tsf_hal_set_timer_rf_ctrl_wait_cycles",
        "tsf_hal_clear_mac_modem_rf_power_state", "tsf_hal_get_mac_modem_rf_power_state",
        "tsf_hal_clear_soc_wakeup_request", "tsf_hal_map_tbtt_target_to_rx_frame",
        "tsf_hal_unmap_tbtt_target_to_rx_frame", "tsf_hal_set_tsf_time_deviation",
        "tsf_hal_set_tsf_time_deviation_sync_enable", "tsf_hal_set_tsf_time_deviation_sync_disable",
        "tsf_hal_set_rx_beacon_success_tsf_time_deviation_sync_enable",
        "tsf_hal_set_rx_beacon_success_tsf_time_deviation_sync_disable",
        "tsf_hal_set_rx_beacon_fail_tsf_time_deviation_sync_enable",
        "tsf_hal_set_rx_beacon_fail_tsf_time_deviation_sync_disable",
        "tsf_hal_set_rx_beacon_abort_tsf_time_deviation_sync_enable",
        "tsf_hal_set_rx_beacon_abort_tsf_time_deviation_sync_disable",
        "tsf_hal_set_rx_control_timestamp_use_tsf_enable",
        "tsf_hal_set_rx_control_timestamp_use_tsf_disable",
        "tsf_hal_select_rx_start_default_tsf", "tsf_hal_set_modem_close_rf_delay_cycles",
        "hal_tsf_get_tbttstart",
    ):
        for seed in (0x00000000, 0xffffffff, 0x12345678):
            yield case((), [
                *base,
                (arena + 0x890, pack("<I", seed)),
                (arena + 0x2aa0, pack("<II", 0x11223344, 0x55667788)),
            ])
        return
    if name in (
        "hal_pwr_interrupt_clr_event", "hal_enable_tsf_timer_wakeup", "hal_disable_tsf_timer_wakeup",
        "hal_enable_tsf_timer", "hal_disable_tsf_timer", "hal_set_sta_tbtt_interval",
        "hal_set_sta_tbtt_ahead_time", "hal_set_sta_light_sleep_wake_ahead_time",
        "hal_set_sta_tsf_wakeup", "tsf_hal_set_tsf_enable", "tsf_hal_set_tsf_disable",
        "tsf_hal_is_tsf_enabled", "tsf_hal_set_modem_wakeup_early_time",
        "tsf_hal_get_time", "tsf_hal_set_tbtt_enable", "tsf_hal_set_tbtt_disable",
        "tsf_hal_set_tbtt_intr_enable", "tsf_hal_set_tbtt_intr_disable",
        "tsf_hal_set_tbtt_soc_wakeup_enable", "tsf_hal_set_tbtt_soc_wakeup_disable",
        "tsf_hal_set_tbtt_modem_wakeup_enable", "tsf_hal_set_tbtt_modem_wakeup_disable",
        "tsf_hal_set_tbtt_rf_ctrl_enable", "tsf_hal_set_tbtt_rf_ctrl_disable",
        "tsf_hal_set_timer_enable", "tsf_hal_set_timer_disable",
        "tsf_hal_set_timer_intr_enable", "tsf_hal_set_timer_intr_disable",
        "tsf_hal_set_timer_soc_wakeup_enable", "tsf_hal_set_timer_soc_wakeup_disable",
        "tsf_hal_set_timer_modem_wakeup_enable", "tsf_hal_set_timer_modem_wakeup_disable",
        "tsf_hal_set_timer_rf_ctrl_enable", "tsf_hal_set_timer_rf_ctrl_disable",
    ):
        for idx in (0, 1, 2, 3, 4):
            yield case((idx,), [*base, (arena + 0x890, pack("<I", 0x12345678 if idx % 2 else 0xffffffff))])
        if name == "tsf_hal_get_time":
            # pp-round4: more counters above 3, where retail's tsf_hal_get_counter_value
            # stores nothing and the zero-initialised words are returned.
            for idx in (5, 0x80000000, 0xffffffff):
                yield case((idx,), [*base])
        return
    if name in (
        "hal_timer_update_by_rtc", "hal_set_sta_tsf", "hal_tsf_timer_set_target",
        "tsf_hal_set_tbtt_early_time", "tsf_hal_set_tbtt_interval", "tsf_hal_set_timer_target",
    ):
        for a0, fill in ((0, 0x12345608), (1, 0x12345678), (2, 0x12345608), (3, 0x12345678), (4, 0x12345608)):
            yield case((a0, 0x00123456), [*base, (arena + 0x890, pack("<I", fill))])
        return
    if name == "hal_get_sta_tsf":
        p0, p1 = arena + 0x1000, arena + 0x1004
        for a0, a1 in ((0, 0), (p0, 0), (0, p1), (p0, p1)):
            yield case((a0, a1), [*base, (arena + 0x890, pack("<I", 0x12345678))])
        return
    if name == "hal_set_sta_tbtt":
        yield case((0x11223344, 0x55667788, 0x28000, 0x100, 0x200), [*base, (arena + 0x890, pack("<I", 0xffffffff))])
        return
    if name == "hal_get_time_to_sta_next_tbtt":
        for tsf_lo, g280, seed in ((1000, 5000, 0x00000100), (6000, 5000, 0x00000100), (1000, 5000, 0x00000000)):
            yield case((), [
                *base,
                (arena + 0x890, pack("<I", seed)),
                (arena + 0x2000 + 280, pack("<I", g280)),
                (w31.RET_MAP["hal_get_sta_tsf"], pack("<I", tsf_lo)),
            ])
        return
    if name == "hal_is_sta_tsf_active":
        for b14, ret_lo, ret_hi in ((0, 0, 0), (1, 50, 0), (1, 5000, 0), (1, 50, 1)):
            yield case((), [
                *base,
                (arena + 0x890, pack("<I", 0)),
                (arena + 0x2000 + 14, bytes([b14])),
                (arena + 0x2000 + 44, pack("<II", 100, 200)),
                (arena + 0x2400 + 48, pack("<I", 300)),
                (w31.RET_MAP["hal_get_time_to_sta_next_tbtt"], pack("<I", (ret_hi << 16) | ret_lo)),
            ])
        return
    if name == "tsf_hal_get_counter_value":
        p1, p2 = arena + 0x1000, arena + 0x1004
        for idx, a1, a2 in ((0, 0, 0), (1, p1, 0), (2, 0, p2), (3, p1, p2), (4, p1, p2)):
            yield case((idx, a1, a2), [*base, (arena + 0x890, pack("<I", 0x12345678))])
        return
    if name in ("tsf_hal_set_counter_value", "tsf_hal_set_time", "tsf_hal_set_tbtt_start_time"):
        for idx in (0, 1, 2, 3, 4):
            yield case((idx, 0x11223344, 0x55667788), [*base, (arena + 0x890, pack("<I", 0x12345678))])
        return
    if name == "tsf_hal_get_timer_target":
        p1, p2 = arena + 0x1000, arena + 0x1004
        for idx, a1, a2 in (
            (0, 0, 0), (0, p1, 0), (0, 0, p2), (0, p1, p2),
            (1, 0, p2), (1, p1, p2), (2, 0, p2), (2, p1, p2),
            (3, 0, p2), (3, p1, p2), (4, p1, p2),
        ):
            yield case((idx, a1, a2), [*base, (arena + 0x890, pack("<I", 0x12345678))])
        return
    if name == "tsf_hal_get_tbtt_interval":
        p1 = arena + 0x1000
        for idx, ptr in ((0, 0), (0, p1), (1, p1), (2, p1), (3, p1), (4, p1)):
            yield case((idx, ptr), [*base, (arena + 0x890, pack("<I", 0x12345678))])
        return
    # Wave 36: hal_pwr.o (55 fns)
    if name.startswith("pwr_hal_"):
        if name == "pwr_hal_clear_intr_status":
            for v in (0, 1, 0x12345678):
                yield case((v,), [*base, (arena + 0x890, pack("<I", 0x5a5a5a5a))])
        else:
            for seed in (0, 0x12345678, 0xffffffff):
                yield case((), [*base, (arena + 0x890, pack("<I", seed))])
        return
    # Wave 36: pm_beacon_offset.o (32 fns)
    if name.startswith("empty_func_p_"):
        yield case((), [*base])
        return
    if name in ("pm_beacon_offset_is_sampling", "pm_beacon_offset_is_enabled"):
        slot = (arena + 0x2ab0) if name == "pm_beacon_offset_is_sampling" else (arena + 0x2b00)
        for v in (0, 1, 100):
            yield case((), [*base, (slot, pack("<H", v))])
        return
    if name in ("pm_beacon_offset_add_total_counter", "pm_beacon_offset_add_loss_counter"):
        off = 8 if "total" in name else 12
        for v in (0, 7, 0xffffffff):
            yield case((), [*base, (arena + 0x2ab0 + off, pack("<I", v))])
        return
    if name == "pm_beacon_offset_get_rx_beacon_success_rate":
        for tot, loss in ((100, 0), (100, 25), (10, 10)):
            yield case((), [*base, (arena + 0x2ab0 + 8, pack("<II", tot, loss))])
        return
    if name == "pm_beacon_offset_get_average":
        arr = arena + 0x1100
        cnt_p, avg_p = arena + 0x1000, arena + 0x1004
        for bcn_int, bcn_to, arr_vals in (
            (100 << 10, 2000, [0, 0, 0, 0]),
            (100 << 10, 2000, [0, 3, 0, 5]),
            (10 << 10, 50000, [2, 4, 6, 8]),
        ):
            yield case((0, 4, cnt_p, avg_p), [
                *base,
                (arena + 0x2000 + 52, pack("<I", bcn_int)),
                (arena + 0x2000 + 464, pack("<I", bcn_to)),
                (arena + 0x2ab0 + 4, pack("<I", arr)),
                (arr, pack("<4H", *arr_vals)),
                (cnt_p, pack("<H", 0)),
                (avg_p, pack("<I", 0)),
            ])
        return
    if name == "pm_beacon_offset_get_expect":
        params_p = arena + 0x1200
        for avg_cnt, bcn_cfg, ratio, max_cnt, dtim in (
            (0, 100, 0x3f800000, 0x41200000, 0),
            (50, 100, 0x3f800000, 0x41200000, 2),
            (100, 100, 0x3f800000, 0x41200000, 0),
            (50, 100, 0x3f000000, 0x40000000, 1),
        ):
            yield case((1, 5, 0x40a00000, ratio, params_p), [
                *base,
                (arena + 0x2000 + 464, pack("<I", 2000)),
                (arena + 0x2000 + 390, pack("<h", dtim)),
                (arena + 0x2b00, pack("<H", bcn_cfg)),
                (params_p + 20, pack("<II", max_cnt, 0x41a00000)),
                (w31.RET_MAP["pm_beacon_offset_get_average"], pack("<I", avg_cnt)),
            ])
        return
    if name == "pm_beacon_offset_get_params":
        for bcn_cfg, avg_cnt, tot, exp_cfg, cfg2, cfg3, pm4b, bcn_to in (
            (100, 50, 100, 0, 1, 90, 1, 2000),
            (100, 100, 50, 0, 1, 90, 1, 2000),
            (100, 100, 100, 0, 1, 90, 1, 2000),
            (100, 100, 100, 1, 1, 90, 1, 2000),
            (100, 100, 100, 1, 0, 90, 1, 2000),
            (100, 100, 100, 1, 1, 90, 0, 2000),
            (100, 100, 100, 2, 1, 90, 1, 300000),
            # Winner at first_bin 2 (beacon_offset = 2 << 10).
            (100, 100, 100, 3, 1, 90, 1, 2000),
            (100, 100, 200, 3, 0, 80, 1, 5000),
            # loss-timeout window of exactly 255 and 256 (duration >> 10 + 1 + bin_count 1).
            (100, 100, 100, 1, 1, 90, 1, 253 << 10),
            (100, 100, 100, 1, 1, 90, 1, 254 << 10),
            # percent (85 or 95 from the stub's probability) equal to and one above standard.
            (100, 100, 100, 1, 1, 85, 1, 2000),
            (100, 100, 100, 1, 1, 86, 1, 2000),
            (100, 100, 100, 2, 1, 95, 1, 2000),
            (100, 100, 100, 2, 1, 96, 1, 2000),
            # get_average accumulating onto the caller's count (stub flag 0x10000):
            # the count must start at 0 to match sample_period.
            (100, 0x10000 | 100, 100, 1, 1, 90, 1, 2000),
        ):
            yield case((tot,), [
                *base,
                (arena + 0x2000 + 52, pack("<I", 4 << 10)),
                (arena + 0x2000 + 464, pack("<I", bcn_to)),
                (arena + 0x2400 + 0x4b, bytes([pm4b])),
                (arena + 0x2b00, pack("<HBB", bcn_cfg, cfg2, cfg3)),
                (w31.RET_MAP["pm_beacon_offset_get_average"], pack("<I", avg_cnt)),
                (w31.RET_MAP["pm_beacon_offset_get_expect"], pack("<I", exp_cfg)),
            ])
        return
    if name == "pm_beacon_offset_sample":
        arr = arena + 0x1100
        for rem, t_lo, t_hi, prev in (
            (0, 1000, 0, 0),
            (2, 0, 0, 0),
            (2, 1000, 0, 1000),
            (2, 1000, 1, 1000),
            (2, 2000, 0, 1000),
            (1, 2000, 0, 1000),
        ):
            yield case((2048,), [
                *base,
                (arena + 0x890, pack("<I", 5000)),
                (arena + 0x2000 + 52, pack("<I", 100)),
                (arena + 0x2000 + 96, pack("<II", t_lo, t_hi)),
                (arena + 0x2ab0, pack("<HHI", rem, 0, arr)),
                (arena + 0x2b10, pack("<II", prev, 5)),
            ])
        return
    if name == "pm_beacon_offset_configure":
        cfg_p = arena + 0x1000
        for period in (0, 100):
            yield case((cfg_p,), [*base, (cfg_p, pack("<HBBB", period, 2, 95, 5))])
        return
    if name == "pm_beacon_offset_set_rx_beacon_standard":
        for v in (80, 95):
            yield case((v,), [*base, (arena + 0x2b00 + 3, bytes([90]))])
        return
    if name == "pm_beacon_offset_reset":
        for buf_p in (0, arena + 0x1100):
            yield case((), [
                *base,
                (arena + 0x2400 + 0x3d, bytes([7])),
                (arena + 0x2ab0, pack("<HHI", 5, 0, buf_p)),
            ])
        return
    if name in ("pm_beacon_offset_init", "pm_beacon_offset_deinit"):
        yield case((), [*base])
        return
    if name == "pm_beacon_offset_sample_start":
        for cur_rem, cfg_p, bcn_int, alloc_ret in (
            (1, 100, 100 << 10, arena + 0x1100),
            (0, 0, 100 << 10, arena + 0x1100),
            (0, 100, 300 << 10, arena + 0x1100),
            (0, 100, 10 << 10, 0),
            (0, 100, 10 << 10, arena + 0x1100),
        ):
            yield case((), [
                *base,
                (arena + 0x2000 + 52, pack("<I", bcn_int)),
                (arena + 0x2ab0, pack("<H", cur_rem)),
                (arena + 0x2b00, pack("<H", cfg_p)),
                (w31.RET_MAP["osi_slot_172"], pack("<I", alloc_ret)),
            ])
        return
    if name in ("pm_beacon_offset_resample_timeout_process", "pm_beacon_offset_resample_timeout"):
        yield case((arena + 0x1000,), [*base])
        return
    if name == "pm_beacon_offset_check":
        tsf_p = arena + 0x1000
        for cfg0, done73, tot, dtim, rate, b44, b72, flag36, arg_p in (
            (0, 0, 0, 1, 0x3f800000, 0x3f800000, 0, 0, 0),
            (10, 0, 0, 1, 0x3f800000, 0x3f800000, 0, 1, 0),
            (10, 1, 5, 1, 0x3f800000, 0x3f800000, 0, 3, tsf_p),
            (10, 1, 20, 1, 0x3e800000, 0x3f800000, 0, 0, tsf_p),
            (10, 1, 20, 1, 0x3f400000, 0x3f800000, 0, 0, tsf_p),
            (10, 1, 20, 1, 0x3f400000, 0x3f800000, 1, 0, tsf_p),
            (10, 1, 20, 1, 0x3f780000, 0x3f800000, 0, 2, tsf_p),
            (10, 0, 20, 1, 0x3f780000, 0x3f800000, 0, 2, tsf_p),
        ):
            yield case((arg_p, 5000), [
                *base,
                (tsf_p, pack("<II", 111, 222)),
                (arena + 0x2000 + 96, pack("<II", 1000, 0)),
                (arena + 0x2000 + 390, pack("<h", dtim)),
                (arena + 0x2b00, pack("<HBBB", cfg0, 0, 0, 10)),
                (arena + 0x2ab0 + 8, pack("<I", tot)),
                (arena + 0x2ab0 + 36, pack("<I", flag36)),
                (arena + 0x2ab0 + 44, pack("<I", b44)),
                (arena + 0x2ab0 + 72, bytes([b72, done73])),
                (w31.RET_MAP["pm_beacon_offset_get_rx_beacon_success_rate"], pack("<I", rate)),
            ])
        return
    if name in ("pm_beacon_offset_funcs_init", "pm_beacon_offset_funcs_empty_init"):
        tbl = arena + 0x1200
        yield case((), [*base, (arena + 0x3430, pack("<I", tbl))])
        return
    if name == "pm_funcs_init":
        for ret_p in (0, arena + 0x1200):
            yield case((), [*base, (w31.RET_MAP["osi_slot_352"], pack("<I", ret_p))])
        return
    if name == "pm_funcs_deinit":
        for cur_p in (0, arena + 0x1200):
            yield case((), [*base, (arena + 0x3430, pack("<I", cur_p))])
        return
    # Wave 37: if_hwctrl.o (107 fns)
    if name in ("bb_intr_handl", "ic_enable_sniffer", "ic_disable_sniffer", "ic_bb_check_noise_init",
                "ic_deinit", "ic_set_interrupt_handler", "ic_clear_interrupt_handler",
                "ic_enable_rx", "ic_disable_rx", "ic_stop_sw_txq", "ic_mac_deinit"):
        for seed in (0x00000000, 0xffffffff):
            yield case((), [*base, (arena + 0x890, pack("<I", seed)), (arena + 0x2b60 + 52, pack("<I", 3))])
        return
    if name in ("ic_get_addr", "ic_get_ptk_alg", "ic_del_ptk_and_gtk_alg", "ic_mac_init", "esp_mesh_set_6m_rate"):
        for a0 in (0, 1, 2, 3):
            yield case((a0,), [*base, (arena + 0x2b20 + 8, pack("<H", 0x1234)), (arena + 0x2b20 + 18, pack("<H", 0x5678))])
        return
    if name == "ic_interface_enabled":
        for mask, idx in ((0x00, 0), (0x01, 0), (0x02, 1), (0x05, 2)):
            yield case((idx,), [*base, (arena + 0x2a90 + 49, bytes([mask]))])
        return
    if name == "ic_is_pure_sta":
        for b6, b7 in ((0, 0), (0, 1), (1, 0), (1, 1)):
            yield case((1,), [*base, (arena + 0x2b20 + 10 + 6, bytes([b6, b7]))])
        return
    if name == "ic_disable_crypto":
        for a0, a1 in ((0, 0), (1, 0), (1, 1)):
            yield case((a0, a1), [*base, (arena + 0x2b20 + 18, pack("<H", 0xabcd))])
        return
    if name == "ic_set_key":
        for ifx, alg, idx in ((0, 3, 4), (1, 0, 2), (1, 5, 2), (2, 2, 0)):
            yield case((ifx, alg, 0x11, 0x22, idx, 0x33, 0x44, 0x55), [*base, (arena + 0x2b20 + 18, pack("<H", 0x9999))])
        # arity-crossarchive-01: a3 and a5 are the key and MAC buffers wDev_Insert_KeyEntry takes.
        key, mac = arena + 0x1800, arena + 0x1840
        yield case((1, 3, 0x11, key, 4, mac, 0x44, 0x55), [*base, (arena + 0x2b20 + 18, pack("<H", 0x9999)),
                                                         (key, bytes(range(32))), (mac, b"\x11\x22\x33\x44\x55\x66")])
        return
    if name == "ic_get_key":
        p0, p1, p2, p3 = arena + 0x1000, arena + 0x1004, arena + 0x1008, arena + 0x1010
        yield case((p0, p1, p2, p3, 4, 1, 0), [*base])
        # arity-crossarchive-01: a5 is the MAC buffer hal_crypto_get_key_entry takes.
        yield case((p0, p1, p2, p3, 4, arena + 0x1800, 6), [*base, (arena + 0x1800, b"\x11\x22\x33\x44\x55\x66")])
        return
    if name == "ic_obtain_key":
        mac = arena + 0x1000
        for valid_idx, cfg, mbytes in (
            (0, 0, b"\x11\x22\x33\x44\x55\x66"),
            (6, 0x00010203, b"\x11\x22\x33\x44\x55\x66"),
            (6, 0x00010204, b"\x11\x22\x33\x44\x55\x66"),
            (6, 0x00010303, b"\x11\x22\x33\x44\x55\x66"),
            (6, 0x00020203, b"\x11\x22\x33\x44\x55\x66"),
            (6, 0x00010203, b"\x11\x22\x33\x44\x55\x77"),
        ):
            yield case((3, 2, 1, mac, 0, 1), [
                *base,
                (mac, mbytes),
                (w31.RET_MAP["hal_crypto_is_key_valid"], pack("<I", valid_idx)),
                (w31.RET_MAP["ic_get_key"], pack("<I", cfg)),
            ])
        # arity-crossarchive-01: a4 is a buffer (its retail caller passes an address),
        # forwarded to ic_get_key as a5.
        yield case((3, 2, 1, mac, arena + 0x1800, 1), [
            *base, (mac, b"\x11\x22\x33\x44\x55\x66"), (arena + 0x1800, bytes(range(16))),
            (w31.RET_MAP["hal_crypto_is_key_valid"], pack("<I", 6)),
            (w31.RET_MAP["ic_get_key"], pack("<I", 0x00010203)),
        ])
        return
    if name == "ic_get_rssi":
        trc = arena + 0x1300
        for ptr, rssi, nf in ((0, 0, 0), (trc, 200, 10), (trc, 50, 150)):
            yield case((0,), [
                *base,
                (trc + 3, bytes([rssi])),
                (arena + 0x2a90 + 46, bytes([nf])),
                (w31.RET_MAP["rc_get_trc"], pack("<I", ptr)),
            ])
        return
    if name in ("ic_tx_pkt", "ic_register_promis_rx_cb", "ic_register_config_cb",
                "ic_register_pm_tx_null_cb", "ic_register_net80211_tx_cb",
                "ic_register_timer_cb", "ic_set_current_channel"):
        for a0, ret in ((0, 0), (arena + 0x1000, 0), (arena + 0x1000, 1)):
            yield case((a0,), [*base, (w31.RET_MAP["ppRegisterPromisRxCallback"], pack("<I", ret))])
        return
    if name == "ic_set_vif":
        mac = arena + 0x1000
        for ifx, op, mask in (
            (0, 2, 0), (0, 0, 0), (1, 0, 0), (3, 0, 0), (2, 0, 0), (8, 0, 0),
            (0, 1, 0x01), (0, 1, 0x03), (1, 1, 0x02), (3, 1, 0x08), (2, 1, 0x00), (0, 9, 0),
        ):
            yield case((ifx, op, mac, 1, 2, 0), [
                *base,
                (mac, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (arena + 0x890, pack("<I", 0x80000000 if op == 1 else 0)),
                (arena + 0x2a90 + 49, bytes([mask])),
            ])
        return
    if name == "ic_add_rx_ba":
        yield case((1, 2, 3, 4, 5, 6), [*base])
        # arity-crossarchive-01: a2 is the peer MAC hal_agreement_add_rx_ba dereferences.
        yield case((1, 2, arena + 0x1800, 4, 5, 6), [*base, (arena + 0x1800, b"\x11\x22\x33\x44\x55\x66")])
        return
    if name == "ic_ampdu_op":
        for op in (0, 1, 2):
            yield case((0, 1, 2, op), [*base, (w31.RET_MAP["rc_get_trc_by_index"], pack("<I", arena + 0x1300))])
        return
    if name == "ic_set_trc":
        arg, trc, ext = arena + 0x1000, arena + 0x1300, arena + 0x1400
        for en, ifx, rc_ret, mesh_st, mesh_rt, ext_p, ext0 in (
            (0, 0, trc, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0),
            (1, 0, trc, 0, 0, 0, 0),
            (1, 0, trc, 1, 0, ext, 0),
            (1, 0, trc, 1, 1, ext, 1),
            (1, 1, trc, 1, 0, ext, 1),
        ):
            yield case((arg,), [
                *base,
                (arg, pack("<BBHIIBBHIHBB", en, ifx, 0, 0x1234, 2, 3, 4, 5, 10, 0, 0, 0)),
                (arg + 20, pack("<I", ext_p)),
                (arg + 24, bytes([1, 2, 0x1f])),
                (ext, bytes([ext0, 7])),
                (arena + 0x2b50, bytes([1])),
                (arena + 0x3be4, bytes([mesh_st])),
                (arena + 0x367c, bytes([mesh_rt])),
                (w31.RET_MAP["rc_enable_trc"], pack("<I", rc_ret)),
            ])
        # Distinct bytes beside every field the body reads (p[2], p[9], p[11], the
        # flags byte p[10]), an AMPDU byte whose two fields differ under shifts and
        # masks, distinct per-interface no_11b_rate, s_is_6m and mesh flags
        # (if_ctrl, s_is_6m and g_mesh_* at arena + 0x2b20/0x2b50/0x2b54/0x2b58), and
        # p+16 values whose mode (+96, low byte) lands on 127, 128, 255 and 0.
        if_rates = b"".join(bytes([0, 0, 0, 0, 0, 0, 0, 0x30 + i, 0, 0]) for i in range(4))
        for en, ifx, mode_in, ampdu, flags, mesh_st, mesh_rt in (
            (1, 0, 31, 0x16, 0x5a, 0, 0),
            (1, 0, 32, 0x09, 0xa5, 1, 1),
            (1, 1, 159, 0x16, 0x01, 1, 1),
            (1, 2, 160, 0x0d, 0x80, 0, 0),
            (1, 0, 0xffffff9f, 0x1e, 0x7f, 1, 0),
        ):
            yield case((arg,), [
                *base,
                (arg, bytes([en, ifx, 3 - ifx, 0x77]) + pack("<I", 0x1234)
                 + bytes([2, 0x9a, flags, 0xbc, 3, 0xde, 0xee, 0xef]) + pack("<I", mode_in)),
                (arg + 20, pack("<I", 0)),
                (arg + 24, bytes([0x41, 0x52, ampdu, 0x63])),
                (arena + 0x2b20, if_rates),
                (arena + 0x2b50, bytes([0x26])),
                (arena + 0x2b54, bytes([mesh_st])),
                (arena + 0x2b58, bytes([mesh_rt])),
                (w31.RET_MAP["rc_enable_trc"], pack("<I", trc)),
            ])
        return
    if name == "ic_init":
        for pp_rc, rx_rc, pm_en in ((1, 0, 0), (0, 2, 0), (0, 0, 0), (0, 0, 1)):
            yield case((1, 2, 3), [
                *base,
                (arena + 0x3740 + 72, bytes([pm_en])),
                (w31.RET_MAP["pp_attach"], pack("<I", pp_rc)),
                (w31.RET_MAP["wDev_Rxbuf_Init"], pack("<I", rx_rc)),
            ])
        return
    if name == "ic_set_mac":
        mac = arena + 0x1000
        for ifx in (0, 3, 4):
            yield case((ifx, mac), [*base, (mac, b"\x11\x22\x33\x44\x55\x66")])
        return
    if name == "ic_set_rx_policy_ubssid_check":
        for ifx in (0, 3, 4):
            yield case((ifx, 1), [*base])
        return
    if name == "ic_set_rx_policy":
        yield case((0, 1, 2), [*base])
        # arity-crossarchive-01: callers set a0..a3; hal_mac_rx_set_policy reads all four.
        yield case((0, 1, 2, 3), [*base])
        return
    if name == "ic_update_trc_params":
        for trc_p in (0, arena + 0x1300):
            yield case((0, 1, 5, 0x1b), [*base, (w31.RET_MAP["rc_get_trc_by_index"], pack("<I", trc_p))])
        return
    if name == "ic_csi_set_config":
        cfg = arena + 0x1000
        for b7 in (0, 1):
            yield case((cfg,), [
                *base,
                (arena + 0x890, pack("<I", 0xffffffff if b7 == 0 else 0)),
                (cfg, bytes([1, 2, 3, 4, 5, 6, 7, b7])),
            ])
        return
    if name == "ic_update_sta_tsf":
        for a0, a1, a2 in ((100, 200, 0), (100, 0xffffffff, 5)):
            yield case((a0, a1, a2), [*base, (arena + 0x890, pack("<I", 5000))])
        return
    if name == "ic_update_light_sleep_wake_ahead_time":
        for active in (0, 1):
            yield case((300,), [
                *base,
                (arena + 0x2000 + 14, bytes([active])),
                (arena + 0x2000 + 44, pack("<I", 100)),
                (arena + 0x2400 + 44, pack("<I", 50)),
            ])
        return
    if name in ("ic_beacon_offset_configure", "ic_beacon_offset_set_rx_beacon_standard"):
        tbl = arena + 0x1200
        off = 20 if name == "ic_beacon_offset_configure" else 28
        for fn_p in (0, _cb("pm_beacon_offset_configure")):
            yield case((0x12,), [*base, (arena + 0x3430, pack("<I", tbl)), (tbl + off, pack("<I", fn_p))])
        return
    if name == "ic_update_listen_interval":
        for is_open in (0, 1):
            yield case((3,), [*base, (w31.RET_MAP["pm_is_open"], pack("<I", is_open))])
        return
    # Remaining 62 pure tail-call wrappers in if_hwctrl.o
    if name.startswith(("ic_", "esp_wifi_internal_free_rx_buffer")):
        for a0 in (0, 1, 0x12345678):
            yield case((a0, 2, 3, 4), [*base])
        # arity-crossarchive-01: the wrappers whose callee takes a pointer (or a fifth
        # register) get one more case with fixture buffers there, as retail callers pass
        # (evidence/arity-crossarchive-01/wifi/prototype-changes.json).
        ptrs = ARITY_WRAPPER_PTRS.get(name)
        if ptrs is not None:
            args = [0x12345678, 2, 3, 4] + ([5] if name == "ic_set_ac_param" else [])
            for k in ptrs:
                args[k] = arena + 0x1800 + 0x40 * k
            yield case(tuple(args), [*base, *[(arena + 0x1800 + 0x40 * k, bytes(range(0x40))) for k in ptrs]])
        return
    # Wave 38: trc.o (74 fns — 68 global + 6 local)
    trc_obj = arena + 0x1000
    pkt_obj = arena + 0x1200
    tx_stat = arena + 0x1300
    sched_arr = arena + 0x1400  # 14 * 12 = 168B synthetic schedule table
    # Build 14 12-byte schedule entries: [rate0, cnt0, rate1, cnt1, rate2, cnt2, rate3, cnt3, rts, per_max, idx, 0]
    synth_sched = b"".join(
        bytes([0x10 + (13 - i), 2, 0x0b, 2, 0x06, 3, 0x00, 25, 0x20, 0x40 + i, i, 0])
        for i in range(14)
    )
    trc_base_writes = [
        *base,
        (sched_arr, synth_sched),
        # Initialize trc_ctl (+24=5, +25=5)
        (arena + 0x2c20, bytes([0]*24 + [5, 5, 0, 0])),
        # Initialize trc_obj with valid sched pointers (+116 = rate2sched fn ptr)
        (trc_obj + 96, pack("<IIIIII", sched_arr + 24, sched_arr, sched_arr + 120, sched_arr + 24, sched_arr, _cb("rc11NRate2SchedIdx"))),
        (trc_obj + 120, pack("<H", 6490)),
        (trc_obj + 128, bytes([0, 0, 10, 0])),
    ]
    if name == "rc11BRate2SchedIdx":
        # Table indices the shared rate list skips (4, 24-30, 32-40) and rates past
        # the 43-entry table: each 0xff entry is otherwise unobserved.
        for r in (4, *range(24, 31), *range(32, 41), 44, 128, 254):
            yield case((r,), [*trc_base_writes])
    if name in ("rc11BRate2SchedIdx", "rc11GRate2SchedIdx", "rc11NRate2SchedIdx", "rcLoRaRate2SchedIdx"):
        for r in (0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 31, 41, 42, 43, 255):
            yield case((r,), [*trc_base_writes])
        if name == "rc11GRate2SchedIdx":
            # Table indices the shared rate list skips (4, 24-30, 32-40) and rates
            # past the 43-entry table: each 0xff entry is otherwise unobserved.
            for r in (4, *range(24, 31), *range(32, 41), 44, 128, 254):
                yield case((r,), [*trc_base_writes])
        return
    if name == "rx11NRate2AMPDULimit":
        for r in (0, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 31, 32, 255):
            yield case((r,), [*trc_base_writes])
        # The second half of the table (rates 25-30) was never read.
        for r in range(25, 31):
            yield case((r,), [*trc_base_writes])
        return
    if name in ("rcGet11BHighestRateIdx", "rcGet11GHighestRateIdx", "rcGet11NHighestRateIdx"):
        for r in (0, 1, 2, 4, 5, 11, 12, 13, 18, 22, 24, 26, 36, 39, 48, 52, 54, 65, 72, 78, 96, 104, 108, 117, 130, 144, 255):
            yield case((r,), [*trc_base_writes])
        return
    if name == "rcGetDefaultHigestRateIdx":
        for v in (0, 1, 2, 4, 5, 12, 255):
            yield case((trc_obj,), [*trc_base_writes, (trc_obj + 130, bytes([v]))])
        return
    if name == "rcGetHighestRateIdx":
        for t130, mode, rate in ((0, 0, 0), (0, 1, 11), (1, 1, 11), (2, 2, 54), (3, 3, 72), (4, 4, 10), (6, 7, 12)):
            yield case((trc_obj, mode, rate), [
                *trc_base_writes,
                (trc_obj + 130, bytes([t130])),
                (w31.RET_MAP["rcGet11BHighestRateIdx"], pack("<I", 1)),
                (w31.RET_MAP["rcGet11GHighestRateIdx"], pack("<I", 2)),
                (w31.RET_MAP["rcGet11NHighestRateIdx"], pack("<I", 3)),
                (w31.RET_MAP["rcGetDefaultHigestRateIdx"], pack("<I", 4)),
            ])
        return
    if name == "rcBuildIndex":
        for cnt in (1, 2, 6, 14):
            yield case((sched_arr, cnt), [*trc_base_writes])
        return
    if name == "trc_calc_duration":
        for rate, length in ((0, 100), (100, 100), (500, 100), (11, 500)):
            yield case((rate, length), [*trc_base_writes])
        return
    if name in ("trcAmpduSetState", "trc_SetTxAmpduState", "trc_isAmpduOn", "trc_isTxAmpduOperational",
                "trc_onScanStart", "trc_onScanDone"):
        for st, cur, flg in ((0, 0, 0), (1, 1, 1), (2, 2, 3), (1, 2, 0xff)):
            args = (trc_obj, st) if name in ("trcAmpduSetState", "trc_SetTxAmpduState") else (trc_obj,)
            yield case(args, [
                *trc_base_writes,
                (trc_obj + 14, bytes([cur])),
                (trc_obj + 16, bytes([flg])),
                (trc_obj + 25, bytes([flg])),
            ])
        return
    if name == "trc_tid_isTxAmpduOperational":
        for tid, v in ((0, 0), (3, 1), (7, 0xff)):
            yield case((trc_obj, tid), [*trc_base_writes, (trc_obj + 16 + tid, bytes([v]))])
        # Per-TID state bytes at trc +17 + tid: the operational value 2 at the TID's own
        # byte only, at a neighbour only, and the near misses 1 and 3.
        for tid in range(8):
            for at, v in ((0, 2), (-1, 2), (1, 2), (0, 1), (0, 3)):
                states = bytearray([0] * 10)
                states[1 + tid + at] = v
                yield case((trc_obj, tid), [*trc_base_writes, (trc_obj + 16, bytes(states))])
        return
    if name in ("rcSetTxAmpduLimit", "rcClearCurStat", "rcClearCurSched", "rcClearCurAMPDUSched"):
        for lim in (0, 6490, 50000, 65535):
            args = (trc_obj, lim) if name == "rcSetTxAmpduLimit" else (trc_obj,)
            yield case(args, [
                *trc_base_writes,
                (trc_obj + 44, b"\x55" * 40),
                (trc_obj + 120, pack("<H", 19200)),
            ])
        return
    if name == "rcUpdateAMPDUParam":
        for a1, a2, a3 in product((0, 1, 2, 3, 4, 6), (0, 1, 2, 3, 4), (0, 5, 6, 7)):
            yield case((trc_obj, a1, a2, a3), [*trc_base_writes])
        return
    if name == "rcSetBarRate":
        for en in (0, 1, 2):
            yield case((trc_obj, en), [*trc_base_writes])
        return
    if name in ("rc_get_default_sched", "rc_get_G6M_sched", "rc_get_mask", "rc_only_sta_trc", "rcAttach", "trc_onDisconnect"):
        for m0, m4, m20 in ((0, 0, 0), (1, 0, 1), (1, 2, 3), (0, 4, 4)):
            yield case((), [
                *trc_base_writes,
                (arena + 0x2c20, pack("<IIIIII", m0, m4, 0, 0, 0, m20)),
            ])
        return
    if name in ("TRC_AMPDU_PER_DOWN_THRESHOLD", "TRC_AMPDU_PER_UP_THRESHOLD"):
        for idx, rssi_m in product((0, 18, 19, 20, 21, 22, 23, 24, 30, 31, 32), (-5, 0, 5, 15)):
            yield case((trc_obj,), [
                *trc_base_writes,
                (trc_obj + 13, bytes([idx])),
                (w31.RET_MAP["rssi_margin"], pack("<i", rssi_m)),
            ])
        return
    if name == "TRC_PER_IS_GOOD":
        for per_max, rssi_m, per in product((0, 50, 80), (-5, 0, 5, 10, 20), (0, 10, 30, 50, 80, 95)):
            yield case((trc_obj, per), [
                *trc_base_writes,
                (sched_arr + 24 + 9, bytes([per_max])),
                (w31.RET_MAP["rssi_margin"], pack("<i", rssi_m)),
            ])
        # Each threshold's two sides: limit 0 (per > 90 - m), the 100 - m floor, the
        # limit <= 64 shortcut at 64/65, and per around limit + 2 - m above it.
        # Margins stay in rssi_margin's 0..32 range.
        # The final compare is only reached with per > 100 - m, so it decides
        # anything only for limits of 99 and up.
        for per_max, rssi_m in product((0, 64, 65, 80, 97, 99, 100, 150, 253), (0, 7, 32)):
            pers = {90 - rssi_m, 91 - rssi_m, 100 - rssi_m, 101 - rssi_m,
                    per_max - rssi_m, per_max + 1 - rssi_m, per_max + 2 - rssi_m,
                    per_max + 3 - rssi_m, per_max + 4 - rssi_m}
            for per in sorted(p for p in pers if 0 <= p <= 255):
                yield case((trc_obj, per), [
                    *trc_base_writes,
                    (sched_arr + 24 + 9, bytes([per_max])),
                    (w31.RET_MAP["rssi_margin"], pack("<i", rssi_m)),
                ])
        return
    if name == "rssi_margin":
        for rate, snr in product(range(0, 33), (0, 5, 10, 20, 33, 50, 127)):
            yield case((snr, rate), [*trc_base_writes])
        # Per-rate edges: rssi at threshold and one above (margin 0 vs 3*(1/2)=0, so +2 too),
        # around the cap (rssi - threshold 20..23 gives 30, 30, 33, 33), 126/128 beside the
        # 127 sentinel and 255 (uint8 margin wrap).
        thresholds = (10, 10, 11, 14, 0, 10, 11, 14, 26, 16, 11, 8, 29, 21, 13, 9,
                      8, 11, 13, 16, 21, 26, 29, 33, 8, 11, 13, 16, 21, 26, 29, 33)
        for rate in range(0, 34):
            t = thresholds[rate] if rate < 32 else 10
            for snr in sorted({t - 1, t, t + 1, t + 2, t + 3, t + 20, t + 21, t + 22, t + 23,
                               126, 128, 200, 255} - {-1}):
                yield case((snr, rate), [*trc_base_writes])
        return
    if name in ("rcLowerSched", "rcUpSched", "rcAmpduLowerRate", "trcResumeAmpdu", "trcStopAmpdu"):
        for cur_off, step, cnt, st, t4, t5, t30 in (
            (0, 1, 0, 0, 0, 0, 0), (24, 5, 5, 1, 0, 10, 5), (24, 5, 5, 1, 10, 2, 30),
            (48, 2, 10, 1, 2, 0, 0), (120, 1, 2, 0, 5, 5, 50),
        ):
            args = (trc_obj, step) if name in ("rcLowerSched", "rcAmpduLowerRate") else (trc_obj,)
            yield case(args, [
                *trc_base_writes,
                (trc_obj + 4, bytes([t4, t5])),
                (trc_obj + 13, bytes([cur_off // 12])),
                (trc_obj + 14, bytes([st])),
                (trc_obj + 16, bytes([st])),
                (trc_obj + 25, bytes([cnt])),
                (trc_obj + 30, bytes([t30])),
                (trc_obj + 96, pack("<IIIII", sched_arr + cur_off, sched_arr, sched_arr + 120, sched_arr + cur_off, sched_arr)),
                (w31.RET_MAP["TRC_AMPDU_PER_DOWN_THRESHOLD"], pack("<I", 30)),
                (w31.RET_MAP["rx11NRate2AMPDULimit"], pack("<I", 19200)),
            ])
        return
    if name == "rcUpdateAckSnr":
        for old_snr, new_snr in ((0, 20), (30, 40), (127, 50), (20, 127), (127, 127)):
            yield case((trc_obj, new_snr), [
                *trc_base_writes,
                (trc_obj + 0, bytes([old_snr & 0xFF])),
                (trc_obj + 1, bytes([old_snr & 0xFF])),
                (trc_obj + 3, bytes([old_snr & 0xFF])),
                (trc_obj + 4, bytes([old_snr & 0xFF])),
            ])
        return
    if name == "rcUpdateRxDone":
        rssi_p = arena + 0x1580
        for old_snr, rssi_val, t11, t25 in (
            (0, 20, 0, 0), (127, 40, 0, 0), (30, 50, 0x80, 0), (30, 50, 0, 1),
        ):
            yield case((trc_obj, rssi_p), [
                *trc_base_writes,
                (rssi_p, bytes([rssi_val & 0xFF])),
                (trc_obj + 2, bytes([old_snr & 0xFF])),
                (trc_obj + 3, bytes([old_snr & 0xFF])),
                (trc_obj + 11, bytes([t11])),
                (trc_obj + 25, bytes([t25])),
                (arena + 0x2a90 + 46, bytes([0xa0])),
            ])
        # rx_snr and rx_snr_avg set independently: 127 sentinels on either one alone,
        # negative odd and even sums (the arithmetic-shift rounding), and smoothing
        # weights. Bias 0xa0 (-96): rx 0x91 -> -15, 0x60 -> 0, 0x87 -> -25, 0xc1 -> 33.
        for prev, smooth, rx in product((127, -50, -1, 0, 40), (127, -40, 0, 3, 50),
                                        (0x91, 0x60, 0x87, 0xc1)):
            yield case((trc_obj, rssi_p), [
                *trc_base_writes,
                (rssi_p, bytes([rx])),
                (trc_obj + 2, bytes([prev & 0xFF])),
                (trc_obj + 3, bytes([smooth & 0xFF])),
                (trc_obj + 11, bytes([0])),
                (trc_obj + 25, bytes([0])),
                (arena + 0x2a90 + 46, bytes([0xa0])),
            ])
        return
    if name == "rcTxUpdatePer":
        for fail, t7, w44 in product((0, 1, 2, 3, 5, 8), (0, 6, 7), (0, 0x1ffffff, 0x2000000)):
            yield case((trc_obj, fail), [
                *trc_base_writes,
                (trc_obj + 7, bytes([t7])),
                (trc_obj + 44, pack("<I", w44)),
            ])
        # Round 3: retries at each threshold (4/5, 7/8), first and second try counts that
        # differ (cur_sched->tries[0].count vs [1]), retries either side of that count, and
        # per_packets one and two below the 0x02000000 halving point with odd attempts.
        for fail, c0, c1, t7, w40, w44 in (
            (4, 3, 1, 0, 0x123457, 0), (4, 3, 1, 6, 0x123457, 0), (6, 3, 1, 6, 0x123457, 0),
            (7, 3, 1, 0, 0x123457, 0), (7, 3, 1, 5, 0x123457, 0), (8, 3, 1, 5, 0x123457, 0),
            (2, 3, 1, 0, 0x123457, 0), (3, 3, 1, 0, 0x123457, 0), (3, 1, 3, 0, 0x123457, 0),
            (1, 1, 3, 0, 0x123457, 0), (2, 1, 3, 0, 0x123457, 0), (0, 5, 0, 0, 0x123457, 0),
            (1, 2, 2, 0, 0x123457, 0x1fffffe), (1, 2, 2, 0, 0x123457, 0x1fffffd),
            (5, 2, 2, 0, 0x123457, 0x1ffffff), (9, 2, 2, 3, 0x2345, 0xffffffff),
        ):
            yield case((trc_obj, fail), [
                *trc_base_writes,
                (sched_arr + 24, bytes([0x0b, c0, 0x06, c1])),
                (trc_obj + 7, bytes([t7])),
                (trc_obj + 40, pack("<II", w40, w44)),
            ])
        return
    if name == "rcUpdateTxDone":
        for ptr, t11, t25, s19, s28, ok, mesh, rcnt, sch8 in (
            (0, 0, 0, 0, 0, 1, 0, 0, 32),
            (trc_obj, 0x80, 0, 0, sched_arr + 24, 1, 0, 0, 32),
            (trc_obj, 0x04, 0, 0, sched_arr + 24, 1, 0, 0, 32),
            (trc_obj, 0x00, 0, 1, sched_arr + 24, 1, 0, 0, 32),
            (trc_obj, 0x00, 0x04, 1, sched_arr + 24, 0, 0, 3, 32),
            (trc_obj, 0x00, 0, 2, sched_arr + 24, 0, 0, 5, 32),
            (trc_obj, 0x00, 0, 2, sched_arr + 24, 0, 1, 5, 5),
            (trc_obj, 0x00, 0, 3, sched_arr + 24, 0, 1, 15, 32),
            (trc_obj, 0x00, 0, 4, sched_arr + 24, 0, 0, 12, 32),
            (trc_obj, 0x00, 0, 0, sched_arr, 1, 0, 0, 32),
            # pp-round4: the mesh clamp `retries > 11` at retry limits 11, 12 and 13, both
            # drop statuses.
            (trc_obj, 0x00, 0, 2, sched_arr + 24, 0, 1, 5, 12),
            (trc_obj, 0x00, 0, 3, sched_arr + 24, 0, 1, 5, 11),
            (trc_obj, 0x00, 0, 3, sched_arr + 24, 0, 1, 5, 13),
            (trc_obj, 0x00, 0, 2, sched_arr + 24, 0, 0, 5, 12),
        ):
            yield case((ptr, tx_stat, ok), [
                *trc_base_writes,
                (sched_arr + 24 + 8, bytes([sch8])),
                (trc_obj + 11, bytes([t11])),
                (trc_obj + 25, bytes([t25])),
                (tx_stat, bytes([rcnt, 0x10, 0x20, 0x30, 0x40, 0x50, 0x60, 0x70, rcnt] + [0]*10 + [s19])),
                (tx_stat + 28, pack("<I", s28)),
                (arena + 0x3be4, bytes([mesh])),
                (arena + 0x2a90 + 46, bytes([0xa0])),
            ])
        return
    if name == "rcUpdateTxDoneAmpdu2":
        for (a4, st14, t11, t12, t15, t25, t30, t39, s5, s6, s19, w64, w68, dur, up_t, dn_t, r2s, m_t, w92, has_s96) in (
            (0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 100, 10, 40, 2, 0, 0, 1),
            (8, 2, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 100, 10, 40, 2, 0, 0, 0),
            (8, 0, 0, 0, 0, 0, 0, 0, 0, 4, 1, 10, 0, 100, 10, 40, 2, 0, 0, 1),
            (8, 2, 4, 0, 0, 0, 0, 0, 0, 4, 1, 10, 0, 100, 10, 40, 2, 0, 0, 1),
            # s6 == 0 path (0xe8..0x148), including t12=255 wrap for 0x106
            (8, 2, 0, 0, 0, 0, 0, 0, 10, 0, 1, 0, 0, 10000, 10, 40, 2, 0, 0, 1),
            (8, 2, 0, 255, 0, 0, 0, 0, 10, 0, 1, 0, 0, 10000, 10, 40, 2, 0, 0, 1),
            (8, 2, 0, 9, 0, 0, 0, 0, 10, 0, 1, 0, 0, 10000, 10, 40, 8, 0, 0, 1),
            (8, 2, 0, 0, 70, 0, 0, 0, 10, 0, 1, 0, 0, 10000, 10, 40, 8, 0, 0, 1),
            (8, 2, 0, 0, 10, 0, 0, 0, 10, 0, 1, 0, 0, 10000, 10, 40, 8, 0, 0, 1),
            # s6 != 0, t12 != 0 (0x1e0 early exit)
            (8, 2, 0, 5, 10, 4, 20, 1, 10, 8, 1, 100, 0x2000000, 200000, 10, 40, 2, 1, 0, 1),
            # s6 != 0, t12 == 0, s1 < s6 (0x80 false: a4=4 < s6=8) and w64+1==0 (0x172)
            (4, 2, 0, 0, 0, 0, 0, 0, 0, 8, 1, 0, 0, 50000, 10, 40, 2, 0, 0, 1),
            (1, 2, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0xffffffff, 0, 50000, 10, 40, 2, 0, 0, 1),
            (8, 2, 0, 0, 0, 0, 0, 0, 0, 1, 1, 100, 50, 50000, 10, 40, 2, 0, 0, 1),
            (8, 2, 0, 0, 0, 0, 0, 0, 0, 1, 1, 600, 50, 200000, 10, 40, 2, 1, 0, 1),
            (8, 2, 0, 0, 0, 0, 0, 0, 0, 1, 1, 100, 95, 200000, 10, 40, 2, 1, 0, 1),
            # s1 < dn_t, t30 < dn_t, dur <= 0x186a0 vs > 0x186a0 (0x242)
            (8, 2, 0, 0, 0, 0, 20, 1, 0, 1, 1, 600, 5, 200000, 10, 80, 2, 1, 100, 1),
            (8, 2, 0, 0, 0, 0, 20, 0, 0, 1, 1, 600, 5, 50000, 10, 80, 2, 1, 100, 1),
            (8, 2, 0, 0, 0, 0, 20, 1, 0, 1, 1, 600, 5, 200000, 10, 80, 2, 1, 0x400000, 1),
            # s1 < dn_t, t30 >= dn_t (0x218 true)
            (8, 2, 0, 0, 0, 0, 90, 1, 0, 1, 1, 600, 5, 200000, 10, 80, 2, 1, 100, 1),
            # s1 >= dn_t, up_t check (0x25a, 0x25e, 0x270)
            (8, 2, 0, 0, 0, 0, 90, 1, 0, 1, 1, 600, 500, 200000, 10, 40, 2, 1, 100, 1),
            (8, 2, 0, 0, 0, 0, 90, 0, 0, 1, 1, 600, 500, 200000, 10, 40, 2, 1, 100, 1),
            (8, 2, 0, 0, 0, 0, 90, 0, 0, 1, 1, 600, 500, 200000, 10, 40, 3, 1, 100, 1),
            (8, 2, 0, 0, 0, 0, 90, 0, 0, 1, 1, 600, 500, 50000, 10, 40, 3, 1, 100000, 1),
            (8, 2, 0, 0, 0, 0, 90, 0, 0, 1, 1, 600, 500, 200000, 95, 40, 3, 1, 100, 1),
            (8, 2, 0, 0, 0, 0, 20, 0, 0, 1, 1, 600, 500, 200000, 30, 40, 3, 1, 100, 1),
            (8, 2, 0, 0, 0, 0, 0, 0, 0, 1, 2, 20, 15, 200000, 5, 10, 2, 1, 0, 1),
            (8, 2, 0, 0, 0, 0, 0, 0, 0, 0, 2, 20, 15, 50, 5, 10, 2, 0, 0, 1),
        ):
            yield case((trc_obj, tx_stat, 50000 if m_t else 0), [
                *trc_base_writes,
                (arena + 0x890, pack("<I", 0x300000 if m_t else 100)),
                (trc_obj + 4, bytes([2])),
                (trc_obj + 11, bytes([t11, t12, 2, st14, t15])),
                (trc_obj + 25, bytes([t25])),
                (trc_obj + 30, bytes([t30])),
                (trc_obj + 39, bytes([t39])),
                (trc_obj + 64, pack("<IIIIIIII", w64, w68, 0, 0, 0, 0, 0, w92)),
                (trc_obj + 96, pack("<IIIIII", sched_arr + 24 if has_s96 else 0, sched_arr, sched_arr + 120, sched_arr + 24, sched_arr, _cb("rc11NRate2SchedIdx"))),
                (tx_stat, pack("<I", 0x1234) + bytes([0, s5, s6, a4, 30, 0, 0, 0, 0, 30, 0, 0, 0, 0, 0, s19])),
                (arena + 0x2a90 + 46, bytes([0xa0])),
                (w31.RET_MAP["TRC_AMPDU_PER_UP_THRESHOLD"], pack("<I", up_t)),
                (w31.RET_MAP["TRC_AMPDU_PER_DOWN_THRESHOLD"], pack("<I", dn_t)),
                (w31.RET_MAP["trc_calc_duration"], pack("<I", dur)),
                (w31.RET_MAP["rx11NRate2AMPDULimit"], pack("<I", 19200)),
                (w31.RET_MAP["rc11NRate2SchedIdx"], pack("<I", r2s)),
            ])
        # Boundary cases. Each names the tx_done bytes (length, attempts A,
        # failed F, tail T, byte 19), the trc fields (streak, streak frames,
        # per_avg prev, probing, ampdu_total/failed sums, probe_interval) and
        # the stub returns (dur for every trc_calc_duration, up/down
        # thresholds, r2s for every rate-to-index call; trc_ctl floor is 5).
        # word1 byte 0 is 0x2b; its low nibble goes to rcAmpduLowerRate's
        # a2, which wave31 does not record (the callee takes two arguments).
        def _a2(length=0, A=1, F=1, T=8, s19=0, streak=0, frames=3, prev=0,
                probing=0, tot=0, fail=0, interval=100, dur=0, up=10, dn=40,
                r2s=3):
            return case((trc_obj, tx_stat, length), [
                *trc_base_writes,
                (arena + 0x890, pack("<I", 0x300000)),
                (trc_obj + 4, bytes([2])),
                (trc_obj + 11, bytes([0, streak, 2, 2, frames])),
                (trc_obj + 25, bytes([0])),
                (trc_obj + 29, bytes([0x5a, prev])),
                (trc_obj + 39, bytes([probing])),
                (trc_obj + 64, pack("<IIIIIIII", tot, fail, 0x77, 0x11, 0x22, 0x33, 7, interval)),
                (trc_obj + 96, pack("<IIIIII", sched_arr + 24, sched_arr, sched_arr + 120, sched_arr + 24, sched_arr, _cb("rc11NRate2SchedIdx"))),
                (tx_stat, pack("<I", 0x1234) + bytes([0x2b, A, F, T, 30, 0, 0, 0, 0, 30, 0, 0, 0, 0, 0, s19])),
                (arena + 0x2a90 + 46, bytes([0xa0])),
                (w31.RET_MAP["TRC_AMPDU_PER_UP_THRESHOLD"], pack("<I", up)),
                (w31.RET_MAP["TRC_AMPDU_PER_DOWN_THRESHOLD"], pack("<I", dn)),
                (w31.RET_MAP["trc_calc_duration"], pack("<I", dur)),
                (w31.RET_MAP["rx11NRate2AMPDULimit"], pack("<I", 19200)),
                (w31.RET_MAP["rc11NRate2SchedIdx"], pack("<I", r2s)),
            ])
        # failed != 0 with a live streak returns right after the sums are
        # added: units of 1-, 2048- and 2049-byte lengths, units*(A-1)+T, and
        # the halving of both sums at failed sum 0x2000000 but not 0x1ffffff.
        for length in (1, 2048, 2049):
            yield _a2(length=length, A=3, F=1, T=8, streak=1, tot=1000)
        yield _a2(length=1, A=3, F=1, T=8, streak=1, tot=1000, fail=0x1ffffff)
        yield _a2(length=1, A=3, F=1, T=8, streak=1, tot=1000, fail=0x1fffffe)
        # failed == 0 and length 0, so total 0: index == trc_ctl floor (5)
        # is not below it; streak 8 vs 9 and streak frames 64 vs 65 around
        # the lower-rate limits.
        yield _a2(F=0, r2s=5)
        yield _a2(F=0, r2s=4)
        for streak in (7, 8):
            yield _a2(F=0, r2s=8, streak=streak)
        for frames in (64, 65):
            yield _a2(F=0, r2s=8, frames=frames)
        # Per-frame sample (F<<7)/total against down: equal, just above, and
        # a total of 1 (128, below down 200).
        yield _a2(F=5, T=16, dn=40)
        yield _a2(F=6, T=16, dn=46)
        yield _a2(F=1, T=1, dn=200)
        # Window gate: total 500 vs 499 with dur 0; dur 100000 vs 99999 with
        # a small total.
        yield _a2(tot=492, dur=0)
        yield _a2(tot=491, dur=0)
        yield _a2(tot=2, dur=100000)
        yield _a2(tot=2, dur=99999)
        # Window 512 (504 + T=8), so measured = failed sum / 4. down 40:
        # smoothed == down with prev below it, prev == down with smoothed
        # below it (probing 1 tells the two branches apart).
        yield _a2(tot=504, fail=207, prev=36, probing=1)
        yield _a2(tot=504, fail=0, prev=40, probing=1)
        # Probe interval doubling at 4000000 vs 3999999, lower-rate timer
        # dur 100000 vs 100001 (prev 20, measured 0: both below down).
        for interval in (4000000, 3999999):
            yield _a2(tot=504, prev=20, probing=1, interval=interval)
        for dur in (100000, 100001):
            yield _a2(tot=504, prev=20, dur=dur)
        # Probe up: down 10, index 3 != highest 2. up == smoothed (< prev),
        # up == prev (< smoothed), probe_interval == elapsed and one below.
        yield _a2(tot=504, fail=79, prev=60, dn=10, up=50, dur=200000)
        yield _a2(tot=504, fail=359, prev=50, dn=10, up=50, dur=200000)
        yield _a2(tot=504, fail=199, prev=50, dn=10, up=5, interval=200000, dur=200000)
        yield _a2(tot=504, fail=199, prev=50, dn=10, up=5, interval=199999, dur=200000)
        # previous == 0: initial (3*down+128)>>2 with 3*down+128 = 3 mod 4.
        yield _a2(tot=504, prev=0, dn=41)
        yield _a2(tot=504, prev=0, dn=1)
        return
    if name == "rcUpdateRate":
        for (cur_off, w60, st14, now, t48, t52, t56, t76, good, rssi_m, s3_b0, s3_b11, rssi3, w40, w44, t28, t131, w92, ctl0) in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 16, 0, 0, 0, 0, 0, 0, 0, 0),
            # st14=2 paths (0x4a..0xca): t76-t56 <= 125000 vs > 125000
            (24, 50, 2, 100000, 0, 0, 0, 100000, 1, 10, 16, 0, 30, 20, 10, 0, 0, 0, 0),
            (0, 50, 2, 200000, 0, 0, 0, 200000, 1, 10, 16, 0, 30, 20, 10, 0, 0, 0, 0),
            (24, 50, 2, 200000, 0, 0, 0, 200000, 1, 10, 16, 0, 30, 20, 10, 0, 0, 0, 0),
            (48, 50, 2, 200000, 0, 0, 0, 200000, 1, 10, 16, 0, 30, 20, 10, 0, 0, 0, 0),
            (24, 150, 2, 100000, 0, 0, 0, 100000, 1, 10, 16, 1, 30, 20, 10, 0, 0, 0, 0),
            # t28==0 (0x1ba..0x1d8): per < (a4=(128+s1)/4)? No, per < a4 vs >= a4
            (24, 150, 0, 500000, 0, 0, 0, 0, 1, 20, 0, 0, 50, 20, 1, 0, 1, 100000, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 1, 20, 0, 0, 50, 20, 18, 0, 0, 100000, 3),
            # good == 1 paths (0x1e6..0x200)
            (24, 150, 0, 500000, 0, 0, 0, 0, 1, 20, 0, 0, 50, 20, 1, 10, 1, 100000, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 1, 20, 0, 0, 50, 20, 1, 10, 0, 100000, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 1, 20, 16, 0, 50, 20, 1, 10, 0, 100000, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 1, 20, 16, 0, 50, 20, 1, 10, 0, 600000, 3),
            # good == 0, s3_b11 == 0, ctl0=0 (0x13c taken) vs ctl0=3 (0x13c fallthrough)
            (24, 150, 0, 500000, 0, 0, 0, 0, 0, 20, 16, 0, 50, 20, 1, 10, 0, 100000, 0),
            # good == 0, per < thresh (0x160..0x1ac)
            (24, 150, 0, 500000, 450000, 0, 0, 0, 0, 20, 0, 0, 50, 20, 1, 10, 0, 100000, 3),
            (24, 150, 0, 500000, 0, 450000, 0, 0, 0, 20, 0, 1, 50, 20, 1, 10, 0, 100000, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 0, 20, 0, 1, 50, 20, 1, 10, 0, 100000, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 0, 20, 41, 1, 50, 20, 1, 10, 0, 0x400000, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 0, 20, 16, 0, 50, 20, 1, 10, 0, 100000, 3),
            # good == 0, per >= thresh (0x20c..0x240)
            # rate 0: rx_snr_avg 10 sets the floor, 11 does not.
            (24, 150, 0, 500000, 0, 0, 0, 0, 0, -5, 0, 0, 10, 20, 18, 80, 0, 0, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 0, -5, 0, 0, 11, 20, 18, 80, 0, 0, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 0, -5, 0, 1, 25, 20, 18, 80, 0, 0, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 0, -5, 41, 1, 5, 20, 18, 80, 0, 0, 3),
            (24, 150, 0, 500000, 0, 0, 0, 0, 0, -5, 16, 0, 5, 20, 18, 80, 0, 0, 3),
        ):
            yield case((trc_obj,), [
                *trc_base_writes,
                (arena + 0x890, pack("<I", now)),
                (arena + 0x2c20, pack("<I", ctl0)),
                (sched_arr + cur_off + 0, bytes([s3_b0])),
                (sched_arr + cur_off + 11, bytes([s3_b11])),
                (trc_obj + 3, bytes([rssi3])),
                (trc_obj + 13, bytes([cur_off // 12, st14])),
                (trc_obj + 28, bytes([t28])),
                (trc_obj + 40, pack("<IIIIII", w40, w44, t48, t52, t56, w60)),
                (trc_obj + 76, pack("<I", t76)),
                (trc_obj + 92, pack("<I", w92)),
                (trc_obj + 96, pack("<IIIIII", sched_arr + cur_off, sched_arr, sched_arr + 120, sched_arr + cur_off, sched_arr, _cb("rc11NRate2SchedIdx"))),
                (trc_obj + 131, bytes([t131])),
                (w31.RET_MAP["TRC_PER_IS_GOOD"], pack("<I", good)),
                (w31.RET_MAP["rssi_margin"], pack("<i", rssi_m)),
                (w31.RET_MAP["trc_calc_duration"], pack("<I", 0)),
                (w31.RET_MAP["rc11NRate2SchedIdx"], pack("<I", 2)),
            ])
        # Named-field cases for the boundaries the table above misses. trc_calc_duration
        # (RET_MAP 0) returns a0 - a1, so every interval below is exact.
        def _ur(now=1000000, attempts=4, packets=1, done=100, last=0, state=0, stamp=0,
                per_avg=40, up=0, low=0, probe=500000, good=0, margin=0, rate=16, flags=1,
                thr=50, ctl0=3, rx_snr=20, floor=0, cur_off=24):
            return case((trc_obj,), [
                *trc_base_writes,
                (arena + 0x890, pack("<I", now)),
                (arena + 0x2c20, pack("<I", ctl0)),
                (sched_arr + cur_off, bytes([rate])),
                (sched_arr + cur_off + 9, bytes([thr])),
                (sched_arr + cur_off + 11, bytes([flags])),
                (trc_obj + 3, bytes([rx_snr])),
                (trc_obj + 13, bytes([cur_off // 12, state])),
                (trc_obj + 28, bytes([per_avg])),
                (trc_obj + 40, pack("<IIIIII", attempts, packets, low, up, last, done)),
                (trc_obj + 76, pack("<I", stamp)),
                (trc_obj + 92, pack("<I", probe)),
                (trc_obj + 96, pack("<IIIIII", sched_arr + cur_off, sched_arr, sched_arr + 120, sched_arr + cur_off, sched_arr, _cb("rc11NRate2SchedIdx"))),
                (trc_obj + 131, bytes([floor])),
                (w31.RET_MAP["TRC_PER_IS_GOOD"], pack("<I", good)),
                (w31.RET_MAP["rssi_margin"], pack("<i", margin)),
                (w31.RET_MAP["trc_calc_duration"], pack("<I", 0)),
                (w31.RET_MAP["rc11NRate2SchedIdx"], pack("<I", 2)),
            ])
        # Entry gate: one attempt, 99/100 completions, 124999/125000 us since the update.
        yield _ur(attempts=1, packets=0)
        yield _ur(done=99)
        yield _ur(done=100)
        yield _ur(now=124999)
        yield _ur(now=125000)
        # Aggregating (state 2): the aggregate stamp 124999/125000 us after the update.
        yield _ur(done=0, state=2, stamp=124999)
        yield _ur(done=0, state=2, stamp=125000)
        # First PER sample: initial = (3 * thr + 128) >> 2; thr 0 and 1 sit on the
        # rounding edges, per 32 equals initial 32 (thr 0), per 33 is above it.
        for thr in (0, 1):
            for attempts, packets in ((4, 1), (128, 33), (128, 31)):
                yield _ur(per_avg=0, thr=thr, attempts=attempts, packets=packets)
        # Good PER: since_up equal to / above the probe interval; a nonzero rate with
        # the floor set keeps the floor.
        yield _ur(good=1, up=500000, probe=500000)
        yield _ur(good=1, up=499999, probe=500000)
        yield _ur(good=1, up=0, rate=16, floor=1)
        yield _ur(good=1, up=0, rate=0, floor=1)
        # Threshold thr - (margin >> 1) with margin 4 (2) and average around it:
        # average = (per_avg + per) >> 1, per 32 here.
        for margin, per_avg in ((4, 64), (4, 62), (4, 60), (4, 66), (4, 70), (8, 64), (8, 58), (3, 66)):
            yield _ur(margin=margin, per_avg=per_avg, thr=50, flags=1, low=0, up=0)
        # Failed probe: the doubling stops above 3999999 us.
        for probe in (3999999, 4000000):
            yield _ur(per_avg=0x10, thr=80, flags=1, probe=probe, good=0)
        # Lowering needs more than 125000 us since both the last lower and the last up.
        for low, up in ((875000, 0), (874999, 0), (0, 875000), (0, 874999)):
            yield _ur(per_avg=0x10, thr=80, low=low, up=up)
        # Rate classes at the floor: 41/42 set it, 40/43 don't; lowering and holding.
        for rate in (40, 41, 42, 43):
            yield _ur(per_avg=0x10, thr=80, rate=rate)
            yield _ur(per_avg=100, thr=10, rate=rate)
        return
    if name == "rcUpdatePhyMode":
        for t130, t135, rssi, bw, sgi, max_rate, mesh, hi_idx in product(
            (0, 1, 2, 3, 4, 5, 6, 7), (0, 1), (5, 15, 20, 25, 28, 32, 40), (0, 1), (0, 1), (0, 11), (0, 1), (0, 5, 8)
        ):
            if rssi not in (5, 28, 40) and (t130 not in (1, 2, 4) or sgi != 0 or max_rate != 0 or mesh != 0 or hi_idx != 0):
                continue
            if hi_idx in (5, 8) and (t130 not in (1, 2, 4) or rssi not in (5, 28, 40)):
                continue
            yield case((trc_obj, rssi & 0xFF, bw, sgi, max_rate), [
                *trc_base_writes,
                (trc_obj + 130, bytes([t130, 0, 0, 0, 0, t135])),
                (arena + 0x3be4, bytes([mesh])),
                (w31.RET_MAP["rcGetHighestRateIdx"], pack("<I", hi_idx)),
                (w31.RET_MAP["rc11BRate2SchedIdx"], pack("<I", 1)),
                (w31.RET_MAP["rc11GRate2SchedIdx"], pack("<I", 2)),
                (w31.RET_MAP["rc11NRate2SchedIdx"], pack("<I", 3)),
                (w31.RET_MAP["rcLoRaRate2SchedIdx"], pack("<I", 0)),
                (w31.RET_MAP["rx11NRate2AMPDULimit"], pack("<I", 19200)),
            ])
        def _phy_case(t130, t135, rssi, p2p, rate_arg, use_highest, mesh, hi_idx):
            return case((trc_obj, rssi & 0xFF, p2p, rate_arg, use_highest), [
                *trc_base_writes,
                (trc_obj + 130, bytes([t130, 0, 0, 0, 0, t135])),
                (arena + 0x3be4, bytes([mesh])),
                (w31.RET_MAP["rcGetHighestRateIdx"], pack("<I", hi_idx)),
                (w31.RET_MAP["rc11BRate2SchedIdx"], pack("<I", 1)),
                (w31.RET_MAP["rc11GRate2SchedIdx"], pack("<I", 2)),
                (w31.RET_MAP["rc11NRate2SchedIdx"], pack("<I", 3)),
                (w31.RET_MAP["rcLoRaRate2SchedIdx"], pack("<I", 0)),
                (w31.RET_MAP["rx11NRate2AMPDULimit"], pack("<I", 19200)),
            ])
        # RSSI on each side of every 11g/11n threshold (11, 16, 21, 26, 29, 30, 33).
        for t130, rssi, p2p, mesh in product(
            (1, 2, 4), (11, 12, 16, 17, 21, 22, 26, 27, 29, 30, 33, 34), (0, 1), (0, 1)
        ):
            yield _phy_case(t130, 0, rssi, p2p, 0, 0, mesh, 0)
        # 11n highest index 4 and 6: the "index < highest" raise and the AMPDU
        # schedule clamp at index 5 then see indices 4 and 6.
        for t130, hi_idx, rssi, p2p, use_highest in product((2, 4), (4, 6), (5, 25, 40), (0, 1), (0, 11)):
            yield _phy_case(t130, 0, rssi, p2p, 0, use_highest, 1, hi_idx)
        # 11b and the modes above LR with a nonzero highest index: only 11b keeps it.
        for t130, hi_idx, p2p, use_highest, t135 in product((0, 7), (2, 5), (0, 1), (0, 11), (0, 1)):
            yield _phy_case(t130, t135, 40, p2p, 0, use_highest, 0, hi_idx)
        return
    if name == "rcGetAmpduSched":
        for t11, t12, t13, t25, r2s in (
            (0, 0, 0, 0, 5), (0, 5, 0, 0, 0), (4, 5, 2, 0, 10), (0, 5, 5, 8, 2), (0, 2, 10, 0, 10),
        ):
            yield case((trc_obj, pkt_obj), [
                *trc_base_writes,
                (trc_obj + 11, bytes([t11, t12, t13])),
                (trc_obj + 25, bytes([t25])),
                (w31.RET_MAP["rc11NRate2SchedIdx"], pack("<I", r2s)),
            ])
        return
    if name == "rcGetRate":
        for ptr, p0, p5, p6, t11 in (
            (0, 0, 0, 0, 0),
            (trc_obj, 0x00400000, 0, 0, 0),
            (trc_obj, 0x00000008, 0, 0, 1),
            (trc_obj, 0x00000000, 0, 0, 1),
            (trc_obj, 0x00200000, 1, 2, 1),
            (trc_obj, 0x00000000, 0, 0, 0),
            (trc_obj, 0x00000000, 1, 0, 0),
            (trc_obj, 0x00000000, 40, 0, 0),
        ):
            yield case((ptr, pkt_obj), [
                *trc_base_writes,
                (trc_obj + 11, bytes([t11])),
                (pkt_obj, pack("<I", p0) + bytes([0, p5, p6, 0])),
                (pkt_obj + 28, pack("<I", sched_arr + 24)),
            ])
        # Flag words with bit 0 set (and bit 3 clear) beside bits 21/22, distinct fixed
        # rates, and a schedule of counts 2, 3, 1, 4 (cumulative 2, 5, 6, 10) walked at
        # every attempt count 0..11 so the fourth step and the end of the walk are seen.
        sched_bytes = bytes([0x51, 2, 0x52, 3, 0x53, 1, 0x54, 4])
        for p0, t11 in ((0x00000001, 0), (0x00000001, 1), (0x00000009, 1),
                        (0x00400001, 0), (0x00200001, 1)):
            yield case((trc_obj, pkt_obj), [
                *trc_base_writes,
                (trc_obj + 8, bytes([0x61, 0x62])),
                (trc_obj + 11, bytes([t11])),
                (sched_arr + 24, sched_bytes),
                (pkt_obj, pack("<I", p0) + bytes([0, 6, 0, 0])),
                (pkt_obj + 28, pack("<I", sched_arr + 24)),
            ])
        for p5, p6 in ((n, 0) for n in range(12)):
            yield case((trc_obj, pkt_obj), [
                *trc_base_writes,
                (trc_obj + 11, bytes([0])),
                (sched_arr + 24, sched_bytes),
                (pkt_obj, pack("<I", 0) + bytes([0, p5, p6, 0, 0xee])),
                (pkt_obj + 28, pack("<I", sched_arr + 24)),
            ])
        for p5, p6 in ((1, 7), (7, 1), (5, 5), (9, 2)):
            yield case((trc_obj, pkt_obj), [
                *trc_base_writes,
                (trc_obj + 11, bytes([0])),
                (sched_arr + 24, sched_bytes),
                (pkt_obj, pack("<I", 0) + bytes([0, p5, p6, 0, 0xee])),
                (pkt_obj + 28, pack("<I", sched_arr + 24)),
            ])
        return
    if name == "rcGetSched":
        for ptr, p0, p16, t11, t130, t135, no_lr, nvs_b in (
            (0, 0, 0, 0, 0, 0, 0, 0),
            (trc_obj, 0x00000000, 0, 0x00, 0, 0, 0, 0),
            (trc_obj, 0x00000000, 0, 0x02, 0, 0, 0, 0),
            (trc_obj, 0x00000008, 0, 0x01, 0, 0, 0, 0),
            (trc_obj, 0x0000000a, 0, 0x00, 0, 0, 0, 0),
            (trc_obj, 0x00000008, 0, 0x80, 0, 0, 0, 0),
            (trc_obj, 0x00000008, 0, 0x00, 0, 0, 0, 0),
            (trc_obj, 0x00000000, 0x00080000, 0x80, 0, 0, 0, 0),
            (trc_obj, 0x00000000, 0x00010000, 0x80, 0, 0, 0, 1),
            (trc_obj, 0x00000000, 0x00020000, 0x80, 0, 0, 1, 0),
            (trc_obj, 0x00000000, 0x00020000, 0x80, 0, 0, 0, 0),
            (trc_obj, 0x00000000, 0x00020000, 0x80, 0, 0, 0, 1),
            (trc_obj, 0x00000000, 0x00000000, 0x80, 0, 0, 0, 0),
            (trc_obj, 0x00200800, 0, 0x00, 1, 1, 0, 0),
            (trc_obj, 0x00200800, 0, 0x00, 1, 0, 0, 0),
            (trc_obj, 0x00200800, 0, 0x00, 0, 0, 0, 0),
        ):
            yield case((ptr, pkt_obj), [
                *trc_base_writes,
                (trc_obj + 11, bytes([t11])),
                (trc_obj + 130, bytes([t130, 0, 0, 0, 0, t135])),
                (pkt_obj, pack("<IIIII", p0, 0, 0, 0, p16)),
                (nvs + 1185, bytes([nvs_b])),
                (nvs + 1341, bytes([nvs_b])),
                (w31.RET_MAP["wl_is_ap_no_lr"], pack("<I", no_lr)),
            ])
        # Mask-boundary cases: word0 bits next to the 0x02000008 / 0x02 /
        # 0x00200800 masks, word4 bits next to 0x80000 / 0x10000 / 0x20000,
        # a non-11B phy_mode, distinct fix_rate bytes and the nvs bytes split.
        for p0, p16, t11, t130, t135, no_lr, n1185, n1341 in (
            (0x00000009, 0, 0x00, 0, 0, 0, 0, 0),
            (0x0000000b, 0, 0x00, 0, 0, 0, 0, 0),
            (0x02000008, 0, 0x00, 3, 0, 0, 0, 0),
            (0x0200000a, 0, 0x00, 3, 1, 0, 0, 0),
            (0x00000009, 0, 0x01, 0, 0, 0, 0, 0),
            (0x00000008, 0, 0x03, 0, 0, 0, 0, 0),
            (0x00000000, 0, 0x02, 0, 0, 0, 0, 0),
            (0x00000000, 0, 0x03, 0, 0, 0, 0, 0),
            (0x00000001, 0, 0x00, 3, 0, 0, 0, 0),
            (0x00000001, 0, 0x00, 3, 1, 0, 0, 0),
            (0x00000800, 0, 0x00, 3, 0, 0, 0, 0),
            (0x00200000, 0, 0x00, 3, 1, 0, 0, 0),
            (0x00000800, 0, 0x00, 1, 2, 0, 0, 0),
            (0x003ff7ff, 0, 0x00, 3, 0, 0, 0, 0),
            (0x00000000, 0x00000001, 0x80, 0, 0, 0, 0, 0),
            (0x00000000, 0x00000001, 0x80, 0, 0, 0, 1, 1),
            (0x00000000, 0x00080000, 0x80, 0, 0, 0, 0, 1),
            (0x00000000, 0x00080000, 0x80, 0, 0, 0, 1, 0),
            (0x00000000, 0x00090000, 0x80, 0, 0, 0, 0, 0),
            (0x00000000, 0x00030000, 0x80, 0, 0, 1, 0, 1),
            (0x00000000, 0x00020000, 0x80, 0, 0, 0, 1, 0),
            (0x00000000, 0x00020000, 0x80, 0, 0, 0, 0, 1),
            (0x00000000, 0x00020000, 0x80, 0, 0, 2, 1, 0),
            (0x00000000, 0xfff6ffff, 0x80, 0, 0, 0, 0, 0),
            (0x00200800, 0, 0x80, 3, 1, 0, 0, 0),
        ):
            yield case((trc_obj, pkt_obj), [
                *trc_base_writes,
                (trc_obj + 8, bytes([0x5a, 0xa7])),
                (trc_obj + 11, bytes([t11])),
                (trc_obj + 130, bytes([t130, 0, 0, 0, 0, t135])),
                (pkt_obj, pack("<IIIII", p0, 0, 0, 0, p16)),
                (nvs + 1185, bytes([n1185])),
                (nvs + 1341, bytes([n1341])),
                (w31.RET_MAP["wl_is_ap_no_lr"], pack("<I", no_lr)),
            ])
        return
    if name == "rcReachRetryLimit":
        for p0, p5, mesh, sch8 in (
            (0x08000000, 5, 0, 32),
            (0x00000000, 5, 0, 32),
            (0x00000000, 2, 0, 32),
            (0x00000000, 40, 0, 32),
            (0x00000000, 5, 1, 5),
            (0x00000000, 40, 1, 32),
            # The attempt boundary of the 0x08000000 shortcut: 4 attempts take the schedule path.
            (0x08000000, 4, 0, 32),
            (0x08000000, 3, 0, 32),
            (0x08000000, 255, 0, 255),
            # Flag words with every bit but 27 set, or only bit 0: the mask is exactly bit 27.
            (0x00000001, 5, 0, 32),
            (0xf7ffffff, 5, 0, 32),
            (0xffffffff, 0, 1, 0),
            # Without mesh the schedule limit applies unclamped (20 < 32).
            (0x00000000, 20, 0, 32),
            (0x00000000, 31, 0, 32),
            # With mesh the limit is clamped to exactly 11: 10 and 11 attempts, limits 12 and 32.
            (0x00000000, 10, 1, 32),
            (0x00000000, 11, 1, 32),
            (0x00000000, 10, 1, 12),
            (0x00000000, 11, 1, 12),
            (0x00000000, 11, 1, 11),
            (0x00000000, 10, 1, 11),
            # Any nonzero mesh byte enables the clamp.
            (0x00000000, 11, 2, 12),
            (0x00000000, 12, 0x80, 200),
            (0x00000000, 0, 0, 0),
        ):
            yield case((pkt_obj,), [
                *trc_base_writes,
                (sched_arr + 24 + 8, bytes([sch8])),
                (pkt_obj, pack("<I", p0) + bytes([0, p5, 0, 0])),
                (pkt_obj + 28, pack("<I", sched_arr + 24)),
                (arena + 0x3be4, bytes([mesh])),
            ])
        return
    if name == "trc_NeedRTS":
        tx_ctrl = arena + 0x1580
        # reserved_20 is 10, so packet lengths 1040/1041 exercise the
        # exact 1050/1051 boundary of rate 15.
        for mode, pkt_len, rts_thr in product((0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 15, 19, 20, 30), (100, 1040, 1041, 1500), (500, 2347)):
            yield case((pkt_obj,), [
                *trc_base_writes,
                (pkt_obj + 20, pack("<HH", pkt_len, 10)),
                (pkt_obj + 44, pack("<I", tx_ctrl)),
                (tx_ctrl + 12, bytes([mode])),
                (arena + 0x2be0 + 22, pack("<H", rts_thr)),
            ])
        # Every rate 0..27 at each fixed threshold's two sides (626, 701, 1001, 1051,
        # 1121) and at the lmacConfMib threshold (length == 800 vs 801); the
        # total length is pkt_len + reserved_20 (10).
        for mode in range(0, 28):
            for total in (625, 626, 700, 701, 800, 801, 1000, 1001, 1050, 1051, 1120, 1121):
                yield case((pkt_obj,), [
                    *trc_base_writes,
                    (pkt_obj + 20, pack("<HH", total - 10, 10)),
                    (pkt_obj + 44, pack("<I", tx_ctrl)),
                    (tx_ctrl + 12, bytes([mode])),
                    (arena + 0x2be0 + 22, pack("<H", 800)),
                ])
        return
    if name == "trc_set_per_pkt_rate":
        tx_ctrl = arena + 0x1580
        for v in (0, 0x12345678, 0xffffffff):
            yield case((pkt_obj,), [
                *trc_base_writes,
                (pkt_obj + 44, pack("<I", tx_ctrl)),
                (tx_ctrl, pack("<I", v)),
            ])
        return
    if name == "trc_onAmpduOp":
        for op, tid, def_idx, t1, t14, t26 in product((0, 1, 2, 3), (0, 2), (1, 2, 5), (10, 50), (0, 2, 3, 4), (0, 16, 17)):
            yield case((trc_obj, op, tid), [
                *trc_base_writes,
                (trc_obj + 1, bytes([t1])),
                (trc_obj + 14, bytes([t14])),
                (trc_obj + 26, bytes([t26])),
                (trc_obj + 130, bytes([def_idx])),
            ])
        # Odd tids (the & 31 mask) with a full tid mask for DEL, and ack_snr_avg on
        # both sides of the 17..126 keep-AMPDU window.
        for op, tid, snr, t14 in product((1, 2), (1, 7), (16, 17, 18, 126, 127), (2, 3)):
            yield case((trc_obj, op, tid), [
                *trc_base_writes,
                (trc_obj + 1, bytes([snr])),
                (trc_obj + 14, bytes([t14])),
                (trc_obj + 16, bytes([0xff if op == 1 else 0x00])),
                (trc_obj + 26, bytes([0])),
                (trc_obj + 130, bytes([5])),
            ])
        return
    if name == "trc_onPPTxDone":
        tx_ctrl = arena + 0x1580
        for ptr, t11, t25, t17, sched_idx in (
            (0, 0, 0, 0, 0),
            (trc_obj, 0x80, 0, 0, 0),
            (trc_obj, 0x01, 0, 0, 0),
            (trc_obj, 0x00, 0x00, 0, 0),
            (trc_obj, 0x00, 0x80, 0, 0),
            (trc_obj, 0x00, 0x80, 1, 0),
            (trc_obj, 0x00, 0x80, 1, 10),
        ):
            yield case((ptr, pkt_obj), [
                *trc_base_writes,
                (trc_obj + 11, bytes([t11])),
                (trc_obj + 17, bytes([t17])),
                (trc_obj + 25, bytes([t25])),
                (trc_obj + 96, pack("<I", sched_arr + sched_idx * 12)),
                (pkt_obj + 44, pack("<I", tx_ctrl)),
                (tx_ctrl + 4, pack("<I", 0)),
                (arena + 0x2c20 + 25, bytes([5])),
            ])
        # Round 3: schedule index 2..6 against ampdu_resume_idx 5 (resume below 4);
        # rc_flags 0x80/0x01 and ampdu_flags 0 or 0x01 on an otherwise resuming frame;
        # TIDs with high word1 bits (0x1b: TID 11, 0x13: TID 3) and distinct per-TID states.
        states = bytes([1, 0, 1, 1, 0, 1, 0, 1]) + bytes([0, 1, 0, 1, 0, 1, 0, 1, 0])
        for t11, t25, word1, sched_idx in (
            (0x00, 0x80, 0x00, 2), (0x00, 0x80, 0x00, 3), (0x00, 0x80, 0x00, 4),
            (0x00, 0x80, 0x00, 5), (0x00, 0x80, 0x00, 6),
            (0x80, 0x80, 0x00, 0), (0x01, 0x80, 0x00, 0), (0x02, 0x80, 0x00, 0),
            (0x00, 0x00, 0x00, 0), (0x00, 0x01, 0x00, 0), (0x00, 0x81, 0x00, 0),
            (0x00, 0x80, 0x13, 0), (0x00, 0x80, 0x1b, 0), (0x00, 0x80, 0x0e, 0),
            (0x00, 0x80, 0x0f, 0), (0x00, 0x80, 0x01, 0),
        ):
            yield case((trc_obj, pkt_obj), [
                *trc_base_writes,
                (trc_obj + 11, bytes([t11])),
                (trc_obj + 17, states),
                (trc_obj + 25, bytes([t25])),
                (trc_obj + 96, pack("<I", sched_arr + sched_idx * 12)),
                (pkt_obj + 44, pack("<I", tx_ctrl)),
                (tx_ctrl + 4, pack("<I", word1)),
                (arena + 0x2c20 + 25, bytes([5])),
            ])
        return
    if name == "rc_disable_trc":
        mac = arena + 0x1500
        for ifx, idx, mask, match in ((0, 0, 0, 0), (0, 0, 1, 1), (1, 1, 2, 0), (1, 1, 2, 1)):
            yield case((ifx, mac, idx), [
                *trc_base_writes,
                (mac, b"\x11\x22\x33\x44\x55\x66"),
                (trc_obj + 31, b"\x11\x22\x33\x44\x55\x66" if match else b"\xaa\xbb\xcc\xdd\xee\xff"),
                (arena + 0x2b80, pack("<19I", *([trc_obj] * 19))),
                (arena + 0x2c20, pack("<IIIIII", 0, mask, mask, 0, 0, mask)),
            ])
        # Matching address with the index bit clear (only its neighbour set); addresses that
        # differ only in their last byte; a matching address whose following byte differs.
        for ifx, idx, mask, peer, after in ((0, 1, 1, b"\x11\x22\x33\x44\x55\x66", 0),
                                            (1, 1, 4, b"\x11\x22\x33\x44\x55\x66", 0),
                                            (1, 2, 4, b"\x11\x22\x33\x44\x55\x67", 0),
                                            (0, 0, 1, b"\x11\x22\x33\x44\x55\x65", 0),
                                            (0, 3, 9, b"\x11\x22\x33\x44\x55\x66", 0x5a),
                                            (1, 3, 8, b"\x11\x22\x33\x44\x55\x66", 0x77)):
            yield case((ifx, mac, idx), [
                *trc_base_writes,
                (mac, b"\x11\x22\x33\x44\x55\x66\x77"),
                (trc_obj + 31, peer + bytes([after])),
                (arena + 0x2b80, pack("<19I", *([trc_obj] * 19))),
                (arena + 0x2c20, pack("<IIIIII", 0, mask, mask, 0, 0, mask | 0x100)),
            ])
        return
    if name == "rc_disable_trc_by_interface":
        for ifx in (0, 1, 2):
            yield case((ifx,), [
                *trc_base_writes,
                (arena + 0x2c20, pack("<IIIIII", 0, 0x0f, 0x30, 0x40, 0, 0x7f)),
            ])
        return
    if name == "rc_get_sta_trc":
        for ifx, m0, m1, m20 in ((0, 0, 0, 0), (0, 1, 0, 1), (0, 3, 0, 3), (1, 0, 4, 4)):
            yield case((ifx,), [
                *trc_base_writes,
                (arena + 0x2b80, pack("<IIII", trc_obj, trc_obj + 136, trc_obj + 272, 0)),
                (arena + 0x2c20, pack("<IIIIII", 0, m0, m1, 0, 0, m20)),
            ])
        return
    if name == "rc_get_trc":
        mac = arena + 0x1500
        for ifx, m, match0, match1 in ((0, 0, 0, 0), (0, 1, 1, 0), (0, 3, 0, 0), (0, 3, 0, 1), (1, 2, 0, 1)):
            yield case((ifx, mac), [
                *trc_base_writes,
                (mac, b"\x11\x22\x33\x44\x55\x66"),
                (trc_obj + 31, b"\x11\x22\x33\x44\x55\x66" if match0 else b"\x00"*6),
                (trc_obj + 136 + 31, b"\x11\x22\x33\x44\x55\x66" if match1 else b"\xaa"*6),
                (arena + 0x2b80, pack("<II", trc_obj, trc_obj + 136)),
                (arena + 0x2c20, pack("<IIIIII", 0, m, m, 0, 0, m)),
            ])
        # Only the selected interface's ifx_mask word names the matching connection.
        for ifx, match0, match1 in ((0, 0, 1), (1, 1, 0), (1, 0, 1), (2, 1, 1), (3, 0, 1)):
            masks = [2 if i == ifx else 1 for i in range(4)]
            yield case((ifx, mac), [
                *trc_base_writes,
                (mac, b"\x11\x22\x33\x44\x55\x66"),
                (trc_obj + 31, b"\x11\x22\x33\x44\x55\x66" if match0 else b"\x00"*6),
                (trc_obj + 136 + 31, b"\x11\x22\x33\x44\x55\x66" if match1 else b"\xaa"*6),
                (arena + 0x2b80, pack("<II", trc_obj, trc_obj + 136)),
                (arena + 0x2c20, pack("<IIIIII", 0, *masks, 3)),
            ])
        return
    if name in ("rc_get_trc_by_index", "rc_get_trc_default"):
        # Every g_per_conn_trc[] slot holds a distinct pointer (never dereferenced here), so
        # returning the connection slot, the interface default or the wrong default differ.
        slots = pack("<19I", *(trc_obj + 136 * i for i in range(19)))
        for ifx, idx, m, m20 in ((0, 0, 1, 1), (0, 1, 0, 0), (1, 0, 0, 0), (1, 1, 0, 0), (1, 1, 0, 2), (1, 2, 4, 4), (2, 0, 1, 1), (0, 20, 1, 1)):
            args = (ifx, idx) if name == "rc_get_trc_by_index" else (ifx,)
            yield case(args, [
                *trc_base_writes,
                (arena + 0x2b80, slots),
                (arena + 0x2c20, pack("<IIIIII", 0, m, m, 0, 0, m20)),
            ])
        # active_mask (trc_ctl +0x14) with only bit idx, only its neighbours, all or all but bit
        # idx set; ifx_mask[] holds the complement so reading the wrong word changes the result.
        for ifx, idx in product((0, 1, 2, 3, 255), (0, 1, 2, 5, 15, 16, 17, 18)):
            bit = 1 << idx
            for m20 in (bit, bit << 1, bit >> 1, 0xffffffff, 0xffffffff ^ bit):
                args = (ifx, idx) if name == "rc_get_trc_by_index" else (ifx,)
                yield case(args, [
                    *trc_base_writes,
                    (arena + 0x2b80, slots),
                    (arena + 0x2c20, pack("<IIIIII", 0, ~m20 & 0xffffffff, ~m20 & 0xffffffff,
                                          ~m20 & 0xffffffff, ~m20 & 0xffffffff, m20)),
                ])
        return
    if name == "trc_init":
        for alloc_ptr in (0, arena + 0x1600, (arena + 0x1600) | 1):
            yield case((), [
                *trc_base_writes,
                (w31.RET_MAP["osi_slot_372"], pack("<I", alloc_ptr)),
            ])
        return
    if name == "trc_deinit":
        yield case((), [
            *trc_base_writes,
            (arena + 0x2b80, pack("<19I", trc_obj, 0, trc_obj + 136, *([0]*16))),
        ])
        return
    if name == "trc_update_def_rate":
        for a1, a2 in ((0, 0), (0, 1), (1, 0), (1, 2), (1, 3), (2, 0)):
            yield case((0, a1, a2), [
                *trc_base_writes,
                (arena + 0x2b80 + 68, pack("<II", trc_obj, trc_obj + 136)),
            ])
        return
    if name == "trc_update_ifx_phy_mode":
        for ifx, mode in ((0, 0), (0, 1), (0, 2), (0, 6), (1, 0), (1, 3), (1, 6), (2, 0)):
            yield case((ifx, mode), [
                *trc_base_writes,
                (arena + 0x2b80 + 68, pack("<II", trc_obj, trc_obj + 136)),
            ])
        return
    if name == "rc_set_per_conn_fix_rate":
        for idx, mask, rate, has_trc, t14, t25, lim in (
            (0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 2, 0x80, 0),
            (0, 0, 0, 1, 0, 0x80, 0),
            (0, 0, 0, 1, 2, 0x00, 0),
            (0, 1, 0x0b, 1, 2, 0x80, 19200),
            (0, 1, 0x10, 1, 2, 0x80, 19200),
            (0, 1, 0x13, 1, 2, 0x80, 19200),
            (0, 1, 0x13, 1, 0, 0x80, 0),
            (0, 1, 0x13, 1, 2, 0x00, 19200),
            (17, 1, 0x13, 1, 0, 0, 0),
            (18, 2, 0x00, 1, 0, 0, 0),
            (19, 1, 0, 1, 0, 0, 0),
        ):
            yield case((idx,), [
                *trc_base_writes,
                (trc_obj + 14, bytes([t14])),
                (trc_obj + 25, bytes([t25])),
                (arena + 0x2b80, pack("<19I", *([trc_obj if has_trc else 0] * 19))),
                (arena + 0x2c40, pack("<I", mask)),
                (arena + 0x2c44, pack("<II", rate, rate)),
                (w31.RET_MAP["rx11NRate2AMPDULimit"], pack("<I", lim)),
            ])
        # Rate words at the aggregation-floor edges (15, 18 = &7 == 2, 19, 31), the
        # SoftAP slot (group 1, s_fix_rate[4..7]) beside distinct station-slot bytes,
        # and the disabled path with AMPDU off in a non-operational state.
        for idx, mask, slot0, slot1, t14, t25 in (
            (0, 1, 15, 0, 0, 0x80),
            (0, 1, 18, 0, 0, 0x80),
            (0, 1, 31, 0, 0, 0x80),
            (0, 1, 19, 0, 1, 0x80),
            (1, 2, 0x13131313, 0x1f15171b, 0, 0x80),
            (1, 2, 0x1b1b1b1b, 0x12131415, 2, 0x80),
            (20 - 2, 2, 0x0a0a0a0a, 0x1d1c1b1a, 0, 0x80),
            (0, 0, 0, 0, 0, 0x00),
            (0, 0, 0, 0, 1, 0x00),
        ):
            yield case((idx,), [
                *trc_base_writes,
                (trc_obj + 14, bytes([t14])),
                (trc_obj + 25, bytes([t25])),
                (arena + 0x2b80, pack("<19I", *([trc_obj] * 19))),
                (arena + 0x2c40, pack("<I", mask)),
                (arena + 0x2c44, pack("<II", slot0, slot1)),
                (w31.RET_MAP["rx11NRate2AMPDULimit"], pack("<I", 19200)),
            ])
        return
    if name == "rc_enable_trc":
        mac = arena + 0x1500
        for ifx, idx, existing, alloc_ptr, m0, m1, m20, match in (
            (0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, arena + 0x1600, 0, 0, 0, 0),
            (0, 0, trc_obj, 0, 0, 0, 0, 0),
            (0, 0, trc_obj, 0, 0, 0, 1, 0),
            (0, 0, trc_obj, 0, 1, 0, 1, 1),
            (0, 0, trc_obj, 0, 1, 0, 1, 0),
            (1, 2, trc_obj, 0, 0, 4, 4, 1),
        ):
            yield case((ifx, mac, idx, 1), [
                *trc_base_writes,
                (mac, b"\x11\x22\x33\x44\x55\x66"),
                (trc_obj + 31, b"\x11\x22\x33\x44\x55\x66" if match else b"\x00"*6),
                (arena + 0x2b80 + idx * 4, pack("<I", existing)),
                (arena + 0x2c20, pack("<IIIIII", 0, m0, m1, 0, 0, m20)),
                (w31.RET_MAP["osi_slot_372"], pack("<I", alloc_ptr)),
            ])
        return
    if name in ("rc_get_fix_rate", "rc_set_fix_rate"):
        out1, out2 = arena + 0x1500, arena + 0x1510
        for ifx, mask, rate in ((0, 0, 0), (0, 1, 0x0b), (1, 2, 0x10), (2, 0, 0)):
            args = (ifx, out1, out2) if name == "rc_get_fix_rate" else (ifx, mask & 1, rate)
            yield case(args, [
                *trc_base_writes,
                (arena + 0x2c40, pack("<I", mask)),
                (arena + 0x2c44, bytes([rate] * 8)),
            ])
        return
    if name in ("trc_get_espnow_rate", "trc_get_80211_tx_rate", "trc_set_80211_tx_rate"):
        for ifx, val in ((0, 0x0b), (1, 0x10)):
            args = (ifx, val) if name == "trc_set_80211_tx_rate" else (ifx,)
            yield case(args, [
                *trc_base_writes,
                (arena + 0x2c50, pack("<II", 0x0b, 0x10)),
                (arena + 0x2c80, pack("<II", 0x00, 0x00)),
            ])
        return
    if name in ("trc_get_80211_tx_rate_config", "trc_set_80211_tx_rate_config"):
        buf = arena + 0x1500
        for ifx in (0, 1):
            yield case((ifx, buf), [
                *trc_base_writes,
                (buf, bytes(range(12))),
                (arena + 0x2c60, bytes(range(24))),
            ])
        return
    return FALLTHROUGH
