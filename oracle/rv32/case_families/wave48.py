# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave48', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave48_callbacks as w48
    nargs = 0 if params == "void" else len(params.split(","))
    osi_ptr = arena + 0x840
    nvs_ptr = arena + 0x810
    ic_base = arena + 0x20
    nvs_obj = arena + 0x1600
    lock_addr = arena + 0x2000
    mtver_addr = arena + 0x2004
    chm_addr = arena + 0x2010
    txinfo_addr = arena + 0x2200
    osi_tbl = arena + 0x2400
    peer_node = arena + 0x2700
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    menu_addr = arena + 0x3740
    oui_addr = arena + 0x3880
    gmt_addr = arena + 0x3d80
    tbl_writes = (
        [(osi_ptr, pack("<I", osi_tbl)), (nvs_ptr, pack("<I", nvs_obj))]
        + [(osi_tbl + i * 4, pack("<I", w48.ADDR_MAP[f"osi_slot_{i * 4}"])) for i in range(128)]
    )
    ptr_map = {
        "esp_now_add_peer": (0,), "esp_now_del_peer": (0,), "esp_now_fetch_peer": (1,),
        "esp_now_get_peer": (0, 1), "esp_now_get_peer_num": (0,), "esp_now_get_user_oui": (0,),
        "esp_now_get_version": (0,), "esp_now_is_peer_exist": (0,), "esp_now_mod_peer": (0,),
        "esp_now_remain_on_channel": (0,),
        "esp_now_send": (0, 1), "esp_now_set_peer_rate_config": (0, 1), "esp_now_set_pmk": (0,),
        "esp_now_set_user_oui": (0,), "esp_now_switch_channel_tx": (0, 1),
        "mt_add_peer": (0,), "mt_clear_lmk": (0,), "mt_copy_peer": (0, 1), "mt_del_peer": (0,),
        "mt_fetch_peer": (1,), "mt_get_key_idx.constprop.0": (0,), "mt_get_lmk": (0, 1),
        "mt_get_peer": (0, 1), "mt_get_peer_info": (0, 1), "mt_get_peer_num": (0,),
        "mt_get_user_oui": (0,), "mt_get_version": (0,), "mt_is_peer_exist": (0,),
        "mt_mod_peer": (0,), "mt_recv_cb": (0, 1), "mt_send": (0, 1), "mt_send_cb": (0,),
        "mt_set_lmk": (0, 1), "mt_set_peer_rate_config": (0, 1), "mt_set_pmk": (0,),
        "mt_set_user_oui": (0,),
    }
    ptrs = ptr_map.get(name, ())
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
        (7, 250, 2, 250, 0xaa, 0),
        (0, 0, 0, 0, 0xff, 0),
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
                raw_list[p_idx] = 0 if (idx_c == 0 and name not in ("mt_clear_lmk", "mt_copy_peer", "mt_get_key_idx.constprop.0", "mt_get_lmk", "mt_set_lmk", "mt_send_cb")) else bufs[bi % len(bufs)]
        raw_args = tuple(raw_list[:nargs])
        # g_mt layout: +28 is peer list head, +48 recv_cb, +52 send_cb
        gmt_ba = bytearray(bytes([0]) * 60)
        if name != "mt_deinit":
            gmt_ba[0:4] = pack("<I", w48.ADDR_MAP["mt_fp_0"] if (idx_c & 1) else 0)
            gmt_ba[4:8] = pack("<I", w48.ADDR_MAP["mt_fp_4"] if (idx_c & 1) else 0)
            gmt_ba[8:12] = pack("<I", w48.ADDR_MAP["mt_fp_8"] if (idx_c & 1) else 0)
            gmt_ba[12:16] = pack("<I", w48.ADDR_MAP["mt_fp_12"] if (idx_c & 1) else 0)
            gmt_ba[28:32] = pack("<I", peer_node if (idx_c & 1) else 0)
        gmt_ba[48:52] = pack("<I", w48.ADDR_MAP["mt_fp_0"] if (idx_c & 1) else 0)
        gmt_ba[52:56] = pack("<I", w48.ADDR_MAP["mt_fp_4"] if (idx_c & 1) else 0)
        # peer_node: next=0 at +0, +4, +20=vap ptr (bufs[4]), +10=mac
        pn_ba = bytearray(bytes([0]) * 0x80)
        pn_ba[8:16] = bytes([(p_fill + i) & 0xff for i in range(8)])
        pn_ba[20:24] = pack("<I", bufs[4])
        ic_ba = bytearray(bytes([p_fill & 3]) * 0x200)
        ic_ba[16:24] = pack("<II", bufs[4], bufs[5])
        ccmp_ba = b"".join(pack("<I", w48.ADDR_MAP[f"mt_fp_{i * 4}"]) for i in range(16))
        ret_writes = [(w48.RET_MAP[cb], pack("<I", ret_v)) for cb in w48.CALLBACKS if cb not in ("wifi_log", "chm_get_current_channel", "ieee80211_get_tx_info_from_eb")]
        ret_writes.append((w48.RET_MAP["osi_slot_360"], pack("<I", 1 if (idx_c & 1) else 0)))
        ret_writes.append((w48.RET_MAP["osi_slot_372"], pack("<I", 1 if (idx_c & 1) else 0)))
        ret_writes.append((w48.RET_MAP["ieee80211_mt_key_is_mask_zero"], pack("<I", 1)))
        if name == "r_bigHexInversion256":
            raw_args = (bufs[0], bufs[1])
            bh = pack("<8III", 3 + 2 * (idx_c & 3), 0, 0, 0, 0, 0, 0, 0, 1, 0) + bytes(0x160 - 40)
            buf_writes = [(bufs[0], bh), *[(b, bytes(0x160)) for b in bufs[1:]]]
            yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w54.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
            continue
        buf_writes = [(b, bytes(((i * 23 + idx_c * 19 + bi * 7 + p_fill) & 0xff) for i in range(0x160))) for bi, b in enumerate(bufs)]
        if name in ("mt_clear_lmk", "mt_set_lmk", "mt_copy_peer"):
            b0 = bytearray(buf_writes[0][1])
            b0[0:8] = pack("<II", 0, 0)
            b0[20:24] = pack("<I", bufs[4])
            buf_writes[0] = (bufs[0], bytes(b0))
            b1 = bytearray(buf_writes[1][1])
            b1[0:8] = pack("<II", 0, 0)
            b1[20:24] = pack("<I", bufs[4])
            buf_writes[1] = (bufs[1], bytes(b1))
        writes = [
            *tbl_writes,
            (lock_addr, pack("<I", 0x402080 if (idx_c != 0) else 0)),
            (mtver_addr, pack("<I", 2)),
            (chm_addr, pack("<I", chm_addr + 0x10) + bytes([idx_c & 0xf, 0, 0, 0] * 12)),
            (txinfo_addr, bytes([p_fill] * 64)),
            (ic_base, bytes(ic_ba)),
            (arena + 0x37c0, ccmp_ba),
            (arena + 0x3f40, ccmp_ba),
            (nvs_obj, bytes([p_fill & 7] * 0x400)),
            (menu_addr, bytes([p_fill & 3] * 64)),
            (oui_addr, b"\x18\xfe\x34"),
            (gmt_addr, bytes(gmt_ba)),
            (peer_node, bytes(pn_ba)),
            *buf_writes,
            *ret_writes,
        ]
        if idx_c == 1:
            base_writes = writes  # lock created, peer list populated
            base_peer_mac = bytes(pn_ba[10:16])
        yield case(raw_args, writes)
    # Targeted cases for the espnow.o entry points whose bodies the generic
    # sweep above never reaches past the init check: callbacks get
    # per-case return values on top of the idx_c == 1 state.
    def ret(callback, value):
        return (w48.RET_MAP[callback], pack("<I", value & 0xffffffff))
    inited = [ret("ieee80211_espnow_get_init_flag", 1), ret("wifi_init_completed", 1)]
    extra = []
    if name in ("esp_now_add_peer", "esp_now_unregister_send_cb"):
        # Audit A-1222, pre-init entry (evidence/c3-snowball-08/audit-a1222/libespnow): before
        # esp_wifi_init registers the OS adapter, g_osi_funcs_p is NULL and g_espnow_lock is NULL, so
        # the entry loads the mutex-create slot from address 0x4c (76(NULL)). PMP entry 0 makes that
        # a load access fault on the C3 (PROOF-P-abort-pmp-null.md); verify.FAULT_TARGETS grades it.
        extra.append(((bufs[0],) if name == "esp_now_add_peer" else (),
                      [(osi_ptr, pack("<I", 0)), (lock_addr, pack("<I", 0)),
                       ret("ieee80211_espnow_get_init_flag", 0), ret("wifi_init_completed", 0)]))
    if name == "esp_now_send":
        # broadcast: fetch ok + send fails, fetch finds nothing, malloc fails; unicast
        for fetch, send, alloc in ((0, 5, 1), (1, 0, 1), (0, 5, 0)):
            extra.append(((0, bufs[1], 10), [ret("mt_fetch_peer", fetch), ret("mt_send", send),
                                              ret("osi_slot_360", alloc)]))
        extra.append(((bufs[0], bufs[1], 10), [ret("mt_send", 0x3069)]))
        # broadcast over two unicast peers: fetch OK, OK, then not found. Only
        # the first fetch restarts from the head (from_head = 0 after a send).
        extra.append(((0, bufs[1], 10), [ret("mt_fetch_peer", w48.fetch_then_end(2)),
                                          ret("mt_send", 0), ret("osi_slot_360", 1)]))
    if name == "mt_send":
        # esp_now_send passes a peer address (its own or one from
        # mt_fetch_peer), the payload and its length. The first listed peer
        # misses; the second matches dest at +10 and supplies channel (+8),
        # interface (+9) and rate-config pointer (+24) for the vendor action.
        second = bufs[3]
        mac = bytes.fromhex("02 11 22 33 44 55")
        def _send(chan=0, home=0, send_cb=1, result=0, length=10, head=peer_node, ifidx=1,
                  dest=mac, data=bufs[1], rate_cfg=bufs[5]):
            return ((bufs[0], data, length), [
                (gmt_addr + 28, pack("<I", head)),
                (gmt_addr + 52, pack("<I", w48.ADDR_MAP["mt_fp_4"] if send_cb else 0)),
                (peer_node, pack("<I", second)),
                (second, pack("<IIBB6sIII", 0, 0, chan, ifidx, mac, 0, 0, rate_cfg)),
                (arena + 0x828, pack("<I", chm_addr + 0x10)),  # g_chm
                (chm_addr + 0x10 + 80, bytes([home])),
                (bufs[0], dest),
                ret("ieee80211_send_action_vendor_spec", result)])
        for length in (1470, 1471):
            extra.append(_send(length=length))
        extra.append(_send(data=0))
        extra.append(_send(head=0))
        extra.append(_send(dest=b"\x02\x11\x22\x33\x44\x56"))
        for chan, home in ((6, 6), (6, 1), (1, 6)):
            extra.append(_send(chan=chan, home=home))
        extra.append(_send(send_cb=0, ifidx=0, rate_cfg=0))
        # No send callback beside a flash-resident receive callback (+48) and
        # a configured wake window (+56): only the +52 word decides the flag.
        no_cb = _send(send_cb=0)
        extra.append((no_cb[0], [*no_cb[1], (gmt_addr + 48, pack("<I", 0x42001234)),
                                 (gmt_addr + 56, pack("<I", 0x00320019))]))
        for result in (257, -1, 0x3004, 0x3005, 256, 258, -2, 5):
            extra.append(_send(result=result))
        # libespnow stub audit: results retail ieee80211_send_action_vendor_spec really returns above
        # ESP_ERR_NO_MEM other than 0x3004 (the 0x120 -> 0x5c arm); the out-of-set ones above are
        # labelled beyond domain (targets._w48_stub_domain).
        for result in (0x3002, 0x3012):
            extra.append(_send(result=result))
    if name == "esp_now_set_peer_rate_config":
        extra.append(((bufs[0], 0), []))
        extra.append(((0, bufs[1]), []))
        for phymode, rate in ((0, 41), (0, 42), (0, 10), (3, 10), (7, 1), (1, 43), (1, 5)):
            for sta_lr, ap_lr in ((0, 0), (1, 0), (0, 1)):
                for found in (0, 1):
                    extra.append(((bufs[0], bufs[1]), [
                        (bufs[1], pack("<IIBB", phymode, rate, 0, 0)),
                        (nvs_obj + 1185, bytes([sta_lr])), (nvs_obj + 1341, bytes([ap_lr])),
                        ret("mt_get_peer", found), ret("mt_set_peer_rate_config", 0x55),
                        ret("osi_slot_360", 1)]))
        extra.append(((bufs[0], bufs[1]), [(bufs[1], pack("<IIBB", 1, 5, 0, 0)), ret("osi_slot_360", 0)]))
        # evidence/c3-snowball-02: phymode 0 (accepted only with rate 41/42 and a long-range
        # NVS byte set) with the found peer's ifidx (esp_now_peer_info_t +24, filled by
        # mt_get_peer) STA (0), SoftAP (1) or neither (2), against the STA and SoftAP
        # long-range bytes: the 0x1f0 and 0x23c tests.
        for ifidx in (0, 1, 2):
            for sta_lr, ap_lr in ((1, 0), (0, 1), (1, 1)):
                extra.append(((bufs[0], bufs[1]), [
                    (bufs[1], pack("<IIBB", 0, 41, 0, 0)),
                    (nvs_obj + 1185, bytes([sta_lr])), (nvs_obj + 1341, bytes([ap_lr])),
                    ret("mt_get_peer", w48.peer_found(ifidx)), ret("mt_set_peer_rate_config", 0x55),
                    ret("osi_slot_360", 1)]))
    if name == "esp_now_switch_channel_tx":
        for data_len, peer, alloc in ((0, 1, 1), (1471, 1, 1), (1470, 1, 1), (10, 0, 1),
                                      (10, 1, 0), (10, 1, 1), (37, 1, 1)):
            extra.append(((bufs[0],), [
                (bufs[0] + 24, pack("<H", data_len)),
                ret("mt_get_peer_info", peer_node if peer else 0),
                ret("osi_slot_372", alloc), ret("ieee80211_ioctl", 0x99)]))
        extra.append(((0,), []))
        # evidence/c3-snowball-02: the first _wifi_zalloc succeeds and a later one fails (0x18c).
        for successes in (1, 2):
            extra.append(((bufs[0],), [
                (bufs[0] + 24, pack("<H", 10)),
                ret("mt_get_peer_info", peer_node),
                ret("osi_slot_372", w48.alloc_then_fail(successes)), ret("ieee80211_ioctl", 0x99)]))
    if name == "mt_get_key_idx.constprop.0":
        # evidence/c3-snowball-02: ieee80211_mt_key_is_mask answers per call (call_bits):
        # index 24 free on iface 0 but used on iface 1 (0x28), then free on both; used on both
        # once, then free; and every index used on iface 1 only.
        for bits in (0b0010, 0b001110, 0b0101):
            extra.append(((bufs[0],), [(arena + w48.CALLBITS_OFF, pack("<I", bits)),
                                       ret("ieee80211_mt_key_is_mask", w48.call_bits())]))
        extra.append(((bufs[0],), [(arena + w48.CALLBITS_OFF, pack("<I", 0xaaaaaaaa)),
                                   ret("ieee80211_mt_key_is_mask", w48.call_bits())]))
    if name == "mt_fetch_peer":
        # esp_now_fetch_peer and esp_now_send's broadcast loop: (from_head,
        # out). List A (unicast) -> B (multicast, skipped) -> C (unicast);
        # g_mt + 44 is the fetch cursor.
        a, b, c = peer_node, bufs[2], bufs[3]
        def _fetch(restart, cursor, first=0x02, last=0x06):
            return ((restart, bufs[0]), [
                (gmt_addr + 28, pack("<IIII", a, c, 3, 0)), (gmt_addr + 44, pack("<I", cursor)),
                (a, pack("<IIBB6s", b, 0, 1, 0, bytes([first, 1, 2, 3, 4, 5]))),
                (b, pack("<IIBB6s", c, a, 1, 0, bytes([0x03, 1, 2, 3, 4, 6]))),
                (c, pack("<IIBB6s", 0, b, 1, 0, bytes([last, 1, 2, 3, 4, 7])))])
        extra.append(_fetch(1, 0))
        extra.append(_fetch(1, c, first=0x01))
        extra.append(_fetch(0, b))
        extra.append(_fetch(0, c))
        extra.append(_fetch(0, a))
        extra.append(_fetch(0, 0))
        extra.append(_fetch(0, b, last=0x07))
        extra.append(_fetch(1, b, first=0x01, last=0x05))
    if name == "mt_copy_peer":
        # mt_fetch_peer copies a listed peer into esp_now_peer_info_t: MAC,
        # LMK decrypted from key state +168, channel, ifidx, encrypt, priv.
        dst, src, state = bufs[0], bufs[1], bufs[4]
        def _copy(key=1, crypto=1, crypt_ret=0):
            return ((dst, src), [
                (src, pack("<IIBB6sIII", 0, 0, 9, 1, bytes.fromhex("02 a1 b2 c3 d4 e5"), 0x5a5a1234,
                           state if key else 0, 0x00c0ffee)),
                (state + 168, bytes(range(0x70, 0x80)) + b"\x10\x03\x05"),
                (arena + 0x37c0 + 20, pack("<I", w48.ADDR_MAP["mt_fp_20"] if crypto else 0)),
                ret("mt_fp_20", crypt_ret)])
        extra.append(_copy())
        extra.append(_copy(crypt_ret=1))
        extra.append(_copy(crypto=0))
        extra.append(_copy(key=0))
    if name == "esp_now_remain_on_channel":
        for opmode, alloc in ((2, 1), (1, 1), (0, 1), (2, 0)):
            extra.append(((bufs[0],), [(nvs_obj, bytes([opmode])), ret("osi_slot_372", alloc),
                                       ret("ieee80211_ioctl", 0x99)]))
        extra.append(((0,), []))
    if name == "mt_send_cb":
        # pp's TX-done callback (registered by mt_init with pp_register_tx_cb):
        # a NULL eb, an eb without a descriptor (+44), and a complete eb, each
        # with the user send callback (g_mt + 52) installed; then none installed.
        eb = bufs[2]
        for arg, desc, send_cb in ((0, 0, 1), (eb, 0, 1), (eb, bufs[3], 1), (eb + 0x40, bufs[3], 1),
                                   (eb, bufs[3], 0)):
            extra.append(((arg, 0x11), [
                (gmt_addr + 52, pack("<I", w48.ADDR_MAP["mt_fp_4"] if send_cb else 0)),
                (eb + 44, pack("<I", desc)), (eb + 0x40 + 44, pack("<I", desc))]))
    if name == "esp_now_get_peer_num":
        # First call after Wi-Fi init and before ESP-NOW init. The new mutex
        # must be published, taken, and released even when the getter fails.
        extra.append(((bufs[0],), [(lock_addr, pack("<I", 0)),
                                   ret("osi_slot_76", bufs[2]),
                                   ret("ieee80211_espnow_get_init_flag", 0)]))
    if name == "mt_deinit":
        # Teardown walks a populated list and releases the encrypted peer's
        # two allocations before freeing the node. The second peer has neither.
        second, key, rate = bufs[:3]
        extra.append(((), [
            (gmt_addr + 28, pack("<IIiiI", peer_node, second, 2, 1, second)),
            (peer_node, pack("<IIBB6sIII", second, 0, 6, 0,
                             bytes.fromhex("02 11 22 33 44 55"), 0, key, rate)),
            (second, pack("<IIBB6sIII", 0, peer_node, 6, 0,
                          bytes.fromhex("02 11 22 33 44 56"), 0, 0, 0)),
        ]))
    if name == "mt_deinit":
        # HANG_TARGETS cases (coordinator ruling 2026-12-18): states that concurrent esp_now_*
        # calls can leave, each reaching an invariant-failure log and `j .` in both images.
        # g_mt: +28 head, +32 tail, +36 peer count, +40 encrypted count.
        node, key, rate = bufs[:3]
        unkeyed = pack("<IIBB6sIII", 0, 0, 6, 0, bytes.fromhex("02 11 22 33 44 57"), 0, 0, 0)
        keyed = pack("<IIBB6sIII", 0, 0, 6, 0, bytes.fromhex("02 11 22 33 44 58"), 0, key, rate)
        # 0x5e, count high: two overlapping removals lose one decrement (list empty, count 1).
        extra.append(((), [(gmt_addr + 28, pack("<IIii", 0, 0, 1, 0))]))
        # 0x5e, count low: two overlapping additions lose one increment (one peer, count 0;
        # the walk takes it to -1).
        extra.append(((), [(gmt_addr + 28, pack("<IIii", node, node, 0, 0)), (node, unkeyed)]))
        # 0xee, encrypted count high: overlapping removals of encrypted peers (list empty, 1).
        extra.append(((), [(gmt_addr + 28, pack("<IIii", 0, 0, 0, 1))]))
        # 0xee, encrypted count low: overlapping additions of encrypted peers (one encrypted
        # peer, encrypted count 0; the walk takes it to -1).
        extra.append(((), [(gmt_addr + 28, pack("<IIii", node, node, 1, 0)), (node, keyed)]))
        # 0x13c: an addition for an interface-0 peer has set its key-mask bit (mt_set_lmk) but
        # not yet linked the peer when deinit runs: list and counts agree, mask 0 is not zero.
        extra.append(((), [(arena + w48.CALLBITS_OFF, pack("<I", 0b00)),
                           ret("ieee80211_mt_key_is_mask_zero", w48.call_bits())]))
        # 0x186: the same for an interface-1 peer: mask 0 is zero, mask 1 is not.
        extra.append(((), [(arena + w48.CALLBITS_OFF, pack("<I", 0b01)),
                           ret("ieee80211_mt_key_is_mask_zero", w48.call_bits())]))
    if name == "mt_get_peer_num":
        # The existing list has one unencrypted peer. Distinct counters let
        # the memory comparison distinguish the two output fields.
        extra.append(((bufs[0],), [(gmt_addr + 32, pack("<III", peer_node, 1, 0))]))
    if name == "mt_set_lmk":
        # Callers: mt_add_peer passes (peer, info + 6, 0) to allocate a key
        # slot; mt_mod_peer passes reuse != 0 to rewrite the key in place.
        # peer +9 is the interface (0 STA, 1 SoftAP), +20 the key state.
        lmk = bytes(range(0x40, 0x50))
        def _lmk(reuse, iface=0, kidx=2, crypto=1, crypt_ret=0, pmf=0):
            return ((bufs[0], bufs[1], reuse), [
                (bufs[0] + 9, bytes([iface])), (bufs[0] + 20, pack("<I", bufs[4])),
                (bufs[1], lmk),
                (arena + 0x37c0 + 16, pack("<I", w48.ADDR_MAP["mt_fp_16"] if crypto else 0)),
                ret("mt_fp_16", crypt_ret), ret("mt_get_key_idx.constprop.0", kidx),
                ret("esp_wifi_sta_pmf_enabled", pmf), ret("wifi_ap_pmf_enabled", pmf)])
        for iface in (0, 1, 2):
            for pmf in (0, 1):
                extra.append(_lmk(0, iface=iface, pmf=pmf, kidx=3 + iface))
        extra.append(_lmk(0, kidx=0xffff))
        extra.append(_lmk(0, kidx=0xfffe))
        extra.append(_lmk(0, crypt_ret=1))
        extra.append(_lmk(0, crypto=0))
        extra.append(_lmk(1, iface=1, pmf=1))
        extra.append(_lmk(1, crypto=0))
    if name == "esp_now_init":
        for privacy, ipc, init in ((1, 0, 0), (1, 7, 0), (1, 0, 3), (0, 0, 0)):
            extra.append(((), [(menu_addr + 0x61, bytes([privacy])),
                               ret("ieee80211_espnow_get_init_flag", 0),
                               ret("esp_wifi_ipc_internal", ipc), ret("mt_init", init)]))
    # Lookups by MAC: the generic buffers never match the listed peer, so
    # add a matching address (peer_node +10, list head == tail) and a miss.
    lookup_args = {
        "mt_get_peer_info": (bufs[0],), "mt_get_lmk": (bufs[0], bufs[1]),
        "mt_get_peer": (bufs[0], bufs[1]), "mt_is_peer_exist": (bufs[0],),
        "mt_del_peer": (bufs[0],),
    }
    if name in lookup_args:
        peer_mac = base_peer_mac
        for mac, priv, rate_cfg, channel in ((peer_mac, bufs[3], bufs[5], 0),
                                             (peer_mac, 0, 0, 0x11),
                                             (b"\x02" + peer_mac[1:], 0, 0, 0)):
            extra.append((lookup_args[name], [
                (gmt_addr + 32, pack("<I", peer_node)), (gmt_addr + 36, pack("<II", 1, 1)),
                (peer_node + 8, bytes([channel])),
                (peer_node + 16, pack("<I", priv)), (peer_node + 24, pack("<I", rate_cfg)),
                (bufs[0], mac)]))
    if name == "mt_del_peer":
        # esp_now_del_peer passes the address under the ESP-NOW lock. A
        # three-node doubly linked list (+0 next, +4 prev, +10 MAC, +20 key
        # state, +24 rate config) with g_mt head +28, tail +32, total +36,
        # encrypted +40 and fetch cursor +44.
        nodes = (peer_node, bufs[2], bufs[3])
        macs = [bytes([0x02, 0x11, 0x22, 0x33, 0x44, 0x50 + i]) for i in range(3)]
        def _del(target, count=3, cursor=None, key=1, rate=1, mac=None):
            used = nodes[:count]
            writes = [(gmt_addr + 28, pack("<IIIII", used[0], used[-1], count, 2,
                                            used[0] if cursor is None else cursor))]
            for i, node in enumerate(used):
                nxt = used[i + 1] if i + 1 < count else 0
                prv = used[i - 1] if i > 0 else 0
                own = i == target
                # Channel 1..3 and a RAM-resident priv pointer, as esp_now_add_peer stores.
                writes.append((node, pack("<IIBB6sIII", nxt, prv, 1 + i, 0, macs[i], 0x3fc81230 + i,
                                          bufs[4] if own and key else 0,
                                          bufs[5] if own and rate else 0)))
            writes.append((bufs[0], macs[target] if mac is None else mac))
            return ((bufs[0],), writes)
        for target in range(3):
            extra.append(_del(target, cursor=nodes[target]))
            extra.append(_del(target, cursor=nodes[(target + 1) % 3], key=0))
        extra.append(_del(1, rate=0))
        extra.append(_del(0, key=0, rate=0))
        extra.append(_del(0, count=1, cursor=nodes[0]))
        extra.append(_del(1, count=2, cursor=0))
        extra.append(_del(0, mac=b"\x02\x11\x22\x33\x44\x5f"))
    if name == "mt_mod_peer":
        pmac = base_peer_mac
        def _mod_info(mac, ifidx=0, chan=6, enc=0, priv=0x1234):
            b = bytearray(40)
            b[0:6] = mac
            b[6:22] = bytes(range(16))
            b[22] = chan
            b[24:28] = pack("<I", ifidx)
            b[28] = enc
            b[32:36] = pack("<I", priv)
            return bytes(b)
        extra.append(((0,), []))
        # 2-node list miss
        extra.append(((bufs[0],), [
            (peer_node, pack("<I", bufs[3])), (bufs[3], pack("<I", 0)),
            (bufs[0], _mod_info(b"\xfe" * 6))]))
        # Encrypted peer: same ifidx + keep enc; diff ifidx + key_idx==0xffff; diff ifidx + ok + keep enc; same ifidx + disable enc
        for ifidx, kidx, enc, lmk_r in ((0, 1, 1, 0), (1, 0xffff, 1, 0), (1, 2, 1, 0), (0, 1, 0, 0)):
            extra.append(((bufs[0],), [
                (peer_node + 9, bytes([0])), (peer_node + 20, pack("<I", bufs[4])),
                (gmt_addr + 40, pack("<I", 2)),
                (bufs[0], _mod_info(pmac, ifidx=ifidx, enc=enc)),
                ret("mt_get_key_idx.constprop.0", kidx), ret("mt_set_lmk", lmk_r)]))
        # Unencrypted peer: keep unenc; enc full; enc malloc fail; enc malloc ok (in-arena)
        for enc, cnt, lim, alloc in ((0, 0, 6, 0), (1, 6, 6, 0), (1, 1, 6, 0), (1, 1, 6, bufs[2])):
            extra.append(((bufs[0],), [
                (peer_node + 9, bytes([0])), (peer_node + 20, pack("<I", 0)),
                (gmt_addr + 40, pack("<I", cnt)), (menu_addr + 80, pack("<I", lim)),
                (bufs[0], _mod_info(pmac, ifidx=1, enc=enc)),
                ret("osi_slot_360", alloc), ret("mt_set_lmk", 0)]))
        # RAM priv pointers (user data, 0x3fc8xxxx) beside the key-state word:
        # disabling encryption clears +20 only, and an unencrypted peer with
        # a priv pointer and rate configuration stays unencrypted.
        extra.append(((bufs[0],), [
            (peer_node + 9, bytes([0])), (peer_node + 16, pack("<II", 0x3fc80010, bufs[4])),
            (gmt_addr + 40, pack("<I", 2)),
            (bufs[0], _mod_info(pmac, ifidx=0, enc=0, priv=0x3fc81234)),
            ret("mt_get_key_idx.constprop.0", 1), ret("mt_set_lmk", 0)]))
        extra.append(((bufs[0],), [
            (peer_node + 9, bytes([0])), (peer_node + 16, pack("<III", 0x3fc80010, 0, bufs[5])),
            (gmt_addr + 40, pack("<I", 0)),
            (bufs[0], _mod_info(pmac, ifidx=1, enc=0, priv=0x3fc81234)),
            ret("osi_slot_360", bufs[2]), ret("mt_set_lmk", 0)]))
    if name == "mt_set_peer_rate_config":
        pmac = base_peer_mac
        def _rate_peer(mac, chan=6, ifidx=0):
            b = bytearray(32)
            b[0:6] = mac
            b[22] = chan
            b[24:28] = pack("<I", ifidx)
            return bytes(b)
        def _rate_cfg(mode, rate=0, ersu=0, dcm=0):
            return pack("<IIBBH", mode, rate, ersu, dcm, 0)
        extra.append(((0, bufs[1]), []))
        extra.append(((bufs[0], 0), []))
        # mode == 0: alloc fail, alloc ok + match (old!=0 / old==0), alloc ok + miss
        for mac, old_p, alloc in ((pmac, bufs[3], bufs[2]), (pmac, 0, bufs[2]),
                                  (pmac, 0, 0), (b"\xfe" * 6, 0, bufs[2])):
            extra.append(((bufs[0], bufs[1]), [
                (peer_node + 24, pack("<I", old_p)),
                (bufs[0], _rate_peer(mac)), (bufs[1], _rate_cfg(0)),
                ret("osi_slot_360", alloc)]))
        # iface == NULL for ifidx 0 and 1
        for ifidx in (0, 1):
            extra.append(((bufs[0], bufs[1]), [
                (ic_base + 16, pack("<II", 0, 0)),
                (bufs[0], _rate_peer(pmac, chan=6, ifidx=ifidx)),
                (bufs[1], _rate_cfg(1, 5))]))
        # 2.4 GHz & 5 GHz mode/rate/cap validation
        for chan, ifidx, cap, mode, rate, band, ersu, dcm in (
            (0, 0, 2, 3, 16, 0, 0, 0),   # chan==0 + cap<=2 & mode>2
            (6, 0, 4, 3, 16, 0, 0, 0),   # (mode & ~4)==3
            (6, 0, 4, 2, 16, 0, 0, 0),   # mode<=2 & rate>15
            (6, 0, 4, 4, 15, 0, 0, 0),   # mode>2 & rate<=15
            (6, 0, 3, 6, 16, 0, 0, 0),   # cap==3 & mode>5
            (36, 0, 5, 2, 5, 1, 0, 0),   # 5G: cap>4 & mode<=2
            (36, 0, 4, 3, 7, 1, 0, 0),   # 5G: mode==3 bad rate
            (36, 0, 4, 3, 8, 1, 0, 0),   # 5G: mode==3 ok
            (36, 0, 4, 4, 15, 1, 0, 0),  # 5G: mode>3 bad rate
            (36, 0, 4, 4, 16, 1, 0, 0),  # 5G: mode>3 ok
            (6, 0, 4, 6, 19, 0, 1, 0),   # mode==6 ersu bad (19..23)
            (6, 0, 4, 6, 27, 0, 1, 0),   # mode==6 ersu bad (>26)
            (6, 0, 4, 6, 16, 0, 1, 0),   # mode==6 ersu ok
            (6, 0, 4, 6, 15, 0, 0, 1),   # mode==6 dcm bad (<16)
            (6, 0, 4, 6, 18, 0, 0, 1),   # mode==6 dcm bad (18)
            (6, 0, 4, 6, 21, 0, 0, 1),   # mode==6 dcm bad (21..23)
            (6, 0, 4, 6, 16, 0, 0, 1),   # mode==6 dcm ok
        ):
            iface_b = bufs[5] if ifidx == 1 else bufs[4]
            extra.append(((bufs[0], bufs[1]), [
                (iface_b + 340, bytes([cap])),
                (bufs[0], _rate_peer(pmac, chan=chan, ifidx=ifidx)),
                (bufs[1], _rate_cfg(mode, rate, ersu, dcm)),
                ret("chm_get_band_from_chan", band), ret("osi_slot_360", bufs[2])]))
        # mode == 5: all 4 (band, ifidx) bandwidth offsets + chm[81] 0 vs 1
        for band, ifidx, bw_off, bw_val, sec_ch in (
            (1, 0, 157, 1, 0), (1, 1, 1019, 2, 0), (0, 0, 1183, 2, 1), (0, 1, 1334, 2, 1),
        ):
            iface_b = bufs[5] if ifidx == 1 else bufs[4]
            extra.append(((bufs[0], bufs[1]), [
                (iface_b + 340, bytes([4])),
                (nvs_obj + bw_off, bytes([bw_val])),
                (arena + 0x828, pack("<I", chm_addr + 0x10)),
                (chm_addr + 0x10 + 81, bytes([sec_ch])),
                (bufs[0], _rate_peer(pmac, chan=6, ifidx=ifidx)),
                (bufs[1], _rate_cfg(5, 16)),
                ret("chm_get_band_from_chan", band), ret("osi_slot_360", bufs[2])]))
        # Boundaries of each validation predicate, with the neighbouring
        # bytes of the capability (+340) and bandwidth fields set to values
        # that would flip the verdict if the wrong byte were read.
        def _rc(chan, mode, rate, cap=4, ifidx=0, ersu=0, dcm=0, band=0, mac=None, extra_w=()):
            iface_b = bufs[5] if ifidx == 1 else bufs[4]
            other_b = bufs[4] if ifidx == 1 else bufs[5]
            return ((bufs[0], bufs[1]), [
                (iface_b + 339, bytes([2, cap, 2])), (other_b + 339, bytes([5, 2, 5])),
                (bufs[0], _rate_peer(pmac if mac is None else mac, chan=chan, ifidx=ifidx)),
                (bufs[1], _rate_cfg(mode, rate, ersu, dcm)),
                ret("chm_get_band_from_chan", band), ret("osi_slot_360", bufs[2]), *extra_w])
        for chan, mode, rate, cap, ifidx in (
            (6, 3, 16, 4, 1), (6, 4, 16, 3, 1),          # interface +20 vs +16
            (6, 4, 16, 3, 0), (6, 4, 16, 2, 0), (6, 2, 5, 2, 0),
            (6, 2, 15, 4, 0), (6, 2, 16, 4, 0), (6, 4, 15, 4, 0), (6, 4, 16, 4, 0),
            (14, 3, 8, 4, 0), (14, 4, 16, 4, 0),
            (36, 2, 5, 4, 0), (36, 3, 8, 5, 0), (36, 3, 15, 4, 0), (36, 3, 16, 4, 0),
            (6, 5, 16, 3, 0), (6, 6, 16, 3, 0),
        ):
            extra.append(_rc(chan, mode, rate, cap=cap, ifidx=ifidx, band=1 if chan > 14 else 0))
        # Channel 0 takes the current channel's first byte (5 GHz here, while
        # the second byte is a 2.4 GHz channel).
        extra.append(_rc(0, 3, 8, band=1, extra_w=[(chm_addr, bytes([36, 6]))]))
        for rate in (18, 23, 24, 26):
            extra.append(_rc(6, 6, rate, ersu=1))
        for rate in (17, 20, 24, 25, 26, 28, 29):
            extra.append(_rc(6, 6, rate, dcm=1))
        # Bandwidth bytes: 40 MHz configured at +157 only (neighbours 1).
        extra.append(_rc(6, 5, 16, band=1, extra_w=[
            (nvs_obj + 156, bytes([1, 2, 1])), (arena + 0x828, pack("<I", chm_addr + 0x10)),
            (chm_addr + 0x10 + 81, bytes([1]))]))
        # Peer lookup compares exactly six bytes.
        extra.append(_rc(6, 0, 0, mac=pmac[:5] + bytes([pmac[5] ^ 1])))
        extra.append(_rc(6, 0, 0, extra_w=[(bufs[0] + 6, bytes([0xa5])), (peer_node + 16, bytes([0x5a]))]))
        # Audit A-1222 (evidence/c3-snowball-08/audit-a1222/libespnow): caller-legal twins. The only
        # caller, esp_now_set_peer_rate_config, passes a non-NULL config with phymode <= 6 and
        # rate <= 42, phymode 0 only with rate 41 or 42, and a non-NULL copy of a peer that
        # mt_get_peer found. The cases above with phymode 0 and rate 0 (or other values the caller
        # rejects) are labelled beyond domain (domain_overrides.json); these reach the same arms
        # with legal configurations. A peer missing from the list (0x2c6 -> 0x2c8) is a peer
        # deleted between the caller's mt_get_peer and this walk by another task while the
        # caller's lock wait was aborted (xTaskAbortDelay; coordinator ruling 2026-12-18).
        other = bufs[3]
        other_node = pack("<IIBB6s", peer_node, 0, 6, 0, bytes.fromhex("02aabbccddee"))
        missing = pmac[:5] + bytes([pmac[5] ^ 1])
        for rate in (41, 42):
            extra.append(_rc(6, 0, rate))                                       # 0x30 -> 0x262, match
        extra.append(_rc(6, 0, 42, extra_w=[(peer_node + 24, pack("<I", bufs[3]))]))  # 0x2ec -> 0x2ee
        extra.append(_rc(6, 0, 41, extra_w=[ret("osi_slot_360", 0)]))            # 0x274 -> 0x276
        extra.append(_rc(6, 0, 41, mac=missing))                                # 0x2c6 -> 0x2c8
        extra.append(_rc(6, 0, 41, extra_w=[(bufs[0] + 6, bytes([0xa5])), (peer_node + 16, bytes([0x5a]))]))
        extra.append(_rc(6, 1, 5, extra_w=[ret("osi_slot_360", 0)]))            # 0x274 -> 0x276
        extra.append(_rc(6, 1, 5, mac=missing))                                 # 0x2c6 -> 0x2c8
        extra.append(_rc(6, 1, 5, extra_w=[(gmt_addr + 28, pack("<I", other)), (other, other_node)]))
        extra.append(_rc(6, 1, 5, mac=missing, extra_w=[(gmt_addr + 28, pack("<I", other)), (other, other_node)]))
        extra.append(_rc(6, 6, 16, extra_w=[(gmt_addr + 28, pack("<I", other)), (other, other_node),
                                            (peer_node + 24, pack("<I", bufs[0] + 0x100))]))
    if name == "mt_add_peer":
        def _add_info(b0=0x02, chan=0, ifidx=0, enc=0):
            b = bytearray(40)
            b[0:6] = bytes([b0, 0x11, 0x22, 0x33, 0x44, 0x55])
            b[6:22] = bytes(range(16))
            b[22] = chan
            b[24:28] = pack("<I", ifidx)
            b[28] = enc
            b[32:36] = pack("<I", 0x5678)
            return bytes(b)
        extra.append(((0,), []))
        # count > 19 (full); multicast+enc; bad channel; bad ifidx; already exists; malloc peer fail
        for cnt, b0, chan, ifidx, enc, ch_ok, ex_v, alloc in (
            (20, 2, 0, 0, 0, 1, 0, bufs[2]),
            (0, 1, 0, 0, 1, 1, 0, bufs[2]),
            (0, 2, 6, 0, 0, 0, 0, bufs[2]),
            (0, 2, 6, 2, 0, 1, 0, bufs[2]),
            (0, 2, 0, 0, 0, 1, 1, bufs[2]),
            (0, 2, 0, 0, 0, 1, 0, 0),
        ):
            extra.append(((bufs[0],), [
                (gmt_addr + 36, pack("<II", cnt, 0)),
                (bufs[0], _add_info(b0=b0, chan=chan, ifidx=ifidx, enc=enc)),
                ret("ieee80211_regdomain_check_channel", ch_ok),
                ret("mt_is_peer_exist", ex_v), ret("osi_slot_360", alloc)]))
        # enc full, enc set_lmk fail, enc ok (non-empty list), unenc ok (empty list & non-empty list)
        for head, tail, cnt, ecnt, lim, enc, lmk_r in (
            (0, 0, 0, 6, 6, 1, 0),
            (0, 0, 0, 0, 6, 1, 1),
            (peer_node, peer_node, 1, 0, 6, 1, 0),
            (0, 0, 0, 0, 6, 0, 0),
            (peer_node, peer_node, 1, 0, 6, 0, 0),
        ):
            extra.append(((bufs[0],), [
                (gmt_addr + 28, pack("<IIII", head, tail, cnt, ecnt)),
                (menu_addr + 80, pack("<I", lim)),
                (bufs[0], _add_info(b0=2, chan=6, ifidx=1, enc=enc)),
                ret("ieee80211_regdomain_check_channel", 1),
                ret("mt_is_peer_exist", 0), ret("osi_slot_360", bufs[2]),
                ret("mt_set_lmk", lmk_r)]))
        # HANG_TARGETS cases (coordinator ruling 2026-12-18): list states that concurrent
        # esp_now_* writers leave on the insert path, each reaching a log and `j .` in both images.
        # g_mt: +28 head, +32 tail, +36 peer count, +40 encrypted count.
        for head, tail, cnt, ecnt in (
            (0, peer_node, 0, 0),          # 0x306: an empty-list add stores tail before head
            (0, 0, 1, 0),                  # 0x346: overlapping removals lost a peer-count decrement
            (0, 0, 0, 1),                  # 0x386: ... an encrypted-count decrement
            (peer_node, 0, 1, 0),          # 0x3f0: mt_del_peer of the only peer stores tail = 0 before head = 0
        ):
            extra.append(((bufs[0],), [
                (gmt_addr + 28, pack("<IIII", head, tail, cnt, ecnt)),
                (menu_addr + 80, pack("<I", 6)),
                (bufs[0], _add_info(b0=2, chan=6, ifidx=1, enc=0)),
                ret("ieee80211_regdomain_check_channel", 1),
                ret("mt_is_peer_exist", 0), ret("osi_slot_360", bufs[2]),
                ret("mt_set_lmk", 0)]))
        # Limits: the 20th peer (count 19) is accepted, as is an encrypted
        # peer one below the menuconfig limit, and an unencrypted multicast.
        for cnt, ecnt, b0, enc in ((19, 0, 2, 0), (5, 5, 2, 1), (1, 0, 1, 0)):
            extra.append(((bufs[0],), [
                (gmt_addr + 28, pack("<IIII", peer_node, peer_node, cnt, ecnt)),
                (menu_addr + 80, pack("<I", 6)),
                (bufs[0], _add_info(b0=b0, chan=6, ifidx=1, enc=enc)),
                ret("ieee80211_regdomain_check_channel", 1),
                ret("mt_is_peer_exist", 0), ret("osi_slot_360", bufs[2]),
                ret("mt_set_lmk", 0)]))
        # Encrypted peer whose node allocation (28 bytes, +0x186) succeeds and
        # whose key allocation (192 bytes, +0x22a) then fails: "malloc key fail"
        # at level 1, the node is freed and ESP_ERR_ESPNOW_NO_MEM returned.
        for head, cnt, ecnt in ((0, 0, 0), (peer_node, 3, 5)):
            extra.append(((bufs[0],), [
                (gmt_addr + 28, pack("<IIII", head, head, cnt, ecnt)),
                (menu_addr + 80, pack("<I", 6)),
                (bufs[0], _add_info(b0=2, chan=6, ifidx=1, enc=1)),
                ret("ieee80211_regdomain_check_channel", 1),
                ret("mt_is_peer_exist", 0), ret("osi_slot_360", w48.alloc_then_fail(1)),
                ret("mt_set_lmk", 0)]))
    for args, overrides in extra:
        # mt_set_lmk's retail entry also consumes a2 (see its C wrapper).
        yield case(args if name == "mt_set_lmk" else args[:nargs], [*base_writes, *inited, *overrides])
    return
    return FALLTHROUGH
