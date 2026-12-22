# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Named retail-ABI profiles for scan_parse_beacon, scan_add_ssid and scan_add_ssid_do.

The world is built from one default ordinary-Wi-Fi state (STA interface up, WPA
supplicant callbacks registered, scan running) and a profile of overrides. Each
profile names the row of docs/guarded-scan-retirement.md it exercises where
there is one. Supported input domain (checked against retail, see the README of
this family in scan_beacon_callbacks.py):

* g_ic.sta_vif and g_ic.wpa_cb (+0x1b4) are non-NULL: both are dereferenced
  without a check at the end of scan_add_ssid_do and in scan_parse_beacon's
  profile path; esp_wifi_init registers the WPA callbacks before any scan.
* Element pointers in the parsed record point into the frame and their length
  bytes are within it (ieee80211_parse_beacon only stores elements it has
  bounds-checked). Retail never re-checks them.
* The scan queue is well formed: tail is the last node, or &head when empty.
"""
from itertools import product
from struct import pack

import scan_beacon_callbacks as sb
from scan_beacon_callbacks import cfg

A = sb.ARENA


def ab(off):
    return A + off


MAC_AP = bytes.fromhex("10223344556a")
MAC_OTHER = bytes.fromhex("10223344556b")
MAC_TRANS = bytes.fromhex("2a2233445566")

# struct wpa_ie_data as the supplicant's parser fills it (36 bytes used here)
def wpa_data(proto=0, pairwise=0, group=0, key_mgmt=0, caps=0, tail=0):
    return pack("<IIIIIIIII", proto, pairwise, group, key_mgmt, caps, tail, 0x51, 0x52, 0x53)


def ie(eid, payload):
    return bytes([eid, len(payload)]) + payload


class Frame:
    """A beacon frame in FRAME with elements laid out sequentially from offset 36."""

    def __init__(self, bssid=MAC_AP, ta=None, subtype=0x80):
        self.data = bytearray(36)
        self.data[0] = subtype
        self.data[10:16] = ta if ta is not None else bssid
        self.data[16:22] = bssid
        self.data[24:32] = bytes(range(0xa0, 0xa8))  # timestamp
        self.data[32:34] = pack("<H", 100)
        self.data[34:36] = pack("<H", 0x0401)
        self.elements = {}

    def add(self, key, element):
        off = len(self.data)
        self.data += element
        self.elements[key] = sb.FRAME + off
        return ab(sb.FRAME + off)

    def writes(self):
        assert len(self.data) <= 0x200
        return [(ab(sb.FRAME), bytes(self.data))]


def base_world(scan_mode=0, scan_state=1, nchan_mode=3):
    """Arena state shared by every case: callbacks, tables, empty queue."""
    w = []
    w.append((ab(sb.CFG), bytes(sb.HEAP_NEXT - sb.CFG + 0x1e0)))  # results, counters and parameters
    w.append((ab(sb.HEAP_NEXT), pack("<I", ab(sb.HEAP))))
    w.append((ab(sb.OSI_PTR), pack("<I", ab(sb.OSI))))
    w.append((ab(sb.LOCK), pack("<I", 0x3fc81234)))
    for off, name in sb.OSI_SLOTS.items():
        w.append((ab(sb.OSI + off), pack("<I", sb.cb_addr(name))))
    w.append((ab(sb.G_SCAN_PTR), pack("<I", ab(sb.SCAN))))
    w.append((ab(sb.G_CHM_PTR), pack("<I", ab(sb.CHM))))
    w.append((ab(sb.MISC_NVS_PTR), pack("<I", ab(sb.MISC_NVS))))
    # g_ic
    ic = sb.IC
    w.append((ab(ic + 16), pack("<I", ab(sb.VIF))))
    w.append((ab(ic + 116), pack("<I", 0)))
    w.append((ab(ic + 0x130), pack("<II", 0, ab(ic + 0x130))))
    w.append((ab(ic + 436), pack("<I", ab(sb.WPA_TBL))))
    w.append((ab(ic + 440), pack("<I", 0)))
    w.append((ab(ic + 444), pack("<I", 0)))
    w.append((ab(ic + 509), bytes([0])))
    w.append((ab(ic + 572), pack("<I", 0)))
    w.append((ab(ic + 612), pack("<I", 0)))
    w.append((ab(ic + 616), pack("<I", 0)))
    w.append((ab(ic + 628), pack("<I", ab(sb.WAPI_TBL))))
    w.append((ab(ic + 756), bytes([0, 0, 0])))
    # WPA / WAPI / WPS callback tables
    w.append((ab(sb.WPA_TBL), bytes(112)))
    w.append((ab(sb.WPA_TBL + 60), pack("<I", sb.cb_addr("wpa_parse_ie"))))
    w.append((ab(sb.WPA_TBL + 84), pack("<I", sb.cb_addr("rx_mgmt_cb"))))
    w.append((ab(sb.WPA_TBL + 108), pack("<I", sb.cb_addr("wpa_parse_ie_alt"))))
    w.append((ab(sb.WAPI_TBL), pack("<II", 0, sb.cb_addr("wapi_parse_ie"))))
    w.append((ab(sb.WPS_TBL), pack("<I", sb.cb_addr("wps_scan_cb"))))
    w.append((ab(sb.MISC_NVS), pack("<III", 0, 0, 0)))
    # STA interface: not connected, scanning
    w.append((ab(sb.VIF + 152), pack("<I", 0)))
    w.append((ab(sb.VIF + 228), pack("<I", 0)))
    w.append((ab(sb.VIF + 320), bytes([1])))
    # g_scan
    scan = bytearray(0x11c)
    scan[0:4] = pack("<I", 0)
    scan[68] = scan_mode
    scan[70] = scan_state
    scan[152:154] = bytes([2, 0])  # wildcard probe slot 0, slot 1 unused
    scan[163] = 0
    w.append((ab(sb.SCAN), bytes(scan)))
    w.append((ab(0x3344), pack("<H", 0)))  # scannum
    w.append((ab(0x3338), bytes(8)))       # passive_scan_send_probereq
    w.append((ab(0x3be8), pack("<I", 0)))  # g_mesh_init_ps_type
    w.append((ab(0x367c), bytes([0])))     # g_mesh_is_root
    w.append((ab(0x3f84), bytes([0])))     # g_authmode_incompatible
    w.append((ab(0x3f8d), bytes([0])))     # g_in_blacklist_scanned_again
    # NVS: configured SSID "HomeAP", no BSSID, OWE off
    w.append((ab(sb.NVS + 4), pack("<I", 6) + b"HomeAP".ljust(32, b"\0")))
    w.append((ab(sb.NVS + 146), bytes([0]) + bytes(6)))
    w.append((ab(sb.NVS + 860), bytes([0])))
    w.append((ab(sb.NVS + 1045), bytes([0])))
    return w


def parsed_record(fields):
    """The ieee80211_parse_beacon output: {offset: value}; pointers default to NULL."""
    rec = bytearray(0xa0)
    for off, value in fields.items():
        if isinstance(value, bytes):
            rec[off:off + len(value)] = value
        elif off in (4, 112, 124, 125, 126, 148):
            rec[off] = value
        elif off in (6, 114):
            rec[off:off + 2] = pack("<H", value)
        else:
            rec[off:off + 4] = pack("<I", value)
    return [(ab(sb.PARSED), bytes(rec))]


# ---------------------------------------------------------------- scan_add_ssid_do

KEYMGMT = (0, 0x2, 0x40, 0x42, 0x100, 0x102, 0x142, 0x400, 0x800, 0x4000000, 0x1, 0x81, 0x80, 0xa0, 0x20,
           0x22, 0x1000, 0x1002, 0x20000, 0x20002, 0x400000, 0x400002, 0x800000, 0x800002, 0x800100,
           0x800102, 0x800400, 0x880, 0x8000, 0x200, 0x101, 0x81000, 0x1080,
           0x402, 0x442, 0x802, 0x800402, 0x800802, 0x4000002, 0x4000400, 0x4000102, 0x502, 0x800c00)


def add_ssid_do_case(case, *, scan_mode=0, g_scan_null=False, hidden=0, ssid=b"HomeAP", ht=None,
                     wpa=None, rsn=None, ovr=None, wapi=None, tbl=True, tbl60=True, tbl108=True,
                     wapi_tbl=True, wapi4=True, privacy=0, wps=False, rates=None, xrates=False,
                     htcap=False, p148=0, country=False, rxcb=True, vif320=1, entry_in_ic=False,
                     rssi=-40, rx_word=0x1234, rx_flag=1, records=None, results=None, trailer=None):
    f = Frame()
    fields = {4: 6, 6: 0x0401 | (0x10 if privacy else 0), 20: 0x55, 112: 1, 114: 0xbeef, 148: p148}
    fields[36] = f.add("ssid", ie(0, ssid))
    if rates is not None:
        fields[40] = f.add("rates", ie(1, bytes(rates)))
        if trailer is not None:
            f.add("trailer", trailer)   # the element right after the rates: catches an over-long scan
    if xrates:
        fields[44] = f.add("xrates", ie(50, bytes([0x30, 0x48, 0x60, 0x6c])))
    if htcap:
        fields[68] = f.add("htcap", ie(45, bytes(26)))
    if ht is not None:
        fields[72] = f.add("htop", ht)
    if wps:
        fields[80] = f.add("wps", ie(221, bytes.fromhex("0050f204") + b"\x10\x4a\x00\x01\x10"))
    if country:
        fields[32] = f.add("country", ie(7, b"US \x01\x0b\x14"))
    parsers = []  # call order: WPA, RSN, override, WAPI
    for key, off, spec, eid in (("wpa", 52, wpa, 221), ("rsn", 60, rsn, 48), ("ovr", 152, ovr, 221), ("wapi", 56, wapi, 68)):
        if spec is None:
            continue
        payload = bytes(spec.get("len", 20))
        fields[off] = f.add(key, ie(eid, payload))
        parsers.append((key, spec))
    w = base_world(scan_mode=scan_mode)
    w += f.writes() + parsed_record(fields)
    if g_scan_null:
        w.append((ab(sb.G_SCAN_PTR), pack("<I", 0)))
    if not tbl:
        w.append((ab(sb.IC + 436), pack("<I", 0)))
    if not tbl60:
        w.append((ab(sb.WPA_TBL + 60), pack("<I", 0)))
    if not tbl108:
        w.append((ab(sb.WPA_TBL + 108), pack("<I", 0)))
    if not rxcb:
        w.append((ab(sb.WPA_TBL + 84), pack("<I", 0)))
    if not wapi_tbl:
        w.append((ab(sb.IC + 628), pack("<I", 0)))
    if not wapi4:
        w.append((ab(sb.WAPI_TBL + 4), pack("<I", 0)))
    w.append((ab(sb.VIF + 320), bytes([vif320])))
    # parser outputs in call order and their results
    seq = 0
    rets = {"wpa_parse_ie": [], "wpa_parse_ie_alt": [], "wapi_parse_ie": []}
    for key, spec in parsers:
        w.append((ab(sb.PARSE_OUT + sb.PARSE_RECORD * seq), spec.get("data", wpa_data())))
        seq += 1
        fn = "wapi_parse_ie" if key == "wapi" else ("wpa_parse_ie_alt" if scan_mode == 3 and tbl108 else "wpa_parse_ie")
        rets[fn].append(spec.get("ret", 0))
    for fn, values in rets.items():
        if values:
            w.append(cfg(fn, *values))
    w.append(cfg("scan_check_hidden", hidden))
    for name, values in (results or {}).items():
        w.append(cfg(name, *values))
    entry = ab(sb.IC + 0xd0) if entry_in_ic else ab(sb.HEAP)
    if not entry_in_ic:
        w.append((entry, bytes(range(96))))  # a recycled heap block: retail must clear what it reads back
    return case((entry, ab(sb.FRAME), ab(sb.PARSED), rssi & 0xffffffff, rx_word & 0xffffffff, rx_flag), w)


def add_ssid_do_cases(case):
    # Element plumbing: absent / table missing / alternate parser / failure for each IE.
    ok = wpa_data(2, 16, 16, 2, 0)
    for scan_mode in (0, 3):
        yield add_ssid_do_case(case, scan_mode=scan_mode)
        for key in ("wpa", "rsn", "ovr", "wapi"):
            for ret in (0, 1, -3):
                yield add_ssid_do_case(case, scan_mode=scan_mode, **{key: {"data": wpa_data(1 if key == "wpa" else 2, 8, 8, 2, 0x40), "ret": ret}})
            yield add_ssid_do_case(case, scan_mode=scan_mode, tbl60=False, **{key: {"data": ok}})
            yield add_ssid_do_case(case, scan_mode=scan_mode, tbl108=False, **{key: {"data": ok}})
        yield add_ssid_do_case(case, scan_mode=scan_mode, wapi_tbl=False, wapi={"data": ok})
        yield add_ssid_do_case(case, scan_mode=scan_mode, wapi4=False, wapi={"data": ok})
        yield add_ssid_do_case(case, scan_mode=scan_mode, wpa={"data": wpa_data(1, 8, 8, 2)},
                               rsn={"data": wpa_data(2, 16, 16, 0x100, 0x80)},
                               ovr={"data": wpa_data(2, 16, 16, 0x400, 0xc0)},
                               wapi={"data": wpa_data(0x10, 0, 0, 0x1000), "len": 254})
    yield add_ssid_do_case(case, g_scan_null=True, rsn={"data": ok})
    # SSID: visible, hidden (empty and all-zero), over-long (strncpy past 32 bytes)
    for hidden, ssid in ((0, b"HomeAP"), (1, b""), (1, b"\0\0\0\0"), (0, b"A" * 32), (0, b"AB\0CD"), (0, b"")):
        yield add_ssid_do_case(case, hidden=hidden, ssid=ssid)
    # HT operation: secondary-channel offset, vendor HT element, absent
    # (byte 3 of the element is the second HT-information byte; a vendor element is offset by its 4-byte header)
    for ht in (ie(61, bytes([6, 0, 0, 0]) + bytes(18)), ie(61, bytes([6, 5, 0, 0]) + bytes(18)),
               ie(61, bytes([6, 7, 0, 0]) + bytes(18)), ie(61, bytes([6, 6, 0, 0]) + bytes(18)),
               ie(61, bytes([6, 4, 0, 0]) + bytes(18)), ie(61, bytes([6, 0xfd, 0, 0]) + bytes(18)),
               ie(221, bytes.fromhex("00904c34") + bytes([6, 5, 0, 0]) + bytes(18)),
               ie(221, bytes.fromhex("00904c34") + bytes([6, 7, 0, 0]) + bytes(18)),
               ie(221, bytes.fromhex("00904c34") + bytes([6, 1, 0, 0]) + bytes(18)),
               ie(221, bytes.fromhex("00904c34") + bytes([6, 0, 0, 0]) + bytes(18))):
        yield add_ssid_do_case(case, ht=ht)
    # PHY mode: rates, extended rates, HT capabilities, parsed[148]
    for rates, xrates, htcap, p148 in ((None, False, False, 0), ([0x82, 0x84, 0x8b, 0x96], False, False, 0),
                                       ([0x82, 0x0c, 0x12], True, False, 0), ([0x8c, 0x98], False, True, 0),
                                       ([0x02, 0x04], True, True, 0), ([], False, False, 0),
                                       ([0x82], True, True, 1), (None, False, False, 2)):
        yield add_ssid_do_case(case, rates=rates, xrates=xrates, htcap=htcap, p148=p148)
    # rate scan boundaries: 12 rates without an 11b/11g marker, the length byte itself would match,
    # markers in second place, rates 0x0d/0x8d (not 12 under the 0x7f mask), a marker right after
    for rates, trailer in (([0x02, 0x04, 0x0b, 0x16, 0x24, 0x30, 0x48, 0x60, 0x6c, 0x12, 0x18, 0x8b], None),
                           ([0x04, 0x82, 0x0c], None), ([0x8d], None), ([0x0d, 0x02], None),
                           ([0x02, 0x04], ie(12, b"\x82")), ([0x02], ie(0x82, b"\x0c"))):
        yield add_ssid_do_case(case, rates=rates, trailer=trailer)
    # RSN element absent while the override and WPA elements make proto 3: the RSN AKM and
    # capability words read back must be the zeroed ones
    for scan_mode, okm, ocaps in product((0, 3), (0x400, 0x402), (0x80, 0xc0, 0)):
        yield add_ssid_do_case(case, scan_mode=scan_mode, wpa={"data": wpa_data(1, 16, 16, 2)},
                               ovr={"data": wpa_data(2, 16, 16, okm, ocaps)})
        yield add_ssid_do_case(case, scan_mode=scan_mode, wpa={"data": wpa_data(1, 16, 16, 2)},
                               rsn={"data": wpa_data(2, 16, 16, 0x142, 0x80), "ret": 1},
                               ovr={"data": wpa_data(2, 16, 16, okm, ocaps)})
    # WPS, country, rx-management callback, interface state, entry inside g_ic
    yield add_ssid_do_case(case, wps=True, country=True)
    yield add_ssid_do_case(case, rxcb=False)
    yield add_ssid_do_case(case, vif320=5)
    yield add_ssid_do_case(case, entry_in_ic=True, rssi=-90, rx_word=-2, rx_flag=0)
    yield add_ssid_do_case(case, rssi=127, rx_word=0x7fff)
    # Security classification: open/WEP, then the RSN/WPA key-management tree.
    for scan_mode, privacy in product((0, 3), (0, 1)):
        yield add_ssid_do_case(case, scan_mode=scan_mode, privacy=privacy)
    for scan_mode, proto, km, caps, (pw, grp) in product(
            (0, 3), (1, 2, 3, 4), KEYMGMT, (0, 0x40, 0x80, 0xc0), ((16, 16), (3, 16), (16, 3))):
        yield add_ssid_do_case(case, scan_mode=scan_mode, rsn={"data": wpa_data(proto, pw, grp, km, caps)})
    # RSNE override: its key management joins the RSN AKMs, its capabilities replace them
    for scan_mode, proto, km, okm, ocaps in product((0, 3), (2, 3), (0x2, 0x100, 0x42, 0x400), (0x100, 0x2, 0x400, 0x800000),
                                                    (0, 0x40, 0x80, 0xc0)):
        yield add_ssid_do_case(case, scan_mode=scan_mode, rsn={"data": wpa_data(proto, 16, 16, km, 0)},
                               ovr={"data": wpa_data(2, 16, 16, okm, ocaps)})
    # WPA + RSN: proto bits from both elements, pairwise/group from the last
    for scan_mode, km in product((0, 3), (0x2, 0x100, 0x102, 0x1, 0x81)):
        yield add_ssid_do_case(case, scan_mode=scan_mode, wpa={"data": wpa_data(1, 8, 8, 2)},
                               rsn={"data": wpa_data(2, 16, 3, km, 0x80)})


# ---------------------------------------------------------------- scan_add_ssid

def queue_writes(rssis, tail_index=None):
    """Pre-existing queue nodes in QUEUE with the given RSSIs, in list order."""
    w = []
    nodes = [ab(sb.QUEUE + 96 * i) for i in range(len(rssis))]
    for i, (node, r) in enumerate(zip(nodes, rssis)):
        data = bytearray(bytes((0x40 + i + j) & 0xff for j in range(96)))
        data[0:4] = pack("<I", nodes[i + 1] if i + 1 < len(nodes) else 0)
        data[45] = r & 0xff
        data[52:60] = bytes(8)
        w.append((node, bytes(data)))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else ab(sb.IC + 0x130)
    w.append((ab(sb.IC + 0x130), pack("<II", head, tail)))
    w.append((ab(0x3344), pack("<H", len(rssis))))
    return w


def add_ssid_case(case, *, rssis=(), new_rssi=-50, limit=0, scannum=None, zfail=0, mesh=0, mesh_ie=False,
                  mesh_ps_ie=False, mesh_ps=0, mesh_assoc=False, owe=0, owe_ie=False, owe_ret=1, owe_chan=6,
                  owe_opclass=81, cap=1, rx_word=0x1234, rx_flag=1, raw_tail=None, owe_tail=bytes([81, 6])):
    f = Frame()
    fields = {4: 6, 112: 3}
    fields[36] = f.add("ssid", ie(0, b"HomeAP"))
    if mesh_ie:
        fields[84] = f.add("mesh", ie(221, bytes(range(1, 61))))
    if mesh_ps_ie:
        fields[108] = 1
    if mesh_assoc:
        fields[104] = f.add("massoc", ie(221, bytes(range(0x70, 0x7b))))
    if owe_ie:
        fields[128] = f.add("owe", ie(221, bytes.fromhex("506f9a1c") + MAC_TRANS + bytes([4]) + b"OWE!" + owe_tail))
    w = base_world()
    w += f.writes() + parsed_record(fields)
    w += queue_writes(list(rssis))
    if scannum is not None:
        w.append((ab(0x3344), pack("<H", scannum)))
    if raw_tail is not None:
        w.append((ab(sb.IC + 0x134), pack("<I", raw_tail)))
    w.append((ab(sb.SCAN + 282), bytes([limit])))
    w.append((ab(sb.ZALLOC_FAIL), pack("<I", zfail)))
    w.append((ab(sb.IC + 116), pack("<I", mesh)))
    w.append((ab(0x3be8), pack("<I", mesh_ps)))
    w.append((ab(sb.NVS + 1045), bytes([owe])))
    w.append(cfg("scan_parse_owe_opclass_chan", owe_ret))
    w.append((ab(sb.OWE_OPCLASS), bytes([owe_opclass, owe_chan])))
    return case((ab(sb.FRAME), ab(sb.PARSED), new_rssi & 0xffffffff, rx_word & 0xffffffff, rx_flag, cap), w)


def add_ssid_cases(case):
    # allocation failure of the entry itself
    yield add_ssid_case(case, zfail=1)
    # insertion order: empty, first, last, middle, equal RSSI (existing entries first)
    for rssis, new in (((), -50), ((-40,), -50), ((-60,), -50), ((-40, -60), -50), ((-50,), -50),
                       ((-30, -50, -50, -70), -50), ((-50, -50), -50), ((127, -128), 0), ((-128,), 127)):
        yield add_ssid_case(case, rssis=rssis, new_rssi=new)
    # max_scan_ap_num: below, at and above the limit; eviction of the tail (possibly the new entry)
    for rssis, new, limit, num in (((-40, -60), -50, 3, None), ((-40, -60), -50, 2, None), ((-40, -60), -70, 2, None),
                                   ((-40, -60, -80), -50, 2, None), ((-40,), -50, 1, None), ((-40,), -30, 1, None),
                                   ((), -50, 1, None), ((-40, -60), -50, 2, 7), ((-40, -60), -50, 9, 1),
                                   ((-40, -45, -60, -65, -80), -50, 5, None), ((-40, -45, -60, -65, -80), -90, 5, None),
                                   ((-40, -60), -50, 255, 0xffff), ((-40, -60), -50, 0, 0xffff)):
        yield add_ssid_case(case, rssis=rssis, new_rssi=new, limit=limit, scannum=num)
    # scannum above the queue length: the only (new) node is evicted again
    yield add_ssid_case(case, rssis=(), limit=1, scannum=3)
    # mesh information elements: ps-type match/mismatch, allocation failures
    for mesh, mesh_ie, ps_ie, ps, assoc, zfail in product((0, 1), (False, True), (False, True), (0, 1), (False, True), (0, 2, 4)):
        if not mesh and (ps_ie or ps or assoc or zfail):
            continue
        yield add_ssid_case(case, mesh=mesh, mesh_ie=mesh_ie, mesh_ps_ie=ps_ie, mesh_ps=ps, mesh_assoc=assoc, zfail=zfail,
                            rssis=(-40,))
    # OWE transition: disabled, IE absent, parse failure (entry freed), channel zero / non-zero
    for owe, owe_ie, ret, chan in ((0, True, 1, 6), (1, False, 1, 6), (1, True, 0, 6), (1, True, 1, 0), (1, True, 1, 6),
                                   (1, True, 7, 11)):
        yield add_ssid_case(case, owe=owe, owe_ie=owe_ie, owe_ret=ret, owe_chan=chan, rssis=(-40,))
    # mesh allocations followed by an OWE parse failure (retail leaks the mesh copies)
    yield add_ssid_case(case, mesh=1, mesh_ie=True, mesh_assoc=True, owe=1, owe_ie=True, owe_ret=0)
    # capability / rx arguments are forwarded unchanged
    yield add_ssid_case(case, cap=0, rx_word=-1, rx_flag=0, rssis=(-40,))
    yield add_ssid_case(case, cap=0xffffffff, rx_word=0x7fff, rx_flag=0xffffffff, new_rssi=-128)
    # n80-refresh (2026-12-21): in-domain twins of the four OWE cases hook-audit2 labelled
    # (domain_overrides.json): the element's bytes after the SSID are set so the retail
    # scan_parse_owe_opclass_chan agrees with the stub (tools/hook_value_check.py): one byte left
    # returns 0 and writes nothing; two bytes (81, chan) return 1 and write them. Received-frame
    # content, any bytes in domain. Appended last so the labelled indices stay put.
    for ret, chan, tail in ((0, 6, bytes([81])), (1, 0, bytes([81, 0])), (7, 11, bytes([81, 11]))):
        yield add_ssid_case(case, owe=1, owe_ie=True, owe_ret=ret, owe_chan=chan, rssis=(-40,), owe_tail=tail)
    yield add_ssid_case(case, mesh=1, mesh_ie=True, mesh_assoc=True, owe=1, owe_ie=True, owe_ret=0,
                        owe_tail=bytes([81]))


def cases(name, arena, nvs, ic, case):
    assert arena == A and ic == ab(sb.IC) and nvs == ab(sb.NVS)
    if name == "free_bss_info":
        yield case((0,), base_world())
        entry = ab(sb.HEAP)
        first = entry + 0x100
        second = entry + 0x180
        for first_pointer, second_pointer in ((0, 0), (first, 0), (0, second), (first, second)):
            body = bytearray(96)
            body[52:56] = pack("<I", first_pointer)
            body[56:60] = pack("<I", second_pointer)
            yield case((entry,), [*base_world(), (entry, bytes(body)), (first, bytes(32)), (second, bytes(32))])
    elif name == "scan_add_ssid_do":
        yield from add_ssid_do_cases(case)
    elif name == "scan_add_ssid":
        yield from add_ssid_cases(case)
    elif name == "scan_parse_beacon":
        import scan_beacon_parse_cases
        yield from scan_beacon_parse_cases.cases(case)
    else:
        raise ValueError(name)
