# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave40', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave40_callbacks as w40
    osi_tbl = arena + 0x2200
    rx_dscr = arena + 0x1000   # 64B rx descriptor
    rx_dscr2 = arena + 0x1080  # 64B next rx descriptor
    rx_buf = arena + 0x1100    # 256B rx payload buffer
    eb = arena + 0x1200        # 128B eb
    pkt_buf = arena + 0x1300   # 256B payload/sniffer/csi buffer
    out_buf = arena + 0x1400   # 256B output/arg buffer
    wdev_funcs_buf = arena + 0x1500  # 512B pp_wdev_funcs struct
    ptxrx = arena + 0x1700     # 1024B pTxRx struct
    osi_writes = [
        (arena + 0x840, pack("<I", osi_tbl)),
        (arena + 0x21a0, pack("<I", osi_tbl)),
        (osi_tbl + 4, pack("<I", w40.ADDR_MAP["osi_slot_4"])),
        (osi_tbl + 8, pack("<I", w40.ADDR_MAP["osi_slot_8"])),
        (osi_tbl + 40, pack("<I", w40.ADDR_MAP["osi_slot_40"])),
        (osi_tbl + 44, pack("<I", w40.ADDR_MAP["osi_slot_44"])),
        (osi_tbl + 176, pack("<I", w40.ADDR_MAP["osi_slot_176"])),
        (osi_tbl + 256, pack("<I", w40.ADDR_MAP["osi_slot_256"])),
        (osi_tbl + 260, pack("<I", w40.ADDR_MAP["osi_slot_260"])),
        (osi_tbl + 264, pack("<I", w40.ADDR_MAP["osi_slot_264"])),
        (osi_tbl + 344, pack("<I", w40.ADDR_MAP["osi_slot_344"])),
        (osi_tbl + 352, pack("<I", w40.ADDR_MAP["osi_slot_352"])),
        (osi_tbl + 356, pack("<I", w40.ADDR_MAP["osi_slot_356"])),
        (osi_tbl + 360, pack("<I", w40.ADDR_MAP["osi_slot_360"])),
    ]
    wdev_ctrl_init = bytearray(56)
    wdev_ctrl_init[0:4] = pack("<I", rx_dscr)
    wdev_ctrl_init[4:8] = pack("<I", rx_dscr2)
    wdev_ctrl_init[8:12] = pack("<I", w40.ADDR_MAP["cb_sniffer_rx"])
    wdev_ctrl_init[46] = 0x60
    wdev_ctrl_init[47] = 0x17
    wdev_ctrl_init[52] = 0x05
    wdev_base = [
        *osi_writes,
        (arena + 0x890, pack("<I", 0x00010000)),
        (arena + 0x2000, pack("<III", w40.ADDR_MAP["cb_ftm_set_t1t4"], w40.ADDR_MAP["cb_ftm_record_t1t4"], w40.ADDR_MAP["cb_ftm_record_t2t3"])),
        (arena + 0x200c, pack("<II", w40.ADDR_MAP["cb_csi_rx"], arena + 0x1480)),
        (arena + 0x2014, pack("<II", 102400, 0x1234)),
        (arena + 0x201c, pack("<I", 0)),
        (arena + 0x2020, bytes(wdev_ctrl_init)),
        (arena + 0x205c, pack("<I", ptxrx)),
        (arena + 0x2060, b"\x00" * 116),
        (arena + 0x2100, b"\x00" * 132),
        (arena + 0x2190, pack("<III", wdev_funcs_buf, 0, arena + 0x201c)),
        (arena + 0x2800, b"\x00" * 1024),
        (arena + 0x3740, b"\x00" * 128),
        (ptxrx, b"\x00" * 1024),
        (ptxrx + 952, pack("<I", 128)),
        (rx_dscr, pack("<IIII", 0x80080040, rx_buf, rx_dscr2, 0)),
        (rx_dscr2, pack("<IIII", 0x80080040, rx_buf, 0, 0)),
        (rx_buf, b"\x00" * 256),
        (eb, b"\x00" * 128),
        (eb + 4, pack("<II", out_buf, out_buf)),
        (eb + 44, pack("<I", out_buf + 64)),
        (pkt_buf, b"\x00" * 256),
        (out_buf, b"\x00" * 256),
        (out_buf + 4, pack("<I", arena + 0x2d00)),
        (arena + 0x2c00, b"\x00" * 512),
        (wdev_funcs_buf, b"\x00" * 512),
        (w40.RET_MAP["osi_slot_176"], pack("<I", pkt_buf)),
        (w40.RET_MAP["osi_slot_344"], pack("<I", pkt_buf)),
        (w40.RET_MAP["osi_slot_352"], pack("<I", pkt_buf)),
        (w40.RET_MAP["osi_slot_356"], pack("<I", pkt_buf)),
        (w40.RET_MAP["osi_slot_360"], pack("<I", pkt_buf)),
        (w40.RET_MAP["esf_buf_alloc"], pack("<I", eb)),
        (w40.RET_MAP["hal_mac_rx_get_last_dscr"], pack("<I", rx_dscr2)),
        (w40.RET_MAP["hal_mac_rx_read_rxdscrnext"], pack("<I", rx_dscr2)),
    ]
    if name in ("wdev_csi_hw_bug_check", "wDev_Reset_TBTT", "wDev_reset_bcnSendTick",
                "wDev_Mesh_Enable_Tsf", "wdev_set_promis_misc_buf", "wDev_FetchFirstDesc",
                "wDev_disable_low_rate", "wDev_enable_low_rate", "wDev_is_low_rate_enable",
                "wdev_process_beacon_filter", "wdev_is_mgmt_hwdecr_enabled",
                "wdev_mac_special_reg_load", "wdev_mac_special_reg_store", "wdev_data_init"):
        for r in (0, 1):
            yield case((), [
                *wdev_base,
                (w40.RET_MAP["hal_mac_is_low_rate_enabled"], pack("<I", r)),
                (w40.RET_MAP["hal_crypto_mgmt_rx_enabled"], pack("<I", r)),
                (w40.RET_MAP["hal_beacon_ie_crc_get"], pack("<I", 0x1234 if r else 0)),
            ])
        return
    if name in ("wdev_bank_store", "wdev_bank_load"):
        for a, b, c in ((0x60033000, pkt_buf, 172), (0x60034000, out_buf, 64)):
            yield case((a, b, c), [*wdev_base])
        return
    if name in ("wdev_mac_reg_store", "wdev_mac_reg_load", "wDev_SetCurChannel", "wdev_funcs_init"):
        for v in (0, 4, 8, 12):
            a0 = v if name == "wdev_funcs_init" else out_buf
            yield case((a0,), [
                *wdev_base,
                (out_buf, bytes([v & 0xff, (v + 1) & 0xff, 0, 0])),
                (w40.RET_MAP["esp_pp_rom_version_get"], pack("<I", 9387209 if v else 0)),
                (w40.RET_MAP["osi_slot_352"], pack("<I", wdev_funcs_buf if v else 0)),
            ])
        return
    if name in ("wDev_Set_Beacon_Int", "wdev_process_tbtt", "wdev_process_tsf_timer",
                "wDev_RxSecError", "wDev_Crypto_Disable", "wDev_remove_KeyEntry_all_cnx",
                "wdev_record_rx_linked_list"):
        vals = (0, 1, 2, 3) if name in ("wDev_Crypto_Disable", "wDev_remove_KeyEntry_all_cnx") else (0, 1, 2, 3, 225, 230, 240, 102400)
        if name == "wDev_RxSecError":
            # Both ends of each status range (225..230, 240..252) and the values
            # just outside them.
            vals = vals + (224, 231, 239, 252, 253, 0x1e5)
        for v in vals:
            yield case((v,), [
                *wdev_base,
                (arena + 0x2020 + 28, pack("<IIII", 0x5, 0x3, 0x1, 0)),
            ])
        if name == "wDev_remove_KeyEntry_all_cnx":
            # arity-crossarchive-01: wDev_remove_KeyEntry_all_cnx(ifx, keep_mask). Its retail
            # callers (ic_del_key_all, a tail call forwarding a0/a1) pass ifx 0 or 1 and the
            # word at conn+456 or ic+460 as a1; the body removes the entries set in
            # wDevCtrl[7 + ifx] and clear in a1 (`not a1; and s1, a1, a5`), entries 0..24 only.
            # The cases above leave a1 to the harness's register fill.
            for ifx, keep, words in (
                (0, 0, (0x03000005, 0x3, 0x1, 0)),
                (0, 0x4, (0x03000005, 0x3, 0x1, 0)),
                (0, 0xffffffff, (0x03000005, 0x3, 0x1, 0)),
                (1, 0x1, (0x5, 0x00ff00ff, 0x1, 0)),
                (1, 0x00f000f0, (0x5, 0x00ff00ff, 0x1, 0)),
                (2, 0, (0x5, 0x3, 0x01000000, 0)),
                (3, 0x7, (0x5, 0x3, 0x1, 0x80ff0f0f)),
            ):
                yield case((ifx, keep), [
                    *wdev_base,
                    (arena + 0x2020 + 28, pack("<IIII", *words)),
                ])
        return
    if name == "wDev_remove_KeyEntry":
        # Key-entry masks with every bit set (and keys[2], which retail leaves
        # alone, distinct), entries on both sides of bit 31, so the cleared bit,
        # the shift and which words change are observed.
        for entry, sel in ((0, 1), (5, 0), (17, 2), (31, 3), (33, 1), (255, 0)):
            yield case((entry, sel), [
                *wdev_base,
                (arena + 0x2020 + 0x1c, pack("<IIII", 0xffffffff, 0xfedcba98, 0x7fffffff, 0xaaaaaaaa)),
            ])
    if name in ("wDev_Mesh_Set_TBTT", "wDev_remove_KeyEntry", "wdev_set_csi_rx_cb",
                "wdev_dump_rx_linked_list", "wDev_DiscardFrame"):
        for a, b in ((0, 0), (1, 1), (2, 3), (3, 0)):
            args = (rx_dscr, b) if name == "wDev_DiscardFrame" else (a, b)
            yield case(args, [*wdev_base])
        return
    if name in ("wDev_ftm_set_t1t4", "wDev_ftm_record_t1t4", "wDev_ftm_record_t2t3",
                "wdev_ftm_set_callbacks", "wDev_record_ftm_data", "wDev_record_ftm_data_local",
                "wdev_csi_len_align"):
        for has_cb, f0, t28, t3, h0, h1, h4, h24, h25 in (
            (0, 0, 0, 0, 0x00, 0, 0, 0, 0),
            (1, 0x10, 0x00000100, 100, 0xd0, 0, 0, 4, 33),
            (1, 0x00, 0x00000500, 0, 0xd0, 0, 1, 4, 33),
            (1, 0x10, 0x00010000, 0x1234, 0xd0, 0x08, 0, 4, 33),
            (1, 0x30, 0x40000000, 0, 0xd0, 0, 0, 4, 33),
            (1, 0x00, 0x00100000, 0x1234, 0xd0, 0, 0, 4, 1),
            (1, 0x00, 0x00100000, 0x1234, 0xd0, 0, 0, 1, 33),
        ):
            if name == "wdev_ftm_set_callbacks":
                args = (w40.ADDR_MAP["cb_ftm_set_t1t4"] if has_cb else 0, w40.ADDR_MAP["cb_ftm_record_t1t4"], w40.ADDR_MAP["cb_ftm_record_t2t3"])
            elif name in ("wDev_ftm_record_t1t4", "wDev_ftm_record_t2t3"):
                args = (eb, f0)
            elif name in ("wDev_record_ftm_data", "wDev_record_ftm_data_local"):
                args = (eb, pkt_buf)
            else:
                args = (eb,)
            yield case(args, [
                *wdev_base,
                (arena + 0x2000, pack("<III", w40.ADDR_MAP["cb_ftm_set_t1t4"] if has_cb else 0,
                                      w40.ADDR_MAP["cb_ftm_record_t1t4"] if has_cb else 0,
                                      w40.ADDR_MAP["cb_ftm_record_t2t3"] if has_cb else 0)),
                (eb + 28, pack("<I", t28)),
                (pkt_buf, bytes([h0, h1, 0, 0, h4]) + b"\x00" * 19 + bytes([h24, h25])),
                (out_buf, pack("<I", f0)),
                (w40.RET_MAP["hal_mac_ftm_get_t3"], pack("<I", t3)),
            ])
        if name == "wDev_record_ftm_data_local":
            # Accepted FTM action frames (category 4, action 33) with every rx_info
            # byte the body reads distinct from its neighbours: rssi sign at 128,
            # rx[11] & 0x7f, the le32 at +12 times 640, and the 11-bit fine field at
            # +28 bits 20..30 on both sides of its 1023/1024 fold. f[1] bits outside
            # 0x48 must not reject the frame.
            def rx_bytes(rssi, b11, t12, w28):
                rx = bytearray(range(0x41, 0x41 + 32))
                rx[0] = rssi
                rx[11] = b11
                rx[12:16] = pack("<I", t12)
                rx[28:32] = pack("<I", w28)
                return bytes(rx)
            for rssi, b11, t12, w28, h1, token, t3 in (
                (0x80, 0xff, 0x12345678, 0x3ff00000 | 0x800fffff, 0x00, 0x5c, 0x1111),
                (0x7f, 0x80, 0x00000001, 0x40000000, 0xb7, 0x01, 0x2222),
                (0xff, 0x45, 0xfedcba98, 0x3ff00000, 0x01, 0xa3, 0x3333),
                (0x00, 0x7f, 0x00000100, 0x00100000, 0x80, 0xff, 0x4444),
                (0x81, 0x01, 0x0000a000, 0x7ff00000, 0x20, 0x10, 0x5555),
                (0x40, 0x3c, 0x00000005, 0x000fffff, 0x04, 0x42, 0x6666),
                (0x7e, 0x00, 0x00000000, 0x80000000, 0x02, 0x00, 0x7777),
            ):
                frame = bytearray(range(0x90, 0x90 + 32))
                frame[0], frame[1], frame[24], frame[25], frame[26] = 0xd0, h1, 4, 33, token
                yield case((eb, pkt_buf), [
                    *wdev_base,
                    (arena + 0x2000, pack("<III", w40.ADDR_MAP["cb_ftm_set_t1t4"],
                                          w40.ADDR_MAP["cb_ftm_record_t1t4"],
                                          w40.ADDR_MAP["cb_ftm_record_t2t3"])),
                    (eb, rx_bytes(rssi, b11, t12, w28)),
                    (pkt_buf, bytes(frame)),
                    (w40.RET_MAP["hal_mac_ftm_get_t3"], pack("<I", t3)),
                ])
        return
    if name == "wDevCheckBlockError":
        for f0, has_d, d0, magic, match_end in (
            (0x00, 0, 0, 0, 0),
            (0x10, 0, 0, 0, 0),
            (0x10, 1, 0x40, 0xdeadbeef, 1),
            (0x10, 1, 0x40, 0x12345678, 1),
            (0x10, 1, 0x40, 0x12345678, 0),
            (0x10, 1, 0xffc, 0x12345678, 1),
            # A dirty block with the check bit clear, or only the other bits set.
            (0x00, 1, 0x40, 0x12345678, 1),
            (0xef, 1, 0x40, 0x12345678, 1),
        ):
            yield case((eb,), [
                *wdev_base,
                (out_buf + 64, pack("<I", f0)),
                (eb + 4, pack("<II", rx_dscr if has_d else 0, rx_dscr if match_end else rx_dscr2)),
                (rx_dscr, pack("<IIII", d0, rx_buf, rx_dscr2, 0)),
                (rx_dscr2, pack("<IIII", 0x40, rx_buf, 0, 0)),
                (rx_buf + 0x40, pack("<I", magic)),
            ])
        return
    if name in ("wDev_Get_Next_TBTT", "wDev_Get_Next_BcnOffset"):
        for bcn_tick, tsf in ((50000, 120000), (0, 120000), (100000, 150000), (0, 250000)):
            yield case((), [
                *wdev_base,
                (arena + 0x2018, pack("<I", bcn_tick)),
                (w40.RET_MAP["hal_get_tsf_time"], pack("<I", tsf)),
            ])
        return
    if name == "wdev_mac_sleep_init":
        for f4, ptr in ((0, 0), (0, pkt_buf), (pkt_buf, 0)):
            yield case((), [
                *wdev_base,
                (arena + 0x2060 + 4, pack("<I", f4)),
                (w40.RET_MAP["osi_slot_344"], pack("<I", ptr)),
            ])
        return
    if name in ("wDev_GetNoiseFloor",
                "wdev_mac_wakeup", "wdev_mac_sleep", "wdev_is_data_in_rxlist",
                "wdev_mac_sleep_deinit", "wdev_funcs_deinit",
                "wDev_Rxbuf_Deinit", "wDev_ProcessFiq", "wdevProcessRxSucDataAll"):
        for flag, f1, ev, pwr, dma, nf, ptr, bcn_tick, d0, d4, rst, has_ctrl0 in (
            (0, 0, 0, 0, 0, -90, 0, 0, 0x00080040, 0, 0, 0),
            (0, 1, 0, 0, 0, -90, pkt_buf, 0, 0x00080040, 0, 1, 1),
            (0, 1, 0, 0, 0, -90, 0, 0, 0x00080040, 0, 1, 0),
            (1, 0, 0x00080000, 0, 1, -80, pkt_buf, 50000, 0x40080040, rx_buf, 0, 1),
            (1, 1, 0x00100000, 1, 1, -70, pkt_buf, 50000, 0x80080040, rx_buf, 1, 1),
            (1, 1, 0x00008100, 0xff, 1, -95, 0, 50000, 0xc0080040, 0, 0, 1),
            (0, 0, 0xffffffff, 0x02, 0, 10, rx_dscr, 50000, 0x80080040, rx_buf, 0, 1),
            (0, 1, 0, 0, 0, -90, pkt_buf, 0, 0x00080040, rx_buf, 1, 2),
        ):
            yield case((), [
                *wdev_base,
                (arena + 0x890, pack("<I", ev)),
                (arena + 0x2018, pack("<I", bcn_tick)),
                (arena + 0x201c, pack("<I", rst)),
                (arena + 0x2020, pack("<I", rx_dscr if has_ctrl0 else 0)),
                (arena + 0x2020 + 8, pack("<I", ptr)),
                (arena + 0x2020 + 47, pack("<b", nf)),
                (arena + 0x2060, bytes([flag, f1, 0, 0]) + pack("<I", ptr)),
                (arena + 0x2190, pack("<I", wdev_funcs_buf if flag else 0)),
                (rx_dscr, pack("<IIII", d0, d4, rx_dscr2 if flag else 0, 0)),
                (rx_dscr2, pack("<IIII", d0, d4, rx_dscr if name == "wDev_Rxbuf_Deinit" else 0, 0)),
                (w40.RET_MAP["hal_get_tsf_time"], pack("<I", 120000 if flag else 10000)),
                (w40.RET_MAP["rom_read_hw_noisefloor"], pack("<i", nf)),
                (w40.RET_MAP["hal_mac_interrupt_get_event"], pack("<I", ev)),
                (w40.RET_MAP["hal_pwr_interrupt_get_event"], pack("<I", pwr)),
                (w40.RET_MAP["hal_mac_is_dma_enable"], pack("<I", dma)),
                (w40.RET_MAP["hal_mac_rx_get_last_dscr"], pack("<I", rx_dscr2 if has_ctrl0 == 1 else 0)),
                (w40.RET_MAP["wdev_is_data_in_rxlist"], pack("<I", flag)),
                (w40.RET_MAP["osi_slot_344"], pack("<I", ptr)),
                (w40.RET_MAP["osi_slot_352"], pack("<I", ptr)),
                (w40.RET_MAP["osi_slot_356"], pack("<I", ptr)),
            ])
        if name == "wDev_GetNoiseFloor":
            # Stored noise floors 0, 1, 126..129, 255 (the != 0 and < 128 tests and
            # the signed return), with hardware readings whose low two bits are
            # 1 and 2 (the +2 rounding before >> 2).
            for nf, rom in ((1, -95), (127, -94), (126, -93), (128, -95), (129, -90), (255, -95), (0, -95), (100, 3)):
                yield case((), [
                    *wdev_base,
                    (arena + 0x2020 + 47, bytes([nf])),
                    (w40.RET_MAP["rom_read_hw_noisefloor"], pack("<i", rom)),
                ])
        if name == "wDev_ProcessFiq":
            # Each MAC event bit alone, and bit 0 alone (the neighbour of every
            # mask), so each dispatch is tied to exactly its own bit.
            for ev in (0x00008000, 0x00200000, 0x00004000, 0x01000000, 0x00000080, 0x00080000,
                       0x00000100, 0x00000001, 0x00007fff):
                yield case((), [
                    *wdev_base,
                    (arena + 0x890, pack("<I", ev)),
                    (w40.RET_MAP["hal_mac_interrupt_get_event"], pack("<I", ev)),
                    (w40.RET_MAP["hal_pwr_interrupt_get_event"], pack("<I", 0)),
                    (w40.RET_MAP["hal_mac_is_dma_enable"], pack("<I", 0)),
                ])
        return
    if name == "wDev_Rxbuf_Init":
        for arg, a356, a344, m24 in (
            (0, 0, 0, 0),
            (1, 0, 0, 0),
            (1, arena + 0x2c00, 0, 0),
            (1, arena + 0x2c00, arena + 0x2d00, 0),
            (2, arena + 0x2c00, arena + 0x2d00, 1),
        ):
            yield case((arg,), [
                *wdev_base,
                (arena + 0x3740 + 24, pack("<I", m24)),
                (ptxrx + 952, pack("<I", 64)),
                (w40.RET_MAP["osi_slot_356"], pack("<I", a356)),
                (w40.RET_MAP["osi_slot_344"], pack("<I", a344)),
            ])
        # Odd buffer sizes (stride + 4 with bit 0 set) so every 0xfff/0xffe-style
        # mask on the descriptor length shows, three descriptors, and an empty
        # (count 0) list from a non-NULL zalloc, which links through the stack
        # sentinel only.
        for arg, stride in ((1, 65), (3, 0x63b), (2, 0x7f9), (0, 64)):
            yield case((arg,), [
                *wdev_base,
                (arena + 0x3740 + 24, pack("<I", 0)),
                (ptxrx + 952, pack("<I", stride)),
                (w40.RET_MAP["osi_slot_356"], pack("<I", arena + 0x2c00)),
                (w40.RET_MAP["osi_slot_344"], pack("<I", arena + 0x2d00)),
            ])
        return
    if name in ("wdev_set_promis_misc_pkt", "wdev_set_promis_ctrl_pkt", "wdev_set_promis",
                "wdev_set_promis_filter", "wdev_get_promis_filter",
                "wdev_set_promis_ctrl_filter", "wdev_get_promis_ctrl_filter"):
        for arg, en, flt in (
            (0, 0, 0), (1, 1, 0xffffffff), (1, 1, 0x00), (1, 1, 0x02), (1, 1, 0x08), (1, 0, 0x01),
        ):
            if name in ("wdev_set_promis_filter", "wdev_get_promis_filter",
                        "wdev_set_promis_ctrl_filter", "wdev_get_promis_ctrl_filter"):
                a0 = out_buf
            else:
                a0 = arg
            yield case((a0,), [
                *wdev_base,
                (arena + 0x2020 + 48, bytes([en, 0, 0, 0]) + pack("<I", flt)),
                (out_buf, pack("<II", flt ^ 0x11, flt)),
                (w40.RET_MAP["osi_slot_344"], pack("<I", rx_dscr if en else 0)),
                (w40.RET_MAP["osi_slot_352"], pack("<I", rx_dscr if en else 0)),
                (w40.RET_MAP["osi_slot_356"], pack("<I", rx_dscr if en else 0)),
                (w40.RET_MAP["osi_slot_360"], pack("<I", rx_buf if en else 0)),
            ])
        return
    if name == "wDev_Insert_KeyEntry":
        for a0, a1, a2, a4, a6, a7, a8 in ((0, 0, 0, 0, 0, 0, 0), (1, 1, 2, 1, 1, 1, 1), (2, 0, 3, 2, 0, 0, 1), (3, 2, 1, 2, 1, 1, 0), (0, 1, 2, 3, 2, 0, 1), (1, 0, 2, 1, 3, 1, 0)):
            yield case((a0, a1, a2, out_buf, a4, pkt_buf, a6, a7, a8), [*wdev_base])
        # Distinct byte arguments and a patterned 8-byte address source, so each
        # entry byte, the copied MAC (and nothing beside it) and every argument of
        # the two hal_crypto calls is observed.
        for a0, a1, a2, a4, a6, a7, a8 in ((0x21, 0x01, 0x43, 5, 0x65, 0x76, 0x87), (0x12, 0x00, 0x34, 9, 0x56, 0x78, 0x9a),
                                           (0x33, 0x02, 0x44, 1, 0x55, 0x66, 0x77)):
            yield case((a0, a1, a2, out_buf + 1, a4, pkt_buf, a6, a7, a8), [
                *wdev_base,
                (out_buf, bytes(range(0xa0, 0xa8))),
            ])
        return
    if name == "wDev_AppendRxBlocks":
        for has_ctrl0, reload_f, rxdscrnext, last_dscr, d_nxt in (
            (0, 0, 0, rx_dscr2, 0),
            (1, 1, rx_dscr2, rx_dscr2, rx_dscr2),
            (1, 0, 0, rx_dscr2, 0),
            (1, 0, 0, rx_dscr, 0),
            (1, 0, 0, rx_dscr, rx_dscr2),
        ):
            yield case((rx_dscr, rx_dscr2), [
                *wdev_base,
                (arena + 0x2020, pack("<I", rx_dscr if has_ctrl0 else 0)),
                (rx_dscr, pack("<IIII", 0x80080040, rx_buf, d_nxt, 0)),
                (rx_dscr2, pack("<IIII", 0x80080040, rx_buf, 0, 0)),
                (w40.RET_MAP["hal_mac_rx_is_dscr_reload"], pack("<I", reload_f)),
                (w40.RET_MAP["hal_mac_rx_read_rxdscrnext"], pack("<I", rxdscrnext)),
                (w40.RET_MAP["hal_mac_rx_get_last_dscr"], pack("<I", last_dscr)),
            ])
        # The reload poll never sees the reload (hal_mac_rx_is_dscr_reload's return slot reads 1 on
        # every poll, verify.py read_seq): the 100001-poll budget runs out, 0xc0 falls through and
        # wdev_dump_rx_linked_list runs. In domain: the C3 TRM does not bound the reload time
        # (hardware ruling, coordinator 2026-12-18).
        yield _targets.with_read_seq(case((rx_dscr, rx_dscr2), [
            *wdev_base,
            (arena + 0x2020, pack("<I", rx_dscr)),
            (rx_dscr, pack("<IIII", 0x80080040, rx_buf, rx_dscr2, 0)),
            (rx_dscr2, pack("<IIII", 0x80080040, rx_buf, 0, 0)),
            (w40.RET_MAP["hal_mac_rx_is_dscr_reload"], pack("<I", 1)),
            (w40.RET_MAP["hal_mac_rx_read_rxdscrnext"], pack("<I", rx_dscr2)),
            (w40.RET_MAP["hal_mac_rx_get_last_dscr"], pack("<I", rx_dscr2)),
        ]), {w40.RET_MAP["hal_mac_rx_is_dscr_reload"]: [1]})
        # Round 3: descriptor words with bits 30/29 and bit 0 set and odd size fields, so the
        # owner/eof/suberr masks and the size masks show in the rewritten word and in the
        # sentinel written at buf + size; two buffers so each descriptor's sentinel lands apart.
        rx_buf2 = arena + 0x1300
        for has_ctrl0, w0, w1 in (
            (0, 0x60081041, 0xe00ff0c1),
            (1, 0x7fffffff, 0x40000001),
            (1, 0x20000fff, 0x00abc0ab),
            (0, 0xe1234567, 0x9fedcba9),
        ):
            yield case((rx_dscr, rx_dscr2), [
                *wdev_base,
                (arena + 0x2020, pack("<I", rx_dscr if has_ctrl0 else 0)),
                (rx_dscr, pack("<IIII", w0, rx_buf, rx_dscr2, 0)),
                (rx_dscr2, pack("<IIII", w1, rx_buf2, 0, 0)),
                (rx_buf2, bytes((i * 7 + 1) & 0xff for i in range(256))),
                (w40.RET_MAP["hal_mac_rx_is_dscr_reload"], pack("<I", 0)),
                (w40.RET_MAP["hal_mac_rx_read_rxdscrnext"], pack("<I", 0)),
                (w40.RET_MAP["hal_mac_rx_get_last_dscr"], pack("<I", rx_dscr2)),
            ])
        return
    if name == "wDev_SnifferRxAmpdu":
        for flt, alloc_r, post_r in (
            (0x00, pkt_buf, 0),
            (0x04, 0, 0),
            (0x04, 1, 0),
            (0x04, pkt_buf, 0),
            (0x20, pkt_buf, 1),
        ):
            yield case((eb,), [
                *wdev_base,
                (arena + 0x2020 + 52, pack("<I", flt)),
                (eb + 4, pack("<I", out_buf)),
                (out_buf + 4, pack("<I", rx_buf)),
                (rx_buf + 44, pack("<I", 64)),
                (w40.RET_MAP["osi_slot_360"], pack("<I", alloc_r)),
                (w40.RET_MAP["pp_post"], pack("<I", post_r)),
            ])
        return
    if name == "wdev_csi_rx_process":
        for has_cb, alloc_r, hdr_len, mode, fc0, st47 in (
            (1, arena + 0x2c00, 24, 3, 0x00, 0),
            (0, arena + 0x2c00, 24, 0, 0x00, 0),
            (1, 0, 24, 0, 0x00, 0),
            (1, arena + 0x2c00, 10, 1, 0x04, 0),
            (1, arena + 0x2c00, 24, 0, 0x08, 0),
            (1, arena + 0x2c00, 24, 2, 0x00, 198),
            (1, arena + 0x2c00, 24, 2, 0x00, 245),
            (1, arena + 0x2c00, 24, 2, 0x00, 1),
        ):
            yield case((rx_buf, 32, out_buf, pkt_buf, hdr_len, mode), [
                *wdev_base,
                (arena + 0x200c, pack("<II", w40.ADDR_MAP["cb_csi_rx"] if has_cb else 0, arena + 0x1480)),
                (out_buf + 47, bytes([st47])),
                (pkt_buf, bytes([fc0, 0, 0, 0]) + b"\x11\x22\x33\x44\x55\x66\xaa\xbb\xcc\xdd\xee\xff" + b"\x00" * 16),
                (w40.RET_MAP["osi_slot_360"], pack("<I", alloc_r)),
            ])
        # Patterned cases: the malloc'd info block (arena+0x2c00) is prefilled so a store that
        # is skipped, short or misplaced shows up in the final arena; rx_ctrl (out_buf) and the
        # frame carry distinct nonzero bytes (seq_ctrl at frame[22..23], addresses at 4 and 10);
        # wDevCtrl.channel/second_channel (+0x2c/+0x2d) are nonzero so rx_ctrl[10] is observed.
        info_fill = bytes((0xa0 + i) & 0xff for i in range(96))
        rx_fill = bytes((0x30 + 3 * i) & 0xff for i in range(48))
        for hdr_len, mode, fc0, st47, st46, st48, chan, chan2 in (
            (24, 0, 0x00, 0, 0x55, 0x66, 0x1b, 0x03),    # status 0: seq_ctrl >> 4 stored at +82
            (24, 1, 0x08, 198, 0x55, 0x66, 0x1b, 0x03),  # status 198, rx_kind 1 -> info[60] = 1
            (24, 2, 0x88, 245, 0x55, 0x66, 0x05, 0x0c),  # status 245
            (24, 0, 0x00, 1, 0x00, 0x00, 0x1b, 0x03),    # status 1 (neighbours 0): +82 left as is
            (24, 0, 0x00, 197, 0x00, 0x00, 0x1b, 0x03),  # just below 198
            (24, 0, 0x00, 199, 0x00, 0x00, 0x1b, 0x03),  # just above 198
            (24, 0, 0x00, 244, 0x00, 0x00, 0x1b, 0x03),  # just below 245
            (24, 0, 0x00, 246, 0x00, 0x00, 0x1b, 0x03),  # just above 245
            (24, 0, 0x04, 0, 0x55, 0x66, 0x1b, 0x03),    # control frame: +82 = 0xffff
            (24, 0, 0x05, 1, 0x55, 0x66, 0x1b, 0x03),    # (fc & 12) == 4 with bit 0 set
            (24, 0, 0x0c, 0, 0x55, 0x66, 0x1b, 0x03),    # (fc & 12) == 12: not control
            (16, 0, 0x00, 0, 0x55, 0x66, 0x1b, 0x03),    # frame_len 16: addr copied from frame+10
            (15, 0, 0x00, 0, 0x55, 0x66, 0x1b, 0x03),    # frame_len 15: +48..+53 zeroed
            (10, 2, 0x00, 0, 0x55, 0x66, 0x0f, 0x0f),    # short frame, other channel bytes
        ):
            frame = bytes([fc0]) + bytes((0x11 * i + 7) & 0xff for i in range(1, 32))
            ctrl = bytearray(rx_fill)
            ctrl[46], ctrl[47] = st46, st47
            yield case((rx_buf, 0x12345, out_buf, pkt_buf, hdr_len, mode), [
                *wdev_base,
                (arena + 0x2020 + 0x2c, bytes([chan, chan2])),
                (arena + 0x2c00, info_fill),
                (out_buf, bytes(ctrl) + bytes([st48]) + b"\x77" * 15),
                (pkt_buf, frame),
                (w40.RET_MAP["osi_slot_360"], pack("<I", arena + 0x2c00)),
            ])
        return
    if name == "wDev_IndicateCtrlFrame":
        for a2, csi_len, en, rx0, alloc_r, post_r in (
            (0, 16, 0, 0, pkt_buf, 0),
            (1, 0, 0, 0, pkt_buf, 0),
            (1, 16, 1, 0x80000000, pkt_buf, 0),
            (1, 16, 1, 0, 0, 0),
            (1, 16, 0, 0, pkt_buf, 0),
            (1, 16, 1, 0, pkt_buf, 1),
        ):
            yield case((rx_dscr, 0, a2, 0), [
                *wdev_base,
                (arena + 0x2020 + 48, bytes([en])),
                (rx_buf, pack("<I", rx0)),
                (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
                (w40.RET_MAP["osi_slot_360"], pack("<I", alloc_r)),
                (w40.RET_MAP["pp_post"], pack("<I", post_r)),
            ])
        # Patterned receive data (every copied byte and the frame-length word at
        # copy+44 are distinct), a dirty copy buffer, descriptor words with bits 11
        # and 24 set beside an odd 12-bit length, and the promiscuous skip tested on
        # bit 0 alone.
        pat = bytes(((i * 0x2d + 0x13) & 0xff) | 0x81 for i in range(256))
        for csi_len, en, rx0, d0 in (
            (16, 1, 0x00000001, 0x81081840),
            (12, 0, 0x7fffffff, 0x8007b840),
            (40, 0, 0x12345678, 0x80096840),
            (4, 1, 0x0000a5a5, 0x810c9fff),
        ):
            yield case((rx_dscr, 0, 1, 0), [
                *wdev_base,
                (arena + 0x2020 + 48, bytes([en])),
                (rx_dscr, pack("<IIII", d0, rx_buf, rx_dscr2, 0)),
                (rx_buf, pack("<I", rx0) + pat[4:]),
                (pkt_buf, b"\xcc" * 256),
                (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
                (w40.RET_MAP["osi_slot_360"], pack("<I", pkt_buf)),
                (w40.RET_MAP["pp_post"], pack("<I", 0)),
            ])
        return
    if name == "wDev_SnifferRxData":
        rx_dscr3 = arena + 0x10c0
        for a0, a1, a2, a3, flt, fc, csi_len, alloc_r, post_r in (
            (rx_dscr, 1, 64, 0, 0x3f, 0x00, 0, arena + 0x2c00, 0),
            (rx_dscr, 1, 120, 0, 0x3f, 0x00, 0, arena + 0x2c00, 0),
            (rx_dscr, 1, 0, 0, 0x00, 0x00, 0, arena + 0x2c00, 0),
            (rx_dscr, 1, 0, 0, 0x3f, 0x00, 0, 0, 0),
            (rx_dscr, 1, 0, 0, 0x3f, 0x04, 0, 1, 0),
            (rx_dscr, 1, 0, 0, 0x3f, 0x08, 16, arena + 0x2c00, 0),
            (rx_dscr, 1, 0, 0, 0x3f, 0x0c, 0, arena + 0x2c00, 1),
            (rx_dscr2, 2, 0, 1, 0x3f, 0x08, 16, arena + 0x2c00, 0),
            (rx_dscr3, 3, 0, 0, 0x3f, 0x08, 0, arena + 0x2c00, 0),
        ):
            yield case((a0, a1, a2, a3), [
                *wdev_base,
                (rx_dscr2, pack("<IIII", 0x80080040, rx_buf, rx_dscr3, 0)),
                (rx_dscr3, pack("<IIII", 0x80080040, rx_buf, 0, 0)),
                (arena + 0x2020 + 52, pack("<I", flt)),
                (rx_buf + 48, pack("<H", fc)),
                (rx_buf + 48 + 16, pack("<H", fc)),
                (rx_buf + 28, pack("<I", csi_len << 8)),  # rx_ctrl word 7: what ROM reads
                (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
                (w40.RET_MAP["osi_slot_360"], pack("<I", alloc_r)),
                (w40.RET_MAP["pp_post"], pack("<I", post_r)),
            ])
        # Patterned payload: the copies into the allocated packet become visible, so the
        # copy offsets and lengths are checked. Filter words isolate single bits so each
        # frame class's filter constant is checked on both sides.
        pattern = bytes((i * 37 + 11) & 0xff for i in range(256))
        for a0, a1, a2, flt, fc, csi_len in (
            (rx_dscr, 1, 121, 0x08, 0x08, 0),    # status&0xf8==120 with low bits set
            (rx_dscr, 1, 120, 0x08, 0x08, 0),    # 120 path, filter 8 bit
            (rx_dscr, 1, 120, 0x01, 0x08, 0),    # 120 path rejected by filter bit 0
            (rx_dscr, 1, 0, 0x01, 0x00, 0),      # class 0 (type 0, filter 1)
            (rx_dscr, 1, 0, 0x02, 0x00, 0),      # class 0 rejected by filter bit 1
            (rx_dscr, 1, 0, 0x3f, 0x01, 0),      # fc&15 == 1 -> class "other"
            (rx_dscr, 1, 0, 0x02, 0x04, 0),      # class 4 (type 1, filter 2)
            (rx_dscr, 1, 0, 0x01, 0x04, 0),      # class 4 rejected by filter bit 0
            (rx_dscr, 1, 0, 0x04, 0x08, 0),      # other class, filter 20 bit 2
            (rx_dscr, 1, 0, 0x01, 0x08, 0),      # other class rejected by filter bit 0
            (rx_dscr, 1, 0, 0x3f, 0x08, 16),     # one block with CSI
            (rx_dscr2, 2, 0, 0x3f, 0x08, 16),    # two blocks with CSI
            (rx_dscr3, 3, 0, 0x3f, 0x08, 16),    # three blocks with CSI (middle block)
            (rx_dscr3, 3, 0, 0x3f, 0x04, 0),     # three blocks, no CSI
        ):
            yield case((a0, a1, a2, 0), [
                *wdev_base,
                (rx_dscr2, pack("<IIII", 0x80080040, rx_buf, rx_dscr3, 0)),
                (rx_dscr3, pack("<IIII", 0x80080040, rx_buf, 0, 0)),
                (arena + 0x2020 + 52, pack("<I", flt)),
                (rx_buf, pattern),
                (rx_buf + 44 + csi_len, pack("<I", 0x5a5a1fff)),
                (rx_buf + 48 + csi_len, pack("<H", fc)),
                (rx_buf + 28, pack("<I", csi_len << 8)),  # rx_ctrl word 7: what ROM reads
                (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
                (w40.RET_MAP["osi_slot_360"], pack("<I", arena + 0x2c00)),
                (w40.RET_MAP["pp_post"], pack("<I", 0)),
            ])
        # Short descriptors (length field in bits 12..23): a frame whose payload is empty
        # after the 44-byte header, and a two-block frame whose last block is a 16-byte tail,
        # so an over-long first-block copy is not hidden by the next block's copy.
        for a0, a1, d0, d2, csi_len in (
            (rx_dscr, 1, 0x8002c040, 0x80080040, 0),
            (rx_dscr2, 2, 0x80080040, 0x80010040, 16),
            (rx_dscr2, 2, 0x80080040, 0x80010040, 0),
        ):
            yield case((a0, a1, 0, 0), [
                *wdev_base,
                (rx_dscr, pack("<IIII", d0, rx_buf, rx_dscr2, 0)),
                (rx_dscr2, pack("<IIII", d2, rx_buf, 0, 0)),
                (arena + 0x2020 + 52, pack("<I", 0x3f)),
                (rx_buf, pattern),
                (rx_buf + 44 + csi_len, pack("<I", 0x5a5a1fff)),
                (rx_buf + 48 + csi_len, pack("<H", 0x08)),
                (rx_buf + 28, pack("<I", csi_len << 8)),  # rx_ctrl word 7: what ROM reads
                (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
                (w40.RET_MAP["osi_slot_360"], pack("<I", arena + 0x2c00)),
                (w40.RET_MAP["pp_post"], pack("<I", 0)),
            ])
        # Real CSI lengths (rom-real-01 finding 2). The ROM's wdev_csi_len_align reads
        # rx_ctrl word 7 (bits 8..17, rounded up to 4) and returns up to 1024, which the
        # 256-byte rx_buf cannot hold: these frames live in a 768-byte buffer at +0x2e00
        # (one block) or that buffer plus a 256-byte second block at +0x3100, and the
        # packet is allocated at +0x3200 (up to 0x500 bytes). Raw fields 128, 384, 612
        # and 613 (rounded up to 616).
        big, big2, pkt = arena + 0x2e00, arena + 0x3100, arena + 0x3200
        bigpat = bytes((i * 29 + 7) & 0xff for i in range(0x300))
        for raw, frame, blocks, fc in (
            (128, 64, 1, 0x08), (384, 64, 1, 0x08), (612, 64, 1, 0x08), (613, 40, 1, 0x08),
            (384, 100, 1, 0x00), (612, 56, 1, 0x04), (128, 64, 2, 0x08), (612, 40, 2, 0x08),
        ):
            csi = (raw + 3) & ~3
            first = 44 + csi + (frame if blocks == 1 else 0)
            d0 = 0x80000000 | (first << 12) | 0x300
            buf = bytearray(bigpat)
            buf[28:32] = pack("<I", (raw << 8) | 0x5a)
            buf[44:48] = pack("<I", 0x5a5a1000 | (first & 0xfff))
            if 44 + csi + 2 <= len(buf):
                buf[44 + csi:46 + csi] = pack("<H", fc)
            writes = [
                *wdev_base,
                (arena + 0x2020 + 52, pack("<I", 0x3f)),
                (big, bytes(buf)),
                (big2, bytes((i * 13 + 3) & 0xff for i in range(0x100))),
                (pkt, b"\x00" * 0x500),
                (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi)),
                (w40.RET_MAP["osi_slot_360"], pack("<I", pkt)),
                (w40.RET_MAP["pp_post"], pack("<I", 0)),
            ]
            if blocks == 1:
                writes.append((rx_dscr, pack("<IIII", d0, big, rx_dscr2, 0)))
                yield case((rx_dscr, 1, 0, 0), writes)
            else:
                writes.append((rx_dscr, pack("<IIII", d0, big, rx_dscr2, 0)))
                writes.append((rx_dscr2, pack("<IIII", 0x80000000 | ((frame + 16) << 12) | 0x100, big2, 0, 0)))
                yield case((rx_dscr2, 2, 0, 0), writes)
        return
    if name == "wDev_IndicateFrame":
        rx_dscr3 = arena + 0x10c0
        for a0, a1, a2, a3, d0, alloc_r, csi_len, en, rx0 in (
            (0, 0, rx_dscr, 1, 0x80080040, 0, 0, 0, 0),
            (1, 0, rx_dscr, 1, 0x80080040, 0, 0, 0, 0),
            (1, 0, rx_dscr, 1, 0x80200040, eb, 0, 0, 0),
            (1, 1, rx_dscr, 1, 0x80080040, eb, 16, 1, 0),
            (1, 0, rx_dscr, 1, 0x80080040, eb, 16, 1, 0x80000000),
            (0, 1, rx_dscr2, 2, 0x80080040, eb, 0, 0, 0),
            (0, 0, rx_dscr3, 3, 0x80080040, eb, 16, 0, 0),
        ):
            yield case((a0, a1, a2, a3, 0x55), [
                *wdev_base,
                (eb + 16, pack("<I", rx_buf)),
                (rx_dscr, pack("<IIII", d0, rx_buf, rx_dscr2, 0)),
                (rx_dscr2, pack("<IIII", 0x80080040, rx_buf, rx_dscr3, 0)),
                (rx_dscr3, pack("<IIII", 0x80080040, rx_buf, 0, 0)),
                (arena + 0x2020 + 48, bytes([en])),
                (rx_buf, pack("<I", rx0)),
                (w40.RET_MAP["esf_buf_alloc"], pack("<I", alloc_r)),
                (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
            ])
        # Patterned payloads (every copy offset and length shows in the output
        # buffer), all-ones descriptor and meta words (their masks show), a CSI info
        # length word with bits above 0xfff, distinct nonzero channel bytes, and the
        # 500/501 head-length boundary of the small-buffer allocation.
        pat = bytes(((i * 0x3b + 0x11) & 0xff) | 1 for i in range(256))
        for a0, a1, last, count, d0, csi_len, en, rx0, info44 in (
            (1, 0, rx_dscr, 1, 0x801f4040, 0, 0, 0, 0),
            (1, 1, rx_dscr, 1, 0x801f5040, 0, 0, 0, 0),
            (1, 0, rx_dscr, 1, 0x800c8040, 16, 0, 0, 0xfffff123),
            (1, 1, rx_dscr, 1, 0x800c8040, 12, 1, 0x7fffffff, 0x0000a5a5),
            (0, 0, rx_dscr2, 2, 0x800a0040, 8, 0, 0, 0xffff0fff),
            (0, 1, rx_dscr3, 3, 0x80080040, 4, 1, 0x80000000, 0x12345678),
            (1, 0, rx_dscr3, 3, 0x80060040, 0, 0, 0, 0),
            # skip = 44 + 40 > stride / 2, so a first copy of stride + skip bytes
            # would reach past what the later descriptors overwrite.
            (0, 0, rx_dscr2, 2, 0x80080040, 40, 0, 0, 0),
            (0, 1, rx_dscr3, 3, 0x80080040, 40, 0, 0, 0),
        ):
            yield case((a0, a1, last, count, 0x55 + count), [
                *wdev_base,
                (arena + 0x2020 + 0x2c, bytes([0x0b, 0x07])),
                (eb + 16, pack("<I", rx_buf)),
                (rx_dscr, pack("<IIII", d0, rx_buf, rx_dscr2, 0)),
                (rx_dscr2, pack("<IIII", 0x80070040 if csi_len != 40 else 0x80010040, rx_buf, rx_dscr3, 0)),
                (rx_dscr3, pack("<IIII", 0x80050040 if csi_len != 40 else 0x80010040, rx_buf, 0, 0)),
                (arena + 0x2020 + 48, bytes([en])),
                (rx_buf, pack("<I", rx0) + pat[4:44] + pack("<I", info44) + pat[48:]),
                (out_buf, pack("<I", 0xffffffff)),
                (out_buf + 64, pack("<III", 0xffffffff if count != 2 else 0x12345678, 0xeeeeeeee, 0xdddddddd)),
                (w40.RET_MAP["esf_buf_alloc"], pack("<I", eb)),
                (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
            ])
        return
    if name == "wDev_IndicateAmpdu":
        # Build AMPDU subframes inside rx_buf (+44 + csi_len = delimiter: len[11:0], byte3=status, halfword+4=fc)
        rx_buf2 = arena + 0x1600
        for d0, d2_0, sub_len, sub_st, sub_fc, rx0, sec_err, alloc_r, csi_len, en in (
            (0x40040040, 0x40040040, 32, 0, 0x0000, 0, 0, eb, 0, 0),           # eof=1, len=64 <= 44+24 -> discard
            (0x40100040, 0x40080040, 2000, 0, 0x0000, 0, 0, eb, 0, 0),         # sub_len > 1575 -> discard
            (0x40100040, 0x40080040, 48, 0, 0x0000, 0, 0, 0, 0, 0),            # esf_buf_alloc == 0 -> discard
            (0x40100040, 0x40080040, 48, 0, 0x4000, 0x10000000, 0, eb, 0, 0),  # encrypted + rx0&0x30000000 -> len-=8, lmacRxDone
            (0x40100040, 0x40080040, 48, 198, 0x4000, 0x00000000, 0, eb, 16, 1), # st==198, rx0==0 -> csi + recycle
            (0x40100040, 0x40080040, 48, 5, 0x0000, 0x80000000, 1, eb, 16, 1), # st==5, sec_err==1, rx0<0 -> sniffer + lmacRxDone
            (0x40100040, 0x40080040, 48, 5, 0x0000, 0x80000000, 0, eb, 0, 0),  # st==5, sec_err==0 -> skip subframe
            (0x00030040, 0x40080040, 48, 0, 0x0000, 0x00010000, 0, eb, 0, 0),  # eof=0, d0_len=48 <= s5=48 -> read fc from next dscr!
            (0x00060040, 0x40080040, 64, 0, 0x0000, 0x00010000, 0, eb, 0, 0),  # eof=0, spans dscr1->dscr2 (0x194, 0x1d4, 0x210, 0x2b4)
            (0x00060040, 0x40080040, 64, 5, 0x0000, 0x00010000, 0, eb, 0, 0),  # eof=0, sec_err=0, spans dscr (0x104, 0x10e)
            (0x40050040, 0x40080040, 64, 5, 0x0000, 0x00010000, 0, eb, 0, 0),  # eof=1, sec_err=0, exceeds dscr1 (0x10e taken)
            (0x40050040, 0x40080040, 64, 0, 0x0000, 0x00010000, 0, eb, 0, 0),  # eof=1, exceeds dscr1 (0x1d4 not taken, 0x1d8 not taken -> recycle)
            (0x40050040, 0x40080040, 36, 0, 0x0000, 0x00010000, 0, eb, 0, 0),  # eof=1, exact fit 44+36==80 (0x1d8 taken, 0x2b4 not taken)
            (0x00050040, 0x40080040, 36, 0, 0x0000, 0x00010000, 0, eb, 0, 0),  # eof=0, exact fit 44+36==80 (0x210 taken)
            (0x00060040, 0x40080040, 48, 0, 0x0000, 0x00010000, 0, eb, 16, 0), # eof=0, spans to rx_dscr2 with csi_len=16 -> 2nd iter (0x23e)
        ):
            off = 44 + csi_len
            delim = pack("<IH", (sub_len & 0xfff) | (sub_st << 24), sub_fc)
            delim2 = pack("<IH", (32 & 0xfff), 0)
            yield case((rx_dscr2, 2, 0x55), [
                *wdev_base,
                (eb + 16, pack("<I", rx_buf)),
                (rx_dscr, pack("<IIII", d0, rx_buf, rx_dscr2, 0)),
                (rx_dscr2, pack("<IIII", d2_0, rx_buf2, 0, 0)),
                (rx_buf, pack("<I", rx0) + b"\x00" * (off - 4) + delim),
                (rx_buf2, pack("<H", sub_fc) + b"\x00" * 10 + (delim2 if csi_len == 16 else b"\x00" * 6) + b"\x00" * 110),
                (arena + 0x2020 + 48, bytes([en])),
                (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
                (w40.RET_MAP["wDev_RxSecError"], pack("<I", sec_err)),
                (w40.RET_MAP["esf_buf_alloc"], pack("<I", alloc_r)),
            ])
        # Patterned payloads: every byte outside the placed delimiters is nonzero and has
        # a low nibble >= 7, so a delimiter read at any wrong offset decodes a length
        # >= 0x700 and discards, and copies of the wrong span or to the wrong place show
        # in memory. Nonzero channel bytes expose the meta channel stores.
        def amp_pat(seed):
            return bytearray(((i * 0x35 + seed) & 0xf0) | (7 + (i * 5 + seed) % 9) for i in range(256))

        def amp_dw(eof, ln):
            return (eof << 30) | ((ln & 0xfff) << 12) | 0x40

        def amp_hdr(raw_len, st, fc):
            return pack("<IH", (raw_len & 0xfff) | (st << 24), fc) + b"\x00\x00"

        for eof1, len1, eof2, len2, rx0, hdrs1, hdrs2, csi_len, en, sec_err in (
            # boundary: offset + 24 >= desc length on the last descriptor
            (1, 67, 1, 128, 0x10000000, ((44, 24, 0, 0),), (), 0, 0, 0),
            (1, 68, 1, 128, 0x10000000, ((44, 24, 0, 0),), (), 0, 0, 0),
            (1, 69, 1, 128, 0x10000000, ((44, 24, 0, 0),), (), 0, 0, 0),
            # subframe length bounds: (raw_len - 24) & 0xfff > 1575
            (1, 256, 1, 128, 0x10000000, ((44, 23, 0, 0),), (), 0, 0, 0),
            (1, 256, 1, 128, 0x10000000, ((44, 24, 0, 0),), (), 0, 0, 0),
            (1, 256, 1, 128, 0x10000000, ((44, 1599, 0, 0),), (), 0, 0, 0),
            (1, 256, 1, 128, 0x10000000, ((44, 1600, 0, 0),), (), 0, 0, 0),
            # odd lengths, two subframes in one descriptor (second at 44 + roundup(len))
            (1, 256, 1, 128, 0x10000000, ((44, 37, 0, 0x0001), (76, 29, 0, 0), (84, 31, 0, 0)), (), 0, 0, 0),
            (1, 256, 1, 128, 0x10000000, ((44, 37, 0, 0x4000), (76, 29, 0, 0), (84, 31, 0, 0)), (), 0, 0, 0),
            (1, 256, 1, 128, 0x00000001, ((44, 37, 0, 0x4000), (76, 29, 0, 0), (84, 31, 0, 0)), (), 0, 1, 0),
            (1, 256, 1, 128, 0xa0000000, ((44, 37, 0, 0x4000), (76, 29, 0, 0), (84, 31, 0, 0)), (), 0, 1, 0),
            (1, 256, 1, 128, 0x90000000, ((60, 37, 0, 0x4000), (92, 29, 0, 0), (100, 31, 0, 0)), (), 16, 1, 0),
            # skipped subframe (status 5, not a security error), then one kept at roundup(end)
            (1, 256, 1, 128, 0x10000000, ((44, 37, 5, 0), (84, 30, 0, 0)), (), 0, 0, 0),
            # skipped subframe ending exactly at a non-last descriptor's end
            (0, 80, 1, 128, 0x10000000, ((44, 36, 5, 0), (80, 30, 0, 0)), ((0, 30, 0, 0),), 0, 0, 0),
            # kept subframe ending exactly at a non-last descriptor's end
            (0, 80, 1, 128, 0x10000000, ((44, 36, 0, 0), (80, 30, 0, 0)), ((0, 30, 0, 0),), 0, 0, 0),
            # kept subframe spilling 1 and 5 bytes into the next descriptor
            (0, 80, 1, 128, 0x10000000, ((44, 37, 0, 0),), ((4, 30, 0, 0),), 0, 0, 0),
            (0, 80, 1, 128, 0x10000000, ((44, 41, 0, 0),), ((8, 30, 0, 0),), 0, 0, 0),
            # delimiter flags exactly at the descriptor end come from the next descriptor
            (0, 48, 1, 128, 0x10000000, ((44, 40, 0, 0x4000),), ((36, 30, 0, 0),), 0, 0, 0),
        ):
            b1 = amp_pat(0x11)
            b1[0:4] = pack("<I", rx0)
            for pos, raw_len, st, fc in hdrs1:
                b1[pos:pos + 8] = amp_hdr(raw_len, st, fc)
            b2 = amp_pat(0x63)
            for pos, raw_len, st, fc in hdrs2:
                b2[pos:pos + 8] = amp_hdr(raw_len, st, fc)
            if len1 == 48:
                b2[0:2] = pack("<H", 0)
            yield case((rx_dscr2, 2, 0x55), [
                *wdev_base,
                (eb + 16, pack("<I", rx_buf)),
                (rx_dscr, pack("<IIII", amp_dw(eof1, len1), rx_buf, rx_dscr2, 0)),
                (rx_dscr2, pack("<IIII", amp_dw(eof2, len2), rx_buf2, 0, 0)),
                (rx_buf, bytes(b1)),
                (rx_buf2, bytes(b2)),
                (arena + 0x2020 + 0x2c, bytes([6, 3])),
                (arena + 0x2020 + 48, bytes([en])),
                (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
                (w40.RET_MAP["wDev_RxSecError"], pack("<I", sec_err)),
                (w40.RET_MAP["esf_buf_alloc"], pack("<I", eb)),
            ])
        return
    # wDev_ProcessRxSucData
    for a1, st47, r8, rx0, rx4, fc, f1, f4, en, flt, en_if, has_pr, m64, osi4, csi_len in (
        (1, 0, 0, 0x00000000, 0, 0x0000, 0, 0, 0, 0x00, 0, 0, 0, 0, 0),
        (1, 1, 0, 0x00000000, 0, 0x0000, 0, 0, 1, 0x3f, 1, 0, 0, 0, 16),          # csi_len=16 (0x4e), st!=0, r8=0 -> discard
        (1, 1, 65, 0x00004000, 0, 0x0000, 0, 0, 0, 0x3f, 1, 0, 0, 0, 0),          # r8=65 (0x7e), en=0 (0xbc)
        (1, 1, 65, 0x00004000, 0, 0x0000, 0, 0, 1, 0x00, 1, 0, 0, 0, 0),          # r8=65, en=1, flt&8==0 (0xc4)
        (1, 1, 65, 0x00004000, 0, 0x0000, 0, 0, 1, 0x08, 1, 0, 0, 0, 0),          # r8=65, en=1, flt&8!=0, rx0&0xc000==0x4000 (0xce not taken)
        (1, 1, 120, 0x00000000, 0, 0x0000, 0, 0, 1, 0x08, 1, 0, 0, 0, 0),         # r8=120 (0x8a), rx0&0xc000!=0x4000 (0xce taken)
        (1, 198, 0, 0xb0000000, 0, 0x0040, 0, 0, 1, 0x3f, 1, 1, 0, 0, 0),         # mgmt probe req, pr!=0, rx0<0
        (1, 245, 0, 0x10000000, 0, 0x0040, 0, 0, 1, 0x3f, 0, 0, 0, 0, 0),         # mgmt probe req, en_if=0
        (1, 0, 0, 0x10000000, 0, 0x0040, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # mgmt probe req, pr==0
        (1, 0, 0, 0x20000000, 0, 0x0080, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # mgmt beacon, AP match (0x17a taken)
        (1, 0, 0, 0x10000000, 0, 0x00d0, 0, 0, 0, 0x00, 1, 0, 4, 0, 0),           # mgmt action + FTM (0x282)
        (1, 0, 0, 0x10000000, 0, 0x00d0, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # mgmt action no FTM
        (1, 0, 0, 0x10000000, 0, 0x0050, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # mgmt other
        (1, 0, 0, 0x10000000, 0, 0x0084, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # ctrl BAR (0x80)
        (1, 0, 0, 0x10000000, 0, 0x0044, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # ctrl 0x44 (0x2d6 not taken)
        (1, 0, 0, 0x10000000, 0, 0x0094, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # ctrl BA (0x90)
        (1, 0, 0, 0x10000000, 0, 0x00a4, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # ctrl PS-Poll (0xa0)
        (1, 0, 0, 0x10000000, 0, 0x00b4, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # ctrl RTS (0xb0)
        (1, 0, 0, 0x10000000, 0, 0x00c4, 4, 0, 0, 0x00, 1, 0, 0, 0, 0),           # ctrl CTS (0xc0)
        (1, 0, 0, 0x10000000, 0, 0x00d4, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # ctrl ACK (0xd0)
        (1, 0, 0, 0x10000000, 0, 0x00e4, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # ctrl CF-End (0xe0)
        (1, 0, 0, 0x10000000, 0, 0x0008, 4, 0, 0, 0x00, 1, 0, 0, 0, 0),           # data, f1=4 (0x2ec), osi4=0 (0x320)
        (1, 0, 0, 0x10000000, 0, 0x0048, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # null data (0x30e taken)
        (1, 0, 0, 0x10000000, 0, 0x0088, 0, 1, 0, 0x00, 1, 0, 0, 1, 0),           # data QoS, osi4=1 (0x30e, 0x320)
        (1, 0, 0, 0x10000000, 0, 0x000c, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),           # reserved fc&0xf==0xc (0x20a)
        (1, 0, 0, 0x80000000, 0x08000000, 0x0000, 0, 0, 1, 0x3f, 1, 0, 0, 0, 0),  # AMPDU, en=1, rx0<0 (0x134, 0x144, 0x148, 0x162)
        (1, 0, 0, 0x00000000, 0x08000000, 0x0000, 0, 0, 1, 0x3f, 1, 0, 0, 0, 0),  # AMPDU, en=1, rx0>=0, s2=1 (0x148, 0x190, 0x194)
        (1, 0, 0, 0x10000000, 0x08000000, 0x0000, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),  # AMPDU, en=0, rx0&0x10000000, s2=0 (0x144, 0x194)
        (1, 0, 0, 0x20000000, 0x08000000, 0x0000, 0, 0, 0, 0x00, 1, 0, 0, 0, 0),  # AMPDU, en=0, rx0&0x20000000 -> wDev_IndicateFrame
        (1, 0, 0, 0x00000000, 0x08000000, 0x0000, 0, 0, 0, 0x00, 0, 0, 0, 0, 0),  # AMPDU, en_if=0
    ):
        yield case((rx_dscr, a1), [
            *wdev_base,
            (arena + 0x2020 + 48, bytes([en, 0, 0, 0]) + pack("<I", flt)),
            (arena + 0x219c, pack("<I", w40.ADDR_MAP["cb_sniffer_rx"] if has_pr else 0)),
            (arena + 0x3740 + 64, pack("<I", m64)),
            (rx_buf, pack("<I", rx0)),
            (rx_buf + 4, pack("<I", rx4)),
            (rx_buf + 8, bytes([r8])),
            (rx_buf + 12, pack("<I", 0)),
            (rx_buf + 47, bytes([st47])),
            (rx_buf + 47 + csi_len, bytes([st47])),
            (rx_buf + 48 + csi_len, pack("<BBH", fc & 0xff, f1, 0) + bytes([f4, 0])),
            (w40.RET_MAP["ic_interface_enabled"], pack("<I", en_if)),
            (w40.RET_MAP["osi_slot_4"], pack("<I", osi4)),
            (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
        ])
    # Fixture round r2pprx: cases with nonzero channel bytes, distinct rx-buffer
    # words and per-interface ic_interface_enabled answers (0x80000000 | mask,
    # bit N answers interface N), so that field offsets, masks and the two
    # interface checks are observable. The probe-request hook points at a
    # three-argument recording stub so its RSSI argument is observed too.
    def sucdata(st=0, r8=0, rx0=0x10000000, rx4=0, fc=0x0008, f1=0, f4=0, en=0, flt=0x00,
                ifx=1, probe=0, m64=0, osi4=0, csi_len=0, d0=0x80080040, rx44=None, chan=(0x1b, 0x05)):
        h = 48 + csi_len
        writes = [
            *wdev_base,
            (arena + 0x2020 + 44, bytes(chan)),
            (arena + 0x2020 + 48, bytes([en, 0, 0, 0]) + pack("<I", flt)),
            (arena + 0x219c, pack("<I", w40.ADDR_MAP["wDev_SnifferRxAmpdu"] if probe else 0)),
            (arena + 0x3740 + 64, pack("<I", m64)),
            (rx_dscr, pack("<I", d0)),
            (rx_buf, bytes(range(0x81, 0x81 + 64))),   # distinct background bytes
            (rx_buf, pack("<II", rx0, rx4)),
            (rx_buf + 8, bytes([r8, 0x9a, 0x00, 0x9c])),
            (rx_buf + 12, pack("<I", 0x89abcdef)),
        ]
        if rx44 is not None:
            writes.append((rx_buf + 44, pack("<I", rx44)))
        writes += [
            (rx_buf + h - 1, bytes([st])),
            (rx_buf + h, pack("<BBH", fc & 0xff, f1, 0) + bytes([f4, 0])),
            (w40.RET_MAP["ic_interface_enabled"], pack("<I", ifx)),
            (w40.RET_MAP["osi_slot_4"], pack("<I", osi4)),
            (w40.RET_MAP["wdev_csi_len_align"], pack("<I", csi_len)),
        ]
        return case((rx_dscr, 1), writes)
    # rx_ctrl byte +10 packs the channel bytes (shift, mask, OR, offset)
    yield sucdata()
    # sniffer misc path: length copied from rx+4 bits 8..19 into rx+44's low 12 bits;
    # rx0 bit 0 separates the 0xc000 mask, r8=121 the 248 mask
    for r8 in (65, 121):
        yield sucdata(st=1, r8=r8, rx0=0x00004001, rx4=0x12345778, en=1, flt=0x08, rx44=0xdeadbeef)
    # rx0 bit 0 without bit 31: promis sniffer not called; not matched in either path
    yield sucdata(rx0=0x00000001, en=1)
    yield sucdata(rx0=0x00000001, rx4=0x08000000, en=1)
    # rx4 bit 0 is not the aggregate bit
    yield sucdata(rx4=0x00000001, fc=0x0048)
    # fc low nibble 1 is reserved (default: reject)
    yield sucdata(fc=0x0001)
    # probe request: rx[3] bit 0 kept, length and RSSI passed to the probe hook
    yield sucdata(rx0=0x110055c3, fc=0x0040, probe=1, rx44=0xc65c3abd)
    # beacon: rx[3] rewritten from rx[3]; ic answer 0 discards
    yield sucdata(rx0=0x21aa5501, fc=0x0080)
    yield sucdata(rx0=0x20000000, fc=0x0080, ifx=0)
    # header follows the CSI bytes
    yield sucdata(csi_len=16, fc=0x0008, f4=1)
    # more-fragments bit only (bit 2 of fc byte 1) on null data
    for f1 in (4, 1, 2):
        yield sucdata(fc=0x0048, f1=f1)
    # data on a non-chip env: indicate = header[4] & 1
    yield sucdata(fc=0x0008, f4=3)
    yield sucdata(fc=0x0008, f4=2)
    # per-interface answers: interface 1 only / interface 0 only
    yield sucdata(rx0=0x10000001, fc=0x0048, ifx=0x80000002)
    yield sucdata(rx0=0x20000001, fc=0x0048, ifx=0x80000001)
    yield sucdata(rx0=0x20000000, fc=0x0048, ifx=0x80000002)
    yield sucdata(rx0=0x10000000, fc=0x0048, ifx=0x80000001)
    # descriptor word 0 with no length bits: the assert's condition is 0
    yield sucdata(fc=0x0048, d0=0x80000041)
    return
    return FALLTHROUGH
