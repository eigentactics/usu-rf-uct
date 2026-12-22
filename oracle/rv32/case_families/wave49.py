# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave49', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets
import arity_null_args

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})



# --- ESP-Touch v1 phone and TOUCH_Deal_with decoder model (TOUCH_Deal_with block only) ---
#
# The phone side follows the ESP-Touch v1 datum code that the retail decoder inverts.
# Each data byte b with index i is sent as three UDP payload lengths (+40, EXTRA_LEN):
#   left = crc_hi << 4 | b >> 4, middle = 0x100 | i, right = crc_lo << 4 | (b & 15),
#   crc = esp_crc8([b, i]).
# Retail recombines them at 0x186..0x1be (HT40) and 0xdd6..0xe0c (HT20):
#   code[0] = left << 4 | right & 15 (`slli a5,a5,4; or a5,a5,a4; sb a5,40(sp)`),
#   code[1] = middle (`sb a4,41(sp)`), and accepts the code when
#   esp_crc8(code, 2) == (left & 0xf0) | (right >> 4 & 15) (`andi s2,s2,240; or s2,s2,s0;
#   bne s2,a0`). Index 0 is the total length (9 + password + SSID: retail rejects
#   total - 10 > 95, pass > g_pwd_max_len, total - pass > 41 and pass + 9 >= total at
#   0x28e..0x2c0), 1 the password length, 2 esp_crc8(SSID), 3 esp_crc8(BSSID), 4 the XOR
#   of every other byte below the total (checked at 0x1490.. against VALUE(4)), 5..8 the
#   phone's IPv4 address (copied to glob+400..403), then the password and the SSID. The
#   BSSID bytes follow as indices total..total+5, interleaved every fourth code from
#   position 5, as the phone apps send them. Retail stores a code at glob+190+2*index
#   (value) and +191 (reception count).
def _et_crc8(data):
    import wave49_callbacks as w49
    return w49._crc8_maxim(bytes(data))


def _et_codes(ssid, pwd, bssid, ip):
    total = 9 + len(pwd) + len(ssid)
    head = [total, len(pwd), _et_crc8(ssid), _et_crc8(bssid)]
    xor = 0
    for b in head + list(ip) + list(pwd) + list(ssid):
        xor ^= b
    codes = list(enumerate(head + [xor] + list(ip) + list(pwd) + list(ssid)))
    pos = 5
    for i, b in enumerate(bssid):
        codes.insert(pos, (total + i, b))
        pos += 4
    return codes


def _et_lengths(codes):
    out = []
    for index, b in codes:
        crc = _et_crc8([b, index])
        out += [(crc & 0xf0) | (b >> 4), 0x100 | index, ((crc & 15) << 4) | (b & 15)]
    return out


# Set to a list by evidence/sc-touch/chain_check.py only: the TOUCH_Deal_with
# exchange scenarios then yield every frame and record the model state around it.
_ET_TRACE = None
_ET_SCENARIO = [0]


class _TouchModel:
    """The pTouchGlob state TOUCH_Deal_with leaves after each frame, for frames in the
    domain the phone above produces. It mirrors the retail arithmetic quoted in the
    TOUCH_Deal_with block; evidence/sc-touch/chain_check.py replays every frame
    of every scenario through the retail body, carrying retail's own output state from
    frame to frame, and checks that this model's state matches it after each frame.
    `tags` names what the decoder did with the last frame (for picking cases only)."""

    def __init__(self, glob, aps, band_mode=1, pwd_max=64):
        self.t = bytearray(glob)
        self.aps = aps          # AP list nodes (bytes), in pAPListHead order
        self.band_mode = band_mode
        self.pwd_max = pwd_max
        self.done = None
        self.tags = set()

    def u16(self, o):
        return self.t[o] | self.t[o + 1] << 8

    def s16(self, o):
        v = self.u16(o)
        return v - 0x10000 if v & 0x8000 else v

    def p16(self, o, v):
        self.t[o:o + 2] = (v & 0xffff).to_bytes(2, "little")

    def u32(self, o):
        return int.from_bytes(self.t[o:o + 4], "little")

    @staticmethod
    def _ssid(ap):
        return bytes(ap[51:84]).split(b"\0", 1)[0]

    def _strlen(self, o):
        return bytes(self.t[o:]).index(0)

    def ht20(self, delta, seq, rssi=-50):
        t, tag = self.t, self.tags.add
        self.code = None
        if rssi < -84:
            return tag("weak")
        if self.u32(0) != 1:
            if self.u32(0) == 2:
                t[4:8] = (2).to_bytes(4, "little")
            return tag("state")
        delta &= 0xffff
        if delta > 360:
            return tag("long")
        middle = self.u16(36)
        if self.u16(38) == seq or middle == delta:
            self.p16(38, seq)
            return tag("repeat")
        left = self.u16(34)
        self.p16(38, seq)
        self.p16(32, left)
        self.p16(34, middle)
        self.p16(36, delta)
        if (middle - 256) & 0xffff > 104:
            return tag("no-middle")
        if t[121] == 1 and middle > 256 + t[40]:
            return tag("past-limit")
        code0, code1 = ((left << 4) | (delta & 15)) & 0xff, middle & 0xff
        if _et_crc8([code0, code1]) != (left & 240) | ((delta >> 4) & 15):
            return tag("crc")
        self._got(False, code0, code1)

    def ht40(self, rssi, length):
        t, tag = self.t, self.tags.add
        self.code = None
        if rssi < -84:
            return tag("weak")
        state = self.u32(4)
        if state != 1:
            if state == 2:
                t[0:4] = (2).to_bytes(4, "little")
            return tag("state")
        delta = ((length & 0xfff) - self.u16(116) - 40) & 0xffff
        if delta > 360:
            return tag("long")
        if t[121] == 1 and delta > 256 + t[41]:
            return tag("past-limit")
        if not t[418] and ((rssi - self.s16(114) + 15) & 0xffffffff) > 30:
            return tag("rssi")
        if self.s16(186) == delta:
            return tag("repeat")
        if delta == 360:
            tag("middle-360")
        self.p16(186, delta)
        self.p16(188, rssi)
        for off in range(158, 186, 4):
            self.p16(off, self.u16(off + 4))
            self.p16(off + 2, self.u16(off + 6))
        if self.s16(170) <= 255:
            return tag("no-middle")
        for left in (2, 1, 0):
            if self.s16(158 + 4 * left) > 255:
                return tag("left-middle")
            if self.s16(158 + 4 * left) == 255:
                tag("left-255")
            for right in (4, 5, 6):
                y = self.s16(158 + 4 * right)
                if y in (255, 256):
                    tag(f"right-{y}")
                if y > 255:
                    tag("right-middle")
                    break
                x = self.s16(158 + 4 * left)
                code0, code1 = ((x << 4) | (y & 15)) & 0xff, t[170]
                if _et_crc8([code0, code1]) != (x & 240) | ((y >> 4) & 15):
                    tag("crc")
                    continue
                if code1 > 104:
                    return tag("index")
                tag(f"pair{left}{right}")
                total = (self.s16(160 + 4 * left) + self.s16(160 + 4 * right)
                         + self.s16(172) + self.s16(114))
                self.p16(114, int(total / 4))     # `div` truncates toward zero
                self._got(True, code0, code1)
                return
            else:
                tag("rights-exhausted")
        return tag("lefts-exhausted")

    def _got(self, ht40, code0, code1):
        t, tag = self.t, self.tags.add
        self.code = code1
        limit, known, ssid_off, mac_off = (41, 112, 78, 412) if ht40 else (40, 111, 45, 406)
        if t[121] == 0:
            if code1 == 0:
                t[120], t[122] = code0, 1
            elif code1 == 1:
                t[123], t[119] = 1, code0
            elif code1 in (2, 3):
                t[122 + code1], t[40 + code1] = 1, code0
            if t[122:126] == b"\1\1\1\1":
                total, pwd = t[120], t[119]
                if ((total - 10) & 0xff) > 95 or pwd > self.pwd_max or total - pwd > 41 or pwd + 9 >= total:
                    t[122:126] = bytes(4)
                    return tag("header-rejected")
                ssid_len = total - pwd - 9
                t[121] = 1
                tag("header")
                if ht40:
                    self._header_ht40(ssid_len)
                else:
                    self._header_ht20(ssid_len)
            elif t[124:126] == b"\1\1":
                tag("header-high-first")
        index = code1
        count = t[191 + 2 * index]
        if not count:
            t[190 + 2 * index], t[191 + 2 * index] = code0, 1
            tag("new")
        elif t[190 + 2 * index] == code0:
            t[191 + 2 * index] = (count + 1) & 0xff
            tag("again")
        elif count == 1:
            t[190 + 2 * index] = t[191 + 2 * index] = 0
            tag("conflict-once")
        else:
            t[191 + 2 * index] = count - 1
            return tag("conflict")
        if t[121] != 1:
            return
        if any(t[191 + 2 * i] == 0 for i in range(4, t[limit])):
            return tag("incomplete")
        total = t[120]
        x = 0
        if t[known] == 1:
            pwd = t[119]
            for i in range(pwd + 9):
                if i != 4:
                    x ^= t[190 + 2 * i]
            for i in range(total - pwd - 9):
                x ^= t[ssid_off + i]
        else:
            for i in range(total):
                if i != 4:
                    x ^= t[190 + 2 * i]
        t[44] = x
        if x != t[190 + 8]:
            for i in range(4):
                if t[191 + 2 * i] <= 1:
                    t[122 + i] = 0
                    t[121] = 0
                    self.p16(190 + 2 * i, 0)
                    t[known] = 0
                    t[ssid_off:ssid_off + 33] = bytes(33)
                    tag("xor-header")
            for i in range(4, t[limit]):
                if t[191 + 2 * i] <= 1:
                    t[190 + 2 * i] = t[191 + 2 * i] = 0
            self.done = "xor"
            return tag("xor")
        if not ht40:
            self.p16(38, 0)
        for i in range(4):
            t[400 + i] = t[190 + 2 * (5 + i)]
        t[405] = t[120]
        t[4 if ht40 else 0:(4 if ht40 else 0) + 4] = (2).to_bytes(4, "little")
        self.done = "ok"
        tag("done")

    def _take(self, ap, ssid_off, mac_off):
        t = self.t
        n = self._strlen(ssid_off)
        t[ssid_off:ssid_off + n] = bytes(n)
        ssid = self._ssid(ap)
        t[ssid_off:ssid_off + len(ssid)] = ssid
        t[mac_off:mac_off + 6] = ap[0:6]

    def _header_ht40(self, ssid_len):
        t, tag = self.t, self.tags.add
        if t[111] == 1:
            n = self._strlen(45)
            t[78:78 + n] = t[45:45 + n]
            t[412:418] = t[406:412]
            t[112] = t[111]
            tag("ht20-ssid")
        else:
            def visible(ap):
                ssid = self._ssid(ap)
                return (len(ssid) == ssid_len and ap[51] and _et_crc8(ssid) == t[42]
                        and _et_crc8(ap[0:6]) == t[43])
            if sum(map(visible, self.aps)) == 1:
                for ap in filter(visible, self.aps):
                    self._take(ap, 78, 412)
                    if ap[84] != t[26] and ap[84] and not t[24]:
                        t[418] = 1
                        tag("retune")
                    t[112] = 1
                    tag("scan-ssid")
        t[41] = (t[119] + 9) & 0xff if t[112] == 1 else t[120]
        if not t[112]:
            hidden = [ap for ap in self.aps if not ap[51] and _et_crc8(ap[0:6]) == t[43]]
            if len(hidden) == 1:
                tag("hidden")
                channel, width = hidden[0][84], hidden[0][46]
                if (t[26] != channel or t[27] != width) and channel and not t[24]:
                    t[418] = 1
                    tag("retune")

    def _header_ht20(self, ssid_len):
        t, tag = self.t, self.tags.add
        mcast, bcast = bytes([1, 0, 0x5e]), b"\xff" * 6
        for ap in self.aps:
            if bytes(ap[0:3]) == mcast or bytes(ap[0:6]) == bcast:
                continue
            ssid = self._ssid(ap)
            if len(ssid) != ssid_len or _et_crc8(ssid) != t[42]:
                continue
            if t[23] != 1:
                if t[15:21] != ap[0:6]:
                    continue
            elif _et_crc8(ap[0:6]) == t[43]:
                if t[9:15] != ap[0:6]:
                    t[111] = 0
                    tag("other-bssid")
                    continue
            elif not 1 <= self.band_mode <= 2 or t[9:15] != ap[0:6]:
                continue
            self._take(ap, 45, 406)
            t[111] = 1
            tag("scan-ssid")
            break
        assert self.band_mode != 3, "band-mode 3 rescan is not modelled"
        t[40] = (t[119] + 9) & 0xff if t[111] == 1 else t[120]

# arity-crossarchive-01 (bttyped): sc_is_sync_frame generic cases with a sync length and a stored
# AP/peer pair: 1 none stored yet (slot 1), 2 another AP with slot 0 (rejected), 3, 4 and 5 the
# same pair, 7 and 11 another AP with slot 1 (replaced; state 3 cleared in 7, state 1 kept in 11).
_W49_SYNC_CFG = (1, 2, 3, 4, 5, 7, 11)


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave49_callbacks as w49
    nargs = 0 if params == "void" else len(params.split(","))
    osi_ptr = arena + 0x840
    nvs_ptr = arena + 0x810
    nvs_obj = arena + 0x1600
    osi_tbl = arena + 0x2500
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    tbl_writes = (
        [(osi_ptr, pack("<I", osi_tbl)), (nvs_ptr, pack("<I", nvs_obj))]
        + [(osi_tbl + i * 4, pack("<I", w49.ADDR_MAP[f"osi_slot_{i * 4}"])) for i in range(128)]
    )
    if name in ("TOUCH_Deal_with", "sc_recv_completed"):
        # g_wifi_nvs->band_mode (+1480), the only g_wifi_nvs word these bodies branch on (TOUCH_Deal_with
        # 0x10da/0x1382, sc_recv_completed 0x220), is in {0, 1} on the C3 (PROOF-band-mode.md, review
        # 29). The fixture uses 1. Written last, over any fill.
        _case = case

        def case(args, writes=()):
            return _case(args, [*writes, (nvs_obj + 1480, pack("<I", 1))])
    ccmp_ba = b"".join(pack("<I", w49.ADDR_MAP[f"sc_fp_{i * 4}"]) for i in range(16))
    ptr_globals = {
        "pAKGuideGlob", "pAkTrans", "pAkDiret", "pCHListHead", "pCHListTral",
        "pETGuideGlob", "pTouchGlob", "g_config_data", "g_sc_data",
        "pAPListHead", "pAPListTral", "psni_info", "SC_TAG", "SC_EVENT",
    }
    force_ptr_args = {
        "sc_set_key": (0,), "sc_get_key": (0,), "sc_cmp_bssid_crc": (0, 1),
        "sc_add_bss": (0,), "sc_zero_ssid": (0,),
        "sc_ieee80211_data_extract": (0, 1), "sc_recv_callback": (0,),
        "sc_recv_callback_broadcast": (0,),
        "sc_sniffer_cb": (0,), "sc_start_frame": (0,),
        "sc_wifi_scan_done": (0,), "sc_decode_data.part.0": (0, 1),
        "sc_get_apinfo": (0,), "sc_get_apinfo_by_ssid": (0,), "sc_get_encode_len": (0,),
        "sc_ht40_get_qos_auth_group_info": (0, 1), "esp_smartconfig_start_local": (0,),
        "KISS_Deal_with_ht20": (0, 1), "KISS_Find_channel": (0,), "KISS_Find_channel_direct": (0,),
        "KISS_Find_channel_end": (0,), "KISS_Find_channel_trans": (0,),
        "TOUCH_Find_sync_ht20": (0,), "TOUCH_Find_sync_ht20_end.constprop.0": (0,),
        "TOUCH_Find_sync_ht40": (0,), "TOUCH_Deal_with": (0,),
    }
    for idx_c, (v0, v1, v2, v3, p_fill, ret_v) in enumerate((
        (0, 0, 0, 0, 0x00, 0),
        (1, 16, 1, 16, 0x11, 1),
        (2, 32, 2, 32, 0x22, 0),
        (0, 8, 3, 8, 0x33, 0xffffffff),
        (1, 20, 0, 20, 0x44, 0),
        (2, 64, 1, 64, 0x55, 1),
        (3, 12, 2, 12, 0x66, 0),
        (4, 24, 3, 24, 0x77, 2),
        (5, 100, 0, 100, 0x88, 0),
        (6, 4, 1, 4, 0x99, 1),
        (7, 48, 2, 48, 0xaa, 0),
        (0, 0, 0, 0, 0xff, 0),
    )):
        raw_list = [v0, v1, v2, v3, 16, 16]
        if name in ("sc_try_to_replace_same_pos", "sc_try_to_sync_pos"):
            raw_list = [idx_c & 3, (idx_c >> 1) & 3, idx_c & 7, (idx_c + 1) & 7, 1, 1]
        if name == "sc_recv_completed":
            raw_list = [idx_c & 1, bufs[1], idx_c & 3, idx_c & 3, 1, 1]
        if name == "sc_get_ssid_passwd":
            raw_list = [bufs[0], bufs[1], 0, 0, 1, 1]
        # For pointer parameters in prototype, pass arena buffers
        p_types = [] if params == "void" else [t.strip() for t in params.split(",")]
        fptrs = set(force_ptr_args.get(name, ()))
        bi = 0
        for pi, pt in enumerate(p_types):
            if "*" in pt or pi in fptrs:
                raw_list[pi] = bufs[bi % len(bufs)]
                bi += 1
        if name == "sc_is_sync_frame":
            # arity-crossarchive-01 (bttyped): sc_recv_callback_broadcast+0x74 passes seven fields
            # of its packet record: a4 the channel (lbu 21), a5 the HT20/HT40 slot (lbu 20; it
            # indexes the 10-byte sc_fixed_offset[2 * type + slot] and g_config_data + 20 * slot),
            # a6 the sequence number (lhu 4). Cases _W49_SYNC_CFG have a sync length (fixed offset +
            # 0x80..0x86 or 0x418), so the body gets past its length test.
            slot = idx_c & 1
            raw_list[4:6] = [1 + idx_c % 13, slot]
            raw_list.append((idx_c * 0x1111 + 0x0f0) & 0xffff)
            if idx_c in _W49_SYNC_CFG:
                raw_list[1] = w49.RODATA["sc_fixed_offset"][2 * v0 + slot] + (0x80, 0x418, 0x83, 0x86)[idx_c % 4]
        if name == "sc_ieee80211_data_extract":
            # arity-crossarchive-01 (bttyped): sc_recv_callback+0x36 passes (frame = packet + 48,
            # length, type, out): a1 is the length (`bgtz a1` at entry), not a buffer as
            # force_ptr_args made it; the generic lengths 0..100 meet both outcomes.
            raw_list[1] = v1
        arity_null_args.apply(name, idx_c, raw_list)  # arity-crossarchive-01: retail's NULL checks
        raw_args = tuple(raw_list[:nargs])
        lay_writes = []
        for sym_n, (_, off, sz) in w49.LAYOUT.items():
            if sym_n in ptr_globals:
                lay_writes.append((arena + off, pack("<I", arena + 0x1000 if (sym_n == "g_config_data" and name == "sc_get_ssid_passwd") else bufs[4])))
            elif sym_n in w49.RODATA:
                # Pinned retail const contents (see wave49_callbacks.RODATA).
                lay_writes.append((arena + off, w49.RODATA[sym_n].ljust(sz, b"\0")))
            else:
                lay_writes.append((arena + off, bytes([(p_fill + i) & 0xff for i in range(sz)])))
        ret_writes = [(w49.RET_MAP[cb], pack("<I", ret_v)) for cb in w49.CALLBACKS if cb not in ("sc_printf", "puts", "putchar", "strcmp")]
        ret_writes.append((w49.RET_MAP["osi_slot_360"], pack("<I", 1)))
        ret_writes.append((w49.RET_MAP["osi_slot_368"], pack("<I", 1)))
        ret_writes.append((w49.RET_MAP["osi_slot_372"], pack("<I", 1)))
        ret_writes.append((w49.RET_MAP["sc_get_data_len"], pack("<I", (idx_c & 7) + 1)))
        ret_writes.append((w49.RET_MAP["sc_get_apinfo"], pack("<I", bufs[5] if (idx_c & 1) else 0)))
        ret_writes.append((w49.RET_MAP["sc_get_encode_len"], pack("<I", (idx_c & 7) + 4)))
        if name == "sc_get_ssid_passwd":
            ret_writes.append((w49.RET_MAP["esp_crc8"], pack("<I", 0)))
        if name == "r_bigHexInversion256":
            raw_args = (bufs[0], bufs[1])
            bh = pack("<8III", 3 + 2 * (idx_c & 3), 0, 0, 0, 0, 0, 0, 0, 1, 0) + bytes(0x160 - 40)
            buf_writes = [(bufs[0], bh), *[(b, bytes(0x160)) for b in bufs[1:]]]
            yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w54.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
            continue
        buf_writes = []
        for bi2, b in enumerate(bufs):
            if bi2 == 4:
                if name in ("sc_get_ssid_passwd", "sc_recv_completed"):
                    ba = bytearray(bytes([p_fill & 7]) * 0x160)
                    ba[88:92] = pack("<I", bufs[5] if name == "sc_get_ssid_passwd" else 0)
                else:
                    ba = bytearray(pack("<I", bufs[5]) * (0x160 // 4))
                    ba[0:4] = pack("<I", 0)
            elif bi2 == 5:
                ba = bytearray(bytes([0]) * 0x160)
            elif bi2 == 0 and name in ("sc_get_ssid_passwd", "sc_recv_callback_broadcast", "sc_recv_completed"):
                ba = bytearray(bytes([0]) * 0x160)
                if name != "sc_get_ssid_passwd":
                    ba[0:4] = pack("<I", bufs[5])
                    ba[4:8] = pack("<I", bufs[5])
            else:
                ba = bytearray(bytes(((i * 23 + idx_c * 19 + bi2 * 7 + p_fill) & 0xff) for i in range(0x160)))
                ba[0:8] = pack("<II", 0, 0)
            buf_writes.append((b, bytes(ba)))
        if name == "sc_is_sync_frame":
            # arity-crossarchive-01 (bttyped): the AP and peer MACs a2/a3 point at, and for the
            # sync-length cases the stored pair in g_config_data (bufs[4]): +0xaee AP MAC (zero
            # = none yet), +0xa30 peer MAC, +0 the state byte (3 is cleared on an AP change).
            ap, peer = bytes([0x24, 0x0a, 0xc4, 0x11, 0x22, idx_c]), bytes([0x3c, 0x71, 0xbf, 0x33, 0x44, idx_c])
            # zero_mac is .bss that nothing writes (only `lui/addi` reads of it in the archive);
            # the generic fill gives every LAYOUT global a pattern, so it is cleared here.
            buf_writes += [(bufs[0], ap), (bufs[1], peer), (arena + w49.LAYOUT["zero_mac"][1], bytes(6))]
            cfg_ap, cfg_peer, state = {1: (bytes(6), bytes(6), 0), 2: (b"\x01" * 6, peer, 0), 3: (ap, peer, 0),
                                       4: (ap, peer, 0), 5: (ap, peer, 0),
                                       7: (b"\x02" * 6, peer, 3), 11: (b"\x03" * 6, peer, 1)}.get(idx_c, (None, None, None))
            if cfg_ap is not None:
                # +0xa36 the locked channel (0 = none): the fallback path tests it at 0x1b4.
                buf_writes += [(bufs[4] + 0xaee, cfg_ap), (bufs[4] + 0xa30, cfg_peer), (bufs[4], bytes([state])),
                               (bufs[4] + 0xa36, bytes([(0, 6)[idx_c & 1]]))]
            # The AP record sc_get_apinfo returns (bufs[5] in odd cases, NULL in even ones):
            # +48/+49 the frame type seen per slot (above 4 is logged as invalid), +84 its channel.
            rec = {1: (1, 2), 3: (0, 9), 5: (2, 0), 7: (5, 8)}.get(idx_c)
            if rec is not None:
                buf_writes += [(bufs[5] + 48, bytes([rec[0], rec[0]])), (bufs[5] + 84, bytes([rec[1]]))]
        for var_args, var_writes in _w49_branch_overrides(name, idx_c, arena, w49, bufs, osi_ptr, osi_tbl, raw_args):
            yield case(var_args, [
                *tbl_writes,
                *lay_writes,
                (arena + 0x37c0, ccmp_ba),
                (arena + 0x1000, bytes([0]) * 0x1000) if name == "sc_get_ssid_passwd" else (nvs_obj, bytes([p_fill & 7] * 0x400)),
                *buf_writes,
                *ret_writes,
                *var_writes,
            ])
    # Targeted in-arena cases for the top-4 weakest libsmartconfig.a bodies
    # (KISS_Get_sequ_data, KISS_Deal_with_ht20, TOUCH_Find_sync_ht20, TOUCH_Deal_with).
    def _w49_base(snif24=1, ret_overrides=None, extra_lay=None):
        lay = []
        for sym_n, (_, off, sz) in w49.LAYOUT.items():
            if sym_n in ptr_globals:
                lay.append((arena + off, pack("<I", bufs[4])))
            elif sym_n in w49.RODATA:
                lay.append((arena + off, w49.RODATA[sym_n].ljust(sz, b"\0")))
            else:
                lay.append((arena + off, bytes(sz)))
        lay.append((arena + w49.LAYOUT["SnifGlob"][1], bytes([0, 6] + [0] * 22 + [snif24] + [0] * 7)))
        lay.append((arena + w49.LAYOUT["SC_TAG"][1], pack("<I", arena + 0x3780)))
        lay.append((arena + 0x3780, b"smartconfig\0"))
        lay.append((arena + w49.LAYOUT["ET_Multicast_bssid"][1], bytes([0x01, 0x00, 0x5e, 0x00, 0x00, 0x01])))
        lay.append((arena + w49.LAYOUT["ET_Broadcast_bssid"][1], bytes([0xff, 0xff, 0xff, 0xff, 0xff, 0xff])))
        lay.append((arena + w49.LAYOUT["g_pwd_max_len"][1], pack("<I", 64)))
        lay.append((arena + w49.LAYOUT["g_sync_len_min"][1], pack("<I", 100)))
        lay.append((arena + w49.LAYOUT["g_sync_min"][1], pack("<I", 500)))
        if extra_lay:
            lay.extend(extra_lay)
        rets = [(w49.RET_MAP[cb], pack("<I", 0)) for cb in w49.CALLBACKS if cb not in ("sc_printf", "puts", "putchar", "strcmp")]
        rets.append((w49.RET_MAP["osi_slot_340"], pack("<I", 1000)))
        if ret_overrides:
            for cb, val in ret_overrides.items():
                rets.append((w49.RET_MAP[cb], pack("<I", val)))
        return [*tbl_writes, *lay, (arena + 0x37c0, ccmp_ba), (nvs_obj, bytes(0x600)), *rets]

    if name == "sc_recv_callback_ht40_ctrl":
        # No relocation in any ESP-IDF v6.1.1 archive calls this body, so its domain is
        # argued from the sc_ht40.o state it reads: ht40_scanning_sync_frame sets
        # ht40_rssi_high = rssi + 15 (at most -1), ht40_rssi_low = rssi - 15 (at least
        # -128) and ht40_filter when it locks; sc_ht40_get_qos_auth_group_info sets
        # ht40_qos (0 or 2) and ht40_state = 5. Every case keeps low < high, so the
        # "rssi out range" test (low >= rssi >= high) never holds, as on the device.
        # rssi is the signed rx_ctrl value; g_config_data is the ESP-Touch v2 state
        # with u16 package lengths at +1288 + 4 * index and their scores at +1290.
        cfg = arena + 0x1000

        def _h40_case(lock=(1, 0), snif24=1, frame_length=200, rssi=-50, filt=6,
                      state=5, sync=-1, low=-65, high=-35, h_filter=6, qos=2, c21=4,
                      now=5000, ts=4800, data=1, start=0, group_frame=0, group=0,
                      didx=2, c22=8, c23=9, c24=9, c26=0, c27=50, pkgs=(), cmp=1,
                      completed=0, ssid=1, arg3=7, timeout=60):
            cbuf = bytearray(0x5f0)
            cbuf[21], cbuf[22], cbuf[23], cbuf[24], cbuf[26], cbuf[27] = c21, c22, c23, c24, c26, c27
            for index, length, score in pkgs:
                cbuf[1288 + 4 * index:1290 + 4 * index] = pack("<H", length)
                cbuf[1290 + 4 * index] = score
            yield case((filt, rssi & 0xffffffff, frame_length, arg3), [
                *_w49_base(
                    snif24=snif24,
                    ret_overrides={
                        "sc_os_get_time_ms": now,
                        "ht40_scanning_sync_frame": sync & 0xffffffff,
                        "sc_data_frame": data, "sc_start_frame": start,
                        "sc_group_frame": group_frame, "sc_get_group_index": group,
                        "sc_get_data_index": didx, "sc_pkg_cmp": cmp,
                        "sc_recv_completed": completed, "sc_get_ssid_passwd": ssid,
                    },
                    extra_lay=[
                        (arena + w49.LAYOUT["lock_type"][1], pack("<II", *lock)),
                        (arena + w49.LAYOUT["ht40_state"][1], pack("<I", state)),
                        (arena + w49.LAYOUT["ht40_rssi_low"][1], pack("<h", low)),
                        (arena + w49.LAYOUT["ht40_rssi_high"][1], pack("<h", high)),
                        (arena + w49.LAYOUT["ht40_filter"][1], bytes([h_filter])),
                        (arena + w49.LAYOUT["ht40_qos"][1], bytes([qos])),
                        (arena + w49.LAYOUT["ht40_timestamp"][1], pack("<I", ts)),
                        (arena + w49.LAYOUT["g_touch_timeout"][1], pack("<I", timeout)),
                        (arena + w49.LAYOUT["g_config_data"][1], pack("<I", cfg)),
                    ],
                ),
                (cfg, bytes(cbuf)),
            ])

        for kw in (
            dict(lock=(0, 0)),                                    # not locked: drop, logged
            dict(lock=(0, 0), snif24=0),                          # not locked, quiet
            dict(lock=(0, 1), frame_length=24),                   # v2 lock, too short
            dict(lock=(1, 0), frame_length=25, sync=0),           # sync frame, state 5: lock v2
            dict(sync=1, state=3, timeout=90),                    # sync frame, not yet locked
            dict(sync=-1, state=4),                               # not a sync frame, no lock
            dict(filt=5),                                         # other filter, logged
            dict(filt=5, snif24=0, rssi=-70),                     # other filter, quiet, rssi <= low
            dict(frame_length=24 + 6),                            # length == qos + config[21]
            dict(frame_length=24 + 6, snif24=0, qos=0, c21=6),    # same, quiet
            dict(frame_length=24 + 7, qos=0, c21=6, now=5201),    # data frame, 401 ms late
            dict(now=5200, didx=0, c22=8, c23=9),                 # 400 ms; index 8 < previous 9
            dict(didx=1, c23=9, pkgs=((9, 150, 3),)),             # same index, other length
            dict(didx=1, c23=9, pkgs=((9, 170, 3),), cmp=1, completed=1, ssid=0),  # same length: done
            dict(didx=6, c23=9, snif24=0),                        # index 14 > previous + 4
            dict(didx=5, c23=9, c24=20, c27=52, pkgs=((13, 0, 49),), cmp=1),   # score tie, differs
            dict(didx=4, c23=9, c27=52, pkgs=((12, 0, 50),), cmp=0, snif24=0), # score tie, same
            dict(didx=3, c23=9, c26=1, pkgs=((11, 0, 200),), completed=0),     # lower score
            dict(didx=2, c23=9, c26=1, pkgs=((10, 0, 1),), cmp=0, completed=1, ssid=1),
            dict(data=0, start=0, group_frame=0),                 # neither data nor group frame
            dict(data=0, start=1, group=0, c23=4, pkgs=((4, 0, 7),)),         # start frame
            dict(data=0, group_frame=1, group=16, c22=8, c23=15, pkgs=((15, 0, 7),)),  # next group
            dict(data=0, group_frame=1, group=8, c22=8, c23=3, snif24=0),     # same group
            dict(data=0, group_frame=1, group=24, c22=8),         # unrelated group: drop
        ):
            yield from _h40_case(**kw)

    if name == "KISS_Get_sequ_data":
        fr = arena + 0x3200
        st = arena + 0x3300
        for (f44, f48, f70, f72, s4, s18, s20, s22, s28, s30, s32, s88,
             w190, w192, w194, w196, w198, sqs, crc_ret, snif24) in (
            # QoS mismatch
            (100, 136, 5 << 4, 0x1234, 0, 2, 1, 0x1234, 1, 3, 4, 0, 0x80, 0x80, 0x100, 0x101, 0x102, (1, 2, 3, 4, 5), 0, 1),
            # length < 64
            (50, 136, 5 << 4, 0x3412, 0, 2, 1, 0x1234, 1, 3, 4, 0, 0x80, 0x80, 0x100, 0x101, 0x102, (1, 2, 3, 4, 5), 0, 1),
            # length > 511
            (600, 0, 5 << 4, 0, 0, 2, 0, 0, 1, 3, 4, 0, 0x80, 0x80, 0x100, 0x101, 0x102, (1, 2, 3, 4, 5), 0, 1),
            # prev >= seq
            (100, 0, 4 << 4, 0, 0, 2, 0, 0, 1, 3, 4, 0, 0x80, 0x80, 0x100, 0x101, 0x102, (1, 2, 3, 4, 5), 0, 1),
            # seq != prev + 1 (gap reset)
            (100, 0, 7 << 4, 0, 0, 2, 0, 0, 1, 3, 4, 0, 0x80, 0x80, 0x100, 0x101, 0x102, (1, 2, 3, 4, 5), 0, 1),
            # index < 128
            (100, 0, 5 << 4, 0, 0, 2, 0, 0, 1, 3, 4, 0, 0x80, 0x40, 0x100, 0x101, 0x102, (1, 2, 3, 4, 5), 0, 1),
            # bitmask bit cleared
            (100, 0, 5 << 4, 0, 0, 2, 0, 0, 1, 0, 4, 0, 0x85, 0x80, 0x141, 0x142, 0x143, (1, 2, 3, 4, 5), 5, 1),
            # full block CRC mismatch + log
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 1, 3, 4, 0, 0x85, 0x80, 0x141, 0x142, 0x143, (1, 2, 3, 4, 5), 7, 1),
            # full block CRC match, more pending
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 1, 3, 4, 0, 0x85, 0x80, 0x141, 0x142, 0x143, (1, 2, 3, 4, 5), 5, 1),
            # full block CRC match, last bit -> state=5, snif24=0
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 1, 2, 4, 0, 0x85, 0x81, 0x141, 0x142, 0x143, (1, 2, 3, 4, 5), 5, 0),
            # tail block mode=0 (invalid)
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 0, 4, 4, 1, 0x85, 0x82, 0x141, 0x142, 0x143, (2, 3, 4, 5, 6), 5, 1),
            # tail block mode=1 missing 0x100 flag
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 1, 4, 4, 1, 0x85, 0x82, 0x041, 0x142, 0x143, (2, 3, 4, 5, 6), 5, 1),
            # tail block mode=1 seq mismatch
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 1, 4, 4, 1, 0x85, 0x82, 0x141, 0x142, 0x143, (1, 3, 9, 5, 6), 5, 1),
            # tail block mode=1 valid, CRC match -> state=5
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 1, 4, 4, 1, 0x85, 0x82, 0x141, 0x142, 0x143, (2, 3, 4, 5, 6), 5, 1),
            # tail block mode=2 valid, CRC mismatch
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 2, 4, 4, 1, 0x85, 0x82, 0x141, 0x142, 0x143, (2, 3, 4, 5, 6), 9, 1),
            # tail block mode=2 valid, CRC match
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 2, 4, 4, 1, 0x85, 0x82, 0x141, 0x142, 0x143, (2, 3, 4, 5, 6), 5, 1),
            # tail block mode=3 valid, CRC match, pending bits
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 3, 5, 4, 1, 0x85, 0x82, 0x141, 0x142, 0x143, (2, 3, 4, 5, 6), 5, 1),
            # tail block mode=3 seq mismatch
            (0x144, 0, 5 << 4, 0, 0, 2, 0, 0, 3, 5, 4, 1, 0x85, 0x82, 0x141, 0x142, 0x143, (2, 3, 4, 9, 6), 5, 1),
        ):
            fbuf = bytearray(0x100)
            fbuf[44:46] = pack("<H", f44)
            fbuf[48] = f48
            fbuf[70:72] = pack("<H", f70)
            fbuf[72:74] = pack("<H", f72)
            sbuf = bytearray(0x200)
            sbuf[4] = s4
            sbuf[18:20] = pack("<H", s18)
            sbuf[20] = s20
            sbuf[22:24] = pack("<H", s22)
            sbuf[28:30] = pack("<H", s28)
            sbuf[30:32] = pack("<H", s30)
            sbuf[32:34] = pack("<H", s32)
            sbuf[88:90] = pack("<H", s88)
            sbuf[190:200] = pack("<5H", w190, w192, w194, w196, w198)
            sbuf[202:212] = pack("<5H", *sqs)
            yield case((fr, st), [
                *_w49_base(snif24=snif24, ret_overrides={"esp_crc8": crc_ret}),
                (fr, bytes(fbuf)), (st, bytes(sbuf)),
            ])
        # Post-shift view of the AirKiss sequence window. The only retail caller,
        # KISS_Deal_with_ht20 (sc_airkiss.o), passes the rx frame and pAkTrans while
        # state word 0 is 3 or 4. That caller sets state[68] (SSID found by scan) to
        # 0 or 1 and, when it is 1, state[18] = (pass_len+1)>>2 groups, state[88] =
        # 0/1 and state[28] = (pass_len+1)&3 tail bytes (0..3); state[26] is the
        # u16 total length. Sequence-header words carry 0x80|value (128..255), data
        # words carry 0x100|byte. The memmoves shift +190..+200 to +188..+198 and
        # +202..+210 to +200..+208 before any read, so the helper takes post-shift
        # values: crc_ref (+188), idx (+190), words (+192..+196), seqs (+200..+208).
        def _kg(idx, words=(0x141, 0x142, 0x143), seqs=(2, 3, 4, 5, 6), crc_ref=0x85,
                mode=1, full=2, tail=1, pend=4, pad=0, total=0, crc_ret=5, snif24=1,
                length=0x144, f48=0, s20=0, s22=0, f72=0, s4=0, seq=5, prev=4, b188=0):
            fbuf = bytearray(0x100)
            fbuf[44:46] = pack("<H", (length + s4) & 0xfff)
            fbuf[48] = f48
            fbuf[70:72] = pack("<H", seq << 4)
            fbuf[72:74] = pack("<H", f72)
            sbuf = bytearray(0x200)
            sbuf[188] = b188
            sbuf[0:4] = pack("<I", 4)
            sbuf[4] = s4
            sbuf[18:20] = pack("<H", full)
            sbuf[20] = s20
            sbuf[22:24] = pack("<H", s22)
            sbuf[26:28] = pack("<H", total)
            sbuf[28:30] = pack("<H", mode)
            sbuf[30:32] = pack("<H", pend)
            sbuf[32:34] = pack("<H", prev)
            sbuf[68] = pad
            sbuf[88:90] = pack("<H", tail)
            sbuf[190:198] = pack("<4H", crc_ref, idx, *words[:2])
            sbuf[198:200] = pack("<H", words[2])
            sbuf[202:212] = pack("<5H", *seqs)
            return case((fr, st), [
                *_w49_base(snif24=snif24, ret_overrides={"esp_crc8": crc_ret}),
                (fr, bytes(fbuf)), (st, bytes(sbuf)),
            ])
        # QoS frame (frame[48] == 136) with state[20] != 1 skips the sequence check (0x48).
        yield _kg(0x81, f48=136, s20=0, s22=0x1111, f72=0x2222, full=2, tail=0, pend=3)
        # QoS frame with state[20] == 1 and a matching sequence word: both bytes swapped.
        yield _kg(0x81, f48=136, s20=1, s22=0x3412, f72=0x1234, full=2, tail=0, pend=3)
        # Index window edge: 127 + (u8)(full + tail) = 130 accepts 0x82, rejects 0x83 (0x110).
        yield _kg(0x83, full=2, tail=1)
        yield _kg(0x80 + 0x7f, full=2, tail=1)
        # Header word outside 128..255 (0x120): 0x7f and 0x100 rejected, 0x80 / 0xff accepted.
        yield _kg(0x81, crc_ref=0x7f, full=2, tail=0, pend=2)
        yield _kg(0x81, crc_ref=0x100, full=2, tail=0, pend=2)
        yield _kg(0x81, crc_ref=0x80, crc_ret=0, full=2, tail=0, pend=2)
        yield _kg(0x81, crc_ref=0xff, crc_ret=0x7f, full=2, tail=0, pend=2)
        # Full block: CRC mismatch with logging off returns the CRC (0x180), the CRC only
        # compares 7 bits (0x85 vs 0x85 | 0x80), and a non-last bit leaves pending bits.
        yield _kg(0x81, crc_ret=7, snif24=0, full=2, tail=0, pend=3)
        yield _kg(0x81, crc_ret=0x85, snif24=0, full=2, tail=0, pend=3)
        yield _kg(0x80, crc_ret=5, snif24=1, full=2, tail=0, pend=1, length=0x1ff)
        yield _kg(0x80, crc_ret=5, snif24=0, full=2, tail=0, pend=1, length=64)
        # Largest in-domain message: pass_len 64 gives full = 65 >> 2 = 16 groups and one
        # tail. Group 15 uses bit 15, the top of the u16 mask (`lhu a5,30(s0)` at 0x124);
        # the tail at index 16 shifts that u16 right by 16 and is always rejected (0x206).
        yield _kg(0x80 + 15, crc_ret=5, full=16, tail=1, pend=0x8000)
        yield _kg(0x80 + 16, crc_ret=5, full=16, tail=1, mode=1, pend=0xffff)
        # Tail block, its pending bit clear (0x206).
        yield _kg(0x82, pend=3)
        # Mode 1 (one tail byte): last = +204; +202 must be last-1, +200 last-2 (0x238, 0x242).
        yield _kg(0x82, mode=1, seqs=(1, 3, 4, 5, 6))
        yield _kg(0x82, mode=1, seqs=(2, 2, 4, 5, 6))
        # Mode 1 unpadded CRC mismatch: logging on, then off (0x29a).
        yield _kg(0x82, mode=1, crc_ret=9, snif24=1)
        yield _kg(0x82, mode=1, crc_ret=9, snif24=0)
        # Mode 1 padded (state[68] == 1, 0x252): full < total>>2 runs a 5-byte CRC (0x25c),
        # full >= total>>2 skips it; both logging settings on the .L21 path (0x450).
        yield _kg(0x82, mode=1, pad=1, total=12, crc_ret=5)
        yield _kg(0x82, mode=1, pad=1, total=12, crc_ret=6, snif24=1)
        yield _kg(0x82, mode=1, pad=1, total=12, crc_ret=6, snif24=0)
        yield _kg(0x82, mode=1, pad=1, total=11, crc_ret=6, snif24=1)
        yield _kg(0x82, mode=1, pad=1, total=8, crc_ret=6, snif24=0, pend=6)
        # Mode 2: each data word needs 0x100 (0x2b4, 0x2c0); last = +206 and +204, +202,
        # +200 must be last-1..last-3 (0x2d0, 0x2dc, 0x2e6).
        for words in ((0x041, 0x142, 0x143), (0x141, 0x042, 0x143), (0x141, 0x142, 0x043)):
            yield _kg(0x82, mode=2, words=words)
        for seqs in ((2, 3, 9, 5, 6), (2, 9, 4, 5, 6), (9, 3, 4, 5, 6), (2, 3, 4, 5, 9)):
            yield _kg(0x82, mode=2, seqs=seqs)
        # Mode 2 unpadded mismatch with logging off; padded (0x2f8) with and without the
        # CRC (0x302), match (0x334), mismatch with logging on and off (0x33c).
        yield _kg(0x82, mode=2, crc_ret=9, snif24=0)
        yield _kg(0x82, mode=2, pad=1, total=12, crc_ret=5)
        yield _kg(0x82, mode=2, pad=1, total=12, crc_ret=6, snif24=1)
        yield _kg(0x82, mode=2, pad=1, total=12, crc_ret=6, snif24=0)
        yield _kg(0x82, mode=2, pad=1, total=9, crc_ret=6, snif24=1, pend=6)
        # Mode 3: flags on all three words (0x392, 0x39e, 0x3aa); last = +208 and +206..+200
        # must be last-1..last-4 (0x3ba, 0x3c6, 0x3d2, 0x3dc).
        for words in ((0x041, 0x142, 0x143), (0x141, 0x042, 0x143), (0x141, 0x142, 0x043)):
            yield _kg(0x82, mode=3, words=words)
        for seqs in ((2, 3, 4, 9, 6), (2, 3, 9, 5, 6), (2, 9, 4, 5, 6), (9, 3, 4, 5, 6)):
            yield _kg(0x82, mode=3, seqs=seqs)
        # Mode 3 unpadded match and mismatch with logging off; padded (0x3ee) with and
        # without the CRC (0x3f8), match and mismatch with logging on and off (0x426).
        yield _kg(0x82, mode=3, crc_ret=5, pend=6)
        yield _kg(0x82, mode=3, crc_ret=9, snif24=0)
        yield _kg(0x82, mode=3, pad=1, total=12, crc_ret=5)
        yield _kg(0x82, mode=3, pad=1, total=12, crc_ret=6, snif24=1)
        yield _kg(0x82, mode=3, pad=1, total=12, crc_ret=6, snif24=0)
        yield _kg(0x82, mode=3, pad=1, total=8, crc_ret=6, snif24=1)
        # state[4] is the AirKiss base length subtracted from the 12-bit frame length
        # (the caller does the same at its own +120); state[3] and state[5] differ from it.
        yield _kg(0x81, s4=40, crc_ret=5, full=2, tail=0, pend=3)
        yield _kg(0x81, s4=40, length=63, full=2, tail=0, pend=3)
        yield _kg(0x81, s4=40, seq=9, full=2, tail=0, pend=3)
        # Length window top: 511 accepted above, 512 (64 + 448) rejected.
        yield _kg(0x81, length=512, full=2, tail=0, pend=3)
        # Sequence gap: both windows are cleared (10 bytes each, from +188 and +200) with
        # stale bytes at +188 and +208..+209; seq words are 12 bits, so high bytes occur.
        yield _kg(0x81, seq=9, b188=0x5a, seqs=(2, 3, 4, 0x105, 0x206))
        # In-sequence shift with high seq bytes: +209 must take old +211 (memmove 10).
        yield _kg(0x81, crc_ret=5, full=2, tail=0, pend=3, seqs=(2, 3, 4, 0x105, 0x206))
        # CRC differing only in bit 0 (the compare masks 7 bits, 0x7f).
        yield _kg(0x81, crc_ret=4, full=2, tail=0, pend=3)
        yield _kg(0x82, mode=1, crc_ret=4)
        yield _kg(0x82, mode=3, pad=1, total=12, crc_ret=4)
        # Odd tail index (three groups plus a tail, mask 0xf): the tail recomputes
        # index = +190 & 127 and bit 1 << (index & 31) before the store at +90 + 4*index.
        yield _kg(0x83, mode=1, full=3, tail=1, pend=0xf)
        yield _kg(0x83, mode=3, full=3, tail=1, pend=0x8, pad=1, total=16, crc_ret=5)

    if name == "KISS_Deal_with_ht20":
        fr = arena + 0x3200
        st = arena + 0x3300
        ap_head = arena + 0x3800
        ap1 = arena + 0x3900
        mac1 = bytes([0xaa, 0xbb, 0xcc, 0x11, 0x22, 0x33])
        mac2 = bytes([0xde, 0xad, 0xbe, 0xef, 0x01, 0x02])
        # state_addr == 0 -> KISS_Find_channel
        yield case((fr, 0), [*_w49_base(), (fr, bytes(0x100))])
        # addr1 mismatch, addr2 mismatch, state 3, state 4, state 6
        for (a1_ok, a2_ok, state_v) in ((False, True, 1), (True, False, 1), (True, True, 3), (True, True, 4), (True, True, 6)):
            fbuf = bytearray(0x100)
            sbuf = bytearray(0x200)
            sbuf[0:4] = pack("<I", state_v)
            sbuf[5:11] = mac1
            sbuf[11:17] = mac2
            fbuf[58:64] = mac1 if a1_ok else bytes([1] * 6)
            fbuf[52:58] = mac2 if a2_ok else bytes([2] * 6)
            yield case((fr, st), [*_w49_base(), (fr, bytes(fbuf)), (st, bytes(sbuf))])
        # state == 5 completion variants
        for (s68, s24, prom_ret, total, pass_len) in (
            (1, 0, 0, 14, 6),
            (1, 1, 1, 14, 6),
            (0, 0, 0, 5, 8),
        ):
            fbuf = bytearray(0x100)
            sbuf = bytearray(0x200)
            sbuf[0:4] = pack("<I", 5)
            sbuf[5:11] = mac1
            sbuf[11:17] = mac2
            fbuf[58:64] = mac1
            fbuf[52:58] = mac2
            sbuf[24] = s24
            sbuf[26:28] = pack("<H", total)
            sbuf[35:41] = b"MySSID"
            sbuf[68] = s68
            sbuf[78:80] = pack("<H", pass_len)
            sbuf[90:96] = b"secret"
            sbuf[96] = 0x55
            sbuf[97:103] = b"MySSID"
            yield case((fr, st), [
                *_w49_base(ret_overrides={"esp_wifi_set_promiscuous": prom_ret}),
                (fr, bytes(fbuf)), (st, bytes(sbuf)),
            ])
        # state == 1 magic packet variants
        for (f44, f48, f70, s20, s22, prev, w72, w74, w76, snif24) in (
            (0x31, 136, 5 << 4, 1, 0x9999, 4, 0x02, 0x15, 0x20, 1),  # QoS mismatch
            (80, 0, 5 << 4, 0, 0, 4, 0x02, 0x15, 0x20, 1),           # code > 63
            (0x31, 0, 4 << 4, 0, 0, 4, 0x02, 0x15, 0x20, 1),         # seq <= prev
            (0x31, 0, 7 << 4, 0, 0, 4, 0x02, 0x15, 0x20, 1),         # seq != prev+1
            (0x31, 0, 5 << 4, 0, 0, 4, 0x02, 0x15, 0x20, 1),         # total=0x25=37 (tail=1)
            (0x32, 0, 5 << 4, 0, 0, 4, 0x02, 0x14, 0x20, 0),         # total=0x24=36 (tail=0)
            (0x31, 0, 5 << 4, 0, 0, 4, 0x07, 0x10, 0x20, 1),         # total=112 > 97 reset
            (0x31, 0, 5 << 4, 0, 0, 4, 0x09, 0x14, 0x20, 1),         # r=0x94 > 127 -> total=20
        ):
            fbuf = bytearray(0x100)
            sbuf = bytearray(0x200)
            sbuf[0:4] = pack("<I", 1)
            sbuf[5:11] = mac1
            sbuf[11:17] = mac2
            fbuf[58:64] = mac1
            fbuf[52:58] = mac2
            fbuf[44:46] = pack("<H", f44)
            fbuf[48] = f48
            fbuf[70:72] = pack("<H", f70)
            sbuf[20] = s20
            sbuf[22:24] = pack("<H", s22)
            sbuf[32:34] = pack("<H", prev)
            sbuf[72:78] = pack("<3H", w72, w74, w76)
            yield case((fr, st), [*_w49_base(snif24=snif24), (fr, bytes(fbuf)), (st, bytes(sbuf))])
        # state == 2 prefix + AP list scan variants
        for (f44, f70, prev, total, w82, w84, w86, crc_ret, s24, s34, ap_mac, ap_ssid) in (
            (50, 5 << 4, 4, 15, 0x40, 0x58, 0x61, 0x12, 0, 0x12, mac2, b"MySSID"),   # code < 64
            (0x72, 4 << 4, 4, 15, 0x40, 0x58, 0x61, 0x12, 0, 0x12, mac2, b"MySSID"), # seq <= prev
            (0x72, 7 << 4, 4, 15, 0x40, 0x58, 0x61, 0x12, 0, 0x12, mac2, b"MySSID"), # seq != prev+1
            (0x72, 5 << 4, 4, 15, 0x40, 0x58, 0x61, 0x99, 0, 0x12, mac2, b"MySSID"), # CRC mismatch
            (0x72, 5 << 4, 4, 80, 0x45, 0x50, 0x61, 0x12, 0, 0x12, mac2, b"MySSID"), # pass_len=80 > 64
            (0x72, 5 << 4, 4, 50, 0x40, 0x58, 0x61, 0x12, 0, 0x12, mac2, b"MySSID"), # remaining > 33
            (0x72, 5 << 4, 4, 9, 0x40, 0x58, 0x61, 0x12, 0, 0x12, mac2, b"MySSID"),  # remaining <= 1
            (0x72, 5 << 4, 4, 15, 0x40, 0x58, 0x61, 0x12, 0, 0x12, mac2, b"MySSID"), # BSSID match (kind=0, tail=1 -> state=3)
            (0x72, 5 << 4, 4, 14, 0x40, 0x57, 0x61, 0x12, 1, 0x12, mac1, b"MySSID"), # BSSID match (kind=1, tail=0 -> state=3)
            (0x72, 5 << 4, 4, 9, 0x40, 0x52, 0x61, 0x12, 0, 0x12, mac2, b"MySSID"),  # pass_len=2, full_groups=0 -> state=4
            (0x72, 5 << 4, 4, 15, 0x40, 0x58, 0x61, 0x12, 2, 0x12, mac1, b"MySSID"), # kind=2 -> s[68]=0
        ):
            fbuf = bytearray(0x100)
            sbuf = bytearray(0x200)
            ah = bytearray(0x80)
            ap = bytearray(0x80)
            ah[88:92] = pack("<I", ap1)
            ap[0:6] = ap_mac
            ap[51:51 + len(ap_ssid)] = ap_ssid
            sbuf[0:4] = pack("<I", 2)
            sbuf[5:11] = mac1
            sbuf[11:17] = mac2
            fbuf[58:64] = mac1
            fbuf[52:58] = mac2
            fbuf[44:46] = pack("<H", f44)
            fbuf[70:72] = pack("<H", f70)
            sbuf[24] = s24
            sbuf[26:28] = pack("<H", total)
            sbuf[32:34] = pack("<H", prev)
            sbuf[34] = s34
            sbuf[35:39] = b"old!"
            sbuf[82:88] = pack("<3H", w82, w84, w86)
            yield case((fr, st), [
                *_w49_base(
                    ret_overrides={"esp_crc8": crc_ret},
                    extra_lay=[(arena + w49.LAYOUT["pAPListHead"][1], pack("<I", ap_head))],
                ),
                (fr, bytes(fbuf)), (st, bytes(sbuf)), (ap_head, bytes(ah)), (ap1, bytes(ap)),
            ])

    if name == "TOUCH_Find_sync_ht20":
        fr = arena + 0x3200
        guide = arena + 0x3300
        ap_head = arena + 0x3800
        ap1 = arena + 0x3900
        ch_tail = arena + 0x3a00
        node_mem = arena + 0x3b00
        mcast = bytes([0x01, 0x00, 0x5e, 0x00, 0x00, 0x01])
        bcast = bytes([0xff, 0xff, 0xff, 0xff, 0xff, 0xff])
        ap_mac = bytes([0x12, 0x34, 0x56, 0x78, 0x9a, 0xbc])
        for (first_addr, use_bcast, g26, g27, ap_match, length, hist, f0_rssi, f48, calloc_ret, cnt0, snif26) in (
            # Neither mcast nor bcast
            (0, False, 0, 6, False, 515, (512, 513, 514), 0xd0, 0, node_mem, 0, 0),
            # first_addr=1, locked channel change -> touch_sync_end
            (1, False, 1, 1, True, 515, (512, 513, 514), 0xd0, 0, node_mem, 0, 0),
            # first_addr=1, ap not found
            (1, True, 0, 6, False, 515, (512, 513, 514), 0xd0, 0, node_mem, 0, 0),
            # first_addr=1, length > 640
            (1, False, 0, 6, True, 700, (512, 513, 514), 0xd0, 0, node_mem, 0, 0),
            # first_addr=1, sync match, calloc OOM -> sc_smartconfig_restart
            (1, False, 0, 6, True, 515, (512, 513, 514), 0xd0, 0, 0, 0, 0),
            # first_addr=1, sync match, QoS + strong rssi (-48 >= -59) -> touch_sync_end
            (1, False, 0, 6, True, 515, (512, 513, 514), 0xd0, 136, node_mem, 0, 0),
            # first_addr=1, sync match, weak rssi (-70), locks channel & arms timer
            (1, False, 0, 6, True, 515, (512, 513, 514), 0xba, 0, node_mem, 0, 0),
            # first_addr=1, sync match, weak rssi, snif26=1 -> touch_sync_end
            (1, False, 0, 6, True, 515, (512, 513, 514), 0xba, 0, node_mem, 0, 1),
            # first_addr=0 (bcast at +64, ap_mac at +52), sync match (-3,-2,-1), cnt0=0
            (2, True, 0, 6, True, 512, (515, 514, 513), 0xd0, 0, node_mem, 0, 0),
            # first_addr=0, sync match, cnt0=2 -> reaches count==3 completion!
            (2, False, 0, 6, True, 512, (515, 514, 513), 0xd0, 136, node_mem, 2, 0),
        ):
            fbuf = bytearray(0x100)
            gbuf = bytearray(0x80)
            ah = bytearray(0x80)
            ap = bytearray(0x80)
            fbuf[0] = f0_rssi
            fbuf[44:48] = pack("<I", length)
            fbuf[48] = f48
            fbuf[70:72] = pack("<H", 5 << 4)
            fbuf[72:74] = pack("<H", 0x1234)
            if first_addr == 1:
                fbuf[52:58] = bcast if use_bcast else mcast
                fbuf[58:64] = ap_mac
            elif first_addr == 2:
                fbuf[52:58] = ap_mac
                fbuf[64:70] = bcast if use_bcast else mcast
            gbuf[0:2] = pack("<H", cnt0)
            gbuf[2:8] = pack("<3H", 12, 12, 12)
            gbuf[26] = g26
            gbuf[27] = g27
            gbuf[28] = 1
            ah[88:92] = pack("<I", ap1)
            ap[0:6] = ap_mac if ap_match else bytes([0x55] * 6)
            ap[46] = 1
            ap[84] = 6
            hoff = 36 if first_addr == 1 else 26
            ap[hoff + 2:hoff + 8] = pack("<3H", *hist)
            yield case((fr,), [
                *_w49_base(
                    ret_overrides={"osi_slot_368": calloc_ret},
                    extra_lay=[
                        (arena + w49.LAYOUT["pETGuideGlob"][1], pack("<I", guide)),
                        (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", ap_head)),
                        (arena + w49.LAYOUT["pCHListTral"][1], pack("<I", ch_tail)),
                        (arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", arena + 0x3400)),
                        (arena + w49.LAYOUT["SnifGlob"][1], bytes([0, 6] + [0] * 22 + [1, 0, snif26] + [0] * 5)),
                    ],
                ),
                (fr, bytes(fbuf)), (guide, bytes(gbuf)), (ap_head, bytes(ah)),
                (ap1, bytes(ap)), (ch_tail, bytes(0x20)), (node_mem, bytes(0x20)),
                (arena + 0x3400, bytes(0x200)),
            ])
        # Further retail cases, in the domain TOUCH_Deal_with (sc_esptouch.o +0xcac) tail-calls
        # with: a promiscuous data frame (rx_ctrl rssi at +0, 12-bit sig_len at +44, frame
        # control at +48, addr1/2/3 at +52/+58/+64, seq ctrl at +70, QoS at +72) while the
        # touch state word pTouchGlob[0] is 0. pETGuideGlob is TOUCH_Init_guide_glob's
        # calloc(92, 1); only this body writes its counts at +0/+8 and resets them after each
        # increment, so they enter as 0. touch+4 is 0, 1 (TOUCH_Find_sync_ht40) or 2
        # (TOUCH_Deal_with). SnifGlob[1] is the listen channel 1..14 (6 here).
        ap2 = arena + 0x3980
        phone = bytes([0x2a, 0x3b, 0x4c, 0x5d, 0x6e, 0x7f])
        ap2_mac = bytes([0x12, 0x34, 0x56, 0x78, 0x9a, 0xbd])

        def _tfsh(path="A", bc=False, aps=1, pos=0, length=515, hist=(512, 513, 514), seq=5,
                  seq_eq=False, ap32=None, rssi=0xd0, f48=0, calloc_ok=True, snif24=1, snif26=0,
                  g25=0, g26=0, g27=6, g28=1, state=0, sync_len_min=100, qos=0x1234, timeout=60,
                  addr1=None, addr3=None, snif20=0, g29=0, t23=0, b_hist=None):
            fbuf = bytearray(0x100)
            gbuf = bytearray(0x80)
            ah = bytearray(0x80)
            n1 = bytearray(0x80)
            n2 = bytearray(0x80)
            fbuf[0] = rssi
            fbuf[44:48] = pack("<I", 0x5000 | length)  # high bits of the word are rx_ctrl state
            fbuf[48] = f48
            fbuf[70:72] = pack("<H", (seq << 4) | 3)
            fbuf[72:74] = pack("<H", qos)
            grp = bcast if bc else mcast
            if path == "A":
                fbuf[52:58] = grp
                fbuf[58:64] = ap_mac
                fbuf[64:70] = phone
            else:
                fbuf[52:58] = ap_mac
                fbuf[58:64] = phone
                fbuf[64:70] = grp
            if addr1 is not None:
                fbuf[52:58] = addr1
            if addr3 is not None:
                fbuf[64:70] = addr3
            gbuf[16] = 0x99
            gbuf[17:23] = bytes(range(0x61, 0x67))
            gbuf[24] = 3
            gbuf[25] = g25
            gbuf[26] = g26
            gbuf[27] = g27
            gbuf[28] = g28
            gbuf[29] = g29
            target = n1 if pos == 0 else n2
            n1[0:6] = ap_mac if pos == 0 else ap2_mac
            if aps >= 2:
                n1[88:92] = pack("<I", ap2)
                n2[0:6] = ap_mac if pos == 1 else bytes([0x55] * 6)
            for nb, prim, sec in ((n1, 11, 2), (n2, 3, 1)):
                nb[46] = sec
                nb[84] = prim
            hoff = 36 if path == "A" else 26
            if path == "B" and ap32 is not None:
                hist = (hist[0], hist[1], ap32)  # ap+32 is the newest slot of the ap+26 history
            target[hoff + 2:hoff + 8] = pack("<3H", *hist)
            if path == "A":
                target[32:34] = pack("<H", ap32 or 0)
            if seq_eq:
                target[hoff + 8:hoff + 10] = pack("<H", seq)
            if b_hist is not None:
                target[26:36] = pack("<5H", *b_hist)  # addr3 history, newest length, last seq
            ah[88:92] = pack("<I", ap1 if aps else 0)
            tbuf = bytearray(0x200)
            tbuf[4:8] = pack("<I", state)
            tbuf[8] = 0x5a
            tbuf[23] = t23
            tbuf[24:26] = pack("<H", 0x0b0c)
            tbuf[116:118] = pack("<H", 0xeeee)
            return case((fr,), [
                *_w49_base(
                    ret_overrides={"osi_slot_368": node_mem if calloc_ok else 0},
                    extra_lay=[
                        (arena + w49.LAYOUT["pETGuideGlob"][1], pack("<I", guide)),
                        (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", ap_head)),
                        (arena + w49.LAYOUT["pCHListTral"][1], pack("<I", ch_tail)),
                        (arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", arena + 0x3400)),
                        (arena + w49.LAYOUT["g_sync_len_min"][1], pack("<I", sync_len_min)),
                        (arena + w49.LAYOUT["g_sync_min"][1], pack("<I", 500)),
                        (arena + w49.LAYOUT["g_ET_TimeOut"][1], pack("<I", timeout)),
                        (arena + w49.LAYOUT["SnifGlob"][1], bytes([0, 6] + [0] * 18 + list(pack("<I", snif20)) + [snif24, 0, snif26] + [0] * 5)),
                    ],
                ),
                (fr, bytes(fbuf)), (guide, bytes(gbuf)), (ap_head, bytes(ah)),
                (ap1, bytes(n1)), (ap2, bytes(n2)), (ch_tail, bytes(0x20)),
                (node_mem, bytes([0xcd]) * 0x20), (arena + 0x3400, bytes(tbuf)),
            ])

        for kw in (
            # First address (addr1 multicast/broadcast): channel bookkeeping and AP lookup.
            dict(g26=0, g27=5),                                   # channel changed, not locked -> continue
            dict(aps=0),                                          # empty AP list
            dict(aps=2, pos=1),                                   # AP is the second list node
            dict(aps=2, pos=2),                                   # AP not in a two-node list
            dict(bc=True, aps=2, pos=1, rssi=0xc4),               # broadcast addr1, rssi -60 continues
            # Length window and duplicate detection.
            dict(length=640, hist=(637, 638, 639)),               # upper edge accepted
            dict(length=641, hist=(638, 639, 640)),               # just above 640
            dict(length=99, hist=(96, 97, 98)),                   # below g_sync_len_min
            dict(length=100, hist=(97, 98, 99)),                  # at g_sync_len_min
            dict(seq_eq=True, ap32=515),                          # same seq and length -> duplicate
            dict(seq_eq=True, ap32=514),                          # same seq, other length
            # Delta tests (sum and product of the three deltas, masked by ~4).
            dict(hist=(516, 517, 518)),                           # -1,-2,-3: sum and product -6
            dict(hist=(514, 516, 517)),                           # 1,-1,-2: sum -2, product 2
            dict(hist=(514, 514, 514)),                           # 1,1,1: sum 3 fails
            dict(hist=(512, 515, 516)),                           # 3,0,-1: product 0 fails
            dict(hist=(511, 513, 514)),                           # first delta 4 out of range
            dict(hist=(512, 519, 514)),                           # middle delta -4 out of range
            dict(hist=(512, 513, 509)),                           # last delta 6 out of range
            dict(hist=(518, 517, 516)),                           # -3,-2,-1 in reverse order
            # Saved sync node: rssi gate, SnifGlob[26], channel lock and logs.
            dict(rssi=0xc5),                                      # -59 >= -59 -> sync end
            dict(rssi=0xc4, snif24=0),                            # -60, no logs, lock channel
            dict(rssi=0xc4, g25=1),                               # already locked
            dict(rssi=0xc4, g25=1, snif24=0, f48=136, qos=0xa1b2),
            dict(rssi=0x80, snif26=1, snif24=0),                  # SnifGlob[26] == 1 -> sync end
            dict(calloc_ok=False, snif24=0),                      # OOM -> restart, no log
            # Second address (addr3 multicast/broadcast): full sync and touch state.
            dict(path="B", g28=6),                                # channel unchanged
            dict(path="B", aps=0),                                # empty AP list
            dict(path="B", aps=2, pos=1, bc=True),                # second list node
            dict(path="B", aps=2, pos=2),                         # AP absent
            dict(path="B", length=641, hist=(638, 639, 640)),
            dict(path="B", length=640, hist=(637, 638, 639)),     # > 573: no encrypted-password log
            dict(path="B", length=574, hist=(571, 572, 573)),
            dict(path="B", length=573, hist=(570, 571, 572)),
            dict(path="B", length=99, hist=(96, 97, 98)),
            dict(path="B", seq_eq=True, ap32=515),
            dict(path="B", seq_eq=True, ap32=516),                # same seq, other newest length
            dict(path="B", hist=(516, 517, 518)),
            dict(path="B", hist=(514, 516, 517), f48=136, qos=0x0102),
            dict(path="B", hist=(514, 514, 514)),                 # sum 3 fails
            dict(path="B", hist=(512, 515, 516)),                 # product 0 fails
            dict(path="B", hist=(511, 513, 514)),                 # out of range
            dict(path="B", hist=(512, 513, 509)),                 # last delta out of range
            dict(path="B", snif24=0),                             # no conditional logs
            dict(path="B", state=1),                              # touch state 1
            dict(path="B", state=2, snif24=0),                    # touch state 2
            dict(path="B", state=1, f48=136, timeout=15),
            # Group-address tests: ESPTouch multicast 01:00:5e:<data>, other group addresses.
            dict(path="B", addr3=bytes([0x01, 0x00, 0x5e, 0x12, 0x34, 0x56])),
            dict(addr1=bytes([0x01, 0x00, 0x5e, 0x7f, 0x0a, 0x0b])),
            dict(path="B", addr3=bytes([0x01, 0x00, 0x5f, 0x00, 0x00, 0x01])),     # neither: returns memcmp
            dict(path="B", addr1=bytes([0xff, 0xff, 0xff, 0xff, 0xff, 0xfe]),
                 addr3=ap_mac),                                                    # neither
            dict(path="B", addr3=bytes([0xff, 0xff, 0xff, 0xff, 0xff, 0xfe])),     # neither
            # Guide channel bookkeeping: [26] locked flag (sc_channel_timer_cb_local), [27]/[28]
            # last addr1/addr3 channel, [29] HT40 sync channel (TOUCH_Find_sync_ht40).
            dict(g26=1, g27=6),                                   # locked, channel unchanged
            dict(g26=0, g27=1),                                   # changed, not locked
            dict(g26=1, g27=5, g28=6),                            # changed while locked -> sync end
            dict(path="B", g28=3, g29=6),
            # SnifGlob+20 (KISS_Find_channel_end sets it to 1) and touch[23]
            # (TOUCH_Find_sync_ht20_end sets it to 1) are cleared on sync.
            dict(path="B", snif20=1, t23=1),
            # An AP that already heard addr3 (second-address) sync frames: a saved addr1
            # sync clears that history (+26..+33) but keeps its last sequence (+34).
            dict(rssi=0xc4, snif24=0, b_hist=(509, 510, 511, 512, 9)),
        ):
            yield _tfsh(**kw)

    if name == "TOUCH_Deal_with":
        pkt = arena + 0x3200
        touch = arena + 0x3400
        ap_head = arena + 0x3800
        ap1 = arena + 0x3900
        mcast = bytes([0x01, 0x00, 0x5e, 0x00, 0x00, 0x01])
        ap_mac = bytes([0x12, 0x34, 0x56, 0x78, 0x9a, 0xbc])
        # Early exits: low rssi, mode=0, HT40 state=0/2/3, HT20 state=0/2
        for (rssi, mode, st0, st4) in (
            (0xa0, 3, 1, 1),  # rssi = -96 < -84
            (0xd0, 0, 1, 1),  # mode != 2,3
            (0xd0, 3, 1, 0),  # HT40 state=0 -> TOUCH_Find_sync_ht40
            (0xd0, 3, 1, 2),  # HT40 state=2
            (0xd0, 3, 1, 3),  # HT40 state=3
            (0xd0, 2, 0, 1),  # HT20 state=0 -> TOUCH_Find_sync_ht20
            (0xd0, 2, 2, 1),  # HT20 state=2
        ):
            pbuf = bytearray(0x100)
            tbuf = bytearray(0x200)
            pbuf[0] = rssi
            pbuf[58:64] = ap_mac
            pbuf[52:58] = mcast
            tbuf[0:4] = pack("<I", st0)
            tbuf[4:8] = pack("<I", st4)
            tbuf[9:15] = ap_mac
            tbuf[15:21] = mcast
            yield case((pkt, mode), [
                *_w49_base(extra_lay=[(arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", touch))]),
                (pkt, bytes(pbuf)), (touch, bytes(tbuf)),
            ])
        # HT40 (mode=3, state=1) full decode: header (code[1]=0,1,2,3 + AP scan visible/hidden) and completion (XOR fail / pass / encrypted)
        for (code0, code1, t121, t111, t112, hdr_ready, ap_vis, all_ready, xor_ok, enc_en, prom_ret) in (
            (15, 0, 0, 1, 0, True, True, False, False, 0, 0),     # header complete, t[111]=1 copy
            (4, 1, 0, 0, 0, True, True, False, False, 0, 0),      # header complete, visible AP scan match + set_channel
            (0x33, 2, 0, 0, 0, True, False, False, False, 0, 0),  # header complete, hidden AP scan match
            (0x44, 3, 0, 0, 0, False, True, False, False, 0, 0),  # header partial (code[1]=3)
            (5, 0, 0, 0, 0, True, True, False, False, 0, 0),      # invalid total=5 < 10 -> reset
            (0x41, 9, 1, 0, 1, False, True, True, False, 0, 0),   # completion XOR mismatch -> reset COUNT<=1
            (0x41, 9, 1, 0, 1, False, True, True, True, 0, 0),    # completion XOR match, known SSID, unencrypted
            (0x41, 9, 1, 0, 0, False, True, True, True, 1, 1),    # completion XOR match, raw SSID, encrypted + prom fail
        ):
            pbuf = bytearray(0x100)
            tbuf = bytearray(0x200)
            ah = bytearray(0x80)
            ap = bytearray(0x80)
            pbuf[0] = 0xd0  # rssi = -48
            pbuf[4:8] = pack("<I", 0x08000000)
            # x=left(t+166 after shift = old t+170 -> wait: shift copies 162->158, 166->162, 170->166, 174->170, 178->174, 182->178, 186->182)
            # After shift: t[166]=old t[170]=x, t[170]=old t[174]=256+code1, t[174]=old t[178]=y
            x_val = (code0 >> 4) & 0x0f
            y_val = code0 & 0x0f
            crc_expected = (x_val & 240) | ((y_val >> 4) & 15)  # 0
            pbuf[44:48] = pack("<I", 104)  # rx-4=100, delta = 100 - 0 - 40 = 60
            tbuf[4:8] = pack("<I", 1)
            tbuf[114:116] = pack("<h", -48)
            tbuf[170:172] = pack("<H", x_val)
            tbuf[174:176] = pack("<H", 256 + code1)
            tbuf[178:180] = pack("<H", y_val)
            tbuf[111] = t111
            tbuf[112] = t112
            tbuf[121] = t121
            tbuf[45:47] = b"Hi"
            tbuf[78:80] = b"Hi"
            tbuf[412:418] = ap_mac
            tbuf[406:412] = ap_mac
            if hdr_ready:
                tbuf[119] = 4
                tbuf[120] = 15
                tbuf[42] = crc_expected
                tbuf[43] = crc_expected
                tbuf[122:126] = bytes([1, 1, 1, 1])
            if all_ready:
                tbuf[119] = 2  # pass=2
                tbuf[120] = 13  # total=13 -> ssid_len=2
                tbuf[41] = 11 if t112 else 13
                for idx_v in range(13):
                    tbuf[190 + 2 * idx_v] = 0x41
                    tbuf[191 + 2 * idx_v] = 1 if idx_v != 9 else 0
                # compute exact XOR for VALUE(t,4)
                xv = 0
                if t112:
                    for idx_v in range(11):
                        if idx_v != 4:
                            xv ^= 0x41
                    xv ^= ord("H") ^ ord("i")
                else:
                    for idx_v in range(13):
                        if idx_v != 4:
                            xv ^= 0x41
                tbuf[190 + 2 * 4] = xv if xor_ok else (xv ^ 0xff)
            ah[88:92] = pack("<I", ap1)
            ap[0:6] = ap_mac
            ap[84] = 6
            ap[46] = 1
            if ap_vis:
                ap[51:53] = b"Hi"
            yield case((pkt, 3), [
                *_w49_base(
                    ret_overrides={"esp_crc8": crc_expected, "esp_wifi_set_promiscuous": prom_ret},
                    extra_lay=[
                        (arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", touch)),
                        (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", ap_head)),
                        (arena + w49.LAYOUT["g_encrypt_enable"][1], pack("<I", enc_en)),
                    ],
                ),
                (pkt, bytes(pbuf)), (touch, bytes(tbuf)), (ap_head, bytes(ah)), (ap1, bytes(ap)),
            ])
        # HT20 (mode=2, state=1) decode: header + band-switch AP scan + completion
        for (code0, code1, t121, t23, nvs1480, band_ret, all_ready, xor_ok) in (
            (15, 0, 0, 0, 0, 1, False, False),   # header complete, t[23]=0, AP match
            (15, 0, 0, 1, 3, 1, False, False),   # header complete, t[23]=1, nvs=3 band switch
            (0x41, 9, 1, 0, 0, 1, True, False),  # HT20 completion XOR mismatch
            (0x41, 9, 1, 0, 0, 1, True, True),   # HT20 completion XOR match
        ):
            pbuf = bytearray(0x100)
            tbuf = bytearray(0x200)
            ah = bytearray(0x80)
            ap = bytearray(0x80)
            nvs_b = bytearray(0x600)
            nvs_b[1480:1484] = pack("<I", nvs1480)
            pbuf[0] = 0xd0
            pbuf[58:64] = ap_mac
            pbuf[52:58] = mcast
            pbuf[70:72] = pack("<H", 5 << 4)
            left_v = (code0 >> 4) & 0x0f
            delta_v = code0 & 0x0f
            pbuf[44:48] = pack("<I", delta_v + 40)
            tbuf[0:4] = pack("<I", 1)
            tbuf[9:15] = ap_mac
            tbuf[15:21] = mcast
            tbuf[23] = t23
            tbuf[34:36] = pack("<H", left_v)
            tbuf[36:38] = pack("<H", 256 + code1)
            tbuf[38:40] = pack("<H", 4)
            tbuf[121] = t121
            if not t121:
                tbuf[119] = 4
                tbuf[120] = 15
                tbuf[122:126] = bytes([1, 1, 1, 1])
            if all_ready:
                tbuf[119] = 2
                tbuf[120] = 13
                tbuf[40] = 13
                for idx_v in range(13):
                    tbuf[190 + 2 * idx_v] = 0x41
                    tbuf[191 + 2 * idx_v] = 1 if idx_v != 9 else 0
                xv = 0
                for idx_v in range(13):
                    if idx_v != 4:
                        xv ^= 0x41
                tbuf[190 + 2 * 4] = xv if xor_ok else (xv ^ 0xff)
            ah[88:92] = pack("<I", ap1)
            ap[0:6] = ap_mac if t23 == 0 else bytes([0x22] * 6)
            ap[51:53] = b"Hi"
            ap[84] = 6
            yield case((pkt, 2), [
                *_w49_base(
                    ret_overrides={"esp_crc8": 0, "chm_get_band_from_chan": band_ret},
                    extra_lay=[
                        (arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", touch)),
                        (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", ap_head)),
                    ],
                ),
                (nvs_obj, bytes(nvs_b)),
                (pkt, bytes(pbuf)), (touch, bytes(tbuf)), (ap_head, bytes(ah)), (ap1, bytes(ap)),
            ])

        # Filters ahead of the HT20 and HT40 decoders. HT20 frames reach this body from
        # sc_PackCallback with type 2 once ESP-Touch is locked (SnifGlob[25] != 0, state 0);
        # HT40 frames with type 3. code[1] is the middle length - 256, so the code[1] > 104
        # test after the (middle - 256) > 104 filter is one-way.
        def _t20(state=1, phone_ok=True, t15=None, dst=None, fc=0x08, t28=0, t30=0x1234,
                 qos=0x1234, rx_len=None, t8=0, seq=5, t38=4, left=0x0a, middle=256 + 5,
                 delta_lo=7, t121=0, t40=13, crc=None, snif24=1, t119=4, t120=15, t122=(0, 0, 0, 0)):
            pbuf = bytearray(0x100)
            tbuf = bytearray(0x200)
            pbuf[0] = 0xd0
            pbuf[48] = fc
            pbuf[52:58] = mcast if dst is None else dst
            pbuf[58:64] = ap_mac if phone_ok else bytes([0x12, 0x34, 0x56, 0x78, 0x9a, 0xbd])
            pbuf[70:72] = pack("<H", seq << 4)
            pbuf[72] = qos >> 8
            pbuf[73] = qos & 0xff
            delta = 0x100 | delta_lo
            pbuf[44:48] = pack("<I", 0x5000 | ((delta + t8 + 40) if rx_len is None else rx_len))
            tbuf[0:4] = pack("<I", state)
            tbuf[8] = t8
            tbuf[9:15] = ap_mac
            tbuf[15:21] = mcast if t15 is None else t15
            tbuf[28] = t28
            tbuf[30:32] = pack("<H", t30)
            tbuf[34:36] = pack("<H", left)
            tbuf[36:38] = pack("<H", middle)
            tbuf[38:40] = pack("<H", t38)
            tbuf[40] = t40
            tbuf[119] = t119
            tbuf[120] = t120
            tbuf[121] = t121
            tbuf[122:126] = bytes(t122)
            want = (left & 240) | ((delta >> 4) & 15)
            return case((pkt, 2), [
                *_w49_base(
                    snif24=snif24,
                    ret_overrides={"esp_crc8": want if crc is None else crc},
                    extra_lay=[(arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", touch))],
                ),
                (pkt, bytes(pbuf)), (touch, bytes(tbuf)),
            ])

        for kw in (
            dict(phone_ok=False),                                   # other phone
            dict(dst=bytes([0x02, 0x00, 0x5e, 0, 0, 1])),           # not multicast or broadcast
            dict(dst=b"\xff" * 6),                                 # broadcast destination
            dict(t15=bytes([0x24, 0x0a, 0xc4, 0, 0, 1]), dst=bytes([0x24, 0x0a, 0xc4, 9, 9, 9])),
            dict(t15=bytes([0x24, 0x0a, 0xc4, 0, 0, 1]), dst=bytes([0x24, 0x0a, 0xc5, 0, 0, 1])),
            dict(state=2),                                          # resync requested
            dict(state=3),                                          # done
            dict(fc=0x88, t28=1, qos=0x1235),                       # QoS control changed
            dict(fc=0x88, t28=1, qos=0x1234, snif24=0),             # QoS control kept
            dict(fc=0x88, t28=0, qos=0x4321),                       # QoS not tracked
            dict(fc=0x08, t28=1, qos=0x4321, t8=3),                 # not QoS
            dict(rx_len=40 + 361),                                  # delta 361
            dict(rx_len=40 + 360, delta_lo=0x68, middle=256 + 9),   # delta 360 accepted
            dict(seq=4),                                            # repeated sequence number
            dict(middle=0x100 | 7),                                 # middle equals delta
            dict(middle=255),                                       # middle below 256
            dict(middle=256 + 105),                                 # middle above 360
            dict(middle=256 + 104, crc=0),                          # largest middle, CRC mismatch
            dict(t121=1, middle=256 + 14, t40=13),                  # beyond the known total
            dict(t121=1, middle=256 + 13, t40=13, crc=0x55),        # at the total, CRC mismatch
            dict(middle=256 + 0, t122=(0, 1, 1, 1)),                # code 0 completes the header
            dict(middle=256 + 1, t122=(1, 0, 1, 1)),                # code 1 (password length)
            dict(middle=256 + 2, snif24=0),                         # code 2, quiet
            dict(middle=256 + 3, t122=(1, 1, 1, 0), t119=4, t120=12),   # code 3 completes, short total
            dict(middle=256 + 8),                                   # last numeric code
            dict(middle=256 + 9),                                   # first character code
        ):
            yield _t20(**kw)

        def _t40(state=1, rx=104, t116=0, t121=0, t41=0, rssi=0xd0, t114=-48, t418=0,
                 t186=0, t170=0x100, flag=0x08000000):
            pbuf = bytearray(0x100)
            tbuf = bytearray(0x200)
            pbuf[0] = rssi
            pbuf[4:8] = pack("<I", flag)
            pbuf[44:48] = pack("<I", rx)
            tbuf[4:8] = pack("<I", state)
            tbuf[41] = t41
            tbuf[114:116] = pack("<h", t114)
            tbuf[116:118] = pack("<H", t116)
            tbuf[121] = t121
            tbuf[186:188] = pack("<H", t186)
            tbuf[174:176] = pack("<H", t170)
            tbuf[418] = t418
            return case((pkt, 3), [
                *_w49_base(extra_lay=[(arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", touch))]),
                (pkt, bytes(pbuf)), (touch, bytes(tbuf)),
            ])

        for kw in (
            dict(rx=40 + 361 + 4),                                  # delta 361 after the FCS trim
            dict(rx=40 + 361, flag=0),                              # no FCS flag: delta 361
            dict(rx=40 + 300 + 4, t121=1, t41=43),                  # beyond the known total
            dict(rx=40 + 299 + 4, t121=1, t41=43),                  # at the known total
            dict(rssi=0xb0, t114=-48),                              # 32 dB weaker
            dict(rssi=0xb0, t114=-48, t418=1),                      # channel reset: no RSSI window
            dict(rssi=0xc1, t114=-48),                              # 15 dB weaker: inside the window
            dict(t186=60),                                          # repeated length
            dict(t170=0xff),                                        # shifted slot 170 not a code
        ):
            yield _t40(**kw)

        # Whole ESP-Touch v1 exchanges (sc-touch). Each scenario starts from the glob a
        # real sync leaves (TOUCH_Find_sync_ht20 / _ht20_end / _ht40), feeds the frame
        # sequence a phone produces for one SSID, password, BSSID and IP (see _et_codes),
        # and yields the frames where the decoder does something new as cases: the
        # pre-state of each is _TouchModel's state after every earlier frame, which
        # evidence/sc-touch/chain_check.py proves equal to retail's own state
        # carried frame to frame. esp_crc8 returns the ROM CRC-8 (modelled for every target).
        # Values are the retail .data ones: ET_Multicast_bssid 01:00:5e:13:13:13,
        # g_sync_min 512, g_sync_len_min 574, g_pwd_max_len 64; the band mode
        # (g_wifi_nvs+1480) is 1 (2.4 GHz only, the only band the C3 has) and
        # chm_get_band_from_chan returns 1 (2.4 GHz) for the C3's channels.
        et_mcast = bytes([0x01, 0x00, 0x5e, 0x13, 0x13, 0x13])
        et_bcast = b"\xff" * 6
        aps_at = [arena + 0x3900 + 0x80 * i for i in range(5)]

        def _et_ap(bssid, ssid, channel, second=0):
            node = bytearray(0x80)
            node[0:6] = bssid
            node[46] = second
            node[51:51 + len(ssid)] = ssid
            node[84] = channel
            return node

        def _et_glob(**fields):
            g = bytearray(0x1a4)
            g[118] = 0xff
            for off, val in fields.items():
                off = int(off[1:])
                if isinstance(val, (bytes, bytearray)):
                    g[off:off + len(val)] = val
                elif off in (0, 4):
                    g[off:off + 4] = pack("<I", val)
                elif off in (30, 114, 116):
                    g[off:off + 2] = pack("<H", val & 0xffff)
                else:
                    g[off] = val
            return g

        def _et_case(mode, frame, glob, aps, snif24=1, enc=0, prom=0):
            pbuf = bytearray(0x100)
            pbuf[0] = frame["rssi"] & 0xff
            pbuf[4:8] = pack("<I", frame.get("flags", 0))
            pbuf[44:48] = pack("<I", frame["len"])
            if mode == 2:
                pbuf[48] = frame["fc"]
                pbuf[49] = frame["ds"]
                pbuf[52:58], pbuf[58:64], pbuf[64:70] = frame["a1"], frame["a2"], frame["a3"]
                pbuf[70:72] = pack("<H", (frame["seq"] & 0xfff) << 4)
                if frame["fc"] == 0x88:
                    pbuf[72:74] = frame.get("qos", b"\0\0")
                    pbuf[74:82] = bytes([0xaa, 0xaa, 0x03, 0, 0, 0, 0x08, 0x00])
                else:
                    pbuf[72:80] = bytes([0xaa, 0xaa, 0x03, 0, 0, 0, 0x08, 0x00])
            nodes = bytearray(0x80 * len(aps_at))
            for i, ap in enumerate(aps):
                nodes[0x80 * i:0x80 * (i + 1)] = ap
                nodes[0x80 * i + 88:0x80 * i + 92] = pack("<I", aps_at[i + 1] if i + 1 < len(aps) else 0)
            head = bytearray(0x80)
            head[88:92] = pack("<I", aps_at[0] if aps else 0)
            nv = bytearray(0x600)
            nv[1480:1484] = pack("<I", 1)
            snif = bytes([0, 6] + [0] * 22 + [snif24, 1] + [0] * 6)
            return case((pkt, mode), [
                *_w49_base(
                    snif24=snif24,
                    ret_overrides={"esp_crc8": w49.CRC8_MODEL, "chm_get_band_from_chan": 1,
                                   "esp_wifi_set_promiscuous": prom},
                    extra_lay=[
                        (arena + w49.LAYOUT["SnifGlob"][1], snif),
                        (arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", touch)),
                        (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", ap_head)),
                        (arena + w49.LAYOUT["ET_Multicast_bssid"][1], et_mcast),
                        (arena + w49.LAYOUT["g_sync_min"][1], pack("<I", 512)),
                        (arena + w49.LAYOUT["g_sync_len_min"][1], pack("<I", 574)),
                        (arena + w49.LAYOUT["g_encrypt_enable"][1], pack("<I", enc)),
                    ],
                ),
                (nvs_obj, bytes(nv)),
                (pkt, bytes(pbuf)), (touch, bytes(glob)), (ap_head, bytes(head)),
                (aps_at[0], bytes(nodes)),
            ])

        def _et_frames20(lengths, head, a1, a2, a3, ds, fc=0x08, seq=1000, rssi=-52, qos=b"\0\0"):
            out = []
            for i, value in enumerate(lengths):
                out.append(dict(rssi=rssi, len=head + 40 + value, fc=fc, ds=ds,
                                a1=a1, a2=a2, a3=a3, seq=seq + i, qos=qos, value=value))
            return out

        def _et_frames40(lengths, head, rssi=-50, ampdu=True):
            # HT40 (MISC) frames are A-MPDU subframes: aggregation (rx_ctrl bit 59) set,
            # sig_len counts the FCS, which TOUCH_Deal_with trims (0x34..0x56). Without
            # aggregation (ampdu=False: MCS 7, 40 MHz, rx_ctrl word 1 = 0x87) no trim.
            fcs, flags = (4, 0x08000080) if ampdu else (0, 0x87)
            return [dict(rssi=rssi + (i % 3) - 1, len=head + fcs + 40 + value,
                         flags=flags, value=value) for i, value in enumerate(lengths)]

        def _et_run(mode, frames, glob, aps, pick, **kw):
            m = _TouchModel(glob, aps)
            _ET_SCENARIO[0] += 1
            seen = set()
            for i, frame in enumerate(frames):
                pre = bytes(m.t)
                m.done = None
                m.tags = set()
                if "rel" in frame:
                    # a frame whose RSSI sits at a set distance from the decoder's average
                    frame = dict(frame, rssi=m.s16(114) + frame["rel"])
                if mode == 2:
                    m.ht20((frame["len"] & 0xfff) - m.t[8] - 40, frame["seq"] & 0xfff, frame["rssi"])
                else:
                    m.ht40(frame["rssi"], frame["len"] - (4 if frame.get("flags", 0) & 0x08000000 else 0))
                post = bytes(m.t)
                if _ET_TRACE is not None:
                    # chain_check.py: every frame, with the model's state around it
                    _ET_TRACE.append((_ET_SCENARIO[0], i, pre, post, touch - arena, pkt - arena))
                    yield _et_case(mode, frame, pre, aps, **kw)
                elif pick(i, frame, pre, post, m) or (pick is not _pick_header and m.tags - seen):
                    yield _et_case(mode, frame, pre, aps, **kw)
                seen |= m.tags
                if m.done == "ok":
                    return

        def _pick_header(i, frame, pre, post, m):
            # variant scenarios: only the frame that completes (or rejects) the header
            return pre[121] != post[121] or "header-rejected" in m.tags

        def _pick_default(i, frame, pre, post, m):
            # header completion, header fields, first and repeated stores, conflicts,
            # resets, the completion frame, and the last numeric and first character code
            # (indices 8 and 9: the logs switch from %d to %c)
            if pre[121] != post[121] or pre[122:126] != post[122:126] or m.done or m.code in (8, 9):
                return True
            for idx in range(105):
                c0, c1 = pre[191 + 2 * idx], post[191 + 2 * idx]
                if c0 != c1 and (c1 == 2 or c1 < c0 or (c0 == 0 and idx in (5, 9, 13))):
                    return True
            return False

        ap_bssid = bytes([0x24, 0x0a, 0xc4, 0x5d, 0x81, 0x30])
        phone = bytes([0x6c, 0x5c, 0x14, 0x22, 0x7a, 0x01])
        home = _et_ap(ap_bssid, b"HomeNet", 6)
        other = _et_ap(bytes([0xc8, 0x3a, 0x35, 0x10, 0x20, 0x30]), b"Cafe-5G", 11)
        ip = bytes([192, 168, 1, 23])

        # 1. HT20, phone -> AP (ToDS) frames, sync on the BSSID in addr1 (TOUCH_Find_sync_ht20
        #    not-first-address path: glob+9 = phone, +15 = BSSID, +23 = 0): the scan finds the
        #    SSID, so the decoder waits only for the password and completes without the SSID codes.
        codes = _et_codes(b"HomeNet", b"pa55w0rd", ap_bssid, ip)
        g = _et_glob(t0=1, t8=82, t9=phone, t15=ap_bssid, t24=6, t25=0, t28=1, t30=0)
        fr = _et_frames20(_et_lengths(codes), 82, ap_bssid, phone, et_bcast, ds=1, fc=0x88)
        cafe = _et_ap(bytes([0xc8, 0x3a, 0x35, 0x10, 0x20, 0x31]), b"Cafe", 1)
        twin_bssid = bytes([0x24, 0x0a, 0xc4, 0x5d, 0x81, 0x31])
        twin = _et_ap(twin_bssid, b"HomeNet", 1)
        yield from _et_run(2, fr, g, [cafe, other, twin, home], _pick_default)
        # 1l. The phone's AP has a locally administered BSSID (02:..., a phone hotspot
        #     or mesh node), which is not a group address.
        la = bytes([0x02, 0x0f, 0xb5, 0x44, 0x10, 0x01])
        fr = _et_frames20(_et_lengths(_et_codes(b"HomeNet", b"pa55w0rd", la, ip)), 82, la, phone,
                          et_bcast, ds=1, fc=0x88)
        g = _et_glob(t0=1, t8=82, t9=phone, t15=la, t24=6, t28=1, t30=0)
        yield from _et_run(2, fr, g, [_et_ap(la, b"HomeNet", 6)], _pick_header)
        g = _et_glob(t0=1, t8=82, t9=phone, t15=ap_bssid, t24=6, t25=0, t28=1, t30=0)
        # 1q. Quiet logs, and the phone's round already under way when the board locked:
        #     the SSID and BSSID CRC codes (2, 3) arrive before the lengths (0, 1).
        rot = codes[2:] + codes[:2]
        fr = _et_frames20(_et_lengths(rot) * 2, 82, ap_bssid, phone, et_bcast, ds=1, fc=0x88)
        yield from _et_run(2, fr, g, [home], lambda *a: False, snif24=0)
        # 2. HT20, AP -> broadcast (FromDS) relays, direct sync (glob+9 = BSSID, +15 =
        #    ff:ff:ff:ff:ff:ff, +23 = 0): the scan cannot match, SSID comes from the data;
        #    two rounds, so codes are seen twice; quiet logs.
        codes = _et_codes(b"Example", b"", ap_bssid, ip)
        g = _et_glob(t0=1, t8=64, t9=ap_bssid, t15=et_bcast, t24=1)
        fr = _et_frames20(_et_lengths(codes) * 2, 64, et_bcast, ap_bssid, phone, ds=2, seq=40)
        yield from _et_run(2, fr, g, [_et_ap(ap_bssid, b"Example", 1)], _pick_default, snif24=0)
        # 3. HT20 after TOUCH_Find_sync_ht20_end (glob+23 = 1, +9 = strongest BSSID, +15 =
        #    ET_Multicast_bssid): two APs of one ESS share the SSID and the phone is
        #    associated to the other one, so its BSSID CRC matches that AP, which is counted
        #    and skipped; the locked AP's CRC does not match, and band mode 1 takes it by
        #    MAC. Multicast DA.
        codes = _et_codes(b"HomeNet", b"12345678", twin_bssid, ip)
        g = _et_glob(t0=1, t8=80, t9=ap_bssid, t15=et_mcast, t23=1, t24=6)
        mc = bytes([0x01, 0x00, 0x5e, 0x07, 0x01, 0x17])
        fr = _et_frames20(_et_lengths(codes), 80, mc, ap_bssid, phone, ds=2, seq=4000)
        yield from _et_run(2, fr, g, [twin, home], _pick_default, enc=1)
        # 4. Same, the phone associated to the locked AP: its BSSID CRC matches; quiet logs.
        codes = _et_codes(b"HomeNet", b"12345678", ap_bssid, ip)
        g = _et_glob(t0=1, t8=80, t9=ap_bssid, t15=et_mcast, t23=1, t24=6)
        fr = _et_frames20(_et_lengths(codes), 80, mc, ap_bssid, phone, ds=2, seq=100)
        yield from _et_run(2, fr, g, [twin, home], _pick_default, prom=1, snif24=0)
        # 5. HT40 only (glob+24 = 0, +26 = sniffed channel 3, +27 = 0): the SSID is visible
        #    and unique on channel 6, so the decoder retunes (glob+418) and completes.
        codes = _et_codes(b"HomeNet", b"pa55w0rd", ap_bssid, ip)
        g = _et_glob(t4=1, t114=-50, t116=78, t26=3)
        fr = _et_frames40(_et_lengths(codes), 78)
        twin40 = _et_ap(bytes([0x24, 0x0a, 0xc4, 0x5d, 0x81, 0x32]), b"HomeNet", 1)
        yield from _et_run(3, fr, g, [cafe, other, twin40, home], _pick_default)
        # 5h. Already on the AP's channel; another node of the ESS with a colliding BSSID
        #     CRC hides its SSID on channel 11; the visible match wins.
        hidden_mesh = _et_ap(bytes([0x24, 0x0a, 0xc4, 0x5d, 0x00, 0xe2]), b"", 11)
        yield from _et_run(3, fr, _et_glob(t4=1, t114=-50, t116=78, t26=6), [home, hidden_mesh], _pick_header)
        # 5n. Frames received without aggregation (no FCS trim).
        yield from _et_run(3, _et_frames40(_et_lengths(codes), 78, ampdu=False),
                           _et_glob(t4=1, t114=-50, t116=78, t26=6), [home], _pick_header)
        # 5q. Quiet retune, the round already under way (codes 2 and 3 first).
        fr = _et_frames40(_et_lengths(codes[2:] + codes[:2]) * 2, 78)
        yield from _et_run(3, fr, g, [home], lambda *a: False, snif24=0)
        fr = _et_frames40(_et_lengths(codes), 78)
        # 5b. HT40 synced first on channel 3, then HT20 locked the AP on channel 6
        #     (glob+24 = 6, +111 = 0 from a broadcast DA): no retune from HT40.
        g = _et_glob(t0=1, t4=1, t8=64, t9=ap_bssid, t15=et_bcast, t24=6, t114=-50, t116=78, t26=3)
        yield from _et_run(3, fr, g, [home], _pick_header)
        # 6. HT40, hidden SSID: only the BSSID CRC matches an empty-SSID node; the SSID is
        #    decoded from the data. Encrypted event.
        hidden = _et_ap(ap_bssid, b"", 6, 1)
        codes = _et_codes(b"Secret Lab", b"correct horse", ap_bssid, ip)
        g = _et_glob(t4=1, t114=-60, t116=78, t26=6)
        fr = _et_frames40(_et_lengths(codes) * 3, 78, rssi=-60)
        hidden2 = _et_ap(bytes([0x24, 0x0a, 0xc4, 0x5d, 0x81, 0x33]), b"", 11)
        yield from _et_run(3, fr, g, [other, hidden2, hidden], _pick_default, enc=1)
        # 6q. Quiet retune; 6s. already on the AP's channel and width; 6h. HT20 locked.
        yield from _et_run(3, fr, g, [hidden], _pick_header, snif24=0)
        yield from _et_run(3, fr, g, [_et_ap(ap_bssid, b"", 6, 0)], _pick_header)
        g = _et_glob(t0=1, t4=1, t8=64, t9=ap_bssid, t15=et_bcast, t24=6, t114=-60, t116=78, t26=3)
        yield from _et_run(3, fr, g, [hidden], _pick_header)
        # 7. HT40 after HT20 found the SSID (glob+111 = 1, SSID and BSSID copied over).
        codes = _et_codes(b"HomeNet", b"pa55w0rd", ap_bssid, ip)
        g = _et_glob(t0=1, t4=1, t8=82, t9=phone, t15=ap_bssid, t24=6, t26=6, t114=-50, t116=78,
                     t111=1, t45=b"HomeNet", t406=ap_bssid)
        fr = _et_frames40(_et_lengths(codes), 78)
        yield from _et_run(3, fr, g, [home], _pick_default, snif24=0)
        # 8. HT40, two APs of one ESS (same SSID) whose BSSIDs have the same CRC-8
        #    (02:00:00:00:00:02 and 02:00:00:00:00:03 both give 0xde): no unique match, so
        #    the SSID is decoded from the data.
        codes = _et_codes(b"HomeNet", b"pa55w0rd", ap_bssid, ip)
        g = _et_glob(t4=1, t114=-50, t116=78, t26=6)
        fr = _et_frames40(_et_lengths(codes) * 3, 78)
        mesh = _et_ap(bytes([0x24, 0x0a, 0xc4, 0x5d, 0x00, 0xe2]), b"HomeNet", 6)
        assert _et_crc8(mesh[0:6]) == _et_crc8(ap_bssid)
        yield from _et_run(3, fr, g, [home, mesh], _pick_default)
        # 8l. Frames lost on the air (every 13th, and every 29th from the 5th), and two
        #     frames of another station far weaker than the phone: the decoder's
        #     three-left by three-right window search pairs around the gaps. Cases at
        #     the first frame of each new window outcome.
        fr = _et_frames40(_et_lengths(codes) * 5, 78)
        lossy = [f for i, f in enumerate(fr) if i % 13 != 6 and i % 29 != 5]
        lossy[20:20] = [dict(lossy[20], rssi=-82, len=lossy[20]["len"] + 7)] * 2
        yield from _et_run(3, lossy, g, [home, mesh], lambda *a: False)
        # 9. The phone app was restarted with a corrected password of the same length
        #    while the board kept sniffing. The board caught the old password codes twice
        #    (other frames of that session lost), so the new session's differing code
        #    only decrements their count and the first completion fails the XOR check
        #    (fresh header and data codes reset); the next round completes. A shorter
        #    first attempt also exercises a conflict on a count of one.
        old = _et_codes(b"Example", b"passw0rd", ap_bssid, ip)
        new = _et_codes(b"Example", b"password", ap_bssid, ip)
        g = _et_glob(t0=1, t8=64, t9=ap_bssid, t15=et_bcast, t24=1)
        stale = [c for c in old if 9 <= c[0] < 17]
        lens = _et_lengths(stale * 2 + old[:6]) + _et_lengths(new) * 3
        fr = _et_frames20(lens, 64, et_bcast, ap_bssid, phone, ds=2, seq=2000)

        def _pick_xor(i, frame, pre, post, m):
            return _pick_default(i, frame, pre, post, m) or post[44] != pre[44]
        yield from _et_run(2, fr, g, [], _pick_xor)
        # 10. The same restart seen on HT40 with the SSID visible to the scan: the failed
        #     XOR check also drops the once-seen header codes and the scanned SSID copy.
        g = _et_glob(t4=1, t114=-50, t116=78, t26=6)
        fr = _et_frames40(_et_lengths(stale * 2) + _et_lengths(_et_codes(b"Example", b"password", ap_bssid, ip)) * 3, 78)
        yield from _et_run(3, fr, g, [_et_ap(ap_bssid, b"Example", 6)], _pick_xor, snif24=0)
        # 11. HT40 with the header also seen in the first attempt (counts of two survive
        #     the failed XOR check) and an index-4 conflict on a count of one.
        fr = _et_frames40(_et_lengths(stale * 2 + old[:6]) + _et_lengths(new) * 3, 78)
        yield from _et_run(3, fr, g, [_et_ap(ap_bssid, b"Example", 6)], _pick_xor)
        # 12. Scenario 9 with quiet logs, without the old header codes, and with the
        #     new round's index-10 frames lost the first time: the XOR check then fails
        #     in the second round, with the header seen twice, so the header stays.
        lens = (_et_lengths(stale * 2) + _et_lengths([c for c in new if c[0] != 10])
                + _et_lengths(new) * 2)
        fr = _et_frames20(lens, 64, et_bcast, ap_bssid, phone, ds=2, seq=2000)
        yield from _et_run(2, fr, _et_glob(t0=1, t8=64, t9=ap_bssid, t15=et_bcast, t24=1), [],
                           lambda i, frame, pre, post, m: m.done is not None, snif24=0)
        # 13. The phone app restarted for a different network while the board decoded:
        #     the header first mixes the old total (9 + 21 + 32 = 62) with the new
        #     password length (0), then the new total (16) with the old password length
        #     (21). Retail rejects both (an SSID of 53 and of -14 bytes) and then
        #     decodes the new network from its next rounds.
        first = _et_codes(b"Examples Extender 2.4GHz Network", b"a much longer passphr", ap_bssid, ip)
        second = _et_codes(b"Example", b"", ap_bssid, ip)
        #     Two more mixtures from a third and fourth attempt: total 16 with password
        #     length 7 (SSID of 0 bytes) and total 62 with password length 20 (SSID 33).
        third = _et_codes(b"Example", b"letmein", ap_bssid, ip)
        fourth = _et_codes(b"HomeNet", b"twenty-char-password", ap_bssid, ip)
        seq13 = (first[:1] + fourth[1:2] + second[2:4] + second[:1] + third[1:2] + second[2:4]
                 + first[:1] + second[1:4] + second[:1] + first[1:2] + second[2:4] + second * 2)
        fr = _et_frames20(_et_lengths(seq13), 64, et_bcast, ap_bssid, phone, ds=2, seq=300)
        g = _et_glob(t0=1, t8=64, t9=ap_bssid, t15=et_bcast, t24=1)
        yield from _et_run(2, fr, g, [], _pick_header)
        fr = _et_frames40(_et_lengths(seq13), 78)
        yield from _et_run(3, fr, _et_glob(t4=1, t114=-50, t116=78, t26=6), [], _pick_header)
        # 14. Longest credentials the decoder accepts: a 32-byte SSID (with a UTF-8 emoji,
        #     whose 0xf0 lead byte at index 75 gives a left length of 255) and a 64-byte
        #     hex PSK, total 105; the BSSID codes then carry indices 105..110, whose middle
        #     lengths exceed 360 and are dropped. Index 104 (middle 360) is the last code.
        ssid14 = b"My" + "\U0001f3e0".encode() + b" Test Network Examples 24G"
        pwd14 = b"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
        assert len(ssid14) == 32 and len(pwd14) == 64
        assert _et_crc8([0xf0, 75]) >> 4 == 15
        #     The AP's OUI starts with 00 (BSSID 02:00:00:00:00:04).
        b00 = bytes([0x00, 0x1d, 0x7e, 0x4a, 0x20, 0x11])
        codes = _et_codes(ssid14, pwd14, b00, ip)
        big = _et_ap(b00, ssid14, 6)
        g = _et_glob(t0=1, t8=82, t9=phone, t15=b00, t24=6, t28=1, t30=0)
        fr = _et_frames20(_et_lengths(codes) * 2, 82, b00, phone, et_bcast, ds=1, fc=0x88)
        yield from _et_run(2, fr, g, [big], _pick_default)
        g = _et_glob(t0=1, t8=64, t9=ap_bssid, t15=et_bcast, t24=1)
        fr = _et_frames20(_et_lengths(codes) * 2, 64, et_bcast, ap_bssid, phone, ds=2, seq=900)
        yield from _et_run(2, fr, g, [], _pick_default, snif24=0)
        fr = _et_frames40(_et_lengths(codes) * 3, 78)
        yield from _et_run(3, fr, _et_glob(t4=1, t114=-50, t116=78, t26=6), [], _pick_default)
        yield from _et_run(3, fr, _et_glob(t4=1, t114=-50, t116=78, t26=6), [big], _pick_header)
        # 15. Shortest: a one-byte SSID and an open network (total 10); the scan holds it
        #     on HT40.
        codes = _et_codes(b"A", b"", ap_bssid, ip)
        tiny = _et_ap(ap_bssid, b"A", 6)
        fr = _et_frames40(_et_lengths(codes) * 3, 78)
        yield from _et_run(3, fr, _et_glob(t4=1, t114=-50, t116=78, t26=6), [tiny], _pick_default)
        g = _et_glob(t0=1, t8=64, t9=ap_bssid, t15=et_bcast, t24=1)
        fr = _et_frames20(_et_lengths(codes) * 2, 64, et_bcast, ap_bssid, phone, ds=2, seq=77)
        yield from _et_run(2, fr, g, [], _pick_default)
        # 15b. A one-byte SSID "B" on another ESS node whose BSSID CRC collides: neither
        #      a visible nor a hidden match.
        fr = _et_frames40(_et_lengths(codes) * 3, 78)
        yield from _et_run(3, fr, _et_glob(t4=1, t114=-50, t116=78, t26=6),
                           [_et_ap(bytes([0x24, 0x0a, 0xc4, 0x5d, 0x00, 0xe2]), b"B", 11)], _pick_header)
        # 16. The phone at the edge of range and moving: HT20 frames at -84 dBm are taken
        #     and at -85 dropped; HT40 frames 15 dB from the decoder's running average are
        #     taken and 16 dB dropped (either side). The round starts at the password
        #     length, so code 0 completes the header last.
        codes = _et_codes(b"HomeNet", b"pa55w0rd", ap_bssid, ip)
        rot = codes[1:] + codes[:1]
        g = _et_glob(t0=1, t8=64, t9=ap_bssid, t15=et_bcast, t24=1)
        fr = _et_frames20(_et_lengths(rot) * 2, 64, et_bcast, ap_bssid, phone, ds=2, seq=600)
        for i in range(0, len(fr), 5):
            fr[i] = dict(fr[i], rssi=-84 if i % 10 else -85)
        yield from _et_run(2, fr, g, [], lambda i, frame, pre, post, m: frame["rssi"] < -83 and i < 40)
        fr = _et_frames40(_et_lengths(rot) * 3, 78)
        for i in range(0, len(fr), 4):
            fr[i] = dict(fr[i], rel=(15, -15, 16, -16)[(i // 4) % 4])
        yield from _et_run(3, fr, _et_glob(t4=1, t114=-50, t116=78, t26=6), [home],
                           lambda i, frame, pre, post, m: "rel" in frame and i < 48)
        # 17. ESP-Touch multicast mode: the phone addresses each datum to its own
        #     234.x.y.z group, so the DA varies (01:00:5e:xx:yy:zz) and the sync recorded
        #     the first group seen, not ET_Multicast_bssid.
        g = _et_glob(t0=1, t8=64, t9=ap_bssid, t15=bytes([1, 0, 0x5e, 0x28, 1, 9]), t24=1)
        fr = _et_frames20(_et_lengths(codes), 64, et_bcast, ap_bssid, phone, ds=2, seq=50)
        for i, f in enumerate(fr):
            f["a1"] = bytes([1, 0, 0x5e, 0x28 + i % 3, i & 0x7f, f["value"] & 0xff])
        yield from _et_run(2, fr, g, [], lambda i, frame, pre, post, m: i % 9 == 4)
        # 19. A phone restart after it roamed to the twin AP: the BSSID CRC (index 3)
        #     and XOR (4) change. The board had the first attempt's header, IP and
        #     password; the new round starts at index 4, so both codes conflict on a
        #     count of one, and the next index 4 arrives while index 3 is still empty.
        roamed = _et_codes(b"Example", b"password", twin_bssid, ip)
        part = [c for c in roamed if c[0] < 17]
        fresh = new[4:] + new[:4]
        g = _et_glob(t0=1, t8=64, t9=ap_bssid, t15=et_bcast, t24=1)
        fr = _et_frames20(_et_lengths(part + fresh * 2), 64, et_bcast, ap_bssid, phone, ds=2, seq=3000)
        yield from _et_run(2, fr, g, [], _pick_default)
        # 20. HT40, SSID "My_OK_": the 'O' at index 20 and '_' at index 22 give right
        #     lengths of 255 (CRC low nibble 15, data low nibble 15).
        assert all(_et_crc8([c, i]) & 15 == 15 for c, i in ((ord("O"), 20), (ord("_"), 22)))
        fr = _et_frames40(_et_lengths(_et_codes(b"My_OK_", b"password", ap_bssid, ip)) * 2, 78)
        yield from _et_run(3, fr, _et_glob(t4=1, t114=-50, t116=78, t26=6), [], lambda *a: False)
        # 18. The phone restart of scenario 9 seen on HT40 after HT20 handed over the
        #     scanned SSID (glob+111 = 1): the failed XOR check clears the HT40 SSID copy.
        g = _et_glob(t0=1, t4=1, t8=82, t9=phone, t15=ap_bssid, t24=6, t26=6, t114=-50, t116=78,
                     t111=1, t45=b"Example", t406=ap_bssid)
        fr = _et_frames40(_et_lengths(stale * 2) + _et_lengths(new) * 3, 78)
        yield from _et_run(3, fr, g, [], _pick_xor)

    if name == "TOUCH_Find_sync_ht40":
        pkt = arena + 0x3200
        guide = arena + 0x3300
        touch = arena + 0x3400
        # 1. channel change + length out of range (< min and > 640)
        for (ch, gch, plen) in ((6, 1, 50), (6, 6, 700), (6, 6, 500)):
            pbuf = bytearray(0x80)
            pbuf[0] = 0xd0  # rssi = -48
            pbuf[44:48] = pack("<I", plen)
            gbuf = bytearray(0x80)
            gbuf[28] = gch
            if plen == 500:
                gbuf[32:34] = pack("<H", 500)  # duplicate length -> early return
            yield case((pkt,), [
                *_w49_base(extra_lay=[
                    (arena + w49.LAYOUT["pETGuideGlob"][1], pack("<I", guide)),
                    (arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", touch)),
                ]),
                (pkt, bytes(pbuf)), (guide, bytes(gbuf)), (touch, bytes(0x100)),
            ])
        # 2. 3-match pattern fail, RSSI diff > 40, count=1, count=2 mismatch,
        #    count=2 match (encrypted <= 573 & unencrypted > 573, primary!=0 & primary==0, snif24=1 & 0)
        for (plen, prssi, ent_lens, ent_rssis, g84, g86, g29, g30, t24, t25, snif24) in (
            # sum/prod pattern fail (deltas 1,2,2 -> sum=5, prod=4) -> shifts buffer
            (503, -40, (502, 501, 501), (-40, -40, -40), 0, 0, 6, 6, 0, 0, 1),
            # RSSI diff > 40 on j=1
            (503, -40, (502, 501, 500), (-40, -90, -40), 0, 0, 6, 6, 0, 0, 1),
            # count=0 -> count=1 (early return after clearing)
            (503, -40, (502, 501, 500), (-42, -41, -39), 0, 0, 6, 6, 0, 0, 1),
            # count=1 -> count=2, guide[86]!=guide[88] && guide[29]!=guide[30] -> reset count=0
            (503, -40, (502, 501, 500), (-42, -41, -39), 1, 99, 1, 6, 0, 0, 1),
            # count=1 -> count=2 MATCH: plen=503 (<=573 encrypted), t24!=0, snif24=1
            (503, -40, (502, 501, 500), (-42, -41, -39), 1, 0, 6, 6, 11, 1, 1),
            # count=1 -> count=2 MATCH: plen=600 (>573 unencrypted), t24==0, snif24=0, neg deltas
            (600, -45, (601, 602, 603), (-45, -44, -46), 1, 100, 6, 6, 0, 0, 0),
        ):
            pbuf = bytearray(0x80)
            pbuf[0] = prssi & 0xff
            pbuf[44:48] = pack("<I", plen)
            gbuf = bytearray(0x80)
            gbuf[28] = 6
            gbuf[29] = g29
            gbuf[30] = g30
            gbuf[84:86] = pack("<H", g84)
            gbuf[86:88] = pack("<H", g86)
            gbuf[90] = (-40) & 0xff
            gbuf[91] = (-42) & 0xff
            for idx_e, (el, er) in enumerate(zip(ent_lens, ent_rssis)):
                gbuf[32 + 4 * idx_e:34 + 4 * idx_e] = pack("<H", el)
                gbuf[34 + 4 * idx_e:36 + 4 * idx_e] = pack("<h", er)
            tbuf = bytearray(0x100)
            tbuf[24] = t24
            tbuf[25] = t25
            yield case((pkt,), [
                *_w49_base(snif24=snif24, extra_lay=[
                    (arena + w49.LAYOUT["pETGuideGlob"][1], pack("<I", guide)),
                    (arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", touch)),
                    (arena + w49.LAYOUT["g_ET_TimeOut"][1], pack("<I", 15)),
                ]),
                (pkt, bytes(pbuf)), (guide, bytes(gbuf)), (touch, bytes(tbuf)),
            ])
            # Audit A-1222: the same case with a (g_sync_len_min, g_sync_min) pair a writer stores together
            # (the .data initial values 574/512, or esp_smartconfig_internal_set_encrypt's 474/412; the base
            # above has 100/500, which no writer stores and the screen labels). The packet length must be
            # at least the new minimum: 474/412 for lengths up to 573, 574/512 above. With a stored count
            # (guide+84 = 1) the stored entry guide+86 keeps its offset from the length minus g_sync_min.
            len_min, sync_min = (474, 412) if plen <= 573 else (574, 512)
            if plen >= len_min:
                g2 = bytearray(gbuf)
                if g84 == 1:
                    g2[86:88] = pack("<H", (g86 + 500 - sync_min) & 0xffff)
                yield case((pkt,), [
                    *_w49_base(snif24=snif24, extra_lay=[
                        (arena + w49.LAYOUT["pETGuideGlob"][1], pack("<I", guide)),
                        (arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", touch)),
                        (arena + w49.LAYOUT["g_ET_TimeOut"][1], pack("<I", 15)),
                        (arena + w49.LAYOUT["g_sync_len_min"][1], pack("<I", len_min)),
                        (arena + w49.LAYOUT["g_sync_min"][1], pack("<I", sync_min)),
                    ]),
                    (pkt, bytes(pbuf)), (guide, bytes(g2)), (touch, bytes(tbuf)),
                ])

    if name == "KISS_Find_channel_direct":
        # Real domain: KISS_Find_channel(packet) calls this for HT20 data packets
        # (sc_PackCallback type 2) whose addr3 (packet + 64) is AK_Group_bssid. packet is
        # the promiscuous buffer: rx_ctrl (sig_len in the low 12 bits of +44), then the
        # 802.11 header at +48. pAPListHead is the list sentinel (first node at +88);
        # pAKGuideGlob is zalloc'd and only this body writes its u16 at 0 (it increments
        # it and resets it to 0), so it is 0 on entry. pAkDiret comes from
        # KISS_Init_Glob_Diret (a stub here, so the slot keeps the buffer the case sets).
        pkt = arena + 0x3200
        head = arena + 0x3300
        ap_other = arena + 0x3380
        ap1 = arena + 0x3400
        guide = arena + 0x3500
        direct = arena + 0x3540
        bssid = bytes([0x24, 0x0a, 0xc4, 0x11, 0x22, 0x33])
        phone = bytes([0x5c, 0xcf, 0x7f, 0x01, 0x02, 0x03])
        group = bytes([0x01, 0x00, 0x5e, 0x00, 0x00, 0x01])

        def _kd_case(length=100, seq=0x123, fc=0x08, qos=0x3412, node_seq=0x100,
                     deltas=(1, 2, 3), snif=(6, 1, 1, 0), ap_ch=(6, 1), nodes="match",
                     set_ch_ret=0x55):
            pbuf = bytearray(0x60)
            pbuf[44:48] = pack("<I", 0xa000 | length)
            pbuf[48] = fc
            pbuf[52:58] = bssid
            pbuf[58:64] = phone
            pbuf[64:70] = group
            pbuf[70:72] = pack("<H", (seq << 4) | 3)
            pbuf[72:74] = pack("<H", qos)
            hbuf = bytearray(0x60)
            first = {"empty": 0, "match": ap1, "other": ap_other, "other_then_match": ap_other}[nodes]
            hbuf[88:92] = pack("<I", first)
            obuf = bytearray(0x60)
            obuf[0:6] = bytes([0x24, 0x0a, 0xc4, 0x11, 0x22, 0x34])
            obuf[88:92] = pack("<I", ap1 if nodes == "other_then_match" else 0)
            abuf = bytearray(0x60)
            abuf[0:6] = bssid
            hist = [0x1111] + [(length - d) & 0xffff for d in deltas]
            abuf[6:14] = pack("<4H", *hist)
            abuf[14:16] = pack("<H", node_seq)
            abuf[46] = ap_ch[1]
            abuf[84] = ap_ch[0]
            sg = bytearray(32)
            sg[1], sg[2], sg[24], sg[25] = snif
            yield case((pkt,), [
                *_w49_base(
                    snif24=snif[2],
                    ret_overrides={"esp_wifi_set_channel": set_ch_ret},
                    extra_lay=[
                        (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", head)),
                        (arena + w49.LAYOUT["pAKGuideGlob"][1], pack("<I", guide)),
                        (arena + w49.LAYOUT["pAkDiret"][1], pack("<I", direct)),
                        (arena + w49.LAYOUT["AK_Group_bssid"][1], group),
                        (arena + w49.LAYOUT["SnifGlob"][1], bytes(sg)),
                    ],
                ),
                (pkt, bytes(pbuf)), (head, bytes(hbuf)), (ap_other, bytes(obuf)),
                (ap1, bytes(abuf)), (guide, bytes(0x40)), (direct, bytes(0x20)),
            ])

        for kw in (
            dict(nodes="empty"),                                   # no AP nodes: returns the packet
            dict(nodes="other"),                                   # bssid matches no node
            dict(nodes="other_then_match", length=63),             # second node matches; too short
            dict(length=126),                                      # too long
            dict(seq=0x100),                                       # repeated sequence number
            dict(length=64, deltas=(4, 1, 1)),                     # first delta out of range
            dict(length=125, deltas=(1, 1, -4)),                   # last delta out of range
            dict(deltas=(1, 1, 1)),                                # sum 3 fails
            dict(deltas=(2, 2, -2)),                               # sum 2 passes, product -8 fails
            dict(fc=0x88, deltas=(1, 2, 3), snif=(6, 1, 1, 0)),    # QoS: first lock, logging on
            dict(deltas=(-1, -2, -3), snif=(6, 1, 0, 0)),          # sums -6/-6, logging off
            dict(deltas=(1, -1, 2), snif=(6, 1, 1, 2)),            # already transferring, same channel
            dict(deltas=(-1, 1, -2), snif=(3, 1, 0, 1), ap_ch=(6, 1)),   # channel differs
            dict(deltas=(2, 1, -1), snif=(6, 2, 0, 3), ap_ch=(6, 1)),    # second channel differs
            dict(deltas=(3, 1, 2), snif=(11, 0, 0, 1), ap_ch=(11, 0)),   # same channels: returns primary
        ):
            yield from _kd_case(**kw)

    if name == "sc_ieee80211_data_extract":
        # Real domain: the only caller is sc_recv_callback(rx + 48, len, type, out), reached
        # from sc_pack_handle (g_SC_Select == 3) with len = sig_len - 4 in [123, 1196] and a
        # zeroed 24-byte out buffer. The promiscuous filter is DATA|MISC (sc_wifi_scan_done
        # passes 12), and MISC delivers raw frames, so any frame-control byte is in domain.
        # AP nodes come only from sc_add_bss (calloc'd; bytes 48/49 are 0..4 or 255 from
        # sc_ciper_type_transfer), so the encryption == 12 path is outside the domain.
        frame = arena + 0x3200
        out = arena + 0x3300
        ap = arena + 0x3400
        bcast = b"\xff" * 6
        other = bytes([0x02, 0x11, 0x22, 0x33, 0x44, 0x55])
        bssid = bytes([0x24, 0x0a, 0xc4, 0x01, 0x02, 0x03])
        for (fc, flags, a1, a3, length, enc, ap_found) in (
            (0x08, 0x00, other, bcast, 200, (3, 2), True),    # ds=0, addr1 not broadcast -> 0
            (0x08, 0x00, bcast, other, 200, (3, 2), True),    # ds=0 data, enc from ap[48]
            (0x08, 0x01, other, bcast, 300, (2, 4), True),    # ToDS: DA in addr3, enc from ap[49]
            (0x08, 0x01, bcast, other, 300, (2, 4), True),    # ToDS, addr3 not broadcast -> 0
            (0x08, 0x02, bcast, other, 400, (1, 3), True),    # FromDS: bssid in addr2
            (0x08, 0x03, bcast, other, 500, (4, 0), True),    # WDS: 30-byte header
            (0x88, 0x00, bcast, other, 600, (255, 1), True),  # QoS data: +2
            (0x88, 0x80, bcast, other, 700, (0, 2), True),    # QoS data with +HTC/order: +6
            (0x88, 0x83, bcast, other, 701, (3, 1), True),    # QoS WDS with order: 36
            (0x88, 0x01, other, bcast, 702, (1, 2), True),    # QoS ToDS without order: 26
            (0x48, 0x08, bcast, other, 800, (2, 2), True),    # null data (not QoS), retry bit
            (0xc4, 0x00, bcast, other, 123, (1, 1), True),    # control CTS: 10-byte header
            (0xa4, 0x01, bcast, bcast, 124, (0, 3), True),    # control PS-Poll: 16-byte header
            (0x80, 0x0a, bcast, other, 1196, (2, 0), True),   # management: 24
            (0x0c, 0x02, bcast, other, 900, (3, 3), True),    # extension type: 24
            (0x08, 0x02, bcast, other, 400, (1, 3), False),   # no AP for the bssid -> 0
        ):
            fbuf = bytearray(0x40)
            fbuf[0] = fc
            fbuf[1] = flags
            fbuf[4:10] = a1
            fbuf[10:16] = bssid
            fbuf[16:22] = a3
            fbuf[22:24] = pack("<H", 0x1234 + length)
            fbuf[24:30] = other
            fbuf[30:0x40] = bytes(0x30 + i for i in range(0x40 - 30))
            abuf = bytearray(0x60)
            abuf[0:6] = bssid
            abuf[48] = enc[0]
            abuf[49] = enc[1]
            yield case((frame, length, 2 + (fc & 1), out), [
                *_w49_base(
                    ret_overrides={"sc_get_apinfo": ap if ap_found else 0},
                    extra_lay=[(arena + w49.LAYOUT["br_addr"][1], bcast)],
                ),
                (frame, bytes(fbuf)), (out, bytes(24)), (ap, bytes(abuf)),
            ])

    if name == "sc_recv_callback_broadcast":
        cfg_addr = arena + 0x1000
        pkt = arena + 0x3200
        a8 = arena + 0x3240
        a12 = arena + 0x3250
        a16 = arena + 0x3260
        sni = arena + 0x3280
        mac_a = bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0x66])
        mac_b = bytes([0xff, 0xff, 0xff, 0xff, 0xff, 0xff])
        mac_c = bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff])
        def _bc_case(state, sni0=0, is_sync=0, mac_ok=True, now=500, prev_t=50,
                     seq=20, prev_seq=10, length=None, offset=36, data_f=1, grp_f=0,
                     start_f=0, didx=1, gidx=8, e2=8, e3=8, e4=0, e5=1, e6=1, e7=60, e8=0,
                     e14=90, groups=1, score=55, cmp_ret=1, old_sc=40, repl_ret=0,
                     comp_ret=0, getsp_ret=1, snif24=1, slot=0, mode=1, mac12_ok=True,
                     mac16_ok=True, prev_seq12=None, old_sc_banks=None, other=None,
                     frame=0x08):
            # Audit A-1222-full: sc_data_frame, sc_get_data_index, sc_group_frame, sc_start_frame and
            # sc_get_group_index run as the retail bodies (wave49_callbacks.KEEP_REAL) on
            # s1 = length - offset, so the packet length is chosen to give the frame kind the case names:
            # a data frame with index k (1..8) at s1 = 64 * (2k - 1) + 26 (s1 = 90 for index 1, as before),
            # a group frame with group index g at s1 = 127 + g / 8, a start frame at s1 = 1048, and
            # s1 = 300 for none of them. The row offset (row+1) is 36, a value sc_is_sync_frame +0xd2
            # stores (.rodata.sc_fixed_offset: 36, 44, 52, 56); the old 10 was stored by nothing.
            # Index 0 and 9 are values no s1 gives (PROOF-sc_recv_callback_broadcast-pure-callees.md);
            # such a case keeps index 1. g_touch_timeout is its only value, 30 (.data, no writer).
            if length is None:
                if data_f:
                    s1 = 64 * (2 * (didx if 1 <= didx <= 8 else 1) - 1) + 26
                elif grp_f:
                    s1 = 127 + gidx // 8
                elif start_f:
                    s1 = 1048
                else:
                    s1 = 300
                length = offset + s1
            pbuf = bytearray(0x40)
            pbuf[0] = frame
            pbuf[2:4] = pack("<H", length)
            pbuf[4:6] = pack("<H", seq)
            pbuf[8:12] = pack("<I", a8)
            pbuf[12:16] = pack("<I", a12)
            pbuf[16:20] = pack("<I", a16)
            pbuf[20] = slot
            pbuf[21] = mode
            cfg = bytearray(0xc00)
            eo = 20 * slot
            cfg[eo + 0] = state
            cfg[eo + 1] = offset
            cfg[eo + 2] = e2
            cfg[eo + 3] = e3
            cfg[eo + 4] = e4
            cfg[eo + 5] = e5
            cfg[eo + 6] = e6
            cfg[eo + 7] = e7
            cfg[eo + 8] = e8
            cfg[eo + 10:eo + 12] = pack("<H", prev_seq)
            cfg[eo + 12:eo + 14] = pack("<H", prev_seq if prev_seq12 is None else prev_seq12)
            cfg[eo + 14:eo + 16] = pack("<H", e14)
            cfg[eo + 16:eo + 20] = pack("<I", prev_t)
            for k, v in (other or {}).items():
                cfg[20 * (1 - slot) + k] = v
            cfg[0xa30:0xa36] = mac_a
            cfg[0xa37] = groups
            cfg[0xaee:0xaf4] = mac_c
            pos = didx + e2
            for bk in range(2):
                roff = 40 + 4 * (pos + 312 * bk)
                if roff + 4 <= len(cfg):
                    cfg[roff + 2] = old_sc if old_sc_banks is None else old_sc_banks[bk]
            sbuf = bytearray(0x20)
            sbuf[0] = sni0
            return case((pkt,), [
                *_w49_base(
                    snif24=snif24,
                    ret_overrides={
                        "sc_os_get_time_ms": now,
                        "sc_is_sync_frame": is_sync,
                        "sc_data_frame": data_f,
                        "sc_group_frame": grp_f,
                        "sc_start_frame": start_f,
                        "sc_get_data_index": didx,
                        "sc_get_group_index": gidx,
                        "sc_get_data_score": score,
                        "sc_pkg_cmp": cmp_ret,
                        "sc_try_to_replace_same_pos": repl_ret,
                        "sc_recv_completed": comp_ret,
                        "sc_get_ssid_passwd": getsp_ret,
                    },
                    extra_lay=[
                        (arena + w49.LAYOUT["g_config_data"][1], pack("<I", cfg_addr)),
                        (arena + w49.LAYOUT["psni_info"][1], pack("<I", sni)),
                        (arena + w49.LAYOUT["br_addr"][1], mac_b),
                        (arena + w49.LAYOUT["g_touch_timeout"][1], pack("<I", 30)),
                    ],
                ),
                (cfg_addr, bytes(cfg)), (pkt, bytes(pbuf)), (sni, bytes(sbuf)),
                (a8, mac_a if mac_ok else bytes(6)), (a12, mac_b if mac12_ok else mac_a),
                (a16, mac_c if mac16_ok else mac_b),
            ])
        for kw in (
            dict(state=0, is_sync=0),
            dict(state=0, is_sync=1, sni0=0),
            dict(state=0, is_sync=1, sni0=1),
            dict(state=7),                                            # completed row (sc_set_state stores 3 or 7)
            dict(state=3, mac_ok=False),
            dict(state=3, seq=10, prev_seq=10),                       # seq_delta == 0
            dict(state=3, seq=2000, prev_seq=10, now=100, prev_t=50), # seq_delta > 999, !long_gap
            dict(state=3, seq=2000, prev_seq=10, now=600, prev_t=50, e8=1), # seq_delta > 999, long_gap, e8!=0
            dict(state=3, length=5, offset=10),                       # length <= offset
            dict(state=3, data_f=0, grp_f=0, start_f=0),              # not data/group/start
            dict(state=3, data_f=0, grp_f=1, e8=1, snif24=1),         # group frame + sync_pos + log
            dict(state=3, data_f=0, grp_f=0, start_f=1, snif24=0),    # start frame, no log
            dict(state=3, didx=9),                                    # last_index > 8
            dict(state=3, didx=1, e5=2, e8=1),                        # didx < e5 -> sync_pos, e8=1 -> pkg_save
            dict(state=3, didx=1, e5=1, e14=50, e8=0),                # didx==e5 && e14!=len -> e8=1 -> pkg_save
            dict(state=3, didx=2, score=0),                           # score == 0
            dict(state=3, didx=0, e2=0, score=55),                    # position-1 (0xffff) > 310
            dict(state=3, didx=2, score=55, old_sc=40, cmp_ret=1, comp_ret=1, getsp_ret=0), # old < score, differs, complete->6!
            dict(state=3, didx=2, score=55, old_sc=40, cmp_ret=0, comp_ret=1, getsp_ret=1), # old < score, same, getsp!=0
            dict(state=3, didx=2, score=55, old_sc=55, cmp_ret=0),    # old == score, same -> +1
            dict(state=3, didx=2, score=55, old_sc=55, cmp_ret=1, repl_ret=0), # old == score, differs, repl==0 -> >>=1
            dict(state=3, didx=2, score=55, old_sc=55, cmp_ret=1, repl_ret=1), # old == score, differs, repl!=0
            dict(state=3, didx=2, score=55, old_sc=70, cmp_ret=1),    # old > score, differs -> goto process_data!
            dict(state=3, didx=2, score=55, old_sc=60, cmp_ret=0, e7=60), # old > score, same, e7>49 & diff<=9 -> avg
            # slot is packet[20] = (frame[1] & 3) == 1 from sc_ieee80211_data_extract (0 or 1);
            # mode is the rx channel nibble; frame is the encryption type byte (0..4).
            dict(state=0, is_sync=1, sni0=0, slot=1, mode=6, frame=3),  # sync on the ToDS slot
            dict(state=3, mac12_ok=False),                            # destination not broadcast
            dict(state=3, mac16_ok=False),                            # other source
            dict(state=3, seq=2000, prev_seq=10, now=600, prev_t=50, groups=0),   # no groups: no long gap
            dict(state=3, seq=2000, prev_seq=10, now=600, prev_t=700),            # clock behind: no long gap
            dict(state=3, prev_t=300, seq=5, prev_seq=4090, didx=2, score=55, old_sc=40),     # 12-bit sequence wrap
            dict(state=3, didx=2, now=600, prev_t=50, e8=0, e5=1),    # long gap on a data frame, no resync
            dict(state=3, didx=2, now=600, prev_t=50, e8=3, prev_seq12=15),       # long gap, resync, third packet
            dict(state=3, prev_t=300, didx=1, e5=1, e14=90, e8=0, score=55, old_sc=40),       # same index, same length
            dict(state=3, prev_t=300, didx=2, score=70, e7=60, old_sc=40, cmp_ret=0, snif24=0),  # score above entry[7], quiet
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=60, cmp_ret=0, e7=49),         # e7 not above 49: no average
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=65, cmp_ret=0, e7=60),         # 10 apart: no average
            dict(state=3, prev_t=300, didx=2, score=55, old_sc_banks=(40, 70), cmp_ret=1, slot=1, mode=11,
                 other={8: 0}),                                       # slot 1: bank 0 raised, bank 1 re-enters
            dict(state=3, prev_t=300, didx=2, score=55, old_sc_banks=(70, 40), cmp_ret=1, slot=1,
                 other={8: 0}, comp_ret=1, getsp_ret=0),              # slot 1 completes
            dict(state=3, prev_t=300, didx=3, score=55, old_sc_banks=(55, 60), cmp_ret=0, slot=1, e7=60),
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=40, cmp_ret=1, e3=8, e4=20, groups=2, comp_ret=1),
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=40, cmp_ret=1, groups=2, comp_ret=1),  # 8 < 16 packets
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=40, cmp_ret=0, e6=0, comp_ret=1),      # nothing new
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=40, cmp_ret=1, groups=0, comp_ret=1),  # no groups yet
            dict(state=3, prev_t=300, data_f=0, grp_f=1, gidx=16, e8=0, snif24=0, groups=2, e4=16, comp_ret=1, getsp_ret=0),
            # The cases above that leave now=500, prev_t=50 see a 450 ms gap with groups
            # set, so they resynchronise and never reach the score update; these repeat
            # the score cases 200 ms after the previous packet.
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=40, cmp_ret=1, comp_ret=1, getsp_ret=0),
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=55, cmp_ret=0),
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=55, cmp_ret=1, repl_ret=0),
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=55, cmp_ret=1, repl_ret=1),
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=70, cmp_ret=1),
            dict(state=3, prev_t=300, didx=2, score=55, old_sc=60, cmp_ret=0, e7=60),
            dict(state=3, prev_t=300, didx=2, score=0),
            dict(state=3, prev_t=300, didx=0, e2=0, score=55),
            dict(state=3, prev_t=300, didx=0, e2=0, e5=0, score=55),   # position 0: dropped
            dict(state=3, prev_t=300, didx=2, e5=1, e8=3, prev_seq12=15),  # fourth packet of a run
        ):
            yield _bc_case(**kw)

    if name == "sc_recv_completed":
        cfg_addr = arena + 0x1000
        ap_addr = arena + 0x3200
        def _rc_case(total_len=0, hdr_ok=True, dec_ret=1, has_bssid=True, crc_ret=0,
                     ap_ok=True, nvs_mode=1, zero_ssid=0, ssid_bytes=b"TestAP\0",
                     method=0, ssid_len=6, pwd_len=8, rvd_len=4, ssid_pack=0, pwd_pack=0, rvd_pack=0,
                     mismatch=0, mask_ssid=0, exp_len=8, max_pos=16, all_seq_ok=True, snif24=1):
            cfg = bytearray(0xc00)
            cfg[2616] = total_len
            cfg[2804] = method
            cfg[2805] = mismatch
            cfg[2623] = ssid_len
            cfg[2619] = pwd_len
            cfg[2625] = rvd_len
            cfg[2624] = ssid_pack
            cfg[2620] = pwd_pack
            cfg[2626] = rvd_pack
            cfg[2621] = 16
            cfg[4] = max_pos
            if has_bssid:
                cfg[2798:2804] = bytes([0xaa, 0xbb, 0xcc, 0x11, 0x22, 0x33])
            cfg[2699:2699 + len(ssid_bytes)] = ssid_bytes
            for i in range(16):
                if hdr_ok or i > 0:
                    cfg[46 + 4 * i] = 1 if (all_seq_ok or i < exp_len - 1) else 0
            nvs_b = bytearray(0x600)
            nvs_b[1480:1484] = pack("<I", nvs_mode)
            ap_b = bytearray(0x80)
            ap_b[0:6] = bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0x66])
            ap_b[51:58] = b"FoundAP"
            return case((0,), [
                *_w49_base(
                    snif24=snif24,
                    ret_overrides={
                        "sc_decode_data.part.0": dec_ret,
                        "esp_crc8": crc_ret,
                        "sc_cmp_bssid_crc": ap_addr if ap_ok else 0,
                        "sc_get_apinfo": ap_addr if ap_ok else 0,
                        "sc_zero_ssid": zero_ssid,
                        "sc_get_encode_len": exp_len,
                    },
                    extra_lay=[
                        (arena + w49.LAYOUT["g_config_data"][1], pack("<I", cfg_addr)),
                        (arena + w49.LAYOUT["sc_v2_mask_ssid"][1], bytes([mask_ssid])),
                    ],
                ),
                (nvs_obj, bytes(nvs_b)),
                (cfg_addr, bytes(cfg)), (ap_addr, bytes(ap_b)),
            ])
        for kw in (
            dict(total_len=0, hdr_ok=False),                         # missing header byte -> 0
            dict(total_len=0, dec_ret=0),                            # decode_data fails -> 0
            dict(total_len=0, crc_ret=5, has_bssid=True),            # header CRC mismatch + bssid debug
            dict(total_len=0, crc_ret=0, has_bssid=False, ap_ok=False), # !had_bssid, no AP -> 0
            dict(total_len=0, crc_ret=0, has_bssid=False, ap_ok=True),  # !had_bssid, AP found
            dict(total_len=0, crc_ret=5, has_bssid=True, nvs_mode=1),   # CRC mismatch
            dict(total_len=0, crc_ret=0, has_bssid=True, nvs_mode=1, zero_ssid=1, ap_ok=True), # bssid match
            dict(total_len=0, crc_ret=0, has_bssid=True, nvs_mode=3, ap_ok=True),
            # total_len != 0 -> skips header decode, tests SSID masking & completion
            dict(total_len=20, zero_ssid=0, method=0, ssid_len=9, ssid_bytes=b"TestAP\0"), # ssid mismatch!
            dict(total_len=20, zero_ssid=0, method=0, ssid_len=6, pwd_pack=0, rvd_pack=0, max_pos=16, exp_len=8), # complete=1!
            dict(total_len=20, zero_ssid=0, method=0, ssid_len=6, pwd_pack=1, rvd_pack=0, ssid_pack=1, max_pos=4, exp_len=8), # max_pos < exp -> 0
            dict(total_len=20, zero_ssid=0, method=1, ssid_len=6, ssid_pack=0, max_pos=16, exp_len=8, all_seq_ok=False), # missing seq -> 0
            dict(total_len=20, zero_ssid=0, method=2, ssid_len=6, ssid_pack=0, max_pos=16, exp_len=8, snif24=0), # method=2, no debug
            dict(total_len=20, zero_ssid=1, mask_ssid=1, max_pos=16, exp_len=8),
        ):
            yield _rc_case(**kw)

    if name == "sc_get_ssid_passwd":
        cfg_addr = arena + 0x1000
        ap_head = arena + 0x3200
        ap1 = arena + 0x3280
        def _sp_case(mask_data=0, enc_type=0, pwd_len=6, rvd_len=4, enc_len=16,
                     pwd_five=0, rvd_five=0, ssid_len=4, ssid_five=0,
                     dec_ret=1, crc_ret=0, zero_ssid=0, prom_ret=0,
                     change_ap=0, ap_ch=11, flags=0, has_bssid=True, snif24=1):
            cfg = bytearray(0xc00)
            cfg[0xa36] = 6  # channel
            cfg[0xa3a] = flags
            cfg[0xa3b] = pwd_len
            cfg[0xa3c] = pwd_five
            cfg[0xa3d] = enc_len
            cfg[0xa3f] = ssid_len
            cfg[0xa40] = ssid_five
            cfg[0xa41] = rvd_len
            cfg[0xa42] = rvd_five
            cfg[0xa43] = 0  # bssid_crc
            cfg[0xa8b:0xa8f] = b"Wifi"
            if has_bssid:
                cfg[0xaee:0xaf4] = bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0x66])
            cfg[0xaf4] = enc_type
            ah = bytearray(0x80)
            ah[88:92] = pack("<I", ap1)
            ap = bytearray(0x80)
            ap[0:6] = bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff])
            ap[51:55] = b"Wifi"
            ap[84] = ap_ch
            return case((0,), [
                *_w49_base(
                    snif24=snif24,
                    ret_overrides={
                        "sc_decode_data": dec_ret,
                        "esp_crc8": crc_ret,
                        "sc_zero_ssid": zero_ssid,
                        "esp_wifi_set_promiscuous": prom_ret,
                    },
                    extra_lay=[
                        (arena + w49.LAYOUT["g_config_data"][1], pack("<I", cfg_addr)),
                        (arena + w49.LAYOUT["sc_v2_mask_data"][1], bytes([mask_data])),
                        (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", ap_head)),
                        (arena + w49.LAYOUT["g_change_ap"][1], pack("<I", change_ap)),
                    ],
                ),
                (cfg_addr, bytes(cfg)), (ap_head, bytes(ah)), (ap1, bytes(ap)),
            ])
        for kw in (
            dict(pwd_len=0, rvd_len=0, enc_type=0, zero_ssid=0),                       # pwd_seqs == 0 -> goto get_ssid
            dict(enc_type=0, pwd_len=6, rvd_len=6, pwd_five=0, rvd_five=0, dec_ret=0), # decode fail -> -1
            dict(enc_type=0, pwd_len=6, rvd_len=6, pwd_five=0, rvd_five=0, crc_ret=5), # crc error -> -1
            dict(enc_type=0, pwd_len=6, rvd_len=6, pwd_five=0, rvd_five=0, snif24=1),  # full success (6+6)
            dict(enc_type=0, pwd_len=5, rvd_len=6, pwd_five=1, rvd_five=0, snif24=0),  # pwd_five=1, rvd_five=0
            dict(enc_type=0, pwd_len=6, rvd_len=5, pwd_five=0, rvd_five=1, snif24=1),  # pwd_five=0, rvd_five=1
            dict(enc_type=1, enc_len=10, pwd_len=5, rvd_len=5, snif24=1),              # ENC_TYPE=1 (AES decrypt)
            dict(enc_type=2, enc_len=10, pwd_len=5, rvd_len=5, snif24=1),              # ENC_TYPE=2 (IV loop + AES)
            dict(enc_type=2, enc_len=10, pwd_len=5, rvd_len=5, mask_data=16),          # ENC_TYPE=2, mask&16 set
            dict(enc_type=3, enc_len=10, pwd_len=5, rvd_len=5),                        # invalid ENC_TYPE=3 -> -1
            dict(mask_data=2, zero_ssid=1, ssid_five=0, ssid_len=6, snif24=1),         # get_ssid decode (width=6)
            dict(mask_data=2, zero_ssid=1, ssid_five=1, ssid_len=5, snif24=0),         # get_ssid decode (width=5)
            dict(mask_data=10, zero_ssid=0, prom_ret=1, change_ap=1, ap_ch=11, flags=8), # change_ap + channel switch + prom fail + ack port
            dict(mask_data=10, zero_ssid=0, change_ap=1, ap_ch=6, has_bssid=False, snif24=0), # change_ap same ch, zero_mac
        ):
            yield _sp_case(**kw)
    if name == "KISS_Find_channel_direct":
        # string_audit: one branch of 37 both ways; no case found the AP, so the channel-found
        # logs (T|AP MAC, T|head Len, ...) were never compared. A frame from the listed AP
        # (bssid at +52) of length L with stored lengths L-1, L-2, L-3 passes the delta
        # checks (sum 6, product 6), as the AirKiss guide field sequence does in
        # KISS_Deal_with_ht20, its caller. No case fails the delta checks: retail then
        # leaves the loop through .L356/.L352 returning a0 = sp+46, the end of its own
        # delta array (dead through the tail-call chain), which no C frame reproduces.
        fr, head, ap1, ap2 = arena + 0x3200, arena + 0x3800, arena + 0x3900, arena + 0x3980
        guide, direct = arena + 0x3a00, arena + 0x3a80
        bssid = bytes([0xaa, 0xbb, 0xcc, 0x11, 0x22, 0x33])
        phone = bytes([0x5e, 0x01, 0x02, 0x03, 0x04, 0x05])
        for (length, seq, old_seq, qos, snif24, snif25, near, guide0, direct_p, second) in (
            (100, 5, 4, 0, 1, 0, (99, 98, 97), 0, direct, False),     # found: logs with head len
            (100, 5, 4, 136, 0, 0, (99, 98, 97), 0, direct, True),    # QoS frame, second AP, no head len log
            (100, 5, 4, 0, 1, 3, (99, 98, 97), 0, direct, False),     # transfer counter set: trans log
            (100, 5, 4, 0, 0, 3, (99, 98, 97), 0, direct, False),     # transfer counter set, no log
            (100, 5, 5, 0, 1, 0, (99, 98, 97), 0, direct, False),     # same sequence
            (60, 5, 4, 0, 1, 0, (59, 58, 57), 0, direct, False),      # too short
            (126, 5, 4, 0, 1, 0, (125, 124, 123), 0, direct, False),  # too long
            (100, 5, 4, 0, 1, 0, (99, 98, 97), 0xfffe, direct, False),  # guide count <= 0
        ):
            fbuf = bytearray(0x100)
            fbuf[44:48] = pack("<I", length)
            fbuf[48] = qos
            fbuf[52:58] = bssid
            fbuf[58:64] = phone
            fbuf[70:72] = pack("<H", seq << 4)
            fbuf[72:74] = pack("<H", 0x1234)
            other = bytearray(0x60)
            other[0:6] = bytes([0x10, 0x20, 0x30, 0x40, 0x50, 0x60])
            other[88:92] = pack("<I", ap2 if second else 0)
            apb = bytearray(0x60)
            apb[0:6] = bssid
            apb[8:14] = pack("<3H", *near)
            apb[14:16] = pack("<H", old_seq)
            apb[46] = 1
            apb[84] = 6
            hbuf = bytearray(0x60)
            hbuf[88:92] = pack("<I", ap1 if not second else ap2 - 0x80 + 0x80)
            aps = [(ap1, bytes(other if second else apb))]
            if second:
                aps = [(ap1, bytes(other)), (ap2, bytes(apb))]
                hbuf[88:92] = pack("<I", ap1)
            yield case((fr,), [
                *_w49_base(snif24=snif24, extra_lay=[
                    (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", head)),
                    (arena + w49.LAYOUT["pAKGuideGlob"][1], pack("<I", guide)),
                    (arena + w49.LAYOUT["pAkDiret"][1], pack("<I", direct_p)),
                    (arena + w49.LAYOUT["SnifGlob"][1], bytes([0, 6, 1] + [0] * 21 + [snif24, snif25] + [0] * 6)),
                ]),
                (fr, bytes(fbuf)), (head, bytes(hbuf)), *aps,
                (guide, pack("<H", guide0) + bytes(0x3e)), (direct_p, bytes(0x40)),
            ])

    if name == "ht40_scanning_sync_frame":
        # Retail caller: sc_recv_callback_ht40_ctrl(filter, rssi, len, channel) passes
        # (uint16_t)(len - 24), the rx rssi (signed 8-bit, sign-extended) and the rx
        # channel (0 = unknown, else 1..14) through. With the pinned tables
        # (sc_sync_frame[0] = 1048, sc_fixed_offset = 36/44/56/52 at even indices) the
        # window is 165..1102 and the only sync lengths are 1084/1086 (index 0),
        # 1092/1094 (index 1) and 1100/1102 (index 3, qos 0/1); index 2 (1104/1106)
        # lies above the window. Each length matches at most one (index, qos) pair,
        # so the "already matched" edge at 0xa2 is unreachable with retail rodata.
        # g_osi_funcs_p and its log slot are installed by esp_wifi_init before
        # smartconfig can start, and SnifGlob[1] is set to 1..14 by
        # sc_listen_next_channel before promiscuous rx, so those NULL/zero edges stay
        # out of the domain.
        cfg = arena + 0x1000
        sni = arena + 0x3200
        cnt_fill = bytes(((i * 7 + 3) & 0xff) for i in range(64))
        for (state, length, channel, rssi, filt, lock, snif24) in (
            (2, 1084, 6, -40, 0x05, 1, 1),     # ht40_state busy -> -1
            (0, 1103, 6, -40, 0x05, 1, 1),     # above window
            (0, 1102, 6, -40, 0x05, 1, 1),     # top of window: index 3, qos 1
            (0, 164, 6, -40, 0x05, 1, 1),      # bottom edge: rejected
            (0, 165, 6, -40, 0x05, 1, 1),      # in window, no sync length
            (0, 1085, 6, -40, 0x05, 1, 1),     # between sync lengths
            (0, 1084, 6, -40, 0x05, 1, 1),     # index 0 qos 0, lock, log
            (0, 1086, 0, -10, 0x21, 1, 0),     # channel 0 -> current, rssi+15 >= 0
            (0, 1092, 11, -60, 0x05, 0, 1),    # lock refused
            (0, 1094, 0, -120, 0x13, 1, 1),    # low clamp to -128
            (0, 1100, 1, -113, 0x07, 1, 1),    # index 3 qos 0, low == -128 exactly
            (0, 1100, 13, -16, 0x07, 1, 0),    # rssi+15 == -1
            (0, 1092, 0, -50, 0x05, 0, 0),     # channel 0, lock refused
            (0, 1104, 6, -40, 0x05, 1, 1),     # index 2 qos 0 length, above window
            (0, 1106, 6, -40, 0x05, 1, 1),     # index 2 qos 1 length, above window
            (0, 1088, 6, -40, 0x05, 1, 1),     # index 0 + 4: no qos 2 entry
            (0, 1084, 3, -15, 0x05, 1, 1),     # rssi+15 == 0 -> high -1
            (0, 1102, 9, -114, 0x05, 1, 1),    # rssi-15 == -129 -> low -128
        ):
            yield case((filt, rssi & 0xffffffff, length, channel), [
                *_w49_base(snif24=snif24, ret_overrides={"ht40_lock_channel": lock}, extra_lay=[
                    (arena + w49.LAYOUT["g_config_data"][1], pack("<I", cfg)),
                    (arena + w49.LAYOUT["psni_info"][1], pack("<I", sni)),
                    (arena + w49.LAYOUT["ht40_state"][1], pack("<I", state)),
                    (arena + w49.LAYOUT["ht40_sc_frame_cnt"][1], cnt_fill),
                    (arena + w49.LAYOUT["ht40_qos"][1], pack("<I", 0x5a)),
                    (arena + w49.LAYOUT["ht40_filter"][1], pack("<I", 0xa5)),
                    (arena + w49.LAYOUT["ht40_rssi_low"][1], pack("<I", 0x1234)),
                    (arena + w49.LAYOUT["ht40_rssi_high"][1], pack("<I", 0x4321)),
                    (arena + w49.LAYOUT["g_channel_timer_init"][1], pack("<I", 1)),
                ]),
                (cfg, bytes([0x77]) * 0x1000), (sni, bytes(16)),
            ])

    if name == "sc_ht40_get_qos_auth_group_info":
        # Retail caller: sc_recv_callback_ht40_ctrl (sc_ht40.o+0xcc) passes
        # a0 = (u16)(len - 24) for len > 24 after ht40_scanning_sync_frame()
        # returned >= 0, and a1 = its filter word; a2 is not set (unused).
        # ht40_sc_frame_cnt holds u8 per-position sync-frame counts filled by
        # ht40_scanning_sync_frame. g_config_data points at the sc config
        # block (type byte at +20, fields up to +2797 written here).
        qos_cfg = arena + 0x1000
        for (cnt, length, filt, snif24, ctype, state, start_r, group_r, gidx, osi) in (
            ({}, 300, 1, 1, 3, 0, 1, 0, 3, 0),                        # all zero -> tie 0/0
            ({5: 1}, 300, 1, 1, 3, 0, 1, 0, 3, 0),                    # qos0 auth0, start frame
            ({13: 3}, 129, 2, 0, 3, 0, 0, 1, 7, 0),                   # auth1, group frame
            ({20: 2, 22: 4}, 500, 0, 1, 3, 0, 0, 0, 1, 0),            # auth2, neither frame
            ({58: 1, 60: 200}, 40, 2, 1, 3, 0, 1, 0, 0x1234, 0),      # qos1 auth3, length underflow
            ({3: 1, 50: 1}, 300, 1, 1, 3, 0, 1, 0, 3, 0),             # equal counts -> second >= max
            ({40: 1, 41: 1, 8: 50}, 300, 1, 1, 3, 0, 1, 0, 3, 0),     # sum pos != count pos
            ({33: 2, 17: 1, 18: 1}, 300, 1, 0, 3, 0, 1, 0, 3, 0),     # equal block sums
            ({48: 1, 0: 1, 1: 1, 2: 1, 7: 1}, 300, 1, 1, 3, 0, 1, 0, 9, 1),  # later larger count, osi NULL
            ({62: 255, 63: 255}, 700, 1, 1, 3, 0, 1, 0, 5, 2),        # 332 slot NULL
            ({39: 7}, 250, 1, 0, 3, 0, 1, 0, 2, 0),                   # qos1 auth0
            ({39: 7}, 250, 1, 1, 3, 5, 1, 0, 2, 0),                   # ht40_state busy
            ({39: 7}, 250, 1, 1, 2, 0, 1, 0, 2, 0),                   # config type != 3
            ({0: 1, 8: 1}, 300, 1, 0, 3, 0, 1, 0, 3, 0),              # block edges: pos 8 is not block 0's
            ({7: 1, 8: 1}, 300, 1, 0, 3, 0, 1, 0, 3, 0),              # adjacent positions, separate blocks
            ({0: 3}, 300, 1, 0, 3, 0, 1, 0, 3, 0),                    # only position 0 counted
        ):
            cfg = bytearray(0xb00)
            for off in range(20, 28):
                cfg[off] = 0xee
            cfg[20] = ctype
            cfg[2797] = 0xee
            frames = bytearray(64)
            for pos, value in cnt.items():
                frames[pos] = value
            extra = [(osi_ptr, pack("<I", 0))] if osi == 1 else [(osi_tbl + 332, pack("<I", 0))] if osi == 2 else []
            yield case((length, filt, 0x5a5a5a5a), [
                *_w49_base(
                    snif24=snif24,
                    ret_overrides={"sc_start_frame": start_r, "sc_group_frame": group_r,
                                   "sc_get_group_index": gidx, "sc_os_get_time_ms": 0x1357},
                    extra_lay=[
                        (arena + w49.LAYOUT["g_config_data"][1], pack("<I", qos_cfg)),
                        (arena + w49.LAYOUT["ht40_sc_frame_cnt"][1], bytes(frames)),
                        (arena + w49.LAYOUT["ht40_state"][1], bytes([state, 0, 0, 0])),
                        (arena + w49.LAYOUT["ht40_qos"][1], bytes([0xcc, 0, 0, 0])),
                        (arena + w49.LAYOUT["ht40_filter"][1], bytes([0xcc, 0, 0, 0])),
                        (arena + w49.LAYOUT["ht40_timestamp"][1], pack("<I", 0xcccccccc)),
                    ],
                ),
                (qos_cfg, bytes(cfg)),
                *extra,
            ])

    if name == "TOUCH_Find_sync_ht20_end.constprop.0":
        # Retail callers: both call sites in TOUCH_Find_sync_ht20 (sc_esptouch.o) reach
        # this body only after a sync node was saved, so pCHListHead (a sentinel whose
        # +12 link starts the list) holds at least one node {bssid[0:6], rssi int8 [6],
        # head length [7], [8], u16 [10], next [12]} with a real (negative) rx rssi.
        # pAPListHead is the scan list sentinel (+88 link; bssid [0:6], secondary [46],
        # primary channel [84]); the confirmed bssid may be absent from it. pTouchGlob
        # is already allocated, so TOUCH_Init_glob returns at once; its state word +4
        # is 0 on the first lock and nonzero when TOUCH_Deal_with already advanced it.
        # g_osi_funcs_p and its log slot are installed by esp_wifi_init before
        # smartconfig starts, so their NULL edges stay out of the domain.
        ch_head = arena + 0x3200
        ch_nodes = arena + 0x3220
        ap_head = arena + 0x3280
        ap_nodes = arena + 0x32e0
        touch = arena + 0x3400
        macs = [bytes([0x10 + k, 0x22, 0x33, 0x44, 0x55, 0x60 + k]) for k in range(6)]
        for (nodes, aps, state, snif24, timeout, chan_ret) in (
            # one node, AP found, first lock, all logs
            ([(0, -40, 7, 0x81, 0x1234)], [(0, 6, 1)], 0, 1, 60, 0),
            # strongest node in the middle, tie after it keeps the first; second AP matches
            ([(1, -70, 3, 0x82, 0x2345), (2, -50, 9, 0x83, 0x3456), (3, -50, 11, 0x84, 0x4567),
              (4, -60, 5, 0x85, 0x5678)], [(1, 11, 2), (2, 3, 1)], 1, 0, 90, 0x5a),
            # strongest node last; bssid not in the AP list -> channel 0/0
            ([(1, -60, 4, 0x86, 0x6789), (5, -45, 13, 0x87, 0x789a)], [(1, 1, 0), (2, 13, 2)], 2, 2, 15, 1),
            # strongest node first, weaker later; logs on, first lock
            ([(3, -30, 6, 0x88, 0x89ab), (4, -80, 2, 0x89, 0x9abc)], [(3, 9, 0)], 0, 1, 120, 0),
            # empty AP list
            ([(2, -55, 8, 0x8a, 0xabcd)], [], 0, 1, 30, 0),
            # AP whose bssid differs only in the last byte precedes the match
            ([(0, -66, 10, 0x8b, 0xbcde)], [("near0", 4, 1), (0, 7, 2)], 0, 0, 45, 0),
            # -128 rssi node then a weak node; state nonzero, logs on
            ([(5, -128, 1, 0x8c, 0xcdef), (1, -90, 12, 0x8d, 0xdef0)], [(1, 14, 0)], 3, 1, 15, 0),
        ):
            chb = bytearray(0x20)
            nb = bytearray(0x10 * len(nodes))
            for i, (m, rssi, hl, b8, hw) in enumerate(nodes):
                o = 0x10 * i
                nb[o:o + 6] = macs[m]
                nb[o + 6] = rssi & 0xff
                nb[o + 7] = hl
                nb[o + 8] = b8
                nb[o + 9] = 0xee
                nb[o + 10:o + 12] = pack("<H", hw)
                nb[o + 12:o + 16] = pack("<I", ch_nodes + o + 0x10 if i + 1 < len(nodes) else 0)
            chb[12:16] = pack("<I", ch_nodes)
            ahb = bytearray(0x60)
            ab = bytearray(0x60 * len(aps))
            for i, (m, chan, sec) in enumerate(aps):
                o = 0x60 * i
                ab[o:o + 0x60] = bytes(((j * 13 + i * 5 + 7) & 0xff) for j in range(0x60))
                ab[o:o + 6] = macs[0][:5] + bytes([macs[0][5] ^ 1]) if m == "near0" else macs[m]
                ab[o + 46] = sec
                ab[o + 84] = chan
                ab[o + 88:o + 92] = pack("<I", ap_nodes + o + 0x60 if i + 1 < len(aps) else 0)
            ahb[88:92] = pack("<I", ap_nodes if aps else 0)
            tb = bytearray(((j * 11 + 0x35) & 0xff) for j in range(0x1a4))
            tb[4:8] = pack("<I", state)
            snif = bytearray(((j * 3 + 0x41) & 0xff) for j in range(32))
            snif[24] = snif24
            yield case((), [
                *_w49_base(
                    snif24=snif24,
                    ret_overrides={"esp_wifi_set_channel": chan_ret},
                    extra_lay=[
                        (arena + w49.LAYOUT["pCHListHead"][1], pack("<I", ch_head)),
                        (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", ap_head)),
                        (arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", touch)),
                        (arena + w49.LAYOUT["SnifGlob"][1], bytes(snif)),
                        (arena + w49.LAYOUT["g_ET_TimeOut"][1], pack("<I", timeout)),
                        (arena + w49.LAYOUT["g_channel_timer_init"][1], pack("<I", 0x01010101)),
                        (arena + w49.LAYOUT["sc_restart_flag"][1], bytes([1])),
                    ],
                ),
                (ch_head, bytes(chb)), (ch_nodes, bytes(nb)),
                (ap_head, bytes(ahb)), *([(ap_nodes, bytes(ab))] if aps else []),
                (touch, bytes(tb)),
            ])

    if name == "sc_try_to_sync_pos":
        # Retail callers (sc_recv_callback_broadcast +0x2f4, +0x5c2) pass slot = packet[20]
        # (bank 0 or 1, the two 1248-byte history banks), rd16(entry+12), the u8 sequence,
        # entry[2] and hint = UINT32_MAX or sc_get_group_index() (((frame-127)<<3)&0xff, a
        # multiple of 8 in 0..248); sc_get_data_len() returns 8..303. g_config_data holds
        # the per-slot state (slot*20: +4 high water, +6 dirty, +8 pending count), the
        # history records (slot*1248 + 4*i + 44: u16 length, u8 score; scores come from
        # sc_get_data_score, at most 100) and the pending records (0x9ec + 36*slot:
        # u16 length, u8 sequence delta). Byte 3 of every record is never written (0), nor
        # is the record before the pending ones (data_index >= 1), which only the closing
        # memset clears. 0xa30 holds the 6-byte peer MAC (sc_is_sync_frame CFG_PEER_MAC).
        sp_cfg = arena + 0x1000

        def _sync_case(slot, length, hint, pend, hist=None, fill_w=0, prev_end=0, seq=0x1234, mac=b"\x24\x0a\xc4\x5e\x12\x0c"):
            cfg = bytearray(0xa40)
            for s in range(2):
                cfg[s * 20:s * 20 + 20] = bytes((0x30 + 7 * s + k) & 0xff for k in range(20))
            st = slot * 20
            cfg[st + 4] = prev_end
            cfg[st + 6] = 0
            cfg[st + 8] = 3
            hbase = slot * 1248 + 44
            for i in range(312):
                cfg[hbase + 4 * i:hbase + 4 * i + 4] = pack("<HBB", 0, fill_w, 0)
            for i, (val, w) in (hist or {}).items():
                cfg[hbase + 4 * i:hbase + 4 * i + 3] = pack("<HB", val, w)
            pbase = 0x9ec + 36 * slot
            for j, (val, w) in enumerate(pend):
                cfg[pbase + 4 * j:pbase + 4 * j + 4] = pack("<HBB", val, w, 0)
            cfg[0xa30:0xa36] = mac
            return case((slot, seq, seq & 0xff, (hint if hint != 0xffffffff else 0) & 0xff, hint), [
                *_w49_base(snif24=0, ret_overrides={"sc_get_data_len": length},
                           extra_lay=[(arena + w49.LAYOUT["g_config_data"][1], pack("<I", sp_cfg))]),
                (sp_cfg, bytes(cfg)),
            ])

        NONE = 0xffffffff
        P8 = [(300 + j, 2 + j) for j in range(8)]          # every pending record present
        def match(pos, weights, vals=None):
            vals = vals or [300 + j for j in range(8)]
            return {pos + j: (vals[j], w) for j, w in enumerate(weights) if w is not None}
        # No candidate in either pass; no hint -> -1 without writes.
        yield _sync_case(0, 24, NONE, [(0, 0)] * 8)
        yield _sync_case(1, 24, NONE, P8, fill_w=5)
        # No candidate, hint -> threshold 2 at hint-8; hint 0 wraps to len/8*8.
        yield _sync_case(1, 24, 16, P8, fill_w=5)
        yield _sync_case(0, 21, 0, P8, fill_w=5)
        yield _sync_case(0, 8, 248, P8, fill_w=5)
        # Relaxed pass: lengths differ but low scores; no hint -> caps, pos = best.
        yield _sync_case(0, 24, NONE, [(200, 4), (201, 0), (202, 1), (203, 7), (204, 2), (0, 0), (206, 9), (207, 1)],
                       hist={8: (999, 1), 10: (5, 0), 11: (7, 3), 12: (9, 1), 14: (11, 0), 15: (13, 0)},
                       fill_w=50, prev_end=4)
        yield _sync_case(1, 24, NONE, [(200, 4)] + [(0, 0)] * 7, hist={16: (77, 0)}, fill_w=50, prev_end=30)
        # Relaxed pass with hint -> threshold 2 at hint-8, which differs from best.
        yield _sync_case(0, 24, 16, [(200, 4), (201, 1), (202, 3), (203, 1), (204, 2), (205, 5), (206, 1), (207, 2)],
                       hist={0: (1, 0), 1: (2, 1), 16: (3, 1), 17: (4, 0), 18: (5, 2), 19: (6, 1), 20: (7, 0)},
                       fill_w=50)
        # Exact pass, one match: cap 10 (score 40 -> 10), score 7 kept.
        yield _sync_case(0, 24, NONE, P8, hist={**match(8, [40]), 9: (0, 3), 10: (0, 12), 12: (0, 9)})
        yield _sync_case(1, 24, NONE, P8, hist={**match(16, [None, 7]), 18: (0, 6), 19: (0, 8)}, prev_end=17)
        # A missing pending record (sequence delta 0) is skipped even below the threshold.
        yield _sync_case(0, 24, NONE, [(300, 2), (301, 0), (302, 4), (0, 0), (304, 6), (305, 7), (306, 8), (307, 9)],
                         hist={**match(8, [40]), 9: (0, 3), 11: (0, 2), 12: (0, 1)})
        # One match, hint at best+8 -> threshold + 2, full span; hint elsewhere is kept.
        yield _sync_case(0, 32, 16, P8, hist={**match(8, [7]), 13: (0, 8), 14: (0, 9), 15: (0, 10)})
        yield _sync_case(0, 32, 32, P8, hist={**match(8, [7]), 17: (0, 4), 25: (0, 9)})
        # Two matches: cap 20; hint elsewhere -> best.
        yield _sync_case(1, 40, 8, P8, hist={**match(16, [25, 33]), 20: (0, 19), 21: (0, 20), 2: (0, 1)})
        yield _sync_case(0, 40, NONE, P8, hist={**match(0, [15, None, 18]), 3: (0, 14), 4: (0, 16)})
        # Three or more: cap 30 (score 40 -> 30), score 12 kept; a length mismatch ends the span.
        yield _sync_case(0, 48, NONE, P8, hist={**match(8, [40, 45, 41, 60]), 12: (0, 29), 13: (999, 31), 14: (0, 1)})
        yield _sync_case(1, 48, NONE, P8, hist={**match(24, [12, 13, 14]), 27: (0, 11), 28: (0, 5), 29: (0, 0)}, prev_end=40)
        yield _sync_case(0, 48, NONE, P8, hist={**match(0, [20, 30, None, 25, 100]), 5: (321, 9), 6: (0, 2)})
        # Later candidate with more matches wins; an equal count keeps the first.
        yield _sync_case(0, 40, NONE, P8, hist={**match(0, [9, 9]), **match(8, [8, 8]), **match(16, [None, 5, 6, 7]),
                                               20: (0, 1), 21: (0, 0)}, prev_end=19)
        yield _sync_case(1, 40, NONE, P8, hist={**match(0, [3, 4]), **match(24, [5, 6]), 2: (0, 2)}, prev_end=1)
        # Best at the last candidate: the walk stops at len; slot 1 at the largest length.
        yield _sync_case(0, 19, NONE, P8, hist={**match(16, [6]), 17: (0, 0), 18: (0, 0)})
        yield _sync_case(1, 303, 248, P8, hist={**match(296, [9, 9, 9]), **match(240, [4]), 299: (0, 3), 300: (0, 1)},
                       prev_end=200)
        yield _sync_case(1, 303, 248, P8, hist={**match(240, [4]), 241: (0, 1), 245: (0, 2)}, prev_end=250)
        # Relaxed pass with a hint at best+8: threshold 2 rewrites scores 0 and 1, not 2.
        yield _sync_case(0, 24, 16, P8, hist={8: (900, 1), 9: (901, 0), 10: (902, 2), 11: (903, 1)}, fill_w=50)
        # Relaxed pass with a hint elsewhere: threshold 2 at hint-8 over its low scores.
        yield _sync_case(1, 32, 24, P8, hist={0: (900, 0), 1: (901, 0), 2: (902, 0), 16: (910, 1), 17: (911, 1),
                                              18: (912, 2)}, fill_w=50, prev_end=10)
        # Relaxed scores 1 count like 0, 2 does not; best keeps threshold 1.
        yield _sync_case(0, 32, NONE, P8, hist={0: (900, 1), 1: (901, 1), 2: (902, 0), 8: (903, 0), 9: (904, 0),
                                                16: (905, 2), 17: (906, 2), 18: (907, 2), 19: (908, 2)}, fill_w=50)
        # Slot 1: the record after the last pending one is the peer MAC, never a candidate.
        yield _sync_case(1, 40, NONE, [(300, 3)] + [(0, 0)] * 7,
                         hist={0: (900, 0), 16: (901, 0), 24: (902, 0)}, fill_w=50, mac=b"\x18\x02\xc4\x11\x22\x33")
        # Candidates stop below len: a better match at pos == len is ignored.
        yield _sync_case(0, 24, NONE, P8, hist={**match(8, [5]), **match(24, [5, 5])})
        # A record with delta 0 (same sequence) is absent; delta 1 is present.
        yield _sync_case(0, 24, NONE, [(300, 5), (301, 0), (302, 1), (303, 4), (304, 4), (305, 4), (306, 4), (307, 4)],
                         hist={8: (300, 20), 9: (999, 3), 10: (302, 30), 11: (303, 25)})
        # Hint 8 -> pos 0 == best; hint 0 -> pos len/8*8 kept for a single match.
        yield _sync_case(0, 24, 8, P8, hist=match(0, [7]))
        yield _sync_case(0, 35, 0, P8, hist=match(0, [7]))

    if name == "KISS_Find_channel_end":
        # Retail callers: KISS_Find_channel_trans / KISS_Find_channel_direct tail-call this once
        # the guide has locked an AP: guide[16] is the frame's signed rssi, guide[17..22] its
        # bssid, guide[23] the base length, guide[24] the rx channel (1..14) and guide[25] the
        # secondary (0 from trans). pAPListHead is the scan list sentinel; nodes come from
        # sc_add_bss (bssid at +0, secondary at +46, primary channel at +84, next at +88).
        # SnifGlob[24] is the 0/1 log flag, SnifGlob[25] the transfer counter (0 = first lock).
        guide = arena + 0x1000
        trans = arena + 0x1080
        head = arena + 0x1100
        nodes = [arena + 0x1180 + 0x80 * i for i in range(3)]
        bssid = bytes([0x5c, 0xcf, 0x7f, 0x12, 0x34, 0x56])
        others = [bytes([0x5c, 0xcf, 0x7f, 0x12, 0x34, 0x57]),   # differs only in byte 5
                  bytes([0x5d, 0xcf, 0x7f, 0x12, 0x34, 0x56]),   # differs only in byte 0
                  bytes([0x00, 0x11, 0x22, 0x33, 0x44, 0x55])]
        for (snif24, s25, rssi, chan, sec, aps, match_at, ap_pri, ap_sec) in (
            (1, 0, -40, 6, 0, 0, None, 0, 0),        # empty list -> guide channel, all logs
            (0, 0, -40, 6, 0, 1, 0, 11, 2),          # first node matches, quiet
            (1, 0, -70, 3, 0, 3, 2, 13, 1),          # third node matches after two near misses
            (1, 0, -20, 9, 0, 2, 1, 0, 2),           # match with primary 0 -> guide fallback
            (1, 0, -90, 1, 0, 3, None, 0, 0),        # no node matches -> walk to NULL
            (0, 0, 10, 14, 0, 2, None, 0, 0),        # quiet, no match, positive rssi
            (1, 1, -40, 6, 0, 1, 0, 11, 2),          # already locked: count++, log, return log
            (0, 3, -40, 6, 0, 1, 0, 11, 2),          # already locked, quiet: return memcpy dest
            (1, 0xff, -40, 6, 0, 0, None, 0, 0),     # counter wraps to 0
        ):
            g = bytearray(((i * 13 + 7) & 0xff) for i in range(0x40))
            g[8:10] = b"\xaa\x55"
            g[16] = rssi & 0xff
            g[17:23] = bssid
            g[23] = 0x2a + chan
            g[24] = chan
            g[25] = sec
            g[32] = 0
            t = bytes(((i * 5 + 1) & 0xff) for i in range(0x40))
            h = bytearray(0x60)
            mem = []
            link = 0
            for i in reversed(range(aps)):
                n = bytearray(((i * 31 + j) & 0xff) for j in range(0x60))
                n[0:6] = bssid if i == match_at else others[i]
                n[46] = ap_sec if i == match_at else 2
                n[84] = ap_pri if i == match_at else 5
                n[88:92] = pack("<I", link)
                mem.append((nodes[i], bytes(n)))
                link = nodes[i]
            h[88:92] = pack("<I", link)
            sg = bytearray(((i * 3 + 0x41) & 0xff) for i in range(32))
            sg[24] = snif24
            sg[25] = s25
            yield case((), [
                *_w49_base(snif24=snif24, ret_overrides={"osi_slot_332": 0x1234, "osi_slot_180": 0x77,
                                                          "esp_wifi_set_channel": 0x5}, extra_lay=[
                    (arena + w49.LAYOUT["pAKGuideGlob"][1], pack("<I", guide)),
                    (arena + w49.LAYOUT["pAkTrans"][1], pack("<I", trans)),
                    (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", head)),
                    (arena + w49.LAYOUT["AK_Group_bssid"][1], bytes([0x01, 0x00, 0x5e, 0x7f, 0xff, 0xfa])),
                    (arena + w49.LAYOUT["SnifGlob"][1], bytes(sg)),
                    (arena + w49.LAYOUT["SC_EVENT"][1], pack("<I", arena + 0x3700)),
                    (arena + w49.LAYOUT["g_channel_timer_init"][1], pack("<I", 0x01010101)),
                ]),
                (guide, bytes(g)), (trans, t), (head, bytes(h)), *mem,
            ])
    if name == "sc_cmp_bssid_crc":
        # Retail caller: sc_recv_completed passes crc = header[3] (a u8) after the ESPTouch
        # header crc checks, with g_change_ap 0, or 1 in AP mode 3. pAPListHead is the
        # scan-list sentinel; nodes come from sc_add_bss (bssid +0, cipher type +49 from
        # sc_ciper_type_transfer = {0,1,1,2,3,4} or 255, primary channel +84 (1..14),
        # next +88). g_config_data's channel (+2614) is 1..14 and its auth type (+2797)
        # is 0..3 (sc_ht40_get_qos_auth_group_info). lock_type+4 is the 0/1 lock word.
        # esp_crc8 is modelled per node (TARGET_RETURN_MODEL); chm_get_band_from_chan
        # is retail's C3 body (wl_chm.o: li a0,1; ret), so it returns 1.
        crc8 = w49._crc8_maxim
        head = arena + 0x2800
        nodes = [arena + 0x2860 + 0x60 * i for i in range(6)]
        cfg_addr = arena + 0x1000
        mac = [bytes([0x5c, 0xcf, 0x7f, 0x10 + i, 0x34, 0x56]) for i in range(6)]
        # A second bssid whose crc collides with mac[0] (two APs with one crc).
        twin = next(bytes([0x24, 0x0a, 0xc4, 0, i >> 8, i & 0xff]) for i in range(1 << 16)
                    if crc8(bytes([0x24, 0x0a, 0xc4, 0, i >> 8, i & 0xff])) == crc8(mac[0]))

        def _cmp_case(aps, want, change_ap=0, lock=0, cfg_ch=6, cfg_type=3, snif24=1):
            mem = []
            link = 0
            for i in reversed(range(len(aps))):
                bssid, ap_type, ap_ch = aps[i]
                n = bytearray(((i * 29 + j * 3 + 0x11) & 0xff) for j in range(0x60))
                n[0:6] = bssid
                n[49] = ap_type
                n[84] = ap_ch
                n[88:92] = pack("<I", link)
                mem.append((nodes[i], bytes(n)))
                link = nodes[i]
            h = bytearray(0x60)
            h[88:92] = pack("<I", link)
            cfg = bytearray(((j * 7 + 0x23) & 0xff) for j in range(0xb00))
            cfg[2614] = cfg_ch
            cfg[2797] = cfg_type
            return case((want,), [
                *_w49_base(snif24=snif24, ret_overrides={"chm_get_band_from_chan": 1,
                                                          "esp_wifi_set_channel": 0}, extra_lay=[
                    (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", head)),
                    (arena + w49.LAYOUT["g_change_ap"][1], pack("<I", change_ap)),
                    (arena + w49.LAYOUT["lock_type"][1], pack("<II", 0, lock)),
                    (arena + w49.LAYOUT["g_config_data"][1], pack("<I", cfg_addr)),
                ]),
                (cfg_addr, bytes(cfg)), (head, bytes(h)), *mem,
            ])

        c = [crc8(m) for m in mac]
        # Unlocked: channel, then type, then crc must all match one node.
        yield _cmp_case([], c[0])                                                  # empty list
        yield _cmp_case([(mac[0], 3, 6)], c[0])                                    # single exact match
        yield _cmp_case([(mac[1], 3, 6), (mac[0], 3, 6)], c[0])                    # second node matches
        yield _cmp_case([(mac[0], 3, 7)], c[0])                                    # channel differs
        yield _cmp_case([(mac[0], 2, 6)], c[0])                                    # type differs
        yield _cmp_case([(mac[1], 3, 6), (mac[0], 3, 11)], c[0])                   # crc node on wrong channel
        yield _cmp_case([(mac[2], 1, 6)], c[3])                                    # no crc match
        yield _cmp_case([(mac[0], 3, 6), (twin, 3, 6)], c[0])                      # two nodes share the crc
        yield _cmp_case([(mac[0], 3, 6), (mac[0], 3, 6)], c[0], lock=1)            # duplicate bssid, locked
        # Locked: type rule (equal, or AP 4 with config 3), then crc, then channel fix.
        yield _cmp_case([(mac[0], 3, 6)], c[0], lock=1)                            # same channel: no fix
        yield _cmp_case([(mac[0], 3, 11)], c[0], lock=1)                           # fix channel 6 -> 11, log
        yield _cmp_case([(mac[0], 3, 1)], c[0], lock=1, snif24=0, cfg_ch=14)       # fix 14 -> 1
        yield _cmp_case([(mac[0], 4, 9)], c[0], lock=1)                            # AP 4 / config 3 accepted
        yield _cmp_case([(mac[0], 4, 6)], c[0], lock=1)                            # AP 4 / config 3, same ch
        yield _cmp_case([(mac[0], 2, 9)], c[0], lock=1)                            # AP 2 / config 3 rejected
        yield _cmp_case([(mac[0], 4, 9)], c[0], lock=1, cfg_type=2)                # AP 4 / config 2 rejected
        yield _cmp_case([(mac[0], 255, 9)], c[0], lock=1)                          # unknown cipher rejected
        yield _cmp_case([(mac[0], 0, 9)], c[0], lock=1, cfg_type=0)                # open AP, equal types
        yield _cmp_case([(mac[1], 3, 9), (mac[0], 3, 4)], c[0], lock=1)            # first type-ok node, crc differs
        yield _cmp_case([(mac[1], 1, 9), (mac[0], 3, 4)], c[0], lock=1)            # first node type mismatch
        yield _cmp_case([(mac[1], 4, 9), (mac[2], 4, 2), (mac[0], 4, 13)], c[0], lock=1)  # 4/3 walk to third
        yield _cmp_case([(mac[1], 3, 6)], c[0], lock=1)                            # no match while locked
        yield _cmp_case([(mac[0], 3, 6)], c[0], lock=2)                            # any nonzero lock word
        # g_change_ap: on C3 every band is 1, so band-2 matches stay 0 and the result is 0.
        yield _cmp_case([], c[0], change_ap=1)
        yield _cmp_case([(mac[0], 3, 6)], c[0], change_ap=1)
        yield _cmp_case([(mac[1], 3, 6), (mac[0], 3, 11), (twin, 2, 1)], c[0], change_ap=1)
        yield _cmp_case([(mac[0], 3, 6)], c[0], change_ap=0x100)                   # only byte 0 is tested

    if name == "KISS_Find_channel_trans":
        # AirKiss transfer-channel search. Only caller: KISS_Find_channel, after
        # frame+52 (addr1) matched AK_Group_bssid, with the promiscuous packet
        # (rx_ctrl: rssi byte 0, sig_len low 12 bits of word +44; 802.11 header
        # at +48: addr2 at +58, seq_ctrl at +70). AP nodes: bssid 0..5, u16 +6,
        # u32 +8, three length history slots +16..+21, last length +22, last
        # sequence +24, next +88. Guide: s16 counter +8 (reset to 0 here, as
        # KISS_Init_guide_glob leaves it), length table +10, rssi +16, bssid +17.
        fr = arena + 0x3200
        guide = arena + 0x3300
        ap_head = arena + 0x3800
        ap1 = arena + 0x3900
        ap2 = arena + 0x3a00
        mac1 = bytes([0x12, 0x34, 0x56, 0x78, 0x9a, 0xbc])
        mac2 = bytes([0x02, 0x11, 0x22, 0x33, 0x44, 0x55])
        other = bytes([0x66, 0x77, 0x88, 0x99, 0xaa, 0xbb])

        def _kfct(chan=6, g30=6, g29=0, g28=0, nodes=(mac1,), src=mac1, length=100,
                  seq=7, node_seq=3, hist=(0, 99, 98, 97), rssi=0xc0, g16=0xb0,
                  gmac=other, g8=0, snif24=0, snif25=0, snif26=0, osi=2,
                  end_ret=0x5a5a):
            fbuf = bytearray(0x100)
            fbuf[0] = rssi
            fbuf[44:48] = pack("<I", 0x12345000 | length)
            fbuf[52:58] = bytes([0x01, 0x00, 0x5e, 0x00, 0x00, 0x01])
            fbuf[58:64] = src
            fbuf[64:70] = mac1
            fbuf[70:72] = pack("<H", (seq << 4) | 3)
            gbuf = bytearray(0x80)
            gbuf[7] = 0x77                                    # neighbour of the counter
            gbuf[8:10] = pack("<h", g8)
            gbuf[10:20] = pack("<5H", 0x1111, 0x2222, 0x3333, 0x4444, 0x5555)
            gbuf[16] = g16
            gbuf[17:23] = gmac
            gbuf[23:26] = bytes([0xe3, 0xe4, 0xe5])
            gbuf[26] = 0xe6
            gbuf[28] = g28
            gbuf[29] = g29
            gbuf[30] = g30
            ah = bytearray(0x80)
            ah[88:92] = pack("<I", ap1 if nodes else 0)
            mem = []
            for i, (addr, mac) in enumerate(zip((ap1, ap2), nodes)):
                nb = bytearray(0x80)
                nb[0:6] = mac
                nb[6:8] = pack("<H", 0xa5a5)
                nb[8:12] = pack("<I", 0xc3c3c3c3)
                nb[14:16] = pack("<H", hist[0])
                nb[16:24] = pack("<4H", *hist)
                nb[24:26] = pack("<H", node_seq)
                nb[88:92] = pack("<I", ap2 if (i == 0 and len(nodes) > 1) else 0)
                mem.append((addr, bytes(nb)))
            writes = _w49_base(
                ret_overrides={"KISS_Find_channel_end": end_ret},
                extra_lay=[
                    (arena + w49.LAYOUT["pAKGuideGlob"][1], pack("<I", guide)),
                    (arena + w49.LAYOUT["pAPListHead"][1], pack("<I", ap_head)),
                    (arena + w49.LAYOUT["SnifGlob"][1],
                     bytes([0, chan] + [0] * 22 + [snif24, snif25, snif26] + [0] * 5)),
                ],
            )
            if osi == 0:
                writes.append((osi_ptr, pack("<I", 0)))
            elif osi == 1:
                writes.append((osi_tbl + 332, pack("<I", 0)))
            return case((fr,), [*writes, (fr, bytes(fbuf)), (guide, bytes(gbuf)),
                                (ap_head, bytes(ah)), *mem])

        # hist = (old h0, h1, h2, last): after the shift the deltas are
        # length - (h1, h2, last).
        for kw in (
            dict(g30=1, g29=1),                                   # channel changed while locked -> end
            dict(g30=1, g29=0, nodes=()),                         # channel changed, unlocked; empty AP list
            dict(g29=1),                                          # locked, channel unchanged: no end call
            dict(nodes=(mac1[:5] + b"\xbd",), src=mac1),          # bssid differs only in its last byte
            dict(nodes=(mac1[:5] + b"\xbd", mac1), src=mac1),
            dict(nodes=(other, mac2), src=mac1),                  # walk two nodes, no match -> memcmp result
            dict(nodes=(other, mac1)),                            # second node matches, success path
            dict(length=63),                                      # too short
            dict(length=126),                                     # too long
            dict(length=64, hist=(0, 63, 62, 61)),                # shortest length accepted
            dict(length=125, hist=(0, 124, 123, 122)),            # longest length accepted
            dict(seq=3, node_seq=3),                              # repeated sequence
            dict(hist=(0, 96, 99, 98)),                           # first delta 4: not close
            dict(hist=(0, 99, 104, 98)),                          # second delta -4: not close
            dict(hist=(0, 99, 98, 103)),                          # third delta -3 close, sum 1 fails
            dict(hist=(0, 99, 99, 98)),                           # deltas 1,1,2: sum 4 fails
            dict(hist=(0, 101, 102, 103)),                        # deltas -1,-2,-3: sum -6, prod -6
            dict(hist=(0, 100, 100, 98)),                         # deltas 0,0,2: sum 2, prod 0 fails
            dict(hist=(0, 102, 102, 98)),                         # deltas -2,-2,2: sum -2, prod 8 fails
            dict(hist=(0, 98, 99, 101)),                          # deltas 2,1,-1: sum 2, prod -2
            dict(hist=(0, 102, 101, 97)),                         # deltas -2,-1,3: sum 0 fails
            dict(hist=(0, 102, 99, 101)),                         # deltas -2,1,-1: sum -2, prod 2
            dict(rssi=0xc0, g16=0xb0, gmac=other),                # new AP, stronger: copy, weak -> timer
            dict(rssi=0xa0, g16=0xb0, gmac=other),                # new AP, weaker, stored rssi nonzero
            dict(rssi=0xa0, g16=0x00, gmac=other),                # new AP, weaker, stored rssi zero -> copy
            dict(rssi=0xc0, g16=0xb0, gmac=mac1),                 # same AP, stronger -> update
            dict(rssi=0xb0, g16=0xb0, gmac=mac1),                 # same AP, equal rssi
            dict(rssi=0xc0, g16=0xb0, gmac=other, snif24=1),      # log right + lock
            dict(rssi=0xc0, g16=0xb0, gmac=mac1, snif24=1),       # log stored + buf + lock
            dict(rssi=0xa0, g16=0xb0, gmac=mac1, snif24=1, osi=0),  # logging, no OS adapter
            dict(rssi=0xa0, g16=0xb0, gmac=other, snif24=1, osi=1),  # logging, no log slot
            dict(rssi=0xa0, g16=0xb0, gmac=mac1, snif24=1, osi=1),
            dict(rssi=0xc0, g16=0xb0, gmac=other, snif24=1, osi=0, g28=0),
            dict(rssi=0xd0, g16=0xb0, gmac=other),                # rssi -48 >= -59 -> end
            dict(rssi=0xc5, g16=0xc5, gmac=mac1),                 # stored -59 exactly -> end
            dict(rssi=0xc4, g16=0xb0, gmac=mac1),                 # -60 -> timer
            dict(snif26=1),                                       # timer suppressed by SnifGlob[26]
            dict(snif25=1),                                       # timer suppressed by SnifGlob[25]
            dict(snif26=2),                                       # SnifGlob[26] != 1 -> timer
            dict(g28=1),                                          # already locked
            dict(g28=1, snif24=1),
            dict(g8=1, rssi=0xc0, g16=0xb0, gmac=other),          # second table slot
            dict(chan=11, g30=3, g29=0, rssi=0xc0, g16=0xb0, gmac=other, snif24=1),
        ):
            yield _kfct(**kw)

    return
    return FALLTHROUGH
