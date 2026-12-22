# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Named scan_parse_beacon profiles (rows of docs/guarded-scan-retirement.md).

A profile is a dict of overrides of the default world: an ordinary 2.4 GHz
beacon from MAC_AP on channel 6 received by a scanning, unconnected station
with SSID "HomeAP" configured. Every callee is a stub (scan_beacon_callbacks);
the knobs choose callee results and the RX descriptor, parsed-IE record,
frame, g_scan, g_ic, NVS, OWE and BSS-node state.
"""
from itertools import product
from struct import pack

import scan_beacon_callbacks as sb
from scan_beacon_callbacks import cfg
from scan_beacon_cases import (MAC_AP, MAC_OTHER, MAC_TRANS, Frame, ab, base_world, ie, parsed_record)

OWE_OUI = bytes.fromhex("506f9a1c")


def owe_ie(bssid=MAC_TRANS, ssid=b"HomeAP-OWE", tail=bytes([81, 6]), length=None):
    payload = OWE_OUI + bssid + bytes([len(ssid)]) + ssid + tail
    element = bytes([221, len(payload) if length is None else length]) + payload
    return element


def node_bytes(mac, seed, **fields):
    data = bytearray(bytes((seed + 7 * i) & 0xff for i in range(1008)))
    data[4:10] = mac
    for off, value in fields.items():
        off = int(off[1:])
        if isinstance(value, bytes):
            data[off:off + len(value)] = value
        else:
            data[off:off + 4] = pack("<I", value)
    return bytes(data)


DEFAULT = dict(
    channel=6, parsed_channel=None, rssi=-45, rx_word=0x2345, rx_flag=1, body_len=0x60, flag=0,
    chinfo_word=0xc0ffee01,
    # callee results
    chan_info=1, in_range=1, auto_mode=0, active=1, hidden=(0,), password=b"", rc=None, rc2=None,
    alloc=True, profile=1, check_bss=0, trans_valid=1, owe_ret=0, opclass=0, owe_chan=0, cur_ch=6,
    # parsed record
    ssid=b"HomeAP", privacy=0, rsn=False, wpa=False, rsnxe=None, ovr=None, p156=None, ext=None, tim=None,
    owe=None, mesh_ie=False, p112=1, p124=3, p125=1, p126=0,
    # global state
    vif=True, vif152=0, vif320=1, ap_node=None, ap_fields=None, scan_type=0, scan_mode=0, scan_state=1,
    probe0=2, probe1=0, probe_len=6, probe_ssid=b"HomeAP", bssid_set=0, probe_bssid=MAC_AP, show_hidden=0,
    ic116=0, ic440=0, ic509=0, ic572=0, ic612=0, ic616=0, ic756=0, ic757=0, ic758=0, wps=None,
    misc_nvs=0, rx_cb=True, nvs_ssid=b"HomeAP", nvs_len=None, nvs_bssid=None, nvs860=0, owe_en=0,
    owe_data=None, mesh_root=0, blacklist=0, probe_bits=0, node_fields=None, rc_fields=None, misc_word0=0,
)


def parse_case(case, **kw):
    unknown = set(kw) - set(DEFAULT)
    assert not unknown, unknown
    p = {**DEFAULT, **kw}
    f = Frame()
    fields = {4: p["parsed_channel"] if p["parsed_channel"] is not None else p["channel"],
              6: 0x0401 | (0x10 if p["privacy"] else 0), 20: p["body_len"] - 12, 112: p["p112"], 114: 0x7788,
              124: p["p124"], 125: p["p125"], 126: p["p126"]}
    fields[36] = f.add("ssid", ie(0, p["ssid"]))
    if p["tim"] is not None:
        fields[24] = f.add("tim", ie(5, p["tim"]))
    if p["wpa"]:
        fields[52] = f.add("wpa", ie(221, bytes.fromhex("0050f201") + bytes(range(16)) if p["wpa"] is True else p["wpa"]))
    if p["rsn"]:
        fields[60] = f.add("rsn", ie(48, bytes(range(1, 19)) if p["rsn"] is True else p["rsn"]))
    if p["mesh_ie"]:
        fields[84] = f.add("mesh", ie(221, bytes(range(1, 61))))
    if p["ext"] is not None:
        fields[120] = f.add("ext", ie(127, p["ext"]))
    if p["owe"] is not None:
        fields[128] = f.add("owe", p["owe"])
    if p["rsnxe"] is not None:
        fields[132] = f.add("rsnxe", ie(244, p["rsnxe"]))
    if p["ovr"] is not None:
        fields[152] = f.add("ovr", ie(221, p["ovr"]))
    if p["p156"] is not None:
        fields[156] = f.add("p156", ie(221, p["p156"]))
    w = base_world(scan_mode=p["scan_mode"], scan_state=p["scan_state"])
    w += f.writes() + parsed_record(fields)
    # RX descriptor
    w.append((ab(sb.RX), bytes(0x40)))
    w.append((ab(sb.RX + 4), pack("<I", ab(sb.EB))))
    w.append((ab(sb.EB), pack("<II", 0x11111111, ab(sb.FRAME))))
    w.append((ab(sb.RX + 16), pack("<I", ab(sb.META))))
    w.append((ab(sb.RX + 22), pack("<Hh", p["body_len"], p["rx_word"])))
    w.append((ab(sb.RX + 44), pack("<I", ab(sb.CHINFO))))
    w.append((ab(sb.META), bytes([p["rssi"] & 0xff])))
    w.append((ab(sb.META + 28), pack("<I", (p["rx_flag"] << 31) | 0x1234)))
    w.append((ab(sb.CHINFO), pack("<II", 0x22222222, p["chinfo_word"]) + bytes([p["channel"]])))
    # callee results
    w.append(cfg("chm_get_chan_info", ab(sb.CHMI) if p["chan_info"] else 0))
    w.append(cfg("ieee80211_regdomain_chan_in_range", p["in_range"]))
    w.append(cfg("sta_support_auto_mode_connect_passive_channel_hidden_ap", p["auto_mode"]))
    w.append(cfg("ieee80211_regdomain_is_active_scan", p["active"]))
    w.append(cfg("scan_check_hidden", *p["hidden"]))
    w.append((ab(sb.PWD), p["password"] + b"\0"))
    w.append(cfg("wifi_sta_get_prof_password", ab(sb.PWD)))
    w.append(cfg("sta_get_owe_data", ab(sb.OWE)))
    rcs = [ab(sb.NODE_B) if p["rc"] else 0]
    if p["rc2"] is not None:
        rcs = [ab(sb.NODE_B) if p["rc2"] else 0] + rcs  # OWE-path search first, then the BSS search
    w.append(cfg("cnx_rc_search", *rcs))
    w.append((ab(sb.CURCH), bytes([p["cur_ch"], 0])))
    w.append(cfg("chm_get_current_channel", ab(sb.CURCH)))
    w.append(cfg("cnx_bss_alloc", ab(sb.NODE_A) if p["alloc"] else 0))
    w.append(cfg("scan_profile_check", p["profile"]))
    w.append(cfg("check_bss_queue", *(p["check_bss"] if isinstance(p["check_bss"], tuple) else (p["check_bss"],))))
    w.append(cfg("scan_owe_trans_bssid_valid", p["trans_valid"]))
    w.append(cfg("scan_parse_owe_opclass_chan", p["owe_ret"]))
    w.append((ab(sb.OWE_OPCLASS), bytes([p["opclass"], p["owe_chan"]])))
    w.append((ab(sb.TSF), pack("<II", 0x89abcdef, 0x01234567)))
    w.append((ab(sb.WPS_FILL), bytes(range(0x30, 0x48))))
    # elements the connected AP's node points at (RSNXE, RSNE override, +956)
    w.append((ab(sb.SCRATCH), ie(244, b"\x01\x02") + bytes(4) + ie(221, b"\x01\x05") + bytes(4) + ie(221, b"\x01\x07")))
    # nodes
    w.append((ab(sb.NODE_A), node_bytes(bytes(6), 0x11, **(p["node_fields"] or {}))))
    w.append((ab(sb.NODE_B), node_bytes(MAC_AP, 0x33, **(p["rc_fields"] or {}))))
    if p["ap_node"] is not None:
        w.append((ab(sb.NODE_C), node_bytes(p["ap_node"], 0x55, **(p["ap_fields"] or {}))))
    w.append((ab(sb.VIF + 228), pack("<I", ab(sb.NODE_C) if p["ap_node"] is not None else 0)))
    if not p["vif"]:
        w.append((ab(sb.IC + 16), pack("<I", 0)))
    w.append((ab(sb.VIF + 152), pack("<I", p["vif152"])))
    w.append((ab(sb.VIF + 320), bytes([p["vif320"]])))
    # g_scan
    w.append((ab(sb.SCAN), pack("<I", p["scan_type"])))
    w.append((ab(sb.SCAN + 116), pack("<I", p["probe_len"]) + p["probe_ssid"].ljust(32, b"\0")))
    w.append((ab(sb.SCAN + 152), bytes([p["probe0"], p["probe1"]])))
    w.append((ab(sb.SCAN + 156), p["probe_bssid"] + bytes([p["bssid_set"], p["show_hidden"]])))
    # g_ic
    ic = sb.IC
    w.append((ab(ic + 116), pack("<I", p["ic116"])))
    w.append((ab(ic + 440), pack("<I", p["ic440"])))
    w.append((ab(ic + 509), bytes([p["ic509"]])))
    w.append((ab(ic + 572), pack("<I", p["ic572"])))
    w.append((ab(ic + 612), pack("<iI", p["ic612"], p["ic616"])))
    w.append((ab(ic + 756), bytes([p["ic756"], p["ic757"], p["ic758"]])))
    if p["wps"] is not None:
        w.append((ab(ic + 444), pack("<I", ab(sb.WPS_TBL) if p["wps"] else 0)))
        if p["wps"] == "nofn":
            w.append((ab(sb.WPS_TBL), pack("<I", 0)))
    w.append((ab(sb.MISC_NVS), pack("<II", p["misc_word0"], p["misc_nvs"])))
    if not p["rx_cb"]:
        w.append((ab(sb.WPA_TBL + 84), pack("<I", 0)))
    # NVS
    nvs_len = len(p["nvs_ssid"]) if p["nvs_len"] is None else p["nvs_len"]
    w.append((ab(sb.NVS + 4), pack("<I", nvs_len) + p["nvs_ssid"].ljust(32, b"\0")))
    if p["nvs_bssid"] is not None:
        w.append((ab(sb.NVS + 146), bytes([1]) + p["nvs_bssid"]))
    w.append((ab(sb.NVS + 860), bytes([p["nvs860"]])))
    w.append((ab(sb.NVS + 1045), bytes([p["owe_en"]])))
    # OWE data
    owe = bytearray(bytes((0x60 + i) & 0xff for i in range(96)))
    for off, value in (p["owe_data"] or {}).items():
        if isinstance(value, bytes):
            owe[off:off + len(value)] = value
        else:
            owe[off:off + 4] = pack("<I", value)
    w.append((ab(sb.OWE), bytes(owe)))
    w.append((ab(0x367c), bytes([p["mesh_root"]])))
    w.append((ab(0x3f8d), bytes([p["blacklist"]])))
    w.append((ab(0x3338), pack("<H", p["probe_bits"])))
    return case((ab(sb.RX), ab(sb.PARSED), p["flag"]), w)


def owe_model(p):
    """(return, written bytes or None) of retail scan_parse_owe_opclass_chan for profile p
    (tools/hook_value_check.py's model): it needs g_wifi_nvs+1045 (owe_en) and an element longer
    than 10 bytes; the SSID length is at +12; two remaining bytes are written, more write (0, 0)."""
    ie_ = p["owe"]
    if not p["owe_en"] or ie_ is None:
        return 0, None
    n = ie_[1]
    if n <= 10 or len(ie_) < 13:
        return 0, None
    ssid = ie_[12]
    if n <= ssid + 10:
        return 0, None
    rem = n - 11 - ssid
    if rem == 1:
        return 0, None
    if rem == 2:
        return 1, (ie_[ssid + 13], ie_[ssid + 14])
    return 1, (0, 0)


def owe_consistent_twin(kw):
    """n80-refresh (2026-12-21): for a profile whose scan_parse_owe_opclass_chan stub result
    (owe_ret, opclass, owe_chan) disagrees with the retail model on its own element bytes, the same
    profile with received-frame element bytes the retail function agrees with the stub on (any
    bytes are in domain). Only for an element that has exactly two remaining bytes after its SSID:
    - owe_ret != 0: those two bytes become (opclass, owe_chan), so the retail function returns 1
      and writes what the stub writes; the element keeps its length, BSSID and SSID;
    - owe_ret == 0: the last byte is dropped (length - 1), so one byte remains and the retail
      function returns 0 and writes nothing, as the stub does;
    - owe_ret == 0 where the retail function returns 1 and writes (0, 0) (no two-byte tail): the
      stub is given that real result instead (owe_ret 1, opclass 0, owe_chan 0).
    None otherwise (no twin)."""
    p = {**DEFAULT, **kw}
    if not p["owe_ret"]:
        # Stub returns 0 (writes nothing) where the retail function would return 1: drop the
        # element's last byte (one byte remains, so the retail function returns 0 and writes nothing).
        ie_ = p["owe"]
        if (owe_model(p)[0] and ie_ is not None and len(ie_) == ie_[1] + 2
                and ie_[1] - 11 - ie_[12] == 2):
            return {**kw, "owe": bytes([ie_[0], ie_[1] - 1]) + ie_[2:-1]}
        if owe_model(p) == (1, (0, 0)):
            # The retail result on these bytes is "1, writes (0, 0)": give the stub that result.
            return {**kw, "owe_ret": 1, "opclass": 0, "owe_chan": 0}
        return None
    want = (1, (p["opclass"], p["owe_chan"]))
    got = owe_model(p)
    if got[0] and got[1] == want[1]:
        return None
    if got != (1, None) and got[0] and p["owe"] is not None and len(p["owe"]) == p["owe"][1] + 2:
        ie_ = p["owe"]
        if ie_[1] - 11 - ie_[12] == 2:
            return {**kw, "owe": ie_[:-2] + bytes([p["opclass"], p["owe_chan"]])}
    return None


def cases(case):
    profiles = []

    def P(**kw):
        profiles.append(kw)
        return parse_case(case, **kw)

    yield from _cases(P)
    # In-domain twins of the profiles hook-audit2 labelled for the OWE stub (domain_overrides.json),
    # appended after every other case so the labelled indices stay put.
    for kw in profiles:
        twin = owe_consistent_twin(kw)
        if twin is not None:
            yield parse_case(case, **twin)


def _cases(P):
    # --- ordinary passive/active scan, new BSS ------------------------------------
    yield P()                                             # new BSS, profile match, passive wildcard
    yield P(profile=0)                                    # not our profile
    yield P(rc=True)                                      # repeat/update of a known BSS
    yield P(alloc=False)                                  # cnx_bss_alloc() fails
    yield P(alloc=False, blacklist=1)
    # --- channel checks -----------------------------------------------------------
    yield P(in_range=0)                                   # out-of-range channel
    yield P(in_range=7)                                   # non-boolean "in range" is kept
    yield P(parsed_channel=11)                            # DS channel != RX channel (channel mismatch)
    for ch, bits, active in product((1, 6, 13, 14, 0, 15, 36, 37, 40, 52, 64, 68, 100, 101, 104, 108, 112, 116, 120, 124,
                                     128, 132, 144, 145, 149, 150, 153, 165, 177, 178, 200),
                                    (0, 0xffff), (0, 1)):
        yield P(channel=ch, auto_mode=1, probe_bits=bits, active=active)
    # --- hidden SSIDs and show_hidden ---------------------------------------------
    for hidden, show, ssid in product((0, 1, 3), (0, 1), (b"", b"\0\0\0", b"HomeAP")):
        yield P(hidden=(hidden,), show_hidden=show, ssid=ssid)
    yield P(hidden=(1,), ap_node=MAC_AP, vif320=5)          # hidden, BSSID of the connected AP
    yield P(hidden=(1,), ap_node=MAC_OTHER, vif320=5)
    yield P(hidden=(1,), vif=False, show_hidden=1)
    # --- scan state, HT 20/40 coexistence, extended capabilities ------------------
    for state, flag, coex in product((0, 1, 5), (0, 1), (0, 1, 3)):
        yield P(scan_state=state, flag=flag, ic572=coex)
    for ext in (bytes(8), bytes(9), bytes([0] * 8 + [0x40]), bytes([0] * 8 + [0xbf]), bytes([0xff] * 10), b""):
        yield P(ext=ext)
    # --- probe SSID / BSSID matching (active scan for a specific SSID/BSSID) ------
    for probe0, probe1, bssid_set, plen, pssid, pbssid, stype, cbss in product(
            (0, 1, 2), (0, 1, 2), (0, 1, 2), (6, 5, 7), (b"HomeAP", b"HomeAQ"), (MAC_AP, MAC_OTHER), (0, 1024), (0, 1)):
        if probe0 and (probe1, bssid_set, plen, pssid, pbssid, stype, cbss) != (1, 1, 6, b"HomeAP", MAC_AP, 0, 0):
            continue
        yield P(probe0=probe0, probe1=probe1, bssid_set=bssid_set, probe_len=plen, probe_ssid=pssid,
                probe_bssid=pbssid, scan_type=stype, check_bss=cbss)
    # --- WPS and the management RX callback ---------------------------------------
    for wps, misc in product((None, False, "nofn", True), (0, 1)):
        yield P(wps=wps, misc_nvs=misc)
    for rx_cb, flag, mask, state, matched in product((True, False), (0, 1), (0, 1 << 5, 1 << 8), (0, 1), (0, 1)):
        yield P(rx_cb=rx_cb, flag=flag, ic616=mask, scan_state=state, probe1=1 if matched else 0,
                bssid_set=0, probe0=0)
    # --- configured SSID / BSSID --------------------------------------------------
    for nvs_len in (0, 0xffffffff, 1, 6, 32):
        yield P(nvs_len=nvs_len)
    for nvs_ssid, ssid, hidden in product((b"HomeAP", b"Other!"), (b"HomeAP", b"Other!", b""), (0, 1)):
        yield P(nvs_ssid=nvs_ssid, ssid=ssid, hidden=(hidden,), show_hidden=1)
    for nvs_bssid, hidden, ap, v320 in product((None, MAC_AP, MAC_OTHER), (0, 1), (None, MAC_AP, MAC_OTHER), (1, 5)):
        yield P(nvs_bssid=nvs_bssid, nvs_ssid=b"Other!", hidden=(hidden,), show_hidden=1, ap_node=ap, vif320=v320)
    yield P(scan_mode=3)
    yield P(scan_mode=2)
    yield P(scan_mode=2, nvs860=1)
    # --- STA state, encryption policy ---------------------------------------------
    for v320 in (0, 1, 2, 3, 4, 5, 6, 0xfb, 0xfd):
        yield P(vif320=v320, ap_node=MAC_OTHER)
    for pw, ic440, ic756, privacy, mesh in product((b"", b"pw"), (0, 1), (0, 1), (0, 1), (0, 1)):
        yield P(password=pw, ic440=ic440, ic756=ic756, privacy=privacy, ic116=mesh)
    # --- connected STA: security of the AP must stay the same ---------------------
    rsn_ie = bytes(range(1, 19))
    wpa_ie = bytes.fromhex("0050f201") + bytes(range(16))
    for ic509, ap in product((0, 10, 11, 12, 13), (None, MAC_AP)):
        yield P(vif320=5, ic509=ic509, ap_node=ap)
    good = {"_829": bytes([20]) + ie(48, rsn_ie), "_48": bytes([22]), "_51": ie(221, wpa_ie),
            "_824": ab(sb.SCRATCH), "_952": ab(sb.SCRATCH + 8), "_956": ab(sb.SCRATCH + 16)}
    nofield = {"_829": bytes([0]), "_48": bytes([0]), "_824": 0, "_952": 0, "_956": 0}
    for rsn, wpa, x, o, q in product((False, True), (False, True), (None, b"\x01\x02", b"\x09\x02"),
                                     (None, b"\x01\x05", b"\x09\x05"), (None, b"\x01\x07", b"\x09\x07")):
        for fields in (good, nofield):
            yield P(vif320=5, ap_node=MAC_AP, ap_fields=fields, rsn=rsn_ie if rsn else False,
                    wpa=wpa_ie if wpa else False, rsnxe=x, ovr=o, p156=q, alloc=False)
    for which in ("_829", "_51"):
        bad = dict(good)
        bad[which] = (bytes([20]) + ie(48, rsn_ie[:-1] + b"\xff")) if which == "_829" else ie(221, wpa_ie[:-1] + b"\xff")
        yield P(vif320=5, ap_node=MAC_AP, ap_fields=bad, rsn=rsn_ie, wpa=wpa_ie, alloc=False)
    # --- the RSSI-low event for an existing node (connected) ----------------------
    for thr, node_rssi, v320 in product((0, -60, -40), (-70, -50, -40), (1, 5)):
        yield P(rc=True, ic612=thr, rc_fields={"_164": bytes([node_rssi & 0xff])}, vif320=v320, ap_node=MAC_AP,
                ap_fields=nofield)
    for tim in (None, bytes([0, 3, 0, 0]), bytes([9, 9, 1, 0x80])):
        yield P(rc=True, tim=tim)
    # --- profile check / blacklist / mesh / timers --------------------------------
    for profile, bl, rc, mesh, root, mesh_ie in product((0, 1), (0, 1), (False, True), (0, 1), (0, 1), (False, True)):
        yield P(profile=profile, blacklist=bl, rc=rc, ic116=mesh, mesh_root=root, mesh_ie=mesh_ie)
    yield P(profile=0, ap_node=MAC_AP, vif320=5, hidden=(1,), ap_fields=nofield)
    # --- after insertion: BSSID/profile match, terminate flag ---------------------
    for nvs_bssid, stype, owe_en, owe_present in product((None, MAC_AP, MAC_OTHER), (0, 1024, 0x401), (0, 1), (False, True)):
        yield P(nvs_bssid=nvs_bssid, scan_type=stype, owe_en=owe_en,
                owe=owe_ie() if owe_present else None, password=b"")
    for vif152, v320 in product((0, 1), (1, 5)):
        yield P(vif152=vif152, vif320=v320, ap_node=MAC_AP, ap_fields=nofield)
    # mutation-sweep gaps: scan type bit 0 alone, a node whose byte 10 has bit 0 clear, WPS gated by
    # the g_misc_nvs word (its byte 3 is not part of it)
    for stype in (1, 0x400, 0x401):
        yield P(probe0=0, probe1=1, scan_type=stype)
        yield P(nvs_bssid=MAC_AP, scan_type=stype)
    yield P(node_fields={"_10": bytes([0x10])})
    yield P(rc=True, rc_fields={"_10": bytes([0x10])})
    yield P(wps=True, misc_nvs=0, misc_word0=0xff000000)
    yield P(wps=True, misc_nvs=1, misc_word0=0)
    # hidden but not a transition, existing node (node+812 / +973 cleared)
    for rc, nvs_bssid in product((False, True), (None, MAC_AP)):
        yield P(hidden=(1,), show_hidden=1, rc=rc, rc_fields={"_973": bytes([9])}, node_fields={"_973": bytes([9])},
                nvs_bssid=nvs_bssid, nvs_ssid=b"Other!")
    yield from owe_cases(P)


def owe_cases(P):
    """OWE transition: the open BSS carries the OWE BSS (and vice versa)."""
    open_ok = dict(owe_en=1, owe=owe_ie(), ssid=b"HomeAP", rsn=False)
    # OWE IE variants on the open BSS: absent, short, one-byte remainder, valid, extra length
    for element in (None, bytes([221, 4]) + OWE_OUI, bytes([221, 10]) + OWE_OUI + MAC_TRANS,
                    owe_ie(tail=b""), owe_ie(tail=bytes([81])), owe_ie(), owe_ie(tail=bytes([81, 6, 0])),
                    owe_ie(ssid=b"HomeAP", tail=bytes([81, 6])), owe_ie(ssid=b"A" * 40, tail=b""),
                    owe_ie(ssid=b"", tail=b""), owe_ie(length=11), owe_ie(length=10)):
        for owe_en, hidden in product((0, 1), (0, 1)):
            yield P(owe_en=owe_en, owe=element, hidden=(hidden,))
    # the open BSS SSID must be the configured one, RSN absent, non-empty
    for ssid, rsn, nvs_ssid in ((b"HomeAP", False, b"HomeAP"), (b"HomeAP", True, b"HomeAP"), (b"Other!", False, b"HomeAP"),
                                (b"HomeA", False, b"HomeAP"), (b"", False, b"HomeAP")):
        yield P(**{**open_ok, "ssid": ssid, "rsn": rsn, "nvs_ssid": nvs_ssid})
    # transition BSSID validity (null, group, self and distinct are judged by the stub's result)
    for valid, v320, vif152, ic758 in product((0, 1), (1, 5), (0, 1), (0, 1, 2, 3)):
        yield P(**open_ok, trans_valid=valid, vif320=v320, vif152=vif152, ic758=ic758,
                owe_data={72: MAC_TRANS, 78: MAC_AP}, ap_node=MAC_AP, ap_fields={"_829": bytes([0]), "_48": bytes([0]),
                                                                          "_824": 0, "_952": 0, "_956": 0})
    # stored OWE data bssids: match / mismatch for both pairs
    for b72, b78, ic758, vif152 in product((MAC_TRANS, MAC_OTHER), (MAC_AP, MAC_OTHER), (0, 2, 3), (0, 1)):
        yield P(**open_ok, owe_data={72: b72, 78: b78}, ic758=ic758, vif152=vif152)
    # the OWE SSID equals the configured SSID: rejected
    yield P(**{**open_ok, "owe": owe_ie(ssid=b"HomeAP")})
    yield P(**{**open_ok, "owe": owe_ie(ssid=b"HomeAQ")})
    # first sighting: store OWE data, search the OWE BSS node
    for rc2, ssid_len in product((False, True), (6, 32, 33, 40)):
        yield P(**{**open_ok, "owe": owe_ie(ssid=b"S" * ssid_len, tail=b"")}, rc2=rc2, cur_ch=11)
    # the OWE (RSN, hidden) BSS carrying the open BSS
    owe_bss = dict(owe_en=1, owe=owe_ie(bssid=MAC_OTHER, ssid=b"HomeAP"), ssid=b"", rsn=True, hidden=(1, 5))
    for show, hidden2, rsn in product((0, 1), ((1, 5), (1, 0), (0, 0)), (False, True)):
        yield P(**{**owe_bss, "show_hidden": show, "hidden": hidden2, "rsn": rsn})
    for owe_ssid, valid, v320, vif152, ic758 in product((b"HomeAP", b"HomeAQ", b"HomeA"), (0, 1), (1, 5), (0, 1), (0, 1, 3)):
        yield P(**{**owe_bss, "owe": owe_ie(bssid=MAC_OTHER, ssid=owe_ssid)}, trans_valid=valid, vif320=v320,
                vif152=vif152, ic758=ic758, owe_data={72: MAC_AP, 78: MAC_OTHER}, ap_node=MAC_AP,
                ap_fields={"_829": bytes([0]), "_48": bytes([0]), "_824": 0, "_952": 0, "_956": 0})
    for b72, b78, ic758, vif152 in product((MAC_AP, MAC_TRANS), (MAC_OTHER, MAC_TRANS), (0, 1, 2, 3), (0, 1)):
        yield P(**owe_bss, owe_data={72: b72, 78: b78}, ic758=ic758, vif152=vif152)
    for element in (bytes([221, 4]) + OWE_OUI, owe_ie(bssid=MAC_OTHER, ssid=b"", tail=b""),
                    owe_ie(bssid=MAC_OTHER, ssid=b"HomeAP", length=17),
                    owe_ie(bssid=MAC_OTHER, ssid=b"HomeAP", length=16)):
        yield P(**{**owe_bss, "owe": element})
    # s8 (transition) path into insertion: password, scan mode, queue, opclass
    for pw, mode, cbss, (ret, opclass), hidden in product((b"", b"pw"), (0, 3), (0, 1), ((0, 0), (1, 81), (1, 115), (1, 0)), (0, 1)):
        yield P(**open_ok, password=pw, scan_mode=mode, check_bss=cbss, owe_ret=ret, opclass=opclass, owe_chan=6,
                hidden=(hidden, 1))
    # s8 path into the profile/insertion path: configured BSSID vs beacon and node BSSID, terminate flag,
    # scanning state, RX-management mask
    for nvs_bssid, node_mac, stype, state, mask in product((None, MAC_AP, MAC_OTHER), (bytes(6), MAC_OTHER), (0, 1024),
                                                          (0, 1), (0, 1 << 8)):
        yield P(**open_ok, owe_ret=1, opclass=115, owe_chan=6, nvs_bssid=nvs_bssid, node_fields={"_4": node_mac},
                scan_type=stype, scan_state=state, ic616=mask)
    # hidden open BSS on the transition path: STA state decides whether it is kept
    for v320, show in product((0, 1, 4, 5), (0, 1)):
        yield P(**open_ok, hidden=(1, 0), vif320=v320, show_hidden=show, ap_node=MAC_OTHER)
    # OWE SSID exactly one byte short (len == ssid_len + 10), 31/32/33-byte OWE SSIDs, 1-byte open SSID
    yield P(**{**open_ok, "owe": owe_ie(tail=b"", length=10 + len(b"HomeAP-OWE"))})
    for n in (31, 32, 33):
        yield P(**{**open_ok, "owe": owe_ie(ssid=b"S" * n, tail=b"")})
    yield P(**{**open_ok, "ssid": b"H", "nvs_ssid": b"H"})
    yield P(**{**open_ok, "ssid": b"", "nvs_ssid": b"", "nvs_len": 0})
    # OWE enabled and element present outside a transition pair: the scan-queue path still runs
    # for scan_mode 3 and is cut short otherwise
    for mode in (0, 2, 3, 4):
        yield P(owe_en=1, owe=owe_ie(), ssid=b"Other!", scan_mode=mode, probe0=0)
    # OWE enabled, element present, but not a transition beacon: dropped unless scan_mode 3
    for mode in (0, 3):
        yield P(owe_en=1, owe=owe_ie(), ssid=b"Other!", scan_mode=mode)
    # insertion with an OWE BSS: the OWE BSSID is copied into the node
    for hidden, ic758, owe78, olen in product((0, 1), (0, 1), (MAC_OTHER, bytes(6)), (6, 32, 33, 40)):
        yield P(**{**owe_bss, "hidden": (1, hidden)}, owe_data={0: olen, 72: MAC_AP, 78: owe78}, ic758=ic758,
                profile=1, vif152=0, vif320=1)
