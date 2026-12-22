# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave47', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


# C3 snowball 04: the real callers' argument domains for four libwapi bodies (retail
# libnet80211/libwapi call sites; evidence/c3-snowball-04). A generic case outside them still runs
# and compares, but is labelled beyond_domain (domain_label.py) so its branch outcomes do not count.
_BEYOND_DERIVE = ("hex_mode non-NULL: the only caller, ieee80211_sta_new_state +0xe9e, passes "
                  "a1 = 0 (li a1,0)")
_BEYOND_SET_PARAM_SM = "sm NULL: the only caller, wapi_parse_wapi_ie, calls only with gWapiSm set"
_BEYOND_SET_PARAM_ID = "parameter id outside 1-3: the only caller, wapi_parse_wapi_ie, passes 3, 1, 2"
_BEYOND_SET_AP_IE = ("IE NULL or shorter than 22: the only caller chain, ieee80211_parse_wapi +0x58 via "
                     "wapi_set_ap_wapi_ie, passes the IE it checked non-NULL and ie[1] + 2 with ie[1] >= 20")

_BEYOND_WPI_CRYPT = ("length other than 16: the only live caller, wapi_sm_wpi_encrypt from "
                     "wapi_process_packet_type +0x54e (li a2,16 at +0x54a), passes 16; "
                     "wapi_sm_wpi_decrypt has no caller")


def _beyond(item, reason):
    import domain_label
    args, memory = item
    return args, domain_label.label(memory, reason)


def _wapi_domain(name, raw_args):
    """The beyond-domain reason for a generic case of the four bodies above, or None."""
    if name == "wapi_derive_base_key" and len(raw_args) > 1 and raw_args[1] != 0:
        return _BEYOND_DERIVE
    if name == "wapi_sm_set_param":
        if raw_args[0] == 0:
            return _BEYOND_SET_PARAM_SM
        if raw_args[1] not in (1, 2, 3):
            return _BEYOND_SET_PARAM_ID
    if name == "wapi_sm_set_ap_wapi_ie" and (raw_args[1] == 0 or raw_args[2] < 22):
        return _BEYOND_SET_AP_IE
    if name == "wapi_sm_wpi_crypt.part.0" and raw_args[2] != 16:
        return _BEYOND_WPI_CRYPT
    return None


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave47_callbacks as w47
    nargs = 0 if params == "void" else len(params.split(","))
    osi_ptr = arena + 0x840
    gwapi_ptr = arena + 0x2004
    sm_obj = arena + 0x2400
    ctx_obj = arena + 0x2600
    osi_tbl = arena + 0x2800
    crypto_tbl = arena + 0x37c0
    bufs = [arena + 0x2b00 + i * 0x180 for i in range(6)]
    tbl_writes = (
        [(osi_ptr, pack("<I", osi_tbl))]
        + [(osi_tbl + i * 4, pack("<I", w47.ADDR_MAP[f"osi_slot_{i * 4}"])) for i in range(128)]
        + [(crypto_tbl + i * 4, pack("<I", w47.ADDR_MAP[f"wapi_fp_{i * 4}"])) for i in range(32)]
        + [(ctx_obj + i * 4, pack("<I", w47.ADDR_MAP[f"wapi_fp_{i * 4}"])) for i in range(16)]
    )
    # Pointer argument indices for common WAPI functions
    ptr_map = {
        "key_derivation_hmac_sha256": (0, 2, 4),
        "sms4_crypt": (0, 1, 2),
        "sms4_key_expansion": (0, 1),
        "wapi_check_addid": (0, 1, 2),  # a2: the log label (arity-crossarchive-01)
        "wapi_check_mic": (0, 1, 4, 5),  # a4 MIC, a5 log label (arity-crossarchive-01)
        "wapi_check_uskid.constprop.0.isra.0": (1,),  # a0 key id (int), a1 label (arity-crossarchive-01)
        "wapi_derive_base_key": (0, 1),
        "wapi_get_bssid": (0, 1),
        "wapi_mk_mic.constprop.0.isra.0": (0, 1, 3),  # a2 is the length (arity-crossarchive-01)
        "wapi_parse_wapi_ie": (0, 2),
        "wapi_process_packet_type": (0, 1),
        "wapi_put_be32": (0,),
        "wapi_selector_to_bitfield": (0,),
        "wapi_set_ap_wapi_ie": (0,),
        "wapi_set_assoc_wapi_ie": (0, 1),
        "wapi_set_bssid": (0,),
        "wapi_set_key": (0, 2, 3),
        "wapi_sm_asue_challenge": (0,),
        "wapi_sm_check_header": (0, 1, 2),  # a2: the packet again, a3 the length (arity-crossarchive-01)
        "wapi_sm_ether_send": (0, 1, 3),
        "wapi_sm_get_param": (0,),
        "wapi_sm_parse_wapi_ie": (0, 2),
        "wapi_sm_rx_pkt": (0, 1),
        "wapi_sm_set_ap_wapi_ie": (0, 1),
        "wapi_sm_set_assoc_wapi_ie_default": (0, 1, 2),
        "wapi_sm_set_header": (0,),
        "wapi_sm_set_own_addr": (0, 1),
        "wapi_sm_set_param": (0,),
        "wapi_sm_wpi_calc_mic": (0, 1, 3, 4),
        "wapi_sm_wpi_crypt.part.0": (0, 1, 3, 4),
        "wapi_sm_wpi_decrypt": (0, 1, 3, 4),
        "wapi_sm_wpi_encrypt": (0, 1, 3, 4),
        "wapi_supplicant_key_neg_complete": (0, 1),
        "wapi_txcb": (0,),
        "wapi_unicast_1_3": (0, 1),
        "wapi_validate_pdu": (0, 1),
    }
    ptrs = ptr_map.get(name, ())
    for idx_c, (v0, v1, v2, v3, p_fill, ret_v) in enumerate((
        (0, 0, 0, 0, 0x00, 0),
        (1, 16, 1, 16, 0x11, 1),
        (2, 32, 2, 32, 0x22, 0),
        (3, 64, 3, 64, 0x33, 0xffffffff),
        (4, 12, 0, 12, 0x44, 0),
        (5, 24, 1, 24, 0x55, 1),
        (6, 48, 2, 48, 0x66, 0),
        (7, 8, 3, 8, 0x77, 2),
        (8, 20, 0, 20, 0x88, 0),
        (9, 100, 1, 100, 0x99, 1),
        (10, 4, 2, 4, 0xaa, 0),
        (11, 1, 3, 1, 0xff, 0),
    )):
        raw_list = [v0, v1, v2, v3, 16, 16]
        if name in ("sc_try_to_replace_same_pos", "sc_try_to_sync_pos"):
            raw_list = [idx_c & 3, (idx_c >> 1) & 3, idx_c & 7, (idx_c + 1) & 7, 1, 1]
        if name == "sc_recv_completed":
            raw_list = [idx_c & 1, bufs[1], idx_c & 3, idx_c & 3, 1, 1]
        if name == "sc_get_ssid_passwd":
            raw_list = [bufs[0], bufs[1], 0, 0, 1, 1]
        for bi, p_idx in enumerate(ptrs):
            if p_idx < len(raw_list):
                raw_list[p_idx] = (sm_obj if (bi == 0 and name.startswith("wapi_") and "sm_" in name and name not in ("wapi_sm_parse_wapi_ie", "wapi_sm_wpi_calc_mic", "wapi_sm_wpi_crypt.part.0", "wapi_sm_wpi_decrypt", "wapi_sm_wpi_encrypt", "wapi_sm_asue_challenge")) else bufs[bi % len(bufs)])
        if idx_c == 0 and ptrs and name not in ("sms4_crypt", "sms4_key_expansion", "wapi_put_be32", "wapi_selector_to_bitfield", "wapi_sm_set_own_addr", "wapi_sm_wpi_calc_mic", "wapi_sm_wpi_crypt.part.0", "wapi_sm_wpi_decrypt", "wapi_sm_wpi_encrypt"):
            pass
        # Integers for the arguments arity-crossarchive-01 added or retyped: key id 0/1 (what
        # wapi_check_uskid accepts) and 2 (retail's own key_id > 1 guard at +0x10 logs and
        # returns -1), the key-expansion mode 0/1, and the HMAC data length its two callers
        # pass (31, 118).
        if name == "wapi_check_mic":
            raw_list[3] = idx_c % 3
        if name == "sms4_key_expansion":
            raw_list[2] = idx_c & 1
        if name == "wapi_mk_mic.constprop.0.isra.0":
            raw_list[2] = (31, 118)[idx_c & 1]
        raw_args = tuple(raw_list[:nargs])
        sm_ba = bytearray(bytes(((i * 17 + idx_c * 31 + p_fill) & 0xff) for i in range(0x1e0)))
        sm_ba[0:4] = pack("<I", ctx_obj)
        # Put valid pointers in sm_obj slots (288, 296, 408)
        sm_ba[288:292] = pack("<I", bufs[3] if (idx_c & 1) else 0)
        sm_ba[296:300] = pack("<I", bufs[4] if (idx_c & 1) else 0)
        sm_ba[408:412] = pack("<I", bufs[5] if (idx_c & 1) else 0)
        # Also put sm_obj at bufs[0][0:4] for functions taking sm in a0 mapped to bufs[0]
        if name == "r_bigHexInversion256":
            raw_args = (bufs[0], bufs[1])
            bh = pack("<8III", 3 + 2 * (idx_c & 3), 0, 0, 0, 0, 0, 0, 0, 1, 0) + bytes(0x160 - 40)
            buf_writes = [(bufs[0], bh), *[(b, bytes(0x160)) for b in bufs[1:]]]
            yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w54.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
            continue
        buf_writes = [(b, bytes(((i * 23 + idx_c * 19 + bi * 7 + p_fill) & 0xff) for i in range(0x160))) for bi, b in enumerate(bufs)]
        if name in ("wapi_check_addid", "wapi_process_packet_type", "wapi_sm_ether_send", "wapi_validate_pdu", "wapi_unicast_1_3", "wapi_check_mic", "wapi_set_key", "wapi_parse_wapi_ie", "wapi_get_bssid"):
            raw_args = (sm_obj, *raw_args[1:])
        if name == "wapi_process_packet_type":
            b1 = bytearray(buf_writes[1][1])
            b1[6:8] = bytes([0, 20 + (idx_c & 3) * 4])
            b1[2] = idx_c & 3
            b1[3] = (idx_c >> 1) & 0xf
            buf_writes[1] = (bufs[1], bytes(b1))
        if name == "wapi_sm_rx_pkt":
            b0 = bytearray(buf_writes[0][1])
            b0[4:8] = pack("<I", bufs[1])
            b0[0:4] = pack("<I", bufs[1])
            b1 = bytearray(buf_writes[1][1])
            b1[4:8] = pack("<I", bufs[2])
            b1[0:4] = pack("<I", bufs[2])
            buf_writes[0] = (bufs[0], bytes(b0))
            buf_writes[1] = (bufs[1], bytes(b1))
        ret_writes = [(w47.RET_MAP[cb], pack("<I", ret_v)) for cb in w47.CALLBACKS if cb != "wifi_log"]
        # Allow malloc (osi_slot_360/372) to succeed on odd cases and fail (0) on even cases
        ret_writes.append((w47.RET_MAP["osi_slot_360"], pack("<I", 1 if ((idx_c & 1) or name == "wapi_process_packet_type") else 0)))
        ret_writes.append((w47.RET_MAP["osi_slot_372"], pack("<I", 1 if (idx_c & 1) else 0)))
        if name == "wapi_put_be32":
            buf_writes[0] = (bufs[0], pack("<I", bufs[1]))
        if name == "wapi_derive_base_key":
            buf_writes[0] = (bufs[0], b"0123456789abcdef0123456789abcdef\x00" if (idx_c & 1) else b"short\x00")
        if name in ("wapi_sm_wpi_decrypt", "wapi_sm_wpi_encrypt") and idx_c == 0:
            raw_args = (raw_args[0], raw_args[1], 0, raw_args[3], raw_args[4], raw_args[5])
        if name in ("wapi_sm_set_ap_wapi_ie", "wapi_sm_get_param", "wapi_sm_set_param") and idx_c == 0:
            raw_args = (0, *raw_args[1:])
        writes = [
            *tbl_writes,
            (gwapi_ptr, pack("<I", sm_obj if (idx_c != 0 or name in ("wapi_txcb", "wapi_sm_rx_pkt")) else 0)),
            (sm_obj, bytes(sm_ba)),
            *buf_writes,
            *ret_writes,
        ]
        if idx_c == 1:
            base_writes = writes
        reason = _wapi_domain(name, raw_args)
        yield _beyond(case(raw_args, writes), reason) if reason else case(raw_args, writes)
    def ret(callback, value):
        return (w47.RET_MAP[callback], pack("<I", value & 0xffffffff))
    extra = []
    if name == "wapi_sm_parse_wapi_ie":
        def _ie(body):
            return bytes([68, len(body)]) + body
        ver = b"\x01\x00"
        akms_4 = bytes.fromhex("00147202001472010014720000147299")
        pws_2 = bytes.fromhex("0014720100147202")
        ies = [
            (b"", 0),
            (b"\x44\x01\x01", 3),                              # len < 4
            (b"\x43\x02\x01\x00", 4),                          # wrong id
            (b"\x44\x03\x01\x00", 4),                          # wrong ie_len
            (b"\x44\x02\x02\x00", 4),                          # wrong version
            (_ie(ver), 4),                                     # left == 0
            (_ie(ver + b"\x00"), 5),                           # left == 1
            (_ie(ver + b"\x00\x00"), 6),                       # akm count == 0
            (_ie(ver + b"\x02\x00\x00\x14\x72\x02"), 10),      # akm count > left/4
            (_ie(ver + pack("<H", 4) + akms_4), 22),           # all 4 AKM arms, left == 0
            (_ie(ver + pack("<H", 1) + akms_4[:4] + b"\x00"), 11),  # left == 1 after AKM
            (_ie(ver + pack("<H", 1) + akms_4[:4] + b"\x00\x00"), 12),  # pw count == 0
            (_ie(ver + pack("<H", 1) + akms_4[:4] + b"\x02\x00" + pws_2[:4]), 16),  # pw count > left/4
            (_ie(ver + pack("<H", 1) + akms_4[:4] + pack("<H", 2) + pws_2), 20),  # left == 0 after pw
            (_ie(ver + pack("<H", 1) + akms_4[:4] + pack("<H", 1) + pws_2[:4] + b"\x01\x02"), 18),  # left < 4
            (_ie(ver + pack("<H", 1) + akms_4[:4] + pack("<H", 1) + pws_2[:4] + pws_2[:4]), 20),  # group, left==0
            (_ie(ver + pack("<H", 1) + akms_4[:4] + pack("<H", 1) + pws_2[:4] + pws_2[:4] + b"\x34\x12"), 22),  # +cap
            (_ie(ver + pack("<H", 1) + akms_4[:4] + pack("<H", 1) + pws_2[:4] + pws_2[:4] + b"\x34\x12\xaa\xbb"), 24),  # +trailing
        ]
        for raw_ie, l in ies:
            extra.append(((bufs[0], l, bufs[1]), [
                (bufs[0], raw_ie), ret("wapi_selector_to_bitfield", 0x400)]))
        # Lane D wapi-round: boundary lengths and the two other selector values
        # wapi_selector_to_bitfield returns in its real domain (1 for 00-14-72-00,
        # 0 for unknown suites). len stays ie[1] + 2 as wapi_parse_wapi_ie passes it;
        # bytes past len are set so a mutant that read beyond it stays deterministic.
        pw_bip = bytes.fromhex("00147200")
        pw_unk = bytes.fromhex("00147299")
        tail_pw0 = b"\x00\x00"  # pairwise count 0 past the claimed end
        ies2 = [
            # len 3 (ie[1] == 1): rejected before the id/version check (len < 4)
            (b"\x44\x01\x01\x00" + pack("<H", 1) + akms_4[:4], 3, 0x400),
            # AKM count 4 with 12 bytes left: count > left / 4
            (_ie(ver + pack("<H", 4) + akms_4[:12]) + akms_4[12:] + tail_pw0, 18, 0x400),
            # pairwise count 4 with 12 bytes left: count > left / 4
            (_ie(ver + pack("<H", 1) + akms_4[:4] + pack("<H", 4) + pw_bip * 3) + pw_bip + b"\x00" * 4, 24, 0x400),
            # 3 bytes after the pairwise suites: length mismatch (left < 4)
            (_ie(ver + pack("<H", 1) + akms_4[:4] + pack("<H", 1) + pw_bip + pw_bip[:3]) + pw_bip[3:] + b"\x34\x12", 19, 1),
            # group suite with selector value 1, then capabilities
            (_ie(ver + pack("<H", 1) + akms_4[:4] + pack("<H", 1) + pw_bip + pw_bip + b"\x34\x12"), 22, 1),
            # unknown pairwise and group suites (selector value 0)
            (_ie(ver + pack("<H", 1) + akms_4[:4] + pack("<H", 1) + pw_unk + pw_unk + b"\x34\x12"), 22, 0),
            # group suite then a single trailing byte: no capabilities read
            (_ie(ver + pack("<H", 1) + akms_4[:4] + pack("<H", 1) + pw_bip + pw_bip + b"\x5a") + b"\xa5", 21, 1),
        ]
        for raw_ie, l, sel in ies2:
            extra.append(((bufs[0], l, bufs[1]), [
                (bufs[0], raw_ie), ret("wapi_selector_to_bitfield", sel)]))
    if name == "wapi_unicast_1_3":
        bkid = bytes(range(0x10, 0x20))
        def _u13_sm(state=0, auth=0, seq=5, extra_len=16):
            s = bytearray(0x1e0)
            s[0:4] = pack("<I", ctx_obj)
            s[4:8] = pack("<I", state)
            s[204:210] = b"\xaa\xbb\xcc\xdd\xee\xff"
            s[288:296] = pack("<II", bufs[3], extra_len)
            s[304:320] = bytes(range(0x20, 0x30))
            s[320:336] = bkid
            s[370:372] = pack("<H", seq)
            s[380:384] = pack("<I", auth)
            return bytes(s)
        def _u13_pkt(flags=0, kid=0, bkid_bytes=bkid):
            p = bytearray(64)
            p[0] = flags
            p[1:17] = bkid_bytes
            p[17] = kid
            p[18:30] = bytes(range(0x30, 0x3c))
            p[30:62] = bytes(range(0x40, 0x60))
            return bytes(p)
        for state, plen, auth, flags, kid, bad_bkid, uskid_r, addid_r, send_r in (
            (1, 62, 0, 0, 0, False, 0, 0, 0),            # bad state (bit 1 clear)
            (7, 62, 0, 0, 0, False, 0, 0, 0),            # state > 6
            (0, 60, 0, 0, 0, False, 0, 0, 0),            # bad length
            (0, 62, 0x1000, 0, 0, True, 0, 0, 0),        # auth=0x1000 + bkid mismatch
            (0, 62, 0x2000, 0, 0, False, 1, 0, 0),       # auth=0x2000 + bad uskid
            (0, 62, 0, 0, 0, False, 0, 1, 0),            # bad addid
            (2, 62, 0, 0x10, 0, False, 0, 0, 0),         # rekey when state==2
            (0, 62, 0, 0, 0, False, 0, 0, 0),            # full success (kid=0, send=0)
            (6, 62, 0, 0x10, 1, False, 0, 0, 1),         # full path (state=6, kid=1, send=1 fail)
        ):
            extra.append(((sm_obj, bufs[1], plen), [
                (sm_obj, _u13_sm(state=state, auth=auth)),
                (bufs[1], _u13_pkt(flags=flags, kid=kid, bkid_bytes=(b"\xff" * 16 if bad_bkid else bkid))),
                ret("wapi_check_uskid.constprop.0.isra.0", uskid_r),
                ret("wapi_check_addid", addid_r),
                ret("wapi_fp_12", send_r)]))
        # Detail mode (wave47_callbacks.DETAIL_MAGIC): the base-key-ID derivation,
        # pairwise key expansion, MIC and send callees see their stack buffers
        # byte for byte, and get_address/asue_challenge/KDF/MIC fill their outputs.
        # Domain: wapi_process_packet_type passes a 62-byte 1/3 body (subtype 8);
        # sm+380 is the negotiated AKM (0x1000 certificate, 0x2000 PSK, or 0 before
        # negotiation); uskid is 0 or 1 (wapi_check_uskid rejects the rest); the
        # assoc WAPI IE at sm+288/+292 is at most 24 bytes (frame+106..+130).
        detail = (arena + w47.DETAIL_OFFSET, w47.DETAIL_MAGIC)
        assoc_ie = bytes([68, 20]) + bytes(range(0xa0, 0xb4)) + b"\xee\xdd"
        peer = b"\xaa\xbb\xcc\xdd\xee\xff"
        base_key = bytes(range(0x20, 0x30))

        def _u13_bkid(auth):
            if ((auth - 0x1000) & 0xffffefff) == 0:
                return w47.kd_hmac_sha256(base_key, w47.DETAIL_ADDRESS + peer, 16)
            return bkid
        for state, auth, flags, kid, ie_len, seq, bkid_flip, send_r in (
            (0, 0x1000, 0x00, 0, 22, 5, None, 0),       # certificate AKM: derived BKID, kid 0
            (6, 0x2000, 0x10, 1, 24, 0xffff, None, 0),  # PSK rekey from ESTABLISHED, kid 1, seq wrap
            (0, 0x1000, 0x00, 0, 22, 5, 0, 0),          # derived BKID, AP's differs in byte 0
            (0, 0x2000, 0x00, 1, 22, 5, 15, 0),         # derived BKID, AP's differs in byte 15
            (0, 0, 0x00, 1, 22, 5, 15, 0),              # stored BKID, AP's differs in byte 15
            (2, 0, 0x00, 0, 20, 9, None, 0),            # state 2, no rekey flag: proceeds
            (3, 0, 0x01, 1, 22, 9, None, 0),            # state 3, other flag bits: proceeds
            (5, 0, 0xef, 0, 22, 9, None, 0),            # state 5, every bit but rekey: proceeds
            (5, 0, 0x10, 0, 22, 9, None, 0),            # state 5 rekey: -4
            (0, 0, 0x10, 0, 22, 9, None, 0),            # IDLE rekey: proceeds
            (0, 0x2000, 0x00, 1, 22, 5, None, 3),       # send fails: -1
        ):
            pkt_bkid = bytearray(_u13_bkid(auth))
            if bkid_flip is not None:
                pkt_bkid[bkid_flip] ^= 0x01
            sm_d = bytearray(_u13_sm(state=state, auth=auth, seq=seq, extra_len=ie_len))
            sm_d[12:204] = bytes((i * 7 + 3) & 0xff for i in range(192))  # unicast key slots
            sm_d[304:320] = base_key
            sm_d[204:210] = peer
            extra.append(((sm_obj, bufs[1], 62), [
                detail,
                (sm_obj, bytes(sm_d)),
                (bufs[3], assoc_ie),
                (bufs[1], _u13_pkt(flags=flags, kid=kid, bkid_bytes=bytes(pkt_bkid))),
                ret("wapi_check_uskid.constprop.0.isra.0", 0),
                ret("wapi_check_addid", 0),
                ret("wapi_fp_12", send_r)]))
        # libwapi stub audit: the USKID and ADDID rejections after a matching BKID, on the derived
        # (real KD-HMAC-SHA256) BKID path, so their arms do not rest on an underived stored BKID.
        # -1 is what retail wapi_check_uskid and wapi_check_addid return on a mismatch.
        for auth, uskid_r, addid_r in ((0x2000, -1, 0), (0x1000, 0, -1)):
            sm_d = bytearray(_u13_sm(state=0, auth=auth, seq=5, extra_len=22))
            sm_d[12:204] = bytes((i * 7 + 3) & 0xff for i in range(192))
            sm_d[304:320] = base_key
            sm_d[204:210] = peer
            extra.append(((sm_obj, bufs[1], 62), [
                detail,
                (sm_obj, bytes(sm_d)),
                (bufs[3], assoc_ie),
                (bufs[1], _u13_pkt(flags=0, kid=0, bkid_bytes=_u13_bkid(auth))),
                ret("wapi_check_uskid.constprop.0.isra.0", uskid_r),
                ret("wapi_check_addid", addid_r),
                ret("wapi_fp_12", 0)]))
    if name == "wapi_process_packet_type":
        bkid = bytes(range(0x10, 0x20))
        asue = bytes(range(0x50, 0x70))
        ie_b = bytes(range(0x80, 0x8c))  # 12 bytes
        def _ppt_sm(state=6, frag_flag=0, frag_ptr=0, frag_len=0, seq=1, key_type=1024):
            s = bytearray(0x1e0)
            s[0:4] = pack("<I", ctx_obj)
            s[4:8] = pack("<I", state)
            s[12:44] = bytes(range(1, 33))
            s[224:256] = asue
            s[296:304] = pack("<II", bufs[3], len(ie_b))
            s[320:336] = bkid
            s[368:370] = pack("<H", seq)
            s[370:372] = pack("<H", 7)
            s[372:376] = pack("<I", key_type)
            s[408:416] = pack("<II", frag_ptr, frag_len)
            s[427] = frag_flag
            return bytes(s)
        def _ppt_pkt(subtype, body, seq=1, fnum=0, more=0):
            total = 12 + len(body)
            hdr = bytearray(12)
            hdr[3] = subtype
            hdr[6:8] = pack(">H", total)
            hdr[8:10] = pack(">H", seq)
            hdr[10] = fnum
            hdr[11] = more
            return bytes(hdr) + body, total
        # check_header == -1
        pkt, plen = _ppt_pkt(1, b"\x00" * 8)
        extra.append(((sm_obj, bufs[1], plen), [
            (sm_obj, _ppt_sm()), (bufs[1], pkt), ret("wapi_sm_check_header", -1)]))
        # Fragmentation: first frag, next frag (valid/invalid), last frag (valid/invalid), reset stale frag
        p_m, l_m = _ppt_pkt(1, b"\x11" * 16, seq=1, fnum=0, more=1)
        extra.append(((sm_obj, bufs[1], l_m), [
            (sm_obj, _ppt_sm(frag_flag=1, frag_ptr=bufs[2], seq=2)),
            (bufs[1], p_m), ret("wapi_sm_check_header", 0), ret("osi_slot_360", bufs[2])]))
        for v_r in (-1, 0):
            p_n, l_n = _ppt_pkt(1, b"\x22" * 16, seq=1, fnum=1, more=1)
            extra.append(((sm_obj, bufs[1], l_n), [
                (sm_obj, _ppt_sm(frag_flag=1, frag_ptr=bufs[2], frag_len=16, seq=1)),
                (bufs[1], p_n), ret("wapi_sm_check_header", 0), ret("wapi_validate_pdu", v_r)]))
            p_l, l_l = _ppt_pkt(2, b"\x33" * 8, seq=1, fnum=1, more=0)
            extra.append(((sm_obj, bufs[1], l_l), [
                (sm_obj, _ppt_sm(frag_flag=1, frag_ptr=bufs[2], frag_len=8, seq=1)),
                (bufs[1], p_l), ret("wapi_sm_check_header", 0), ret("wapi_validate_pdu", v_r)]))
        # Simple subtypes: 1, 2, 8 (unicast_1_3), 99 (default)
        for st in (1, 2, 8, 99):
            p_s, l_s = _ppt_pkt(st, b"\x00" * 16)
            extra.append(((sm_obj, bufs[1], l_s), [
                (sm_obj, _ppt_sm()), (bufs[1], p_s),
                ret("wapi_sm_check_header", 0), ret("wapi_unicast_1_3", 0)]))
        # Subtype 10 (3/3): body len = 62 + 12 + 20 = 94
        b33 = bytearray(94)
        b33[1:17] = bkid
        b33[17] = 0
        b33[30:62] = asue
        b33[62:74] = ie_b
        p33, l33 = _ppt_pkt(10, bytes(b33))
        for state, bad_len, bad_bk, uskid_r, addid_r, bad_ch, bad_ie, mic_r, ktype in (
            (0, False, False, 0, 0, False, False, 0, 1024),   # wrong state
            (6, True, False, 0, 0, False, False, 0, 1024),    # wrong len
            (6, False, True, 0, 0, False, False, 0, 1024),    # bad bkid
            (6, False, False, 1, 0, False, False, 0, 1024),   # bad uskid
            (6, False, False, 0, 1, False, False, 0, 1024),   # bad addid
            (6, False, False, 0, 0, True, False, 0, 1024),    # bad asue challenge
            (6, False, False, 0, 0, False, True, 0, 1024),    # bad IE
            (6, False, False, 0, 0, False, False, 1, 1024),   # bad MIC
            (6, False, False, 0, 0, False, False, 0, 1024),   # full install (key_type=1024)
            (6, False, False, 0, 0, False, False, 0, 0),      # full install (key_type=0)
        ):
            bb = bytearray(b33)
            if bad_bk: bb[1] ^= 0xff
            if bad_ch: bb[30] ^= 0xff
            if bad_ie: bb[62] ^= 0xff
            pp, pl = _ppt_pkt(10, bytes(bb[:80] if bad_len else bb))
            extra.append(((sm_obj, bufs[1], pl), [
                (sm_obj, _ppt_sm(state=state, key_type=ktype)),
                (bufs[3], ie_b), (bufs[1], pp),
                ret("wapi_sm_check_header", 0),
                ret("wapi_check_uskid.constprop.0.isra.0", uskid_r),
                ret("wapi_check_addid", addid_r), ret("wapi_check_mic", mic_r)]))
        # Opted-in argument snapshots and key-install model (w47.ARGS_SNAPSHOT,
        # w47.TXCB_FLAG_OFFSET): the stubbed siblings' pointer arguments are
        # recorded with their bytes, so the 3/3 key install and the 1/2 reply are
        # compared byte for byte. The caller (wapi_sm_rx_pkt) has already checked
        # key_mgmt, len >= header length and len > 27; key ids are 0 or 1 (the
        # uskid/mskid checks); sm+216 is the current USK index (0 or 1).
        snap = [(arena + w47.ARGS_FLAG_OFFSET, b"ARGS"), (arena + w47.TXCB_FLAG_OFFSET, b"TXCB")]
        def _ppt_sm2(usk=0, rekey_ctr=0x33, **kw):
            s2 = bytearray(_ppt_sm(**kw))
            s2[12:12 + 192] = bytes((0x21 + i * 7) & 0xff for i in range(192))
            s2[216:224] = pack("<II", usk, 1)
            s2[336:368] = bytes((0x90 + i * 3) & 0xff for i in range(32))
            s2[384:388] = pack("<I", 7)
            s2[389] = 0
            s2[390:406] = bytes(range(0xe0, 0xf0))
            s2[405] = rekey_ctr
            s2[416:427] = bytes(range(0x71, 0x7c))
            s2[428:0x1e0] = bytes((0x3c + i) & 0xff for i in range(0x1e0 - 428))
            return bytes(s2)
        b33s = bytearray(b33)
        b33s[0] = 0x5e
        b33s[17] = 1
        b33s[18:30] = bytes(range(0xb0, 0xbc))
        b33s[74:94] = bytes(range(0xd0, 0xe4))
        for usk, ktype, bump in ((0, 1024, None), (1, 1024, None), (1, 0, None),
                                 (0, 1024, 16), (0, 1024, 61)):
            bb = bytearray(b33s)
            if bump is not None:
                bb[bump] ^= 0x01                 # last Base Key ID / ASUE challenge byte
            pp, pl = _ppt_pkt(10, bytes(bb))
            extra.append(((sm_obj, bufs[1], pl), [
                (sm_obj, _ppt_sm2(usk=usk, state=6, key_type=ktype)),
                (bufs[3], ie_b), (bufs[1], pp), *snap,
                ret("wapi_sm_check_header", 0),
                ret("wapi_check_uskid.constprop.0.isra.0", 0),
                ret("wapi_check_addid", 0), ret("wapi_check_mic", 0),
                ret("wapi_fp_4", 0)]))
        b12s = bytearray((0x11 + i * 5) & 0xff for i in range(84))
        b12s[47] = 16
        for flags, msk, usk_b, usk_i, send_r, klen in (
            (0x00, 1, 0, 0, 0, 16), (0x10, 0, 1, 1, 0, 16), (0x10, 1, 1, 0, 1, 16),
            (0x01, 1, 0, 1, 0, 16), (0x30, 1, 0, 0, 0, 16), (0x00, 0, 1, 0, 0, 15),
            (0x00, 2, 0, 0, 0, 16), (0x00, 0, 2, 0, 0, 16),       # invalid mskid / uskid
        ):
            bb = bytearray(b12s)
            bb[0], bb[1], bb[2], bb[3] = flags, msk, usk_b, 0x77
            bb[47] = klen
            pp, pl = _ppt_pkt(11, bytes(bb))
            extra.append(((sm_obj, bufs[1], pl), [
                (sm_obj, _ppt_sm2(usk=usk_i, state=0)),
                (bufs[1], pp), *snap,
                ret("wapi_sm_check_header", 0),
                ret("wapi_check_uskid.constprop.0.isra.0", 0),
                ret("wapi_check_mic", 0), ret("wapi_fp_12", send_r)]))
        # Ignored and unknown subtypes around the silent ones (1, 5, 9, 12).
        for st in (4, 5, 6, 9, 12, 13, 3, 7):
            p_s, l_s = _ppt_pkt(st, b"\x00" * 16)
            extra.append(((sm_obj, bufs[1], l_s), [
                (sm_obj, _ppt_sm2()), (bufs[1], p_s), *snap, ret("wapi_sm_check_header", 0)]))
        # Reassembly: a stale record is dropped when the sequence differs or the
        # fragment number is 0, kept for fragment 1 of the same sequence (sequence
        # low byte 0 separates packet[10] from packet[9]); the last fragment hands
        # the reassembled body and length to the subtype handler. The heap buffer
        # address has a non-zero low byte so a misaligned clear of sm+408 shows.
        for seq_sm, seq_p, fnum, more in ((0x0100, 0x0100, 1, 1), (0x0100, 0x0100, 0, 1),
                                          (0x0100, 0x0101, 1, 1), (0x0100, 0x0100, 1, 0)):
            p_f, l_f = _ppt_pkt(8 if not more else 1, bytes(range(0x20, 0x38)), seq=seq_p, fnum=fnum, more=more)
            extra.append(((sm_obj, bufs[1], l_f), [
                (sm_obj, _ppt_sm2(frag_flag=1, frag_ptr=bufs[2] + 0x14, frag_len=16, seq=seq_sm)),
                (bufs[2] + 0x14, bytes(range(0x80, 0xa0))), (bufs[1], p_f), *snap,
                ret("wapi_sm_check_header", 0), ret("wapi_validate_pdu", 0),
                ret("wapi_unicast_1_3", 0)]))
        # Subtype 11 (1/2): body len = 84
        b12 = bytearray(84)
        b12[0] = 0x10  # rekey flag
        b12[1] = 1     # mskid
        b12[2] = 0     # uskid
        b12[47] = 16   # key len
        for state, bad_len, flags, uskid_r, mic_r, klen, send_r in (
            (6, False, 0, 0, 0, 16, 0),        # wrong state
            (0, True, 0, 0, 0, 16, 0),         # wrong len
            (0, False, 0x20, 0, 0, 16, 0),     # STAKey unsupported
            (0, False, 0, 1, 0, 16, 0),        # bad uskid
            (0, False, 0, 0, 1, 16, 0),        # bad mic
            (0, False, 0, 0, 0, 15, 0),        # body[47] != 16
            (0, False, 0x10, 0, 0, 16, 0),     # full rekey + send ok
            (0, False, 0x00, 0, 0, 16, 1),     # full normal + send fail
        ):
            bb = bytearray(b12)
            bb[0] = flags
            bb[47] = klen
            pp, pl = _ppt_pkt(11, bytes(bb[:60] if bad_len else bb))
            extra.append(((sm_obj, bufs[1], pl), [
                (sm_obj, _ppt_sm(state=state)),
                (bufs[1], pp), ret("wapi_sm_check_header", 0),
                ret("wapi_check_uskid.constprop.0.isra.0", uskid_r),
                ret("wapi_check_mic", mic_r), ret("wapi_fp_12", send_r)]))
    # --- wapi_sm_check_header: own block (lane D wapi-round) ---
    if name == "wapi_sm_check_header":
        # The retail body reads the length from a3 (wapi_process_packet_type passes
        # a0=sm, a1=a2=packet, a3=len & 0xffff), so these cases yield all four
        # registers directly: extra[] would truncate to the three-argument prototype.
        # key_mgmt at sm+380 is 0x1000 or 0x2000 (wapi_sm_rx_pkt rejects others);
        # the expected sequence number is the u16 at sm+368.
        def _hdr(ver=1, typ=1, sub=8, plen=None, seq=0x0102):
            h = bytearray(16)
            h[0:2] = pack(">H", ver)
            h[2] = typ
            h[3] = sub
            h[6:8] = pack(">H", plen & 0xffff)
            h[8:10] = pack(">H", seq)
            return bytes(h)
        for mode, exp, length, kw in (
            (0x2000, 0x0102, 11, {}),                      # length < 12
            (0x2000, 0x0102, 12, {}),                      # minimum length, full pass
            (0x2000, 0x0102, 0, {}),                       # zero length
            (0x2000, 0x0102, 12, {"ver": 0x0100}),         # version byte-swapped
            (0x2000, 0x0102, 12, {"ver": 0x0002}),         # wrong version
            (0x2000, 0x0102, 12, {"ver": 0x0000}),
            (0x2000, 0x0102, 12, {"typ": 0}),              # wrong type
            (0x2000, 0x0102, 12, {"typ": 2}),
            (0x2000, 0x0102, 12, {"sub": 2}),              # PSK cutoff 2: subtype 2 rejected
            (0x2000, 0x0102, 12, {"sub": 3}),              # subtype 3 accepted
            (0x2000, 0x0102, 12, {"sub": 7}),              # subtype 7 accepted outside 0x1000
            (0x2000, 0x0102, 12, {"sub": 0}),
            (0x1000, 0x0102, 12, {"sub": 7}),              # certificate mode cutoff 7
            (0x1000, 0x0102, 12, {"sub": 8}),
            (0x1000, 0x0102, 12, {"sub": 3}),
            (0x1000, 0x0102, 12, {"sub": 0xff}),
            (0x2000, 0x0102, 94, {"plen": 95}),            # header length mismatch
            (0x2000, 0x0102, 94, {"plen": 93}),
            (0x2000, 0x0102, 94, {"plen": 0x5e00}),        # byte-swapped length
            (0x2000, 0x0102, 94, {}),
            (0x2000, 0x0102, 0xffff, {}),                  # u16 length ceiling
            (0x2000, 0x0102, 12, {"seq": 0x0101}),         # sequence below expected
            (0x2000, 0x0102, 12, {"seq": 0x0103}),         # sequence above expected
            (0x2000, 0x0102, 12, {"seq": 0x0201}),         # byte-swapped sequence
            (0x2000, 0x0201, 12, {"seq": 0x0102}),
            (0x2000, 0x0000, 12, {"seq": 0x0000}),
            (0x2000, 0xffff, 12, {"seq": 0xfffe}),
            (0x2000, 0xffff, 12, {"seq": 0xffff}),
        ):
            plen = kw.pop("plen", length)
            yield case((sm_obj, bufs[1], bufs[1], length), [
                *base_writes,
                (sm_obj + 368, pack("<H", exp)),
                (sm_obj + 380, pack("<I", mode)),
                (bufs[1], _hdr(plen=plen, **kw))])
    # --- end wapi_sm_check_header ---

    # --- wapi_sm_rx_pkt: own block (lane D wapi-round) ---
    if name == "wapi_sm_rx_pkt":
        # net80211 hands the WAI frame to the registered rx callback as
        # (unused, pkt, len). gWapiSm is set (a NULL gWapiSm makes retail load
        # 4(NULL) at 0x2c, a load fault on the C3). key_mgmt at sm+380 is
        # 0x1000/0x2000 or anything wapi_sm_set_param stored; sm+4 is the
        # supplicant state; sm+368 the last receive sequence number.
        def _rx_pkt(plen, seq):
            p = bytearray(range(0x40, 0x80))
            p[6:8] = pack(">H", plen)
            p[8:10] = pack(">H", seq)
            return bytes(p)
        for km, state, length, plen, seq, prev, ppt in (
            (0x2000, 6, 64, 64, 0x0102, 0x0102, 0),       # accepted, same sequence
            (0x1000, 6, 64, 60, 0x0103, 0x0102, 0),       # len > header length
            (0x2000, 3, 64, 64, 0x0101, 0x0102, -1),      # sequence went back; deauth
            (0x2000, 2, 64, 64, 0x0201, 0x0102, -1),      # byte order; state 2 no deauth
            (0x2000, 0, 64, 64, 0x0102, 0x0102, -1),
            (0x1000, 3, 64, 64, 0x0102, 0x0102, 1),       # positive error also deauths
            (0x2000, 3, 64, 64, 0x0102, 0x0102, 0),       # success, no deauth
            (0x3000, 6, 64, 64, 0x0102, 0x0102, 0),       # not PSK nor CERT
            (0x0000, 6, 64, 64, 0x0102, 0x0102, 0),
            (0x1001, 2, 64, 64, 0x0102, 0x0102, 0),
            (0x0400, 6, 64, 64, 0x0102, 0x0102, 0),
            (0x2000, 6, 63, 64, 0x0102, 0x0102, 0),       # len < header length
            (0x2000, 6, 64, 0x4000, 0x0102, 0x0102, 0),   # header length byte order
            (0x2000, 6, 27, 27, 0x0102, 0x0102, 0),       # len <= 27
            (0x2000, 2, 28, 28, 0x0102, 0x0102, 0),       # minimum accepted
            (0x2000, 6, 28, 28, 0xffff, 0x0000, 0),
            (0x2000, 6, 28, 28, 0x0000, 0xffff, 0),
        ):
            yield case((bufs[0], bufs[1], length), [
                *base_writes,
                (gwapi_ptr, pack("<I", sm_obj)),
                (sm_obj + 4, pack("<I", state)),
                (sm_obj + 368, pack("<H", prev)),
                (sm_obj + 380, pack("<I", km)),
                (bufs[1], _rx_pkt(plen, seq)),
                ret("wapi_process_packet_type", ppt)])
        # FAULT_TARGETS case (coordinator ruling 2026-12-18): wapi_sm_deinit clears gWapiSm before
        # unregistering the rx callback, so a WAI frame in between arrives with gWapiSm NULL. Both
        # images log "disabled", then load 4(NULL): ("fault", "load", 0x4).
        yield case((bufs[0], bufs[1], 64), [
            *base_writes,
            (gwapi_ptr, pack("<I", 0)),
            (bufs[1], _rx_pkt(64, 0x0102)),
            ret("wapi_process_packet_type", 0)])
    # --- end wapi_sm_rx_pkt ---

    # --- wapi_validate_pdu: own block (lane D wapi-round) ---
    if name == "wapi_validate_pdu":
        # Reassembly record at sm+408..427 (frame_buf, frag_len, then the saved
        # header: subtype at 419, packet number at 424, fragment number at 426), as
        # wapi_process_packet_type keeps it; len is the fragment body length
        # (u16 header length less the 12-byte header). Every check runs and logs
        # independently; any failure releases frame_buf through osi slot 176.
        def _vp_sm(fnum=2, pnum=0x0201, sub=10, fbuf=None, flen=64):
            return [(sm_obj + 408, pack("<II", bufs[2] if fbuf is None else fbuf, flen)),
                    (sm_obj + 416, bytes([0x5a, 0x5b, 0x5c, sub, 0x5e, 0x5f, 0x60, 0x61])),
                    (sm_obj + 424, pack("<HBB", pnum, fnum, 1))]
        def _vp_pdu(fnum=3, pn=(1, 2), sub=10):
            p = bytearray(range(0xa0, 0xb0))
            p[3] = sub
            p[8], p[9] = pn
            p[10] = fnum
            return bytes(p)
        for sm_kw, pdu_kw, length in (
            ({}, {}, 100),                                  # in sequence: accepted
            ({}, {"fnum": 2}, 100),                         # repeated fragment number
            ({}, {"fnum": 4}, 100),                         # skipped fragment number
            ({"fnum": 0xff}, {"fnum": 0}, 100),             # u8 + 1 is compared unwrapped
            ({}, {"pn": (2, 1)}, 100),                      # packet number byte order
            ({}, {"pn": (1, 3)}, 100),
            ({"pnum": 0x0202}, {}, 100),
            ({}, {"sub": 11}, 100),                         # packet type changed
            ({"sub": 11}, {"sub": 10}, 100),
            ({"flen": 0x4000 - 100}, {}, 100),              # exactly MAX_PACKET_SIZE
            ({"flen": 0x4000 - 99}, {}, 100),               # one past
            ({"flen": 0x4000}, {}, 0),
            ({"flen": 0}, {}, 0x4001),
            ({"flen": 0x3000}, {}, 0xfff3),                 # largest u16 body
            ({"fbuf": 0}, {}, 100),                         # frame_buf NULL
            ({"fbuf": 0, "flen": 0x4000}, {"fnum": 9, "pn": (9, 9), "sub": 1}, 100),  # every check fails
            ({}, {"fnum": 9, "sub": 1}, 100),
            ({"fnum": 5, "pnum": 0x0201}, {"fnum": 6}, 100),  # fragment byte != packet-number high byte
        ):
            yield case((sm_obj, bufs[1], length), [
                *base_writes, *_vp_sm(**sm_kw), (bufs[1], _vp_pdu(**pdu_kw))])
    # --- end wapi_validate_pdu ---

    # --- wapi_check_mic: own block (lane D wapi-round) ---
    if name == "wapi_check_mic":
        # Callers (wapi_process_packet_type, messages 3/3 and 1/2) pass a0=sm,
        # a1=signed data, a2=its length, a3=key id, a4=received MIC, a5=label.
        # The opted-in HMAC model computes HMAC-SHA256 over the data with the
        # 16-byte key at sm + 44 + 96 * key_id, so key selection, length and the
        # 20-byte MIC comparison are all observable. Both callers pass a key id that
        # wapi_check_uskid has already accepted (0 or 1), so the key_id > 1 exit at
        # 0x10 stays outside the domain.
        import hashlib as _hl, hmac as _hm
        hflag = [(arena + w47.HMAC_FLAG_OFFSET, b"HMAC"),
                 (arena + w47.CRYPTO_FUNCS_OFFSET + 8, pack("<I", w47.ADDR_MAP["wapi_fp_8"]))]
        keys = bytes((0x30 + i * 7) & 0xff for i in range(192))
        label = bufs[5]
        for key_id, dlen, flip, with_hmac in (
            (0, 62, None, True), (1, 62, None, True), (0, 140, None, True),
            (1, 1, None, True), (0, 62, 0, True), (0, 62, 19, True), (1, 62, 15, True),
            (0, 62, None, False),
            (1, 62, 19, False),
        ):
            data = bytes((0x91 + i * 13) & 0xff for i in range(dlen))
            mic = bytearray(_hm.new(keys[96 * key_id:96 * key_id + 16], data, _hl.sha256).digest()[:20])
            if flip is not None:
                mic[flip] ^= 0x01
            yield case((sm_obj, bufs[1], dlen, key_id, bufs[2], label), [
                *base_writes, *(hflag if with_hmac else [(arena + w47.CRYPTO_FUNCS_OFFSET + 8, bytes(4))]),
                (sm_obj + 44, keys), (bufs[1], data), (bufs[2], bytes(mic) + b"\xee" * 12),
                (label, b"3/3\x00")])
    # --- end wapi_check_mic ---

    # --- key_derivation_hmac_sha256: own block (lane D wapi-round) ---
    if name == "key_derivation_hmac_sha256":
        # Retail callers: (key, 16, data, 62|12|140|82, out, 16|96|32), plus the
        # base-key path with a hexstr2bin-decoded key length. The opted-in HMAC model
        # returns a real HMAC-SHA256, so the chaining (each block keys the next
        # input), the tail copy and the output offsets are observable.
        hflag = [(arena + w47.HMAC_FLAG_OFFSET, b"HMAC"),
                 (arena + w47.CRYPTO_FUNCS_OFFSET + 8, pack("<I", w47.ADDR_MAP["wapi_fp_8"]))]
        key = bytes((0x61 + i * 5) & 0xff for i in range(32))
        for klen, dlen, olen, with_hmac in (
            (16, 62, 16, True), (16, 12, 16, True), (16, 140, 96, True), (16, 82, 32, True),
            (32, 62, 16, True),
            (16, 140, 96, False), (16, 62, 16, False),
        ):
            data = bytes((0xc3 + i * 11) & 0xff for i in range(dlen))
            yield case((bufs[0], klen, bufs[1], dlen, bufs[2], olen), [
                *base_writes, *(hflag if with_hmac else [(arena + w47.CRYPTO_FUNCS_OFFSET + 8, bytes(4))]),
                (bufs[0], key), (bufs[1], data), (bufs[2], bytes(range(0x100)) + bytes(0x60))])
    # --- end key_derivation_hmac_sha256 ---

    # --- wapi_sm_set_assoc_wapi_ie_default: own block (lane D wapi-round) ---
    if name == "wapi_sm_set_assoc_wapi_ie_default":
        # The only caller, wapi_set_assoc_wapi_ie, passes a0=gWapiSm (NULL before
        # init), a1=the IE buffer and a2=&len with len = 32, so the capacity < 24
        # exit (0x34) and the written > capacity / written != 24 assert hangs are
        # outside its domain. Key management (sm+380), pairwise (372) and group
        # (376) come from wapi_sm_set_param; sm+288/292 hold the saved IE copy.
        for sm_arg, akm, pw, grp, saved, alloc_ok in (
            (0, 0x2000, 0x400, 0x400, 0, True),                  # gWapiSm NULL
            (sm_obj, 0x2000, 0x400, 0x400, 0, True),             # PSK: copy saved
            (sm_obj, 0x1000, 0x400, 0x400, 0, True),             # certificate
            (sm_obj, 0x1000, 0x400, 0x400, bufs[4], True),       # copy already saved
            (sm_obj, 0x2000, 0x400, 0x400, 0, False),            # malloc fails
            (sm_obj, 0x3000, 0x400, 0x400, 0, True),             # invalid AKM
            (sm_obj, 0, 0x400, 0x400, 0, True),
            (sm_obj, 0x2001, 0x400, 0x400, 0, True),
            (sm_obj, 0x2000, 0x401, 0x400, 0, True),             # invalid pairwise
            (sm_obj, 0x1000, 0, 0, 0, True),
            (sm_obj, 0x2000, 0x400, 0x401, 0, True),             # invalid group
            (sm_obj, 0x1000, 0x400, 0, 0, True),
        ):
            yield case((sm_arg, bufs[1], bufs[2]), [
                *base_writes,
                (sm_obj + 288, pack("<II", saved, 0x5a5a5a5a)),
                (sm_obj + 372, pack("<III", pw, grp, akm)),
                (bufs[2], pack("<I", 32)),
                (arena + w47.BE32_FLAG_OFFSET, b"BE32"),
                ret("osi_slot_360", 1 if alloc_ok else 0)])
    # --- end wapi_sm_set_assoc_wapi_ie_default ---

    # --- wapi_txcb: own block (lane D wapi-round) ---
    if name == "wapi_txcb":
        # Registered with ic_register_tx_cb by wapi_set_assoc_wapi_ie; runs with
        # gWapiSm set. The opted-in key-install model supplies the BSSID and records
        # set_key's nine arguments (alg, the address at local + 8, key index, the
        # 16-byte sequence, the byte-swapped 32-byte key and its length).
        key = bytes(range(0xc0, 0xe0))
        for running, cipher, kidx in (
            (1, 1024, 0), (1, 1024, 1), (1, 0, 0), (1, 1025, 1), (0, 1024, 0),
        ):
            yield case((bufs[0],), [
                *base_writes,
                (gwapi_ptr, pack("<I", sm_obj)),
                (arena + w47.TXCB_FLAG_OFFSET, b"TXCB"),
                (sm_obj + 220, pack("<I", kidx)),
                (sm_obj + 336, key),
                (sm_obj + 376, pack("<I", cipher)),
                ret("esp_wifi_sta_is_running_internal", running)])
    # --- end wapi_txcb ---

    # --- wapi_sm_init: own block (lane D wapi-round) ---
    if name == "wapi_sm_init":
        # esp_wifi_internal_wapi_init calls this with no arguments. The opted-in
        # allocator fails the 1st, 2nd or 3rd malloc (callbacks, sm, ctx) and fills
        # fresh blocks with a non-zero byte, as heap memory is not zeroed: the old
        # IE pointers at sm+288/296 are then freed, and every field the body clears
        # is visible.
        for fill, fail, ramp in ((0xa5, 0, 0), (0x00, 0, 0), (0x5a, 1, 0), (0x5a, 2, 0), (0x5a, 3, 0),
                                 (0x00, 3, 0), (0x11, 0, 1), (0x80, 0, 7)):
            yield case((), [
                *base_writes,
                (arena + w47.ALLOC_FLAG_OFFSET, b"ALOC"),
                (arena + w47.ALLOC_CONFIG_OFFSET, bytes([fill, fail, ramp])),
                (arena + w47.ALLOC_COUNT_OFFSET, pack("<I", 0)),
                ret("osi_slot_372", 1)])
    # --- end wapi_sm_init ---

    # --- wapi_check_addid: own block (lane D wapi-round) ---
    if name == "wapi_check_addid":
        # Callers (unicast 1/3, message 3/3) pass a0=sm, a1=the 12-byte ADDID
        # from the frame (local BSSID from sm->ops->get_bssid, then the AE address
        # at sm+204) and a2=a rodata label for the log. The TXCB model's get_bssid
        # writes w47.TXCB_BSSID.
        ae = bytes.fromhex("10203040506a")
        label = bufs[5]
        good = w47.TXCB_BSSID + ae
        for flip in (None, 0, 5, 6, 11):
            addid = bytearray(good)
            if flip is not None:
                addid[flip] ^= 0x80
            yield case((sm_obj, bufs[1], label), [
                *base_writes,
                (arena + w47.TXCB_FLAG_OFFSET, b"TXCB"),
                (sm_obj + 204, ae), (bufs[1], bytes(addid) + b"\x77" * 4),
                (label, b"3/3\x00")])
    # --- end wapi_check_addid ---

    # --- wapi_sm_wpi_calc_mic: own block (lane D wapi-round) ---
    if name == "wapi_sm_wpi_calc_mic":
        # No C3 caller (evidence/c3-snowball-04/dispositions.json: no-c3-caller), so no real-caller
        # domain narrows the arguments: lengths that run the 16-byte block loop (16, 32, 48) and
        # the byte tail after it (17, 35, 5), with data, key and IV buffers of distinct bytes
        # (C3 small-desk, 2026-12-21).
        for ln in (16, 32, 48, 17, 35, 5):
            yield case((bufs[0], bufs[1], ln, bufs[3], bufs[4]), base_writes)
    # --- end wapi_sm_wpi_calc_mic ---

    # --- wapi_sm_get_param: every parameter id (C3 small-desk) ---
    if name == "wapi_sm_get_param":
        # No C3 caller (no-c3-caller, as above): ids 0 to 4 and a large id, each with a
        # non-NULL sm whose +8/+372/+376/+380 words differ, and the NULL sm.
        for pid in (0, 1, 2, 3, 4, 0xffffffff):
            yield case((sm_obj, pid), [*base_writes, (sm_obj + 8, pack("<I", 0x11110008)),
                                       (sm_obj + 372, pack("<I", 0x22220174)),
                                       (sm_obj + 376, pack("<I", 0x33330178)),
                                       (sm_obj + 380, pack("<I", 0x4444017c))])
        yield case((0, 1), base_writes)
    # --- end wapi_sm_get_param ---

    # --- wapi_selector_to_bitfield: own block (lane D wapi-round) ---
    if name == "wapi_selector_to_bitfield":
        # wapi_sm_parse_wapi_ie passes each 4-byte AKM / cipher suite selector of a
        # received WAPI IE: any bytes, with 00-14-72-00/01 the recognised suites.
        for sel in ("00147200", "00147201", "00147202", "001472ff", "00147300", "00157201",
                    "01147201", "80147201", "00947201", "0014f201", "00147281", "00147280",
                    "01147200", "00147100", "ff147201", "00000000", "ffffffff"):
            yield case((bufs[0],), [*base_writes, (bufs[0], bytes.fromhex(sel) + b"\x5a" * 4)])
    # --- end wapi_selector_to_bitfield ---

    # --- C3 snowball 04: arms the generic cases miss, from the real callers (evidence/c3-snowball-04) ---
    if name == "wapi_derive_base_key":
        # ieee80211_sta_new_state +0xea0 calls slot 24 with a0 = wifi_sta_get_prof_password()
        # and a1 = 0: an ASCII PSK with hex_mode NULL.
        hmac = [(arena + w47.HMAC_FLAG_OFFSET, b"HMAC"),
                (arena + w47.CRYPTO_FUNCS_OFFSET + 8, pack("<I", w47.ADDR_MAP["wapi_fp_8"]))]
        for psk in (b"snowball04-throwaway\x00", b"12345678\x00", b"0123456789abcdef0123456789abcdef\x00"):
            yield case((bufs[0], 0), [*base_writes, *hmac, (bufs[0], psk)])
        # wapi_sm_deinit clears gWapiSm before ieee80211_unregister_wapi_cb, so a state change on
        # the Wi-Fi task in between calls slot 24 with gWapiSm NULL.
        yield case((bufs[0], 0), [*base_writes, *hmac, (bufs[0], b"snowball04-throwaway\x00"), (gwapi_ptr, bytes(4))])
    if name == "wapi_sm_set_ap_wapi_ie":
        # ieee80211_parse_wapi +0x58: a0 = the IE (checked non-NULL), a1 = ie[1] + 2 with ie[1] >= 20.
        ie = bytes([68, 22, 1, 0, 1, 0, 0, 0x14, 0x72, 2, 1, 0, 0, 0x14, 0x72, 1, 0, 0x14, 0x72, 1, 0, 0, 0, 0])
        for length, alloc_ok in ((24, 1), (22, 1), (40, 1), (24, 0)):
            yield case((sm_obj, bufs[1], length), [*base_writes, (bufs[1], ie + bytes(range(40))),
                                                   ret("osi_slot_360", alloc_ok)])
        # wapi_set_ap_wapi_ie passes gWapiSm, which wapi_sm_deinit clears before unregistering.
        yield case((0, bufs[1], 24), [*base_writes, (bufs[1], ie)])
    if name == "wapi_set_key":
        # wapi_txcb installs the group key with the address at local + 8, which it fills with
        # ff:ff:ff:ff:ff:ff, so the broadcast arm is every association's path (the unicast one is
        # message 3/3's, through sm->ops->get_bssid).
        for addr in (b"\xff" * 6, b"\xff" * 5 + b"\xfe"):
            yield case((sm_obj, 16, bufs[1], bufs[2], 16, 16)[:nargs], [*base_writes, (bufs[1], addr + b"\x00" * 10)])
    if name == "wapi_sm_set_param":
        # wapi_parse_wapi_ie sets parameters 3, 1 and 2 (AKM, pairwise, group) with gWapiSm set.
        for pid, value in ((1, 0x400), (2, 0x400), (3, 0x1000), (3, 0x2000)):
            yield case((sm_obj, pid, value), [*base_writes])
    if name == "wapi_sm_wpi_crypt.part.0":
        # Message 1/2: wapi_sm_wpi_encrypt(iv = key announcement id, in = encrypted NMK, 16,
        # KEK, out) decrypts one 16-byte block (SMS4-OFB).
        for fill in (0x11, 0xa5):
            yield case((bufs[0], bufs[1], 16, bufs[2], bufs[3], 0),
                       [*base_writes, (bufs[0], bytes(range(fill, fill + 16))),
                        (bufs[1], bytes((fill * 3 + i) & 0xff for i in range(16))),
                        (bufs[2], bytes((fill + 7 * i) & 0xff for i in range(16)))])
    if name == "wapi_supplicant_key_neg_complete":
        # wapi_txcb calls it unconditionally (+0xa8) at the end of the WAI exchange. The pairwise /
        # group words (+372/+376) come only from the AP's WAPI IE (wapi_parse_wapi_ie ->
        # wapi_sm_set_param; wapi_selector_to_bitfield: 00-14-72-00 -> 1, 00-14-72-01 -> 1024).
        # Nothing on the path rejects a non-1024 value: libnet80211's ieee80211_parse_wapi accepts
        # on the AKM alone, and when wapi_sm_set_assoc_wapi_ie_default declines to build the
        # station's IE, ieee80211_assoc_req_construct still sends the association request. The
        # peer (AP and AE) can then complete the exchange, so every value pair is in domain
        # (coordinator ruling 2026-12-18).
        for pairwise, group in ((1024, 1024), (1, 1), (1, 1024), (1024, 1)):
            yield case((sm_obj, bufs[1]), [*base_writes, (sm_obj + 372, pack("<II", pairwise, group)),
                                           (bufs[1], bytes.fromhex("02534e423034"))])
    # --- end C3 snowball 04 ---

    for args, overrides in extra:
        yield case(args[:nargs], [*base_writes, *overrides])
    return
    return FALLTHROUGH
