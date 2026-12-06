# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave51', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import mesh_state_cases
import targets as _targets
import mesh_null_args
import mesh_int_args

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave51_callbacks as w51
    nargs = 0 if params == "void" else len(params.split(","))
    osi_ptr = arena + 0x840
    nvs_ptr = arena + 0x810
    nvs_obj = arena + 0x3500
    osi_tbl = arena + 0x2600
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    tbl_writes = (
        [(osi_ptr, pack("<I", osi_tbl)), (nvs_ptr, pack("<I", nvs_obj)), (arena + 0x2580, bytes(0x80)), (arena + 0x3bc0, pack("<I", bufs[5]) * 8), (arena + 0x3be0, pack("<I", 0)),
         (arena + 0x37c0, b"".join(pack("<I", w51.ADDR_MAP[f"mesh_fp_{i * 4}"]) for i in range(16)))]
        + [(osi_tbl + i * 4, pack("<I", w51.ADDR_MAP[f"osi_slot_{i * 4}"])) for i in range(128)]
    )
    ptr_globals = {
        "g_mesh_chain", "g_mesh_nvs_settings", "mesh_conn_mutex", "mesh_ioctl_sem",
        "s_mesh_send_mutex", "s_mesh_stop_mutex", "g_wifi_global_lock", "WIFI_EVENT",
        "WIFI_MESH_EVENT", "libmesh_reversion_git", "g_mesh_last_parent_chain",
        "mesh_nwk_task", "mesh_timer_func", "s_mesh_conflict_roots",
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
        # libmesh-ints-01: integer a1/a3 vary (v1/v3 are multiples of 4, so v1 & 3 was always 0)
        int_a1, int_a3 = mesh_int_args.a1_a3(name, idx_c)
        raw_list = [v0 & 3, int_a1, v2 & 3, int_a3, 2, 2, 0, 0]
        p_types = [] if params == "void" else [t.strip() for t in params.split(",")]
        bi = 0
        for pi, pt in enumerate(p_types):
            if "*" in pt:
                raw_list[pi] = bufs[bi % len(bufs)]
                bi += 1
        if name == "mesh_parent_insert_candidate":
            raw_list[0:4] = [bufs[0], idx_c & 3, bufs[2], 0]
        mesh_null_args.apply(name, idx_c, raw_list)  # libmesh-arity-01: retail's NULL checks
        raw_args = tuple(raw_list[:nargs])
        if name == "mesh_nwk_process_leaf":
            # mesh_nwk_process_leaf(event, data, arg): its retail callers pass the event's data
            # pointer in a1 (mesh_parent.o, mv a1,s2 / mv a1,s3 before each call), so a1 is NULL
            # or a buffer; a non-root node reads its bytes 3..6 (+0x28).
            raw_args = (raw_list[0], bufs[1] if idx_c & 3 else 0, raw_list[2])
        lay_writes = []
        for sym_n, (_, off, sz) in w51.LAYOUT.items():
            if sym_n in mesh_state_cases.LINKED["wave51"]:
                continue  # state globals: set by mesh_state_cases, never by this loop
            if sym_n in ptr_globals:
                lay_writes.append((arena + off, pack("<I", bufs[4] if (idx_c & 1) else 0)))
            elif sym_n == "esp_mesh_quick_funcs":
                lay_writes.append((arena + off, b"".join(pack("<I", w51.ADDR_MAP[f"mesh_fp_{i * 4}"]) for i in range(16))))
            elif sym_n == "esp_mesh_appie":
                lay_writes.append((arena + off, pack("<I", bufs[5]) * (sz // 4)))
            elif sz > 4:
                lay_writes.append((arena + off, bytes(sz)))
            else:
                lay_writes.append((arena + off, bytes([idx_c & 3] + [0] * (sz - 1))))
        ret_writes = [(w51.RET_MAP[cb], pack("<I", ret_v)) for cb in w51.CALLBACKS if cb not in ("wifi_log", "mesh_printf", "snprintf", "sprintf")]
        ret_writes.append((w51.RET_MAP["osi_slot_360"], pack("<I", 1 if (idx_c & 1) else 0)))
        ret_writes.append((w51.RET_MAP["osi_slot_368"], pack("<I", 1 if (idx_c & 1) else 0)))
        ret_writes.append((w51.RET_MAP["osi_slot_372"], pack("<I", 1 if (idx_c & 1) else 0)))
        if name in mesh_int_args.HEAD_CALLERS and raw_args[mesh_int_args.HEAD_CALLERS[name]]:
            # libmesh-ints-01: retail ieee80211_add_ie_esp_mesh_head(frm, ...) always returns
            # frm + 7 (mesh_quick.o +0x44) and these callers store through it; the generic
            # return (0..2, -1) is no pointer and faulted retail once a1 became nonzero.
            ret_writes.append((w51.RET_MAP["ieee80211_add_ie_esp_mesh_head"], pack("<I", raw_args[mesh_int_args.HEAD_CALLERS[name]] + 7)))
        if name == "r_bigHexInversion256":
            raw_args = (bufs[0], bufs[1])
            bh = pack("<8III", 3 + 2 * (idx_c & 3), 0, 0, 0, 0, 0, 0, 0, 1, 0) + bytes(0x160 - 40)
            buf_writes = [(bufs[0], bh), *[(b, bytes(0x160)) for b in bufs[1:]]]
            yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w54.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
            continue
        buf_writes = []
        for bi2, b in enumerate(bufs):
            if bi2 == 4:
                ba = bytearray(pack("<I", bufs[5]) * (0x160 // 4))
                ba[0:4] = pack("<I", 0)
            elif bi2 == 5:
                ba = bytearray(0x160)
                for k in range(0, 0x160, 4):
                    ba[k:k+4] = pack("<I", bufs[3])
            else:
                ba = bytearray(0x160)
                if name not in ("esp_mesh_is_switch_parent", "mesh_parent_select_done", "mesh_scan_done_process_weak", "mesh_update_current_parent", "mesh_parent_insert_candidate", "mesh_select_parent_compute_rank", "ieee80211_vnd_mesh_quick_get", "ieee80211_vnd_mesh_quick_set", "mesh_get_sub_ie", "mesh_set_ie_crypto_config"):
                    for k in range(0, 0x160, 4):
                        ba[k] = (idx_c + bi2 + (k >> 2)) & 3
                ba[0:8] = pack("<II", 0, 0)
                if bi2 == 0 and name == "mesh_parent_insert_candidate":
                    ba = bytearray(0x160)
                    ba[92:96] = pack("<I", bufs[5])
                    ba[108:112] = pack("<I", bufs[5])
                    ba[112:116] = pack("<I", bufs[5])
                elif bi2 in (0, 1) and name in {'print_roots_ie', 'esp_mesh_get_vnd_roots_len', 'mesh_set_ie_crypto_config', 'esp_mesh_find_conflict_root', 'esp_mesh_is_switch_parent', 'mesh_nwk_add_conflict_roots', 'mesh_get_sub_ie', 'ieee80211_vnd_mesh_quick_get', 'mesh_node_process_disconnect', 'esp_mesh_ps_duty_ext_get_process', 'mesh_select_parent_compute_rank', 'mesh_ps_get_duties', 'mesh_is_last_rc_existing', 'esp_mesh_remove_conflict_root', 'mesh_nwk_process_disconnected', 'mesh_nwk_process_vote_done', 'mesh_update_current_parent', 'esp_mesh_parent_select', 'ieee80211_vnd_mesh_quick_set', 'esp_mesh_compute_votes', 'mesh_nwk_duty_post_event', 'mesh_parse_conflict_roots_ie', 'esp_mesh_add_conflict_root', 'mesh_update_ie_rssi', '_mesh_set_flag_roots_found', 'mesh_wifi_event_cb', 'esp_mesh_set_parent_candidate_config', 'mesh_ps_control_set_awake', 'mesh_find_root_competitor', 'mesh_scan_done_process_weak', 'mesh_ps_control_get_min_duty', 'mesh_parent_select_done'}:
                    ba = bytearray(0x160)
                    for k in range(0, 128, 4): ba[k:k+4] = pack("<I", bufs[5])
            ba = mesh_null_args.fill(name, idx_c, bi2, ba, bufs)  # libmesh-arity-01
            buf_writes.append((b, bytes(ba)))
        yield case(raw_args, [*tbl_writes, *lay_writes, *buf_writes, *ret_writes])
    if name == "mesh_root_process_roots_ie":
        # string_audit: no case got past the quick-IE flag (0/18 branches), so the
        # unknown-type wifi_log format was never compared. The flag byte comes from
        # ieee80211_mesh_quick_get's return word (wave51_callbacks). Types are the roots
        # IE types its caller mesh_process_roots_ie dispatches (0 announce, 1 yield,
        # 3 gone) plus unknown values; ie points at a roots IE with a sender MAC at +4.
        ie_p = arena + 0x3100
        for rtype, flag, ie_ptr, present in ((7, 1, ie_p, 1), (2, 1, ie_p, 1), (4, 1, ie_p, 1),
                                            (3, 1, ie_p, 1), (0, 1, ie_p, 1), (7, 0, ie_p, 1),
                                            (7, 1, 0, 1), (7, 1, ie_p, 0)):
            lay = []
            for sym_n, (_, off, sz) in w51.LAYOUT.items():
                if sym_n in mesh_state_cases.LINKED["wave51"]:
                    continue  # state globals: set by mesh_state_cases, never by this loop
                if sym_n in ptr_globals:
                    lay.append((arena + off, pack("<I", bufs[4])))
                elif sym_n == "esp_mesh_quick_funcs":
                    lay.append((arena + off, b"".join(pack("<I", w51.ADDR_MAP[f"mesh_fp_{i * 4}"]) for i in range(16))))
                elif sym_n == "esp_mesh_appie":
                    lay.append((arena + off, pack("<I", bufs[5]) * (sz // 4)))
                else:
                    lay.append((arena + off, bytes(sz)))
            rets = [(w51.RET_MAP[cb], pack("<I", 0)) for cb in w51.CALLBACKS
                    if cb not in ("wifi_log", "mesh_printf", "snprintf", "sprintf")]
            rets.append((w51.RET_MAP["ieee80211_mesh_quick_get"], pack("<I", flag)))
            rets.append((w51.RET_MAP["esp_mesh_find_conflict_root"], pack("<I", 1)))
            ie = bytearray(0x40)
            ie[0:4] = bytes([0xdd, 0x20, rtype, 0x01])
            ie[4:10] = bytes([0x02, 0x11, 0x22, 0x33, 0x44, 0x55])
            ie[12:24] = bytes(range(0x30, 0x3c))
            yield case((rtype, ie_ptr, present), [*tbl_writes, *lay, *rets, (ie_p, bytes(ie))])
    if name == "mesh_nwk_task_main":
        # Scripted event sequences through the task's queue (wave51_callbacks._nwk_script),
        # after the twelve generic cases so the stored mesh_cases diffs keep their bases.
        for seed in NWK_SEEDS:
            yield nwk_task_case(seed, arena, case, tbl_writes)
        for seed, script in NWK_HAND:
            yield nwk_task_case(seed, arena, case, tbl_writes, script)
    return
    return FALLTHROUGH


# --- mesh_nwk_task_main only -------------------------------------------------------
# Each case is one seeded event script: up to five 184-byte queue items, built field by
# field from the readers in mesh_nwk_task_main (event id at +0, payload from +4), with
# the mesh state globals and callee results drawn from the values their writers use.
# NWK_SEEDS lists the 180 seeds of 0..5999 that reached a retail branch outcome no earlier
# case reached (a retail-only search; the candidate C never chose a case).
NWK_SEEDS = (
    0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 25, 27,
    29, 30, 31, 32, 33, 34, 35, 36, 37, 40, 43, 44, 45, 46, 48, 49, 50, 52, 54, 56, 57, 58, 59,
    60, 64, 65, 66, 67, 68, 70, 71, 75, 76, 77, 79, 80, 81, 84, 85, 86, 87, 93, 94, 96, 100,
    103, 106, 108, 109, 110, 111, 115, 128, 132, 135, 141, 145, 150, 151, 152, 153, 155, 165,
    172, 176, 177, 183, 184, 185, 195, 196, 199, 201, 202, 206, 219, 222, 225, 226, 228, 229,
    242, 246, 248, 249, 250, 251, 262, 266, 276, 281, 287, 298, 313, 335, 382, 390, 392, 393,
    394, 400, 403, 414, 428, 455, 462, 474, 498, 502, 515, 522, 529, 538, 541, 547, 558, 606,
    610, 655, 659, 668, 695, 742, 751, 763, 825, 852, 862, 865, 884, 886, 904, 931, 1129, 1169,
    1172, 1233, 1292, 1308, 1424, 1572, 1591, 1806, 1841, 1842, 1951, 2799, 2918, 3068, 3351,
    3377, 3415, 4436, 4725, 4813,
)

# Hand-written scripts for retail branch outcomes no seed reached; each names its site.
NWK_HAND = (
    # 0x568: event 16 (child left) on a non-root whose esp_mesh_remove_child filled the
    # removal record (P(208)+3) -> removal announcement sent.
    (11, {"queue": [(16, {10: bytes([2]), 4: bytes.fromhex("40a1b2c3d4e8")})],
          "globals": [("g_mesh_is_root", 0, b"\0")],
          "out": {"esp_mesh_remove_child": [[(1, 3, "01")]]}}),
    # 0x9b0: scan requested by event 0 (parent selection), scan done while disconnected.
    (13, {"queue": [(6, {4: b"\0", 5: bytes([1]), 12: (0).to_bytes(4, "little")}), (7, {})],
          "globals": [("s_mesh_scan_req", 0, b"\0"), ("s_mesh_scan_done", 0, b"\1"), ("g_is_wifi_connected", 0, b"\0"),
                      ("g_mesh_self_organized", 0, b"\1")],
          "ret": {"esp_wifi_scan_start": 0}}),
    # 0xdec: 33 consecutive parent-selection failures after a root waived (root_hint).
    (14, {"queue": [(33, {9: bytes([3]), 10: bytes.fromhex("40a1b2c3d4e8")})] + [(8, {})] * 34,
          "globals": [("g_mesh_is_root", 0, b"\1"), ("g_is_wifi_connected", 0, b"\0")],
          "ret": {"esp_mesh_parent_select": 0x4004, "mesh_nwk_check_no_parent_found": 1}}),
    # 0x10a8: a switch candidate accepted (event 14, connect_to_candidate 0) then the
    # connection event 9 on a non-root.
    (15, {"queue": [(14, {4: (2).to_bytes(2, "little"), 6: bytes([0xc4]), 7: bytes([1]), 9: bytes([1])}),
                    (9, {37: bytes.fromhex("40a1b2c3d4e8"), 43: bytes([6])})],
          "globals": [("g_mesh_is_root", 0, b"\0"), ("g_is_wifi_connected", 0, b"\1"), ("s_is_parent_set", 0, b"\1"),
                      ("g_mesh_self_organized", 0, b"\1")],
          "ret": {"mesh_is_better_parent": 1, "mesh_connect_to_candidate": 0}}),
    # 0x21c8: the waived root is not a child (cidx 255) but a sub-child (sub_cidx 1, 0).
    (17, {"queue": [(33, {9: bytes([3]), 10: bytes.fromhex("40a1b2c3d4e8")})],
          "globals": [("g_mesh_is_root", 0, b"\1")],
          "ret": {"esp_mesh_lookup_route": 0},
          "out": {"esp_mesh_lookup_route": [[(1, 0, "ff"), (2, 0, "01000000")]]}}),
    # 0x2ce8: a conflicting root found in the table with its flag bit 1 set.
    (18, {"queue": [(29, {4: bytes.fromhex("02aabbccddee0f0000000000")})],
          "globals": [("g_mesh_is_root", 0, b"\1")],
          "ret": {"mesh_nwk_check_conflict_roots": 0, "mesh_nwk_find_conflict_roots.part.0": 1},
          "out": {"mesh_nwk_check_conflict_roots": [[(2, 8, "02")]]}}),
)

# nwk_event_id2str names ids 0..47; 45 (MESH_NWK_DESTROY) ends every script.
NWK_EVENTS = tuple(range(0, 45)) + (46, 47)
NWK_CLUSTERS = ((14, 10, 9, 8), (33, 8, 6, 7), (6, 7, 8, 8, 8), (14, 9, 10, 24), (6, 7, 8), (6, 7, 8, 9, 10), (9, 10, 24, 22), (10, 10, 9), (31, 32, 33, 34, 6, 7),
                (13, 14, 23, 17, 9), (26, 27, 28, 29, 30, 41), (15, 16, 18, 19, 37), (20, 21, 35, 36, 38, 40))
NWK_REASONS = (1, 2, 4, 5, 8, 15, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 200, 201)
NWK_RESULTS = {
    "esp_wifi_scan_stop": (0, 0x3001),
    "esp_wifi_scan_start": (0, 0x3001),
    "esp_wifi_disconnect": (0, 0x3001),
    "esp_mesh_parent_select": (0, 0x4033, 0x4034, 0x400e, 0x4004),
    "mesh_nwk_check_no_parent_found": (0, 1),
    "mesh_is_better_parent": (0, 1),
    "mesh_connect_to_candidate": (0, 1),
    "esp_mesh_insert_child": (0, 0x4006),
    "esp_mesh_is_my_ie_encrypted": (0, 1),
    "esp_mesh_get_child_num": (0, 1, 3),
    "esp_mesh_refresh_routing_table": (0, 0x4032),
    "esp_mesh_get_total_children_num": (0, 1, 2, 5),
    "mesh_nwk_check_conflict_roots": (0, 0x4035),
    "mesh_nwk_find_conflict_roots.part.0": (0xffffffff, 0, 1, 2),
    "esp_mesh_is_roots_found": (0, 1),
    "mesh_vote_root_candidate": (0, 0x4021),
    "esp_mesh_send_rmv_announcement": (0, 1),
    "esp_mesh_remove_nonassociated_children": (0, 0x4032),
    "esp_mesh_get_ap_connections": (0, 6),
}
NWK_OUTS = {
    # callee: (pointer argument, offset, candidate byte strings)
    "mesh_nwk_process_scan_request": (1, 0, ("30000000", "06000000", "08000000")),
    "mesh_nwk_process_reselect": (2, 0, ("30000000", "06000000")),
    "esp_mesh_scan_done": (1, 0, ("00", "01")),
    "mesh_node_process_healing": (2, 0, ("00", "01")),
    "esp_wifi_get_mode": (0, 0, ("01000000", "02000000", "03000000")),
    "esp_mesh_lookup_route": (1, 0, ("ff", "00", "02")),
}


# Globals the shared build() script places before wave51's LAYOUT PROVIDEs (verify.py:
# g_mesh_is_root at ARENA+0x367c, g_mesh_topology at +0x3be0, g_mesh_init_ps_type at
# +0x3be8); both images read them there, not at their LAYOUT offsets.
NWK_LINKED = {"g_mesh_is_root": 0x367c, "g_mesh_topology": 0x3be0, "g_mesh_init_ps_type": 0x3be8}


def nwk_task_case(seed, arena, case, tbl_writes, script=None):
    import random
    import wave51_callbacks as w51
    rng = random.Random(0x6e776b00 + seed)
    pick = rng.choice
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    strings = arena + 0x3e00
    lay = {n: (arena + off, sz) for n, (_, off, sz) in w51.LAYOUT.items()}
    lay.update({n: (arena + off, 4) for n, off in NWK_LINKED.items()})
    writes = list(tbl_writes)
    for n, (addr, sz) in lay.items():
        if n in mesh_state_cases.LINKED["wave51"] and n not in NWK_LINKED:
            continue  # left as before LAYOUT named their linked addresses (libmesh-layout-01)
        if n == "esp_mesh_quick_funcs":
            writes.append((addr, b"".join(pack("<I", w51.ADDR_MAP[f"mesh_fp_{i * 4}"]) for i in range(16))))
        elif n == "esp_mesh_appie":
            writes.append((addr, pack("<I", bufs[5]) * (sz // 4)))
        else:
            writes.append((addr, bytes(sz)))
    for b in bufs:
        writes.append((b, bytes(0x160)))

    def put(sym, data, offset=0):
        addr, sz = lay[sym]
        if offset + len(data) > sz:
            raise ValueError(f"{sym}+{offset} outside its {sz} bytes")
        writes.append((addr + offset, bytes(data)))

    def byte(sym, value, offset=0):
        put(sym, bytes([value & 0xff]), offset)

    def word(sym, value, offset=0):
        put(sym, pack("<I", value & 0xffffffff), offset)

    def half(sym, value, offset=0):
        put(sym, pack("<H", value & 0xffff), offset)

    # Mesh state.
    word("mesh_nwk_mbox", 0x3ffc1000)
    word("g_log_level", pick((3, 3, 3, 4, 2, 0)))
    word("g_mesh_is_root", pick((0, 1)))
    word("g_mesh_self_organized", pick((1, 1, 1, 0)))
    byte("g_is_wifi_connected", pick((0, 1)))
    byte("g_is_wifi_connecting", pick((0, 1)))
    byte("g_is_root_fixed", pick((0, 0, 1)))
    byte("g_is_standalone_sta", pick((0, 0, 1)))
    byte("s_is_parent_set", pick((0, 0, 1)))
    byte("s_mesh_scan_req", pick((0, 1)))
    byte("s_mesh_scan_done", pick((0, 1)))
    byte("s_mesh_running_channel", pick((0, 1, 6, 11)))
    byte("s_mesh_rt_change_dbg", pick((0, 1)))
    topology = pick((0, 0, 1))
    word("g_mesh_topology", topology)
    half("g_mesh_max_layer", pick((2, 3, 6, 25)))
    half("g_mesh_nvs_settings", pick((0, 1, 2, 3)))
    half("g_mesh_chain", pick((0, 4, 5)))
    half("g_mesh_chain", pick((0, 1, 2, 3)), 2)
    half("g_mesh_last_parent_chain", pick((0, 1, 2, 3)), 2)
    half("g_mesh_manual_nwk", pick((1, 2, 3)), 4)
    word("g_mesh_init_ps_type", pick((0, 1)))
    word("g_mesh_passive_scan_time", pick((0, 120, 300)))
    word("g_mesh_stop_event_group", pick((0, 0x3ffc2000)))
    word("g_mesh_stop_reconnection", pick((0, 1)))
    word("mesh_conn_mutex", 0x3ffc3000)
    word("mesh_timer_func", pick((0, w51.ADDR_MAP["mesh_fp_0"])))
    word("s_vote_scan_times", pick((0, 1, 4)))
    word("s_sta_discnx_times", pick((0, 3)))
    word("s_sta_cnx_times", pick((0, 2)))
    word("s_mesh_beacon_interval", pick((100, 300)))
    vote = pick((0, 1, 2, 3, 4, 5, 6, 7))
    put("g_mesh_ext_vote_state", pack("<IIIIIII", vote, 0, 0, pick((0, 1, 2, 5)), 0, pick((0, 1, 2)), 0))
    ie = bytearray(58)
    for k in (7, 15, 17, 22, 50, 57):
        ie[k] = pick((0, 1, 2, 3))
    ie[14] = pick((0, 3, 5))
    ie[20] = pick((0, 1, 4))
    ie[24] = pick((0, 2))
    ie[28] = pick((0xc4, 0xb0, 0xa6))
    ie[30] = pick((0, 2, 4, 0x40, 0x46))
    ie[31:37] = pick((bytes(6), bytes.fromhex("02aabbccddee")))
    ie[37] = pick((0, 6))
    put("g_mesh_ie", ie)
    cfg = bytearray(208)
    cfg[196] = pick((0, 1, 2, 3))
    put("g_mesh_ext_cfg", cfg)
    put("g_mesh_current_parent", pick((bytes(6), bytes.fromhex("10a1b2c3d4e5"))))
    byte("g_mesh_current_parent", pick((0xc4, 0xb0)), 44)
    byte("g_mesh_last_parent", pick((0xc4, 0xb0, 0xa6)), 44)
    put("g_mesh_last_parent", bytes.fromhex("20a1b2c3d4e6"))
    byte("g_mesh_last_parent_ie", pick((1, 2, 3)), 15)
    byte("g_mesh_last_parent_ie", pick((0, 1, 5)), 17)
    put("g_mesh_cfg_switch_parent", pack("<iiiii", 0, pick((-78, -70)), 0, pick((-120, -60, -50)), 0))
    put("s_parent_rssi_threshold", pack("<iii", -78, -82, -85))
    put("g_mesh_self_map_addr", bytes.fromhex("30a1b2c3d4e7"))
    rmv = bytearray(77)
    for k in range(11):
        rmv[7 * k:7 * k + 3] = bytes((k, 1, 0))
        if rng.random() < 0.4:
            rmv[7 * k + 3:7 * k + 7] = pack("<I", bufs[k % 4])
    put("g_mesh_rmv_opt", rmv)
    conn = bytearray(712)
    for k in range(11):
        if 64 * k + 40 < 712:
            conn[64 * k + 40] = pick((0, 1))
    put("g_mesh_conn", conn)
    for k in range(4):
        payload = bytearray(0x160)
        for off in (8, 151):
            payload[off:off + 2] = pack("<H", pick((0, 1, 3)))
        writes.append((bufs[k], bytes(payload)))
    for k, text in enumerate((b"EVT", b"DSC", b"VST", b"VDN", b"IET")):
        writes.append((strings + 8 * k, text + bytes(5)))

    # Event script.
    def mac():
        return pick((bytes(6), bytes.fromhex("40a1b2c3d4e8"), bytes.fromhex("50a1b2c3d4e9")))

    def item(event):
        m = bytearray(184)
        m[0:4] = pack("<I", event)
        for off in range(4, 64):
            m[off] = pick((0, 0, 0, 1, 2, 3))
        if event == 6:
            m[4] = pick((0, 1))
            m[5] = pick((0, 1, 6))
            m[6] = pick((0, 1))
            m[8:12] = pack("<I", pick((0, 0, 120)))
            m[12:16] = pack("<I", pick((7, 23, 31, 43)))
        elif event == 9:
            m[37:43] = mac()
            m[43] = pick((1, 6))
        elif event in (10, 24):
            m[4:8] = pack("<I", pick((0, 1, 2, 3, 12, 13, 14, 8, 9, 16)))
            m[44] = pick(NWK_REASONS)
        elif event in (13, 14, 23):
            m[4:6] = pack("<H", pick((0, 1, 2, 3)))
            m[6] = pick((0xc4, 0xb0))
        elif event == 15:
            m[8:14] = mac()
            m[14] = pick((1, 2, 3))
        elif event == 16:
            m[10] = pick((1, 2, 3))
        elif event in (18, 33):
            m[4:10] = mac()
            m[10:16] = mac()
        elif event == 19:
            m[6:10] = pack("<I", pick((1, 2, 3)))
            m[20:26] = mac()
        elif event == 20:
            m[4:8] = pack("<I", pick((0, 1, 8, 9, 16, 32, 64, 96, 127)))
            m[13] = pick((0, 0x20, 0x40, 0x60))
        elif event in (26,):
            m[7:13] = mac()
        elif event == 31:
            m[4:8] = pack("<f", pick((0.9, 0.5)))
            m[20:24] = pack("<I", pick((1, 2)))
            m[24:28] = pack("<I", pick((1, 2)))
        elif event == 32:
            m[4:8] = pack("<I", pick((0, 1, 5)))
        elif event == 37:
            m[4] = pick((0, 1, 2, 7))
            m[8:12] = pack("<I", rng.randrange(11))
        elif event == 40:
            m[8:10] = pack("<H", pick((100, 300)))
        elif event == 44:
            m[4:10] = mac()
        return bytes(m).rstrip(b"\0").hex() or "00"

    queue = []
    # Half the scripts follow one protocol exchange (scan request/done/parent select,
    # connect/disconnect/heal, vote start/done/root switch, parent monitoring, roots,
    # children), so the task's carried state (layer, weak, forced, switched, pending
    # scan, vote interval) reaches its later readers.
    cluster = pick(NWK_CLUSTERS) if rng.random() < 0.5 else NWK_EVENTS
    for _ in range(rng.randrange(1, 7)):
        if rng.random() < 0.04:
            queue.append(None)
        else:
            queue.append(item(pick(cluster)))
    ret = {cb: pick(vals) if rng.random() < 0.6 else [pick(vals) for _ in range(4)]
           for cb, vals in NWK_RESULTS.items()}
    ret.update({"nwk_event_id2str": strings, "discnx_reason_id2str": strings + 8, "vote_start2str": strings + 16,
                "vote_done2str": strings + 24, "mesh_ie_type2str": strings + 32, "osi_slot_340": 0x1234,
                "osi_slot_264": 0x5000})
    out = {}
    for cb, (arg, offset, values) in NWK_OUTS.items():
        out[cb] = [[(arg, offset, pick(values))] for _ in range(4)]
    if script:
        # A hand-written script on top of the seeded state: queue items as
        # (event, {payload offset: bytes}), global stores as (symbol, offset, bytes),
        # and callee results.
        queue = []
        for event, fields in script["queue"]:
            m = bytearray(184)
            m[0:4] = pack("<I", event)
            for off, data in fields.items():
                m[off:off + len(data)] = data
            queue.append(bytes(m).hex())
        for sym, off, data in script.get("globals", ()):
            put(sym, data, off)
        ret.update(script.get("ret", {}))
        out.update(script.get("out", {}))
    args, memory = case((), writes)
    memory = CaseMemory(memory)
    memory.ret_by_cb = {"nwk": {"queue": queue, "ret": ret, "out": out}}
    return args, memory
