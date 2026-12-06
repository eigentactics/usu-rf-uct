# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Function-specific fixtures for verify_btdm_flash.py.

The generic btdm-flash cases pass the same ten argument patterns to every
body. Bodies that walk caller-owned lists, write MMIO or never return fault
on all of them in retail, so nothing is compared. A fixture here gives such a
body inputs that are valid through its ABI. Fixtured bodies are held to a
stricter standard than the generic cases: retail must execute every
instruction of the body across the cases, and the cases must tell retail
apart from an empty body (negative control).

Each case is a dict:
  args     argument registers a0..
  mem      {arena offset: bytes} written over a zeroed 16 KiB arena
  noreturn the body traps by design (assert); compare the state at the trap
  abs      {absolute address: bytes} written last (globals past the first
           16 KiB of the arena, member storage)
  timer    (polls, clock, fine): the timer sample read model of
           verify_btdm_flash.py; the request bit reads back set `polls` times,
           then the clock register holds `clock` and FINECNT holds `fine`

Function pointers a fixture hands to a body point at observation stubs of
wave59_callbacks (the osi_slot_<n> entries): a call through one is recorded
with its first two arguments and returns the word at RET_SLOT (arena 0x980).
"""
from struct import pack

import wave59_callbacks as _w59

ARENA = 0x400000
F = 0x3200                      # fixture structures live at ARENA + F
HELPERS = 0x3f000               # fixture helper code (inside the callback map)

# printf arguments occupy RV32 words at these call sites. Match the short
# active-scan diagnostic first. The empty prefix matches the full PTI trace.
STRICT_PRINTF_ARITY = {
    "r_lld_sync_start": ((b"", 11),),
    "r_lld_scan_start": ((b"TX PTI ", 2), (b"", 12)),
    # lld_con.o +0x3f6..+0x424: "llcp prog: %u %u %u %u %u\n" (.LANCHOR3 =
    # .dram1.2) with a1 = env124+env126, a2 = PDU opcode byte, a3 = wire
    # instant, a4 = env+70, a5 = env+68.
    "r_lld_con_tx_prog_new_packet_hack": ((b"", 5),),
    # lld_con.o +0x784..+0x7c2: .LC2 "PTI CNTL CS[%d] ..." takes a1..a7 and
    # sp+0..16 (12 words); +0x866..+0x876: .LC1 "TX PTI [CON] ..." takes a1, a2.
    "r_lld_con_start": ((b"TX PTI [CON] ", 2), (b"PTI CNTL CS[", 12)),
    # string-audit-claude: bodies whose C passed "" where retail logs a real format.
    "r_nvds_init": ((b"", 0),),
    "r_llm_env_adv_dup_filt_init": ((b"", 0),),
    "btdm_rom_ref_init": ((b"", 6),),
    "r_hci_tl_hci_pkt_handler": ((b"", 2),),
    "r_btdm_task_post_impl": ((b"", 0),),
    "r_sch_prog_hw_reset_try": ((b"", 1),),
    "r_lld_adv_start_init_evt_param": ((b"", 2),),
}

# Caller-owned parameter blocks whose contents are part of a callback call.
# The normal callback trace collapses stack addresses to "SP", so without
# these snapshots it can accept a handler that passes the right pointer and
# fills the request incorrectly. An integer snapshots that many bytes from
# a0; a tuple of (argument-register index, byte count) pairs snapshots several
# blocks, with index 0 denoting a0.
CALLBACK_MEMORY = {
    # lld_scan.o r_lld_scan_sync_accept +0x8e..+0x9e: r_assert_err(0, .LC0, 0x1c63)
    # where .LC0 is the 11-byte "lld_scan.c\0" (section 6 of the member).
    "r_lld_scan_sync_accept": {"r_assert_err": ((1, 11),)},
    # llm_adv.o lld_adv_end_ind_handler_hack: the 40-byte restart/start block
    # at sp+24 (memset li a2,40 at +0x108; last store sb a5,63(sp)) goes in a1
    # to r_lld_adv_start_eco (+0x1ba addi a1,sp,24) and r_llc_start_eco_hack
    # (+0x48c addi a1,sp,24). The peer address (ind + 21, six bytes, li a1,6
    # at +0x416) goes in a2 to r_ble_log_internal_hex. The coexistence
    # parameter hook (bt_rf_coex_hooks_p->params, STUB[1]) receives the
    # 12-byte block at sp+12..+23 in a2 (+0x680..+0x698).
    "lld_adv_end_ind_handler_hack": {
        "r_lld_adv_start_eco": ((1, 40),),
        "r_llc_start_eco_hack": ((1, 40),),
        "r_ble_log_internal_hex": ((2, 6),),
        "osi_slot_4": ((2, 12),),
    },
    # The 5-byte channel map copied to sp+24 (+0x388..+0x38e) is passed in a1.
    "f_lld_per_adv_rep_ind_handler": {"r_lld_sync_ch_map_update": ((1, 5),)},
    "r_lld_adv_pkt_rx_connect_ind": {
        "r_lld_adv_pkt_rx_connect_post": ((1, 34), (2, 6), (3, 6), (4, 6)),
    },
    "r_lld_adv_pkt_rx_connect_ind_hack": {
        "r_lld_adv_pkt_rx_connect_post": ((1, 34), (2, 6), (3, 6), (4, 6)),
    },
    # lld_con.o r_lld_con_tx_prog_new_packet_coex reads env+142 (+0x1c),
    # env+145 (+0x20) and env+146 (+0x18) of the connection env in a0; the
    # caller stores +145 before the call (+0x258) and +146 after it (+0x272).
    "r_lld_con_tx_prog_new_packet_hack": {
        "r_lld_con_tx_prog_new_packet_coex": 147,
    },
    "f_hci_le_create_con_cmd_handler": {
        "r_sch_plan_req": 32,
        "r_lld_init_start_hack": 64,
    },
    "f_hci_le_ext_create_con_cmd_handler": {
        "r_sch_plan_req": 32,
        "r_lld_init_start_hack": 64,
    },
}

# Per-body argument counts recorded for callbacks whose shared default in
# wave59_callbacks records fewer registers than the retail call passes.
CALLBACK_ARITY = {
    # r_lld_scan_sync_accept +0x8e/+0x94 lui+addi a2 = 0x1c63 before r_assert_err.
    "r_lld_scan_sync_accept": {"r_assert_err": 3},
    # lld_con.o r_lld_con_evt_time_update +0x190..+0x1b0 tail-calls
    # r_sch_slice_per_add(4, act, interval, duration, 0); the callee stores a2
    # (sch_slice.o +0x20 sw a2,12) and a3 (+0x16 sh a3,16) and overwrites a4
    # (+0x2 li a4,1) before reading it, so four registers are live.
    "r_lld_con_evt_time_update": {"r_sch_slice_per_add": 4},
    # llm_adv.o lld_adv_end_ind_handler_hack: assert lines in a2 (+0xbe 0xadd,
    # +0x14a 0xafc, +0x284 0xb2b, +0x80c 0xbc9) and r_assert_param lines in a3
    # (+0x4be 0xb61, +0x7b2 0xb5a). The coexistence state hook (STUB[0]) gets
    # (activity, type, on) with a2 = 1 at +0x254 and +0x662 and 0 at +0x64c;
    # the parameter hook (STUB[1]) gets (activity, 7, sp+12) at +0x698..+0x69c.
    # r_llc_start_eco_hack takes p_llm_env + 156 in a2 (+0x48e).
    # r_lld_res_list_peer_update_hack takes (peer, type, 1) at +0x5da..+0x5e0.
    "lld_adv_end_ind_handler_hack": {
        "r_assert_err": 3, "r_assert_param": 4,
        "osi_slot_0": 3, "osi_slot_4": 3,
        "r_llc_start_eco_hack": 3, "r_lld_res_list_peer_update_hack": 3,
    },
    # llm_scan.o f_lld_per_adv_rep_ind_handler: r_ke_msg_alloc(id, dest, src, len)
    # +0x196..+0x1a0 (0x1104, 0, 62, li a3,18), +0x238..+0x242 (li a3,256),
    # +0x3e2..+0x3e8 (1, recipient, 0, a3 = len + 7); memcpy a2 = 6 (+0x1c4),
    # chunk (+0x294 mv a2,s9), 5 (+0x388 li a2,5), len - 1 (+0x41e);
    # r_lld_sync_ch_map_update(id, sp+24, instant) +0x3a0..+0x3a6;
    # r_assert_err +0x126, +0x2da, +0x324 li a2,148.
    "f_lld_per_adv_rep_ind_handler": {
        "r_ke_msg_alloc": 4, "memcpy": 3, "r_lld_sync_ch_map_update": 3,
        "r_assert_err": 3,
        # +0x64..+0x6e lw a0,0(a5); addi a0,a0,-12 before r_ke_msg_free.
        "r_ke_msg_free": 1,
        # Coex hook calls through osi_slot_0: +0xcc..+0xd2 (a0 = id, a1 = 5,
        # a2 = 1) and +0xd8..+0xe0 (id, 6, 0).
        "osi_slot_0": 3,
    },
    # lld_scan.o +0x42e..+0x478: a0 tag, a1 time, a2 duration, a3 window,
    # a4 activity/priority index into r_ble_log_internal_x4. +0x184..+0x186:
    # interval (a0), window (a1), start (a2) and the remainder pointer
    # sp+12 (a3) into coex_schm_ble_scan_stop_interval_num_get.
    "r_lld_scan_try_sched_hack": {
        "r_ble_log_internal_x4": 5,
        "coex_schm_ble_scan_stop_interval_num_get": 4,
        # +0x1ea li a2,399; +0x37c li a2,750; +0x3ce li a2,166; +0x4e0 li a2,1029.
        "r_assert_err": 3,
    },
    # r_assert_err(cond, file, line): every retail call site loads the line
    # number into a2 just before the call, which the shared observer drops.
    # lld_scan.o r_lld_scan_sched +0xf2 li a2,447; +0x198 li a2,1728;
    # +0x228 li a2,1589; +0x386/+0x38c lui+addi a2 = 2432.
    "r_lld_scan_sched": {"r_assert_err": 3},
    # lld_scan.o r_lld_scan_start +0x3e0 li a2,230; +0x542 li a2,66; +0x746/+0x74c
    # lui+addi a2 = 0x299b; and so on at every assert site.
    "r_lld_scan_start": {"r_assert_err": 3},
    # r_lld_scan_frm_eof_isr +0xba/+0xc0 lui+addi a2 = 0x9cb and
    # +0x12e/+0x134 a2 = 0x9e0 before r_assert_err; +0x1cc/+0x1d2 a3 = 0x9f7
    # (a2 = file) before the r_assert_param tail call at +0x1dc.
    "r_lld_scan_frm_eof_isr": {"r_assert_err": 3, "r_assert_param": 4},
    # lld_con.o r_lld_con_sched_hack tail-calls r_lld_con_cleanup with
    # a0 = link, a1 = 1, a2 = 8 or 62 (+0x4ee..+0x51c); r_lld_con_cleanup
    # reads a2 at +0x46 (mv s1,a2) before writing it.
    "r_lld_con_sched_hack": {"r_lld_con_cleanup": 3},
    # lld_scan.o r_lld_scan_process_pkt_rx_ext_adv_ind: memset(state+88, 0,
    # a2 = 44) at +0x3a..+0x50, memcpy(state+92, AdvA, a2 = 6) at +0x104..+0x10a
    # and memcpy(sp+12, AuxPtr, a2 = 3) at +0x1bc..+0x1c0. The length in a2
    # is part of each call.
    "r_lld_scan_process_pkt_rx_ext_adv_ind": {
        "memset": 3,
        "memcpy": 3,
    },
    # lld_con.o: every r_assert_err call loads its line literal into a2
    # (+0x1ca li a2,66; +0x276 li a2,399; +0x4d2 addi a2,a2,-1637 = 0x299b;
    # +0x88e li a2,831; +0xa6c addi a2,a2,-106 = 0xf96). r_assert_param at
    # +0xa4..+0xb2 passes 1, the role byte, .LC0 and 0xec0 in a0..a3.
    # r_sch_slice_per_add at +0x99c..+0x9a8 takes 4, env[142], env[100],
    # env[16] and 0 in a0..a4.
    "r_lld_con_start": {
        "r_assert_err": 3,
        "r_assert_param": 4,
        "r_sch_slice_per_add": 5,
    },
}

# Helper routines linked at HELPERS in both images.
HELPER_ASM = """
.section .w59_fixture_helpers, "ax", @progbits
.globl w59_fx_cmp_eq
w59_fx_cmp_eq:            /* a0 = (a0 == a1) */
    xor a0, a0, a1
    seqz a0, a0
    ret
.globl w59_fx_key_lt
w59_fx_key_lt:            /* a0 = key(a0) < key(a1), key at offset 4 */
    lw t0, 4(a0)
    lw t1, 4(a1)
    sltu a0, t0, t1
    ret
"""


def a(off):
    return ARENA + off


def u32(*vals):
    return b"".join(pack("<I", v & 0xffffffff) for v in vals)


def _list(base, nodes, keys=None):
    """co_list {first, last} at base; nodes are arena offsets, each node
    {next, key}."""
    mem = {base: u32(a(nodes[0]) if nodes else 0, a(nodes[-1]) if nodes else 0)}
    for i, n in enumerate(nodes):
        nxt = a(nodes[i + 1]) if i + 1 < len(nodes) else 0
        mem[n] = u32(nxt, keys[i] if keys else 0x1000 + i)
    return mem


N = [F + 0x40 + 0x10 * i for i in range(4)]
NEW = F + 0x90


STUB = [_w59.ADDR_MAP[f"osi_slot_{4 * i}"] for i in range(8)]
RET = 0x980                     # arena offset of RET_SLOT


def _h4tl_env(state=0x7f):
    """h4tl environment at F: +0 itf -> {read, write, flow_on, flow_off}
    (osi_slot stubs), +20 rx state byte."""
    env = bytearray(0x40)
    env[0:4] = u32(a(F + 0x40))
    env[20] = state
    return {F: bytes(env), F + 0x40: u32(*STUB[:4])}


def _fixtures(helper):
    cmp_eq, key_lt = helper["w59_fx_cmp_eq"], helper["w59_fx_key_lt"]
    sym = helper.get
    L = F
    h4tl_env = sym("h4tl_env")
    vs_funcs = sym("r_vs_funcs_p")
    eif = sym("r_h4tl_eif_p")
    unloaded = sym("unloaded_area")
    p_cca = sym("p_lld_cca")
    log_env = sym("ble_log_env")
    log_async = sym("ble_log_async_env")
    llc_env = sym("llc_env")
    lld_con_env = sym("lld_con_env")
    coex_hooks = sym("bt_rf_coex_hooks_p")
    sdk_opts = sym("sdk_cfg_priv_opts")
    rwip_priority = sym("rwip_priority")
    init_max_aux_dur = sym("lld_init_max_aux_dur_tab")
    scan_max_aux_dur = sym("lld_scan_max_aux_dur_tab")
    sch_slice_params = sym("sch_slice_params")
    log_lvl = sym("g_bt_plf_log_level")
    lld_sync_env = sym("lld_sync_env")
    lld_scan_env = sym("lld_scan_env")
    lld_scan_sync_env = sym("lld_scan_sync_env")
    scan_anchor = sym("w59_lld_scan_LANCHOR2") or sym("lld_scan_evt_end_reason")
    lld_adv_env = sym("lld_adv_env")
    lld_per_adv_env = sym("lld_per_adv_env")
    lld_init_env = sym("lld_init_env")
    con_cntl_pkt_info = sym("lld_con_cntl_pkt_info")
    p_lld_env = sym("p_lld_env")
    con_interval_min = sym("g_ble_con_interval_min")
    p_buf_env = sym("p_ble_util_buf_env")
    g_event_empty = sym("g_event_empty")
    ke_env = sym("ke_env")
    sch_arb_env = sym("sch_arb_env")
    hci_tl_env = sym("hci_tl_env")
    big_hex_p256 = sym("bigHexP256")
    hli_funcs = sym("r_hli_funcs_p")
    rwip_rst_state = sym("rwip_rst_state")
    rwip_rf = sym("rwip_rf")
    btdm_env_p = sym("btdm_env_p")
    # r_sdk_config_get_opts returns the RET_SLOT word: a config block at F+0x200.
    def opts(b23):
        cfg = bytearray(0x40)
        cfg[23] = b23
        return {RET: u32(a(F + 0x200)), F + 0x200: bytes(cfg)}
    # ble_log_env -> {+20 u8 level limit, +24 u32 module mask, +28 -> u32 per-module type masks}
    def log_cfg(level, mask, types):
        env = bytearray(0x20)
        env[20] = level
        env[24:28] = u32(mask)
        env[28:32] = u32(a(F + 0x340))
        return {F + 0x300: bytes(env), F + 0x340: u32(*types)}
    pwr = sym("btdm_pwr_state")
    osi_funcs = sym("r_osi_funcs_p")
    prog_delay = sym("rwip_prog_delay")
    g_time_msb = sym("g_time_msb")
    g_conflict_elt = sym("g_conflict_elt")
    sch_plan_env = sym("sch_plan_env")
    coex_cfg_p = sym("bt_rf_coex_cfg_p")
    phy_v2m = sym("co_phy_value_to_mask")
    phy_m2v = sym("co_phy_mask_to_value")
    phy_2r = sym("co_phy_to_rate")
    p_llm_env = sym("p_llm_env")
    g_rw_init_sem = sym("g_rw_init_sem")
    g_rw_schd_queue = sym("g_rw_schd_queue")
    g_waking_sem = sym("g_waking_sleeping_sem")
    g_rw_task_hdl = sym("g_rw_controller_task_handle")
    adv_prop2type = sym("adv_evt_prop2type")
    rate2phy = sym("co_rate_to_phy")
    def _ari_case(r0=0, r1=0, ral=0, r18=0, r19=0, act_id=0, props=0, status=0,
                  adv_type=0, tgt_type=0, rate25=0, rate26=0, rssi=0xd0,
                  interval=16, dlen=8, r9=0, r15=0, act0=0, act1=0,
                  env212=0, env215=2, rflags=0, cfg8=0,
                  rpa_res=0, fc_chk=0, fc_upd=0, dup_chk=0, mesh_chk=0):
        # F+0x000: report (48B)
        rep = bytearray(48)
        rep[0], rep[1] = r0, r1
        rep[2:4] = pack("<H", ral)
        rep[4:10] = bytes([0x11, 0x22, 0x33, 0x44, 0x55, r9])
        rep[10:16] = bytes([0x66, 0x77, 0x88, 0x99, 0xaa, r15])
        rep[16:18] = pack("<H", 0x3123)
        rep[18], rep[19], rep[20] = r18, r19, act_id
        rep[21], rep[22], rep[23], rep[24] = props, status, adv_type, tgt_type
        rep[25], rep[26], rep[27], rep[28] = rate25, rate26, 0x7f, rssi
        rep[30:32] = pack("<H", interval)
        rep[32] = dlen
        rep[34:36] = pack("<H", 0x40)
        rep[36:40] = u32(a(F + 0x380))
        rep[40] = 0
        # F+0x080: llm_env (256B): +8 -> act_tbl at F+0x200, +12..17 local_bdaddr, +200 rssi_corr, +212 dup_flags, +215 ver
        env = bytearray(256)
        env[8:12] = u32(a(F + 0x200))
        env[12:18] = bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff])
        env[200:202] = pack("<h", -20)
        env[212] = env212
        env[215] = env215
        # F+0x200: act_tbl[0] -> activity at F+0x240
        act = bytearray(16)
        act[0], act[1] = act0, act1
        # F+0x280: exchange memory / resolving list entry (64B)
        em = bytearray(64)
        em[0:2] = pack("<H", rflags)
        em[18:24] = bytes([1, 2, 3, 4, 5, 6])
        em[24:30] = bytes([7, 8, 9, 10, 11, 12])
        em[46:52] = bytes([13, 14, 15, 16, 17, 18])
        # F+0x300: scan_cfg (16B): +8 = cfg8
        scfg = bytearray(16)
        scfg[8] = cfg8
        # F+0x380: payload data (256B), F+0x480: event msg (256B)
        mem = {F: bytes(rep), F + 0x80: bytes(env), F + 0x200: u32(a(F + 0x240)),
               F + 0x240: bytes(act), F + 0x280: bytes(em), F + 0x300: bytes(scfg),
               F + 0x380: bytes(range(256)), F + 0x480: bytes(256)}
        ab = {p_llm_env: u32(a(F + 0x80)),
              adv_prop2type: bytes(range(32)),
              rate2phy: bytes([1, 2, 3, 3, 0])}
        rcb = {"lld_priv_rpa_res": rpa_res,
               "r_emi_get_mem_addr_by_offset": a(F + 0x280),
               "r_llm_adv_rep_flow_control_check_eco": fc_chk,
               "r_llm_adv_rep_flow_control_update_eco": fc_upd,
               "r_lld_scan_start_eco": a(F + 0x300),
               "r_llm_le_scan_duplicate_opt_get": a(F + 0x300),
               "llm_scan_check_mesh_adv_data": mesh_chk,
               "r_llm_adv_reports_list_check": dup_chk,
               "r_ke_msg_alloc": a(F + 0x480)}
        return dict(args=(0, a(F)), mem=mem, abs=ab, ret_by_cb=rcb)
    def _esr_case(hdl=1, op=3, frag=0, dlen=8, ver=0, state=1, props=2,
                  act_buf=0, pend_buf=0, pend_len=0, cap=251, phy21=1, phy23=1,
                  alloc_ret=0x100, coded500=0, has_hooks=False, hook_fn=True,
                  max_act=2, match_hdl=1):
        cmd = bytearray(64)
        cmd[0], cmd[1], cmd[2], cmd[3] = hdl, op, frag, dlen
        cmd[4:4 + min(dlen, 32)] = bytes(range(min(dlen, 32)))
        env = bytearray(256)
        env[8:12] = u32(a(F + 0x200))
        env[215] = ver
        aset = bytearray(68)
        aset[0:4] = u32(a(F + 0x280))
        aset[42:44] = pack("<H", 0x55)
        aset[50:52] = pack("<H", act_buf)
        aset[54:56] = pack("<H", pend_buf)
        aset[56:58] = pack("<H", pend_len)
        aset[58:60] = pack("<H", cap)
        aset[64] = state
        par = bytearray(32)
        par[0] = match_hdl
        par[2:4] = pack("<H", props)
        par[7:11] = bytes([0x20, 0x00, 0x00, 0x07])
        par[21], par[22], par[23] = phy21, 0x01, phy23
        opts_b = bytearray(32)
        opts_b[13] = max_act
        hooks_b = bytearray(16)
        if hook_fn:
            hooks_b[4:8] = u32(STUB[0])
        mem = {F: bytes(cmd), F + 0x80: bytes(env), F + 0x200: bytes(aset),
               F + 0x280: bytes(par), F + 0x300: bytes(opts_b),
               F + 0x340: bytes(hooks_b), F + 0x380: bytes(64)}
        ab = {p_llm_env: u32(a(F + 0x80)),
              coex_hooks: u32(a(F + 0x340) if has_hooks else 0)}
        rcb = {"r_sdk_config_get_opts": a(F + 0x300),
               "r_ble_util_buf_adv_tx_alloc": alloc_ret,
               "r_emi_get_mem_addr_by_offset": a(F + 0x380),
               "lld_phy_coded_500k_get": coded500}
        return dict(args=(a(F), 0x2038), mem=mem, abs=ab, ret_by_cb=rcb)
    def _iei_case(cid=0, conn=1, state=5, has_req=True, req1=0, phy_min=1, phy_max=1,
                  env34=0, env215=2, env216=0, dev_flag=0, addr_type=0,
                  opts13=3, opts21=0, dur_min=5000, sd_ret=0, dev_ret=12,
                  evt_mask=0, has_hooks=False, h0=True, h1=True):
        # F+0x000: ind (64B)
        ind = bytearray(64)
        ind[0], ind[1] = cid, conn
        ind[2:8] = bytes([1, 2, 3, 4, 5, 6])
        ind[8:14] = bytes([7, 8, 9, 10, 11, 12])
        ind[14:20] = bytes([13, 14, 15, 16, 17, 18])
        ind[20:24] = bytes([0x11, 0x22, 0x33, 0x44])
        ind[24:28] = pack("<HH", 24, 4)
        ind[28:32] = pack("<I", 0x1000)
        ind[32] = addr_type
        ind[38], ind[39] = 0, 1
        ind[44:47] = bytes([0xaa, 0xbb, 0xcc])
        ind[48], ind[49], ind[52] = 5, 2, 1
        # F+0x080: llm_env (256B)
        env = bytearray(256)
        env[8:12] = u32(a(F + 0x200))
        env[29:34] = bytes([0xff, 0xff, 0xff, 0xff, 0x1f])
        env[34] = env34
        env[45] = dev_flag
        env[215], env[216] = env215, env216
        # F+0x200: activity[0] (68B)
        act = bytearray(68)
        if has_req:
            act[0:4] = u32(a(F + 0x280))
        act[64] = state
        # F+0x280: request (48B): +1 req1, +18 latency, +20 timeout, +22 min_slots, +24 max_slots
        req = bytearray(48)
        req[1] = req1
        req[18:26] = pack("<HHHH", 0, 100, phy_min, phy_max)
        opts_b = bytearray(32)
        opts_b[13], opts_b[21] = opts13, opts21
        priv_b = bytearray(32)
        priv_b[16:18] = pack("<H", 10)
        hooks_b = bytearray(16)
        if h0:
            hooks_b[0:4] = u32(STUB[0])
        if h1:
            hooks_b[4:8] = u32(STUB[1])
        mem = {F: bytes(ind), F + 0x80: bytes(env), F + 0x200: bytes(act),
               F + 0x280: bytes(req), F + 0x300: bytes(opts_b),
               F + 0x340: bytes(hooks_b), F + 0x380: bytes(64)}
        ab = {p_llm_env: u32(a(F + 0x80)),
              coex_hooks: u32(a(F + 0x340) if has_hooks else 0),
              sdk_opts: bytes(priv_b)}
        rcb = {"r_sdk_config_get_opts": a(F + 0x300),
               "r_lld_con_evt_duration_min_get": dur_min,
               "r_lld_con_evt_sd_evt_time_get": sd_ret,
               "r_llm_dev_list_search": dev_ret,
               "r_llm_le_evt_mask_check": evt_mask,
               "r_ke_msg_alloc": a(F + 0x380)}
        return dict(args=(0, a(F), 0, 0), mem=mem, abs=ab, ret_by_cb=rcb)
    def _ci_case(rx_type=5, aa=0x8e89bed6, aa_check=0, aa_ok=1,
                 timeout=200, interval=40, latency=0, channels=37,
                 channel_last=0x1f, hop=5, window_offset=0, window_size=1,
                 peer_offset=0, rl_flags=0, peer_compare=1,
                 local=False, local_index=0):
        # The EMI getter returns the base of the requested controller-memory
        # region. Keep each region separate and model the exact call order.
        env = bytearray(256)
        env[216] = 0
        rx = bytearray(32)
        rx[4:6] = pack("<H", rx_type)
        rx[14:16] = pack("<H", peer_offset)
        rx[18:20] = pack("<H", 0x2000)
        packet = bytearray(34)
        packet[0:6] = bytes.fromhex("112233445566")
        packet[12:16] = pack("<I", aa)
        packet[19] = window_size
        packet[20:22] = pack("<H", window_offset)
        packet[22:24] = pack("<H", interval)
        packet[24:26] = pack("<H", latency)
        packet[26:28] = pack("<H", timeout)
        packet[28:32] = b"\xff\xff\xff\xff"
        packet[32] = channel_last
        packet[33] = hop
        activity = bytearray(90)
        if local:
            activity[20:22] = pack("<H", 4)
            activity[44:46] = pack("<H", 0xc60 + 52 * local_index)
        resolving = bytearray(64)
        resolving[0:2] = pack("<H", rl_flags)
        resolving[24:30] = bytes.fromhex("aabbccddeeff")
        resolving[46:52] = bytes.fromhex("102030405060")
        opts_ext = bytearray(48)
        opts_ext[36] = aa_check
        mem = {
            F: bytes(env),
            F + 0x200: bytes(rx),
            F + 0x280: bytes(packet),
            F + 0x300: bytes(activity),
            F + 0x380: bytes(resolving),
            F + 0x3d0: bytes(opts_ext),
        }
        ab = {
            p_lld_env: u32(a(F)),
            con_interval_min: pack("<H", 6),
        }
        emi = [a(F + 0x200), a(F + 0x200), a(F + 0x280),
               a(F + 0x200)]
        if peer_offset == 0:
            emi.append(a(F + 0x200))
        else:
            emi.extend((a(F + 0x380 + 24), a(F + 0x380),
                        a(F + 0x380)))
            if rl_flags & 2:
                emi.append(a(F + 0x380))
            matched = (rl_flags & 0x0a) == 0x0a and peer_compare == 0
            if not matched:
                emi.append(a(F + 0x380))
                if rl_flags & 2:
                    emi.append(a(F + 0x380))
        emi.append(a(F + 0x300))
        if local:
            emi.append(a(F + 0x300))
            emi.extend((a(F + 0x380), a(F + 0x380), a(F + 0x380 + 46)))
        rcb = {
            "r_emi_get_mem_addr_by_offset": emi,
            "r_sdk_config_get_opts_ext": a(F + 0x3d0),
            "r_lld_adv_utils_verify_aa": aa_ok,
            "r_co_nb_good_le_channels": channels,
            "r_co_bdaddr_compare": peer_compare,
        }
        return dict(args=(0,), mem=mem, abs=ab, ret_by_cb=rcb)
    def _ci_cases(include_aa):
        cases = [
            _ci_case(rx_type=4),
            _ci_case(timeout=9),
            _ci_case(timeout=3201),
            _ci_case(interval=5),
            _ci_case(interval=8),
            _ci_case(interval=3201),
            _ci_case(latency=500),
            _ci_case(timeout=20, interval=40, latency=1),
            _ci_case(channels=1),
            _ci_case(channel_last=0xe0),
            _ci_case(hop=4),
            _ci_case(hop=17),
            _ci_case(window_offset=41),
            _ci_case(window_size=0),
            _ci_case(interval=10, window_size=9),
            _ci_case(rx_type=0x45),
            _ci_case(peer_offset=0xc60, rl_flags=0x0b, peer_compare=0),
            _ci_case(peer_offset=0xc60, rl_flags=0x80a, peer_compare=1),
            _ci_case(peer_offset=0xc60, rl_flags=0),
            _ci_case(peer_offset=0xc60, rl_flags=0x802),
            _ci_case(peer_offset=0xc60, rl_flags=0x0a, peer_compare=1),
            _ci_case(peer_offset=0xc60, rl_flags=0xab, peer_compare=0,
                     local=True),
            _ci_case(local=True, local_index=10),
            _ci_case(local=True, rl_flags=0x80),
            _ci_case(local=True, rl_flags=0x20),
        ]
        if include_aa:
            cases[1:1] = [
                _ci_case(aa=0x12341234),
                _ci_case(aa_check=1, aa_ok=0),
                _ci_case(aa_check=1, aa_ok=1),
            ]
        return cases
    def _ipr_case(table_null=False, env_null=False, ready=True, state=0,
                  env_busy=0, table_busy=0, status=0, pdu=0,
                  ext_enabled=1, flags=0x40, header_high=0x2a00):
        table = bytearray(96)
        env = bytearray(96)
        lld = bytearray(256)
        rx = bytearray(24)
        desc = bytearray(96)
        opts_ext = bytearray(48)
        if not env_null:
            table[0:4] = u32(a(F + 0x100))
        table[80] = table_busy
        env[61] = state
        env[80] = env_busy
        env[82] = 0
        lld[216] = 0
        rx[2:4] = pack("<H", status)
        rx[4:6] = pack("<H", pdu)
        rx[6:8] = pack("<H", header_high)
        rx[8:10] = pack("<H", 0x3456)
        rx[10:12] = pack("<H", 0x12)
        rx[12:14] = pack("<H", 100)
        rx[16:18] = pack("<H", flags)
        rx[18:20] = pack("<H", 0x2468)
        opts_ext[24] = ext_enabled
        mem = {
            F: bytes(table),
            F + 0x100: bytes(env),
            F + 0x200: bytes(lld),
            F + 0x300: bytes(rx),
            F + 0x340: bytes(desc),
            F + 0x400: bytes(opts_ext),
        }
        ab = {
            lld_init_env: u32(0 if table_null else a(F)),
            p_lld_env: u32(a(F + 0x200)),
        }
        emi = [a(F + 0x300), a(F + 0x340)]
        emi.extend([a(F + 0x300)] * 7)
        if (status & 0x603d) == 0 and table_busy == 0:
            emi.extend((a(F + 0x300), a(F + 0x300)))
            if (pdu & 0x0e) != 0 and ext_enabled:
                emi.append(a(F + 0x300))
        rcb = {
            "r_lld_rxdesc_check_hack": [1, 0] if ready else [0],
            "r_emi_get_mem_addr_by_offset": emi,
            "r_sdk_config_get_opts_ext": a(F + 0x400),
        }
        return dict(args=(0,), mem=mem, abs=ab, ret_by_cb=rcb)
    def _iad_case(header=0x2240, clock_hi=0x12):
        table = bytearray(16)
        entry = bytearray(96)
        lld = bytearray(256)
        rx = bytearray(24)
        payload = bytes.fromhex("112233445566")
        table[0:4] = u32(a(F + 0x100))
        entry[82] = 3
        lld[216] = 0
        rx[4:6] = pack("<H", header)
        rx[6:8] = pack("<H", 0)
        rx[8:10] = pack("<H", 0x3456)
        rx[10:12] = pack("<H", clock_hi)
        rx[12:14] = pack("<H", 100)
        rx[14:16] = pack("<H", 0x7788)
        mem = {
            F: bytes(table),
            F + 0x100: bytes(entry),
            F + 0x200: bytes(lld),
            F + 0x300: bytes(rx),
            F + 0x380: payload,
        }
        ab = {lld_init_env: u32(a(F)), p_lld_env: u32(a(F + 0x200))}
        emi = [a(F + 0x300)] * 8
        emi.extend((a(F + 0x380), a(F + 0x300), a(F + 0x300)))
        rcb = {
            "r_emi_get_mem_addr_by_offset": emi,
            "r_co_ble_pkt_dur_in_us": [50, 80],
            "r_ble_log_internal_x2": 0,
        }
        return dict(args=(0, 0x2468), mem=mem, abs=ab, ret_by_cb=rcb)
    def _is_case(state=0, now=100, reference=90, keep_priority=0,
                 old_priority=1, phy=1, duration=100, field76=0,
                 remaining=10, reset_remaining=6, interval=20,
                 slice_start=0x2340, slice_limit=4000, arb=0):
        table = bytearray(16)
        env = bytearray(96)
        emi = bytearray(90)
        priority = bytearray(32)
        max_aux = bytearray(16)
        priv = bytearray(80)
        slice_params = bytearray(8)
        table[0:4] = u32(a(F + 0x100))
        env[4:8] = u32(0x11111111)
        env[22] = old_priority
        env[36:40] = u32(remaining)
        env[44:48] = pack("<HH", interval, reset_remaining)
        env[61] = state
        env[64:76] = pack("<III", 0x1234, 0x5678, duration)
        env[76], env[77], env[80], env[82] = field76, phy, 0xa5, 0
        emi[4:6] = pack("<H", 0xa55a)
        emi[38:40] = pack("<H", 0x03a5)
        priority[2], priority[3] = 5, 7
        priority[6], priority[7] = 9, 11
        max_aux[2:10] = pack("<HHHH", 10, 20, 30, 40)
        priv[50:52] = pack("<H", 12)
        slice_params[0:6] = pack("<IH", slice_start, slice_limit)
        mem = {
            F: bytes(table),
            F + 0x100: bytes(env),
            F + 0x300: bytes(emi),
        }
        ab = {
            lld_init_env: u32(a(F)),
            rwip_priority: bytes(priority),
            init_max_aux_dur: bytes(max_aux),
            sdk_opts: bytes(priv),
            sch_slice_params: bytes(slice_params),
        }
        rcb = {
            "r_lld_read_clock": now,
            "r_sch_arb_insert": arb,
            "r_emi_get_mem_addr_by_offset": a(F + 0x300),
        }
        return dict(args=(0, reference, keep_priority), mem=mem, abs=ab,
                    ret_by_cb=rcb)
    def _ss_case(state=1, index=1, slot=1, priority=4, phy=0, window=0x2000,
                 env54=1500, field84=5, b111=0, mode=0, b57=0, arb=0,
                 opts24=1, clock=0x0123456, fine=311, pflags=0x1b):
        # lld_scan.o r_lld_scan_sched: env = lld_scan_env[index]; reads
        # +4/+8 (latched clock/fine), +16 duration, +20/+22 priority, +54,
        # +56 exchange record, +57, +61 mode, +62 state, +67, +72/+76/+80,
        # +84, +85 rate, +111 (highest offset read). Exchange records are
        # 90 bytes (`li a5,90; mul` at +0x10e) at r_emi_get_mem_addr_by_offset(1024).
        table = bytearray(16)
        env = bytearray(128)
        emi = bytearray(0x100)
        priority_tab = bytearray(32)
        max_aux = bytearray(8)
        priv = bytearray(64)
        opts = bytearray(32)
        table[4 * index:4 * index + 4] = u32(a(F + 0x100))
        env[4:12] = u32(0x11111111, 0x22222222)
        env[16:20] = u32(0x33333333)
        env[20:22] = pack("<H", 0xffff)
        env[22] = priority
        env[54:56] = pack("<H", env54)
        env[56], env[57], env[61], env[62] = slot, b57, mode, state
        env[67] = 0x5a
        env[72:84] = u32(clock, fine, window)
        env[84], env[85], env[111] = field84, phy, b111
        record = 90 * slot
        # Neighbouring bits set so the masked read-modify-writes are visible.
        for off, val in ((0, 0xa5b5), (4, 0x5aff), (20, 0x1234), (26, 0x4321),
                         (32, 0x7777), (38, 0x03ff), (40, 0xffff)):
            emi[record + off:record + off + 2] = pack("<H", val)
        priority_tab[2], priority_tab[3] = 6, pflags
        # 1M, 2M, coded S8 and S2 maximum AUX durations in microseconds.
        max_aux[0:8] = pack("<HHHH", 2128, 1080, 17040, 4542)
        priv[50:52] = pack("<H", 150)
        opts[24] = opts24
        mem = {F: bytes(table), F + 0x100: bytes(env), F + 0x300: bytes(emi),
               F + 0x500: bytes(opts)}
        ab = {lld_scan_env: u32(a(F)), rwip_priority: bytes(priority_tab),
              scan_max_aux_dur: bytes(max_aux), sdk_opts: bytes(priv)}
        rcb = {
            "r_sch_arb_insert": arb,
            "r_emi_get_mem_addr_by_offset": a(F + 0x300),
            "r_sdk_config_get_opts_ext": a(F + 0x500),
            "r_ble_log_internal_x3": 0x6c6f6733,
            "r_lld_scan_try_sched_eco": 0x7e,
        }
        return dict(args=(index, 0x2468, 0x1357), mem=mem, abs=ab,
                    ret_by_cb=rcb)
    def _ctp_case(link=1, opcode=5, programmed=0, control=None, data=(),
                  remaining=0, flags=0, limit=27, producer=0, start=0,
                  opts66=0, log_level=0, expected=0x0102, state=3,
                  t114=6, t124=0x0100, t126=0x0020, em=None,
                  other_status=0, x2_ret=0x51):
        """r_lld_con_tx_prog_new_packet_hack: connection env at F (link's
        lld_con_env slot), LLCP control descriptor at F + 0x100 ({next,
        payload EM offset +4, length +6}), data buffers at F + 0x140 + 0x20*i
        ({next, payload +4, meta +6: 10-bit length, LLID in bits 12-13}).
        Exchange memory is mapped at arena 0x1800: TX descriptors at EM
        0x1400 + 14*index, index = 9*link + producer (env+142 holds the
        link's descriptor ring, 9 entries each)."""
        env = bytearray(160)
        for i in range(160):
            env[i] = (0x40 + i) & 0xff
        env[36:40] = u32(a(F + 0x100) if control else 0)
        env[48:52] = u32(a(F + 0x140) if data else 0)
        env[68:70] = pack("<H", expected)
        env[70] = state
        env[114:116] = pack("<H", t114)
        env[124:128] = pack("<HH", t124, t126)
        env[130:134] = pack("<HH", remaining, flags)
        env[140], env[142] = limit, link
        env[144], env[145], env[146] = start, producer, programmed
        # Nonzero neighbours below the env make stray offsets visible.
        mem = {F - 0x100: bytes((0x91 + 3 * i) & 0xff for i in range(0x100)),
               F: bytes(env)}
        if control:
            mem[F + 0x100] = u32(0xdeadbeef) + pack("<HB", control[0], control[1]) + b"\xa5"
        for i, (payload, meta, nxt) in enumerate(data):
            nxt_addr = a(F + 0x140 + 0x20 * nxt) if nxt is not None else 0
            mem[F + 0x140 + 0x20 * i] = u32(nxt_addr) + pack("<HH", payload, meta)
        emem = bytearray(0x1600)
        for i in range(0x200, 0x600):
            emem[i] = (i * 7) & 0xff
        ring = 9 * link
        for slot in range(2):
            d = 0x1400 + 14 * (ring + slot)
            status = (0x8123 if slot == producer else other_status | 0x0456)
            emem[d:d + 6] = pack("<HHH", status, 0x7f2e, 0x3c3c)
        for off, raw in (em or {}).items():
            emem[off:off + len(raw)] = raw
        mem[0x1800] = bytes(emem)
        ab = {lld_con_env: u32(*([0] * link), a(F)),
              sdk_opts + 66: bytes([opts66]),
              log_lvl: u32(log_level)}
        if con_cntl_pkt_info:
            ab[con_cntl_pkt_info] = bytes([0xee]) * 84
        return dict(args=(link, opcode), mem=mem, abs=ab,
                    cb_effects={"r_emi_get_mem_addr_by_offset": ("offset", a(0x1800))},
                    ret_by_cb={"r_ble_log_internal_x2": x2_ret})
    def _ipt_case(active=1, tx_status=0x8000, end_type=0, rx_offset=0,
                  env50=0, rx_flags=0, first=1, second=2):
        env = bytearray(96)
        entry = bytearray(96)
        tx_mem = bytearray(256)
        rx_mem = bytearray(64)
        # Retail lld_init.o allocates 56 bytes via
        # r_ke_msg_alloc(521, 0, 255, 56); pad the compared arena region.
        msg = bytearray(64)
        tx_index = 1
        tx_delta = tx_index * 9 * 14
        env[0:4] = u32(a(F + 0x100))
        # PHY-2 connection parameters at env + phy*10.
        env[22:30] = pack("<HHHH", 0x1111, 0x2222, 0x3333, 0x4444)
        env[30] = 0x55
        env[44] = tx_index
        env[45:50] = bytes([1, 2, 3, 4, 5])
        env[50], env[51] = env50, 3
        env[52:56] = bytes([6, 7, 8, 9])
        env[56:62] = bytes([10, 11, 12, 13, 14, 15])
        env[76:79] = pack("<H", rx_offset) + bytes([2])
        env[80], env[88] = active, 0x66
        entry[50:56] = bytes([0xa1, 0xa2, 0xa3, 0xa4, 0xa5, 0xa6])
        entry[56:60] = pack("<HH", first, second)
        tx_mem[tx_delta:tx_delta + 2] = pack("<H", tx_status)
        rx_mem[0:2] = pack("<H", rx_flags)
        mem = {
            F: bytes(env),
            F + 0x100: bytes(entry),
            F + 0x300: bytes(tx_mem),
            F + 0x400: bytes([0xb1, 0xb2, 0xb3, 0xb4, 0xb5, 0xb6]),
            F + 0x420: bytes([0xc1, 0xc2, 0xc3, 0xc4, 0xc5, 0xc6]),
            F + 0x440: bytes([0xd1, 0xd2, 0xd3, 0xd4, 0xd5, 0xd6]),
            F + 0x480: bytes(rx_mem),
            F + 0x600: bytes(msg),
        }
        emi = [a(F + 0x300)]
        if active and (tx_status & 0x8000) and end_type == 0 and rx_offset:
            emi.append(a(F + 0x400))
            if env50 & 2:
                emi.append(a(F + 0x480))
                if rx_flags & 0x80:
                    emi.append(a(F + 0x440))
            emi.append(a(F + 0x480))
            if rx_flags & 8:
                emi.extend((a(F + 0x420), a(F + 0x480)))
        emi.extend((a(F + 0x300), a(F + 0x300)))
        rcb = {
            "r_emi_get_mem_addr_by_offset": emi,
            "r_lld_init_evt_end_type_get": end_type,
            "r_ke_msg_alloc": a(F + 0x600),
            "r_lld_init_process_pkt_tx_cal_con_timestamp": 0x12345678,
            "r_lld_init_end": 0,
        }
        return dict(args=(0,), mem=mem,
                    abs={lld_init_env: u32(a(F)),
                         rate2phy: bytes([0, 1, 2, 3])},
                    ret_by_cb=rcb)
    def _itc_case(option=0, env89=0, rate=1, period=10, offset=2,
                  base=100, delay=3):
        env = bytearray(96)
        entry = bytearray(96)
        emi = bytearray(90)
        priv = bytearray(80)
        env[0:4] = u32(a(F + 0x100))
        # co_rate_to_phy[rate] == 1, so timing parameters are at env + 10.
        env[12:16] = pack("<HH", period, offset)
        env[78] = rate
        env[84:88] = u32(base)
        env[89] = env89
        entry[82] = 0
        emi[68:70] = pack("<H", delay)
        priv[54] = option
        return dict(args=(0,),
                    mem={F: bytes(env), F + 0x100: bytes(entry),
                         F + 0x200: bytes(emi)},
                    abs={lld_init_env: u32(a(F)),
                         rate2phy: bytes([0, 1, 1, 1]),
                         sdk_opts: bytes(priv)},
                    ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)})
    def _bci_case(init_sem=0, lvl=0, magic0=0x5a5aa5a5, magic1=0x02509280,
                  c23=1, c30=2, c44_b2=1, c44_b3=1, c48=2, c52=10,
                  ext24=0, ext30=1, ext35=0, opts13=3, opts23=0,
                  priv9=0, priv10=0, priv11=2,
                  h4tl_ret=0, lld_i=1, llm_i=1, buf_i=1, fl_i=1, hci_i=1,
                  alloc116=None, alloc120=None, sem36=None, q76=0x2222, task100=1):
        # F+0x000: cfg (64B)
        cfg = bytearray(64)
        cfg[0:8] = pack("<II", magic0, magic1)
        cfg[23] = c23
        cfg[24:28] = u32(a(F + 0x380))
        cfg[30] = c30
        cfg[32:36] = u32(0x11)
        cfg[44:48] = bytes([0, 0, c44_b2, c44_b3])
        cfg[48] = c48
        cfg[52:54] = pack("<H", c52)
        # F+0x080: opts (32B)
        opts_b = bytearray(32)
        opts_b[8:10] = pack("<H", 2048)
        opts_b[10] = 5
        opts_b[11] = 0
        opts_b[13] = opts13
        opts_b[23] = opts23
        # F+0x0c0: opts_ext (48B)
        ext_b = bytearray(48)
        ext_b[6:10] = pack("<HH", 4, 8)
        ext_b[24] = ext24
        ext_b[30] = ext30
        ext_b[35] = ext35
        # F+0x100: osi_funcs table (256B)
        osi_tbl = bytearray(256)
        for off in (36, 52, 76, 100, 116, 120, 124, 232):
            osi_tbl[off:off + 4] = u32(_w59.ADDR_MAP[f"osi_slot_{off}"])
        # F+0x280: env (40B), F+0x300: task_env (16B), F+0x340: mem12 (16B)
        priv_b = bytearray(32)
        priv_b[9] = priv9
        priv_b[10] = priv10
        priv_b[11] = priv11
        mem = {F: bytes(cfg), F + 0x80: bytes(opts_b), F + 0xc0: bytes(ext_b),
               F + 0x100: bytes(osi_tbl), F + 0x280: bytes(48),
               F + 0x300: bytes(16), F + 0x340: bytes(16)}
        ab = {g_rw_init_sem: u32(init_sem), g_rw_schd_queue: u32(0),
              g_waking_sem: u32(0), g_rw_task_hdl: u32(0),
              btdm_env_p: u32(0), osi_funcs: u32(a(F + 0x100)),
              log_lvl: pack("<i", lvl), sdk_opts: bytes(priv_b)}
        rcb = {"r_sdk_config_get_opts": a(F + 0x80),
               "r_sdk_config_get_opts_ext": a(F + 0xc0),
               "r_h4tl_eif_register": h4tl_ret,
               "btdm_hli_get_funcs": a(F + 0x340),
               "btdm_hli_get_null_funcs": a(F + 0x340),
               "r_lld_env_init": lld_i, "r_llm_env_init": llm_i,
               "r_ble_util_buf_env_init": buf_i, "r_flash_env_init": fl_i,
               "r_hci_tl_env_init": hci_i,
               "r_btdm_vnd_ol_task_env_get": a(F + 0x300),
               "osi_slot_116": a(F + 0x280) if alloc116 is None else alloc116,
               "osi_slot_120": a(F + 0x340) if alloc120 is None else alloc120,
               "osi_slot_36": 0x1111 if sem36 is None else sem36,
               "osi_slot_76": q76, "osi_slot_100": task100, "osi_slot_52": 1}
        return dict(args=(a(F),), mem=mem, abs=ab, ret_by_cb=rcb)
    def _ead_case(hdl=1, op=3, frag=0, dlen=8, ver=0, state=1, props=0,
                  prev_buf=0, pend_buf=0, used=0, cap=251, phy21=1, phy23=1,
                  con_len_err=0, alloc_ret=0x100, coded500=0, has_hooks=False,
                  hook_fn=True, max_act=2, match_hdl=1):
        # F+0x000: cmd (64B)
        cmd = bytearray(64)
        cmd[0], cmd[1], cmd[2], cmd[3] = hdl, op, frag, dlen
        cmd[4:4 + min(dlen, 32)] = bytes(range(min(dlen, 32)))
        # F+0x080: llm_env (256B): +8 -> adv_table at F+0x200, +215 = ver
        env = bytearray(256)
        env[8:12] = u32(a(F + 0x200))
        env[215] = ver
        # F+0x200: adv_table[0] (68B)
        aset = bytearray(68)
        aset[0:4] = u32(a(F + 0x280))
        aset[40:42] = pack("<H", prev_buf)
        aset[44:46] = pack("<H", pend_buf)
        aset[46:48] = pack("<H", used)
        aset[48:50] = pack("<H", cap)
        aset[52:54] = pack("<H", 0x55)
        aset[64] = state
        # F+0x280: params (32B)
        par = bytearray(32)
        par[0] = match_hdl
        par[2:4] = pack("<H", props)
        par[7:11] = bytes([0x20, 0x00, 0x00, 0x07])
        par[21] = phy21
        par[22] = 0x01
        par[23] = phy23
        # F+0x300: opts (32B): +13 = max_act
        opts_b = bytearray(32)
        opts_b[13] = max_act
        # F+0x340: coex hooks table: +4 -> STUB[0] (osi_slot_0)
        hooks_b = bytearray(16)
        if hook_fn:
            hooks_b[4:8] = u32(STUB[0])
        mem = {F: bytes(cmd), F + 0x80: bytes(env), F + 0x200: bytes(aset),
               F + 0x280: bytes(par), F + 0x300: bytes(opts_b),
               F + 0x340: bytes(hooks_b), F + 0x380: bytes(64)}
        ab = {p_llm_env: u32(a(F + 0x80)),
              coex_hooks: u32(a(F + 0x340) if has_hooks else 0)}
        rcb = {"r_sdk_config_get_opts": a(F + 0x300),
               "r_llm_adv_con_len_check": con_len_err,
               "r_ble_util_buf_adv_tx_alloc": alloc_ret,
               "r_emi_get_mem_addr_by_offset": a(F + 0x380),
               "lld_phy_coded_500k_get": coded500}
        return dict(args=(a(F), 0x2037), mem=mem, abs=ab, ret_by_cb=rcb)
    def _eae_case(en=1, num=1, hdls=(1,), durs=(10,), evts=(0,), ver=0, pending=0,
                  s0=1, s1=0, s2=0, props=0, adv_frag=0, scan_frag=0, scan_len=0,
                  adv_len=0, own_addr=0, per_id=0xff, conn_id=2, opts14=0,
                  max_act=3, hdl_ret=0, con_len_err=0, dev_conn=0, bd_cmp=0,
                  adv_stop=0, adv_start=0, free_get=0, plan_req=0, per_start=0,
                  has_hooks=False, hook_fn=True, null_params=False):
        cmd = bytearray(64)
        cmd[0], cmd[1] = en, num
        for i, h in enumerate(hdls):
            cmd[2 + i] = h
        for i, d in enumerate(durs):
            cmd[12 + 2 * i:14 + 2 * i] = pack("<H", d)
        for i, e in enumerate(evts):
            cmd[32 + i] = e
        env = bytearray(256)
        env[8:12] = u32(a(F + 0x200))
        env[198] = 1
        env[214] = pending
        env[215] = ver
        tbl = bytearray(68 * 3)
        # entry 0
        if not null_params:
            tbl[0:4] = u32(a(F + 0x300))
        tbl[40:42] = pack("<H", 0x10)
        tbl[42:44] = pack("<H", adv_len)
        tbl[44:46] = pack("<H", adv_frag)
        tbl[50:52] = pack("<H", 0x20)
        tbl[52:54] = pack("<H", scan_len)
        tbl[54:56] = pack("<H", scan_frag)
        tbl[60] = 5
        tbl[61] = per_id
        tbl[62] = conn_id
        tbl[64] = s0
        # entry 1 (periodic or second adv set)
        tbl[68:72] = u32(a(F + 0x340))
        tbl[68 + 40:68 + 44] = pack("<HH", 0x30, 8)
        tbl[68 + 64] = s1
        # entry 2 (free/connection slot)
        tbl[136 + 64] = s2
        # params at F+0x300
        par = bytearray(32)
        par[2:4] = pack("<H", props)
        par[7:10] = bytes([0x20, 0x00, 0x00])
        par[10] = 0x07
        par[11] = own_addr
        par[12] = 1
        par[13:19] = bytes([1, 2, 3, 4, 5, 6])
        par[19] = 0
        par[20] = 0x02
        par[21] = 1
        par[22] = 2
        par[23] = 2
        par[24] = 3
        par[25] = 1
        # per_params at F+0x340
        ppar = bytearray(16)
        ppar[2:8] = pack("<HHH", 0x10, 0x20, 0x01)
        opts_b = bytearray(32)
        opts_b[13] = max_act
        hooks_b = bytearray(16)
        if hook_fn:
            hooks_b[0:4] = u32(STUB[0])
        priv_b = bytearray(32)
        priv_b[14:16] = pack("<H", opts14)
        mem = {F: bytes(cmd), F + 0x80: bytes(env), F + 0x200: bytes(tbl),
               F + 0x300: bytes(par), F + 0x340: bytes(ppar),
               F + 0x380: bytes(opts_b), F + 0x3c0: bytes(hooks_b)}
        ab = {p_llm_env: u32(a(F + 0x80)),
              coex_hooks: u32(a(F + 0x3c0) if has_hooks else 0),
              sdk_opts: bytes(priv_b)}
        rcb = {"r_sdk_config_get_opts": a(F + 0x380),
               "r_llm_adv_hdl_to_id": hdl_ret,
               "r_llm_adv_con_len_check": con_len_err,
               "r_llm_is_dev_connected": dev_conn,
               "r_co_bdaddr_compare": bd_cmp,
               "r_lld_adv_stop": adv_stop,
               "r_lld_adv_start_eco": adv_start,
               "r_llm_activity_free_get": free_get,
               "r_llm_per_adv_slot_dur": 4,
               "r_sch_plan_req": plan_req,
               "r_lld_per_adv_start": per_start}
        return dict(args=(a(F), 0x2039), mem=mem, abs=ab, ret_by_cb=rcb)
    def _phy_case(link_id, exp_st, status, st_ret, flags=0, tx_phy=1, rx_phy=1,
                  env_opt=0, f69=0xff, tx_pref=1, rx_pref=1, m1=0, m2=0,
                  host_req=0, sym_req=0, proc_opt=0, phys_upd=0):
        env = bytearray(80)
        env[16:18] = pack("<H", 10)
        env[28] = tx_phy
        env[29] = rx_phy
        env[36:38] = pack("<H", env_opt)
        env[66:68] = pack("<H", flags)
        env[69] = f69
        proc = bytearray(24)
        proc[8:10] = pack("<H", 0x123)
        proc[10] = tx_pref
        proc[11] = rx_pref
        proc[12] = m1
        proc[13] = m2
        proc[14] = host_req
        proc[15] = sym_req
        proc[16:18] = pack("<H", proc_opt)
        mem = {F: bytes(env), F + 0x80: bytes(proc)}
        ab = {llc_env + 4 * link_id: u32(a(F)),
              phy_v2m: bytes([0, 1, 2, 4]),
              phy_m2v: bytes([0, 1, 2, 0, 3]),
              phy_2r: bytes([0, 0, 1, 3])}
        rcb = {"r_llc_proc_get": a(F + 0x80), "r_llc_proc_state_get": st_ret,
               "r_llc_proc_state_set": 0, "r_llc_proc_unreg": 0,
               "r_lld_con_event_counter_get": 0x100,
               "r_lld_con_phys_update": phys_upd,
               "llc_llcp_phy_upd_ind_pdu_send": 0x77}
        return dict(args=(link_id, exp_st, status), mem=mem, abs=ab, ret_by_cb=rcb)
    def _plan_req(dur=4, alt_dur=6, hdl=1, parity=0, period=16):
        b = bytearray(32)
        b[8:16] = pack("<II", dur, alt_dur)
        b[16:18] = pack("<H", hdl)
        b[19] = parity
        b[20:24] = pack("<I", period)
        return bytes(b)
    def _plan_fixed(period=16, dur=4, off=2, hdl=1):
        return pack("<IIIH2x", period, dur, off, hdl)
    def _plan_elt(nxt=0, period=16, off=2, dur=4, alt_dur=6, hdl=2):
        return pack("<IIIIIH2x", nxt, period, off, dur, alt_dur, hdl)
    def _plan_case(mode, alt, req=None, fixed=None, elts=(), msb_prev=0, now_low=0):
        mem = {}
        if req:
            mem[F] = req
        if fixed:
            mem[F + 0x40] = fixed
        for off, data in elts:
            mem[off] = data
        head = a(elts[0][0]) if elts else 0
        ab = {sch_plan_env: u32(head), g_time_msb: bytes([msb_prev]), g_conflict_elt: u32(0)}
        return dict(args=(mode, alt, a(F), a(F + 0x40)), mem=mem, abs=ab,
                    ret_by_cb={"r_rwip_time_get": (now_low, 0),
                               "r_sch_plan_offset_max_calc": 0x1234})
    def _dl_case(link_id, status, state, phy28=1, phy29=1, f66=0, f49=0, f69=0xff,
                 p_oct8=251, p_t10=0x0c00, p_oct12=251, p_t14=0x0c00, p_flg16=1,
                 e_oct8=27, e_oct12=27, e_t10=0x0148, e_t14=0x0148,
                 coex_en=0, coex_t0=0x0b00, coex_t2=0x0b00, opts13=4, lld_ret=0,
                 null_env_after=False):
        env = bytearray(80)
        env[20:28] = pack("<HHHH", e_oct8, e_oct12, e_t10, e_t14)
        env[28] = phy28
        env[29] = phy29
        env[49] = f49
        env[66:68] = pack("<H", f66)
        env[69] = f69
        proc = bytearray(24)
        proc[8:16] = pack("<HHHH", p_oct8, p_t10, p_oct12, p_t14)
        proc[16] = p_flg16
        cfg = bytearray(80)
        cfg[68:72] = u32(a(F + 0x140))
        tbl = pack("<HH", coex_t0, coex_t2)
        opts_b = bytearray(32)
        opts_b[13] = opts13
        mem = {F: bytes(env), F + 0x80: bytes(proc), F + 0x100: bytes(cfg),
               F + 0x140: tbl, F + 0x180: bytes(opts_b)}
        ab = {llc_env + 4 * link_id: u32(a(F)), coex_cfg_p: u32(a(F + 0x100))}
        rcb = {"r_llc_proc_get": a(F + 0x80), "r_llc_proc_state_get": state,
               "r_bt_rf_coex_conn_phy_coded_data_time_limit_en_get_hack": coex_en,
               "r_sdk_config_get_opts": a(F + 0x180),
               "r_lld_con_data_len_update": lld_ret,
               "r_llc_proc_timer_set": 0, "r_llc_proc_unreg": 0}
        return dict(args=(link_id, status), mem=mem, abs=ab, ret_by_cb=rcb)
    def _arb_elt(nxt=0, clk=200, phase=100, deadline=500, dur=1250, flags=0, prio=5):
        return pack("<IIIIIHBx", nxt, clk, phase, deadline, dur, flags, prio)
    def _arb_case(elt_b, active_off=0, wait_offs=(), extra=None, now=(100, 0),
                  conflicts=None, pdelay=2):
        # osi_funcs table at F+0x180: +20 enter=osi_slot_20, +24 leave=osi_slot_24
        osi_tbl = bytearray(32)
        osi_tbl[20:28] = u32(STUB[5], STUB[6])
        mem = {F: elt_b, F + 0x180: bytes(osi_tbl)}
        if extra:
            mem.update(extra)
        env = pack("<IIIII", a(wait_offs[0]) if wait_offs else 0,
                   a(wait_offs[-1]) if wait_offs else 0,
                   a(active_off) if active_off else 0, 0, 0)
        ab = {sch_arb_env: env, osi_funcs: u32(a(F + 0x180)), prog_delay: bytes([pdelay])}
        rcb = {"r_rwip_time_get": now}
        if conflicts is not None:
            rcb["r_sch_arb_conflict_check"] = conflicts
        return dict(args=(a(F),), mem=mem, abs=ab, ret_by_cb=rcb)
    # r_lld_scan_try_sched_hack(index, previous_clock, keep_priority).
    # lld_scan_env points at the scan environment: +0/+4 the per-PHY scan
    # activities (index 0 = 1M, 1 = coded), +8 the scan end clock
    # (all-ones = none), +14..19 the local address, +20 flags (bit 1 random
    # address), +21 filter list index, +22 filter policy (one bit). A scan
    # activity: +4 next clock, +8 fine offset, +16 duration, +20 priority
    # word, +22 priority, +36 remaining window, +40 anchor, +48/+50
    # interval/window (slots), +54, +56 control-structure index, +58
    # channel (five bits), +59 PHY/mode (two bits), +67, +68 sync flag.
    # Control structures are 90 bytes in exchange memory (lld_scan.o
    # +0x224..+0x228 multiplies the index by 90). sch_slice_params: +0 forced
    # start (all-ones = none), +4 duration limit. rwip_priority +0 scan
    # priority, +1 priority increment.
    def _tsh_case(index=0, now=0x0100000, previous=None, elapsed2=20, keep=0,
                  anchor=0, phase=(), window=50, interval=64, cfg_window=32,
                  forced=0xffffffff, limit=0xffff, end_clock=0xffffffff,
                  mode=1, channel=1, cs=1, env20=0, filter=0, filter_id=0,
                  sync=None, rf_reg=0, arb=0, stop_num=2, remainder=7,
                  prio_step=0x3a):
        env = bytearray(0x40)
        scan = bytearray(0x50)
        other = bytearray(b"\x5a" * 0x50)
        emi = bytearray((0xa5 + i) & 0xff for i in range(0x100))
        prev = (now - elapsed2) & 0x0fffffff if previous is None else previous
        env[0:8] = u32(a(F + 0x100), a(F + 0x180)) if index == 0 else u32(a(F + 0x180), a(F + 0x100))
        env[8:12] = u32(end_clock)
        env[14:20] = bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0xc6])
        env[20], env[21], env[22] = env20, filter_id, filter
        scan[0:4] = u32(0xdeadbeef)
        scan[4:24] = u32(0x0abcdef0, 0x123, 0x77777777, 0x88888888) + pack("<HBB", 0x1234, 3, 0x99)
        scan[36:44] = u32(window, 0x0bbbbbbb)
        scan[48:56] = pack("<HHHH", interval, cfg_window, 0x3333, 0x5555)
        scan[56] = cs
        scan[57], scan[58], scan[59] = 0x42, channel, mode
        scan[66:70] = bytes([0x13, 0xaa, 0xbb, 0x14])
        mem = {F: bytes(env), F + 0x100: bytes(scan), F + 0x180: bytes(other),
               F + 0x400: bytes(emi)}
        ab = {lld_scan_env: u32(a(F)),
              lld_scan_sync_env: u32(a(F + 0x200) if sync is not None else 0),
              sch_slice_params: pack("<IH", forced, limit),
              rwip_priority: bytes([0x0b, prio_step]),
              scan_anchor: u32(anchor),
              0x60031048: u32(rf_reg)}
        if sync is not None:
            mem[F + 0x200] = bytes([0x21, sync, 0x23, 0x24])
        rcb = {"r_lld_read_clock": now,
               "r_emi_get_mem_addr_by_offset": a(F + 0x400),
               "r_sch_slice_bg_remove": 0x51,
               "coex_schm_ble_scan_stop_interval_num_get": stop_num,
               "r_sch_arb_insert": arb}
        if phase:
            rcb["coex_schm_phase_end_ts_get"] = list(phase)
        return dict(args=(index, prev, keep), mem=mem, abs=ab, ret_by_cb=rcb,
                    cb_writes={"coex_schm_ble_scan_stop_interval_num_get":
                               [((3, u32(remainder)),)]})
    # lld_scan.o r_lld_scan_process_pkt_rx_ext_adv_ind(scan, len, rx, packet).
    # Its caller r_lld_scan_process_pkt_rx_ext_adv fills `packet` from the RX
    # descriptor: [0] = extended header length (desc+16 & 63), [4] = len - 1,
    # [5] = PDU length - len - 1, +6 = the whole desc+16 halfword (length,
    # AdvMode in bits 6-7, extended header flags in bits 8-15); it only calls
    # this body for scan state 61 == 0. The exchange-memory mapper returns
    # EM base + offset (EM base = arena 0): RX descriptors at 0x1000 + 20*rx,
    # the extended header fields at the descriptor's payload pointer (+18).
    # memset/memcpy really fill and copy, so the AuxPtr word the body reads
    # back from sp+12 holds the PDU's bytes.
    XA_STATE, XA_PKT, XA_PAYLOAD = F + 0x100, F + 0x300, 0x2600
    XA_FIELDS = ((0x0100, 6), (0x0200, 6), (0x0400, 1), (0x0800, 2),
                 (0x1000, 3), (0x2000, 18), (0x4000, 1))

    def _xa_case(scan=1, rx=3, mode=0, flags=0, s59=0, s111=0, header=0x2547,
                 rx_status=0x0011, aux_phy=1, calc_ret=1, active=0,
                 tx_power=0xf6):
        fields = {0x0100: bytes([0xa1, 0xa2, 0xa3, 0xa4, 0xa5, 0xc6]),
                  0x0200: bytes([0xb1, 0xb2, 0xb3, 0xb4, 0xb5, 0x46]),
                  0x0400: bytes([0x2c]),
                  0x0800: pack("<H", 0x3a5c),
                  0x1000: pack("<I", 0x0003c625 | (aux_phy << 21))[:3],
                  0x2000: bytes(range(0x30, 0x42)),
                  0x4000: bytes([tx_power])}
        data = b"".join(fields[bit] for bit, _ in XA_FIELDS if flags & bit)
        ext_len = 1 + len(data) if flags else 0
        word16 = flags | (mode << 6) | ext_len
        desc = bytearray(20)
        desc[2:4] = pack("<H", rx_status)
        desc[4:6] = pack("<H", (header & 0x00ff) | ((ext_len + 8) << 8))
        desc[16:18] = pack("<H", word16)
        desc[18:20] = pack("<H", XA_PAYLOAD)
        state = bytearray((0x11 + 7 * i) & 0xff for i in range(0xa0))
        state[59], state[61], state[109], state[111] = s59, active, 0x80, s111
        # The caller zeroes its 10-byte report except tail[0] = 0xff
        # (lld_scan.o r_lld_scan_process_pkt_rx_hack), so [1..3] start at 0,
        # [3] (the AdvA offset) stays 0 on this path, and [8] starts at 0xff.
        packet = bytes([ext_len, 0, 0, 0, max(ext_len - 1, 0), 7]) + \
            pack("<H", word16) + bytes([0xff, 0])
        table = u32(*(a(XA_STATE) if i == scan else a(F + 0x40) for i in range(3)))
        return dict(
            args=(scan, 7, rx, a(XA_PKT)),
            # 0xff in the neighbouring scan state and the caller's frame
            # below the report makes stray accesses outside both visible.
            mem={F: table, F + 0x40: b"\xff" * 0xc0, XA_PKT - 0x10: b"\xff" * 0x10,
                 XA_STATE: bytes(state), XA_PKT: packet,
                 0x1000 + 20 * rx: bytes(desc), XA_PAYLOAD: data + b"\xee" * 8},
            abs={lld_scan_env: u32(a(F))},
            ret_by_cb={"r_lld_calc_aux_rx": calc_ret},
            cb_effects={"memcpy": "copy", "memset": "fill",
                        "r_emi_get_mem_addr_by_offset": ("offset", ARENA)})

    def _sfe_case(index=1, env_null=False, scan_null=False, state=1, slot=2,
                  trunc=0, phase=0, status=0, s67=0, opts24=1, rx=(0,)):
        """r_lld_scan_frm_eof_isr: lld_scan_env -> {env[0..3]} at F; the scan
        activity at F+0x40 (retail reads +56 RX descriptor slot, +60 event
        state, +61 AUX phase, +62 RX status, +67 continuation flag); opts_ext
        at F+0x100 (+24 assertion bypass); exchange memory at F+0x400, where
        the RX descriptor status word is at 90 * slot + 24 (lld_scan.o +0x58)."""
        env = bytearray(16)
        scan = bytearray((0x30 + i) & 0xff for i in range(80))
        scan[56], scan[60], scan[61], scan[62], scan[67] = slot, state, phase, status, s67
        if not scan_null:
            env[4 * index:4 * index + 4] = u32(a(F + 0x40))
        env[4 * ((index + 1) & 3):4 * ((index + 1) & 3) + 4] = u32(a(F + 0x90))
        opts = bytearray(range(0x80, 0xa0))
        opts[24] = opts24
        em = bytearray((0xc0 + i) & 0xff for i in range(0x300))
        off = 90 * slot + 24
        # Neighbouring status bits set (bit 0 included) so only bit 10
        # decides the branch and only bit 10 is cleared.
        em[off:off + 2] = pack("<H", 0xa1a5 | (0x0400 if trunc else 0))
        mem = {F: bytes(env), F + 0x40: bytes(scan), F + 0x90: bytes(80),
               F + 0x100: bytes(opts), F + 0x400: bytes(em)}
        return dict(args=(index, 0x1234, 0xabcd), mem=mem,
                    abs={lld_scan_env: u32(0 if env_null else a(F))},
                    ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x400),
                               "r_sdk_config_get_opts_ext": a(F + 0x100),
                               "r_lld_rxdesc_check_hack": list(rx),
                               "r_lld_scan_end": 0xe0e0,
                               "r_lld_scan_sched": 0x5c5c})

    # r_lld_scan_sync_accept(scan_index, rx_index, address_type, address_lo,
    # address_hi, sid): lld_scan_sync_env -> sync {+1 filter policy (1 =
    # periodic advertiser list), +2 SID, +3 address type, +4..9 address};
    # lld_scan_env -> env {+0/+4 per-PHY activity, +22 privacy}, activity
    # +68 sync flag. RX descriptors are 20 bytes at EM 0x1000 (+2 status,
    # bit 10 = periodic-list match; +14 resolving-list entry pointer). The
    # periodic advertiser list is 12 eight-byte entries at EM 0xc00 (bit 15
    # valid, bit 0 address match); 0x6003113c holds the list pointer last
    # matched. Resolving-list entries are 52 bytes at EM 0xc60 (bit 0
    # address type, +0x18 identity address). p_lld_env +188 holds one
    # 16-bit SID mask per periodic list entry.
    ADDR = bytes.fromhex("a1b2c3d4e5c6")
    IDENT = bytes.fromhex("112233445566")
    def _ssa_case(mode=0, scan_index=0, rx_index=2, atype=0, sid=3,
                  sync_type=0, sync_sid=3, sync_addr=ADDR, addr=ADDR,
                  sync_flag=1, status=0x0400, list_ptr=None, pal=(),
                  masks=None, privacy=0, rl_ptr=0, rl_type=0):
        env = bytearray(0x40)
        acts = (a(F + 0x80), a(F + 0xe0))
        env[0:8] = u32(*(acts if scan_index == 0 else acts[::-1]))
        env[20], env[21], env[22] = 0x02, 0x00, privacy
        act = bytearray(b"\x3c" * 0x50)
        act[68] = sync_flag
        other = bytearray(b"\x3c" * 0x50)
        other[68] = 0
        sync = bytearray(16)
        sync[0:4] = bytes([0x02, mode, sync_sid, sync_type])
        sync[4:10] = sync_addr
        sync[10:16] = bytes.fromhex("7788990a0b0c")
        lld = bytearray(0x100)
        for i in range(12):
            lld[188 + 2 * i:190 + 2 * i] = pack("<H", 0x0101 << (i % 8) if masks is None else masks[i])
        rx = bytearray((0x40 + i) & 0xff for i in range(0x64))
        rx[20 * rx_index + 2:20 * rx_index + 4] = pack("<H", status | 0x0021)
        rx[20 * rx_index + 14:20 * rx_index + 16] = pack("<H", rl_ptr)
        plist = bytearray(96)
        for i in range(12):
            plist[8 * i:8 * i + 8] = pack("<HHHH", 0x0000, 0x1111 * (i % 7), 0x2222, 0x3333)
        for i, word in pal:
            plist[8 * i:8 * i + 2] = pack("<H", word)
        rl = bytearray(52 * 4)
        for i in range(4):
            rl[52 * i:52 * i + 2] = pack("<H", 0x0100 | (rl_type if i == 2 else (i & 1)))
            rl[52 * i + 0x18:52 * i + 0x1e] = IDENT if i == 2 else bytes([0x90 + i] * 6)
        mem = {F: bytes(env), F + 0x80: bytes(act), F + 0xe0: bytes(other),
               F + 0x140: bytes(sync), F + 0x160: bytes(lld),
               F + 0x260: bytes(rx), F + 0x2e0: bytes(plist), F + 0x340: bytes(rl)}
        lp = 0xc00 + 8 * 3 if list_ptr is None else list_ptr
        ab = {lld_scan_env: u32(a(F)), lld_scan_sync_env: u32(a(F + 0x140)),
              p_lld_env: u32(a(F + 0x160)), 0x6003113c: u32(lp)}
        rxb, pl, rlb = a(F + 0x260), a(F + 0x2e0), a(F + 0x340)
        # memcpy and memcmp are the linked routines, so the copies into the
        # sync entry and the address comparisons act on the modelled bytes.
        if mode == 1:
            emi = [rxb, pl]
        elif privacy and rl_ptr:
            idx = ((rl_ptr - 0xc60) // 52) & 0xff
            emi = [rxb, rxb, rlb + 52 * idx + 0x18, rlb]
        else:
            emi = [rxb]
        lo, hi = int.from_bytes(addr[:4], "little"), int.from_bytes(addr[4:], "little") | 0xbeef0000
        return dict(args=(scan_index, rx_index, atype, lo, hi, sid), mem=mem, abs=ab,
                    ret_by_cb={"r_emi_get_mem_addr_by_offset": emi})
    fx = {
        # rwip_time_t {hs, hus} in a0/a1 (PAIR_RETURN). The clock's top nibble is
        # set to check the 28-bit mask; fine spans 0, mid and the 624 limit.
        "r_rwip_time_get": [
            dict(args=(), mem={}, timer=(0, 0x00000123, 5)),
            dict(args=(), mem={}, timer=(2, 0x7abcdef1, 0x26f)),
            dict(args=(), mem={}, timer=(1, 0x0fffffff, 0)),
        ],
        # btdm_pwr_state & ~4 == 0: sample path; else the low-power path reads the
        # clock unsampled and converts the sleep counter (r_rwip_lpcycles_2_hus).
        "rwip_time_get_us": [
            dict(args=(), mem={}, abs={pwr: u32(0)}, timer=(1, 0x01234567, 0x100)),
            dict(args=(), mem={}, abs={pwr: u32(4)}, timer=(0, 0x7000abcd, 0x26f)),
            dict(args=(), mem={RET: u32(0x1234)}, abs={pwr: u32(1)}, timer=(0, 0, 0)),
        ],
        "r_co_list_size": [
            dict(args=(a(L),), mem=_list(L, [])),
            dict(args=(a(L),), mem=_list(L, N[:1])),
            dict(args=(a(L),), mem=_list(L, N[:3])),
        ],
        "r_co_list_find": [
            dict(args=(a(L), a(N[0])), mem=_list(L, N[:3])),
            dict(args=(a(L), a(N[2])), mem=_list(L, N[:3])),
            dict(args=(a(L), a(NEW)), mem=_list(L, N[:3])),
            dict(args=(a(L), a(NEW)), mem=_list(L, [])),
        ],
        "r_co_list_pool_init": [
            dict(args=(a(L), a(F + 0x100), 8, 3), mem={}),
            dict(args=(a(L), a(F + 0x100), 12, 1), mem={}),
            dict(args=(a(L), a(F + 0x100), 4, 6), mem={}),
        ],
        "r_ke_queue_extract": [
            dict(args=(a(L), cmp_eq, a(N[0])), mem=_list(L, N[:3])),
            dict(args=(a(L), cmp_eq, a(N[1])), mem=_list(L, N[:3])),
            dict(args=(a(L), cmp_eq, a(N[2])), mem=_list(L, N[:3])),
            dict(args=(a(L), cmp_eq, a(N[0])), mem=_list(L, N[:1])),
            dict(args=(a(L), cmp_eq, a(NEW)), mem=_list(L, N[:3])),
            dict(args=(a(L), cmp_eq, a(NEW)), mem=_list(L, [])),
        ],
        "r_ke_queue_insert": [
            dict(args=(a(L), a(NEW), key_lt), mem={**_list(L, N[:3], [10, 20, 30]), NEW: u32(0xffffffff, k)})
            for k in (5, 25, 40)
        ] + [dict(args=(a(L), a(NEW), key_lt), mem={**_list(L, []), NEW: u32(0xffffffff, 7)})],
        "r_dump_data": [
            dict(args=(0x12345678, 0x0000abcd), mem={}),
            dict(args=(0, 0xffff), mem={}),
        ],
        "r_assert_err": [
            dict(args=(a(F), a(F + 0x20), 115), mem={F: b"cond\0", F + 0x20: b"file.c\0"}, noreturn=True),
            dict(args=(0, a(F + 0x20), 7), mem={F + 0x20: b"x.c\0"}, noreturn=True),
        ],
        # ke_msg_find_by_id(id, list): walk {next, u16 id at +4} from list->first.
        "ke_msg_find_by_id": [
            dict(args=(0x1101, a(L)), mem={**_list(L, N[:3]), N[0] + 4: u32(0x2201), N[1] + 4: u32(0x1101),
                                           N[2] + 4: u32(0x3301)}),
            dict(args=(0x2201, a(L)), mem={**_list(L, N[:3]), N[0] + 4: u32(0x2201)}),
            dict(args=(0x7777, a(L)), mem=_list(L, N[:3])),
            dict(args=(0x7777, a(L)), mem=_list(L, [])),
        ],
        # ble_log_async_length_get(buf, idx, size): little-endian u16 at idx,
        # the second byte wrapping to buf[0] when idx + 1 reaches size.
        "ble_log_async_length_get": [
            dict(args=(a(F), 3, 16), mem={F: bytes(range(0x40, 0x50))}),
            dict(args=(a(F), 15, 16), mem={F: bytes(range(0x40, 0x50))}),
            dict(args=(a(F), 20, 16), mem={F: bytes(range(0x40, 0x80))}),
        ],
        # h4tl: the transport calls itf->read(buf, len, r_h4tl_rx_done, env)
        # after setting the rx state; read_hdr/read_start also tail-call the
        # sleep-prevention hooks.
        "r_h4tl_read_payl": [dict(args=(a(F),), mem={**_h4tl_env(), F + 4: u32(a(F + 0x80)), F + 8: u32(0x77)})],
        "r_h4tl_read_next_out_of_sync": [dict(args=(a(F),), mem=_h4tl_env())],
        "r_h4tl_read_hdr": [dict(args=(a(F),), mem=_h4tl_env())],
        "r_h4tl_read_start": [dict(args=(a(F),), mem=_h4tl_env(1))],
        # r_h4tl_start/stop go through the global h4tl_env -> itf table
        # (+8 flow_on, +12 flow_off; flow_on runs only when flow_off returns 0).
        "r_h4tl_start": [dict(args=(), mem=_h4tl_env(), abs={h4tl_env: u32(a(F + 0x40))})] if h4tl_env else None,
        "r_h4tl_stop": [dict(args=(), mem={**_h4tl_env(), RET: u32(r)}, abs={h4tl_env: u32(a(F + 0x40))})
                        for r in (0, 1)] if h4tl_env else None,
        # Tail-calls vs_funcs[0] when it is set.
        "r_llm_adv_flow_control_event_check_hack": [
            dict(args=(5, 6), mem={F: u32(stub)}, abs={vs_funcs: u32(a(F))}) for stub in (0, STUB[5])
        ] if vs_funcs else None,
        # rw_stop: option byte 23 selects the H4 transport (0: eif->+16 then
        # r_emi_deinit), VHCI (1: r_vhci_deinit first) or neither.
        "rw_stop": [dict(args=(), mem={**opts(b), F + 0x40: u32(*STUB[:8])}, abs={eif: u32(a(F + 0x40))})
                    for b in (0, 1, 2)] if eif else None,
        # r_platform_reset(kind): H4 flow-off when option 23 is 0, stores kind
        # through unloaded_area, returns for the two magic kinds and otherwise
        # jumps to address 0 (reset), which traps here.
        "r_platform_reset": [
            dict(args=(0xc3c3c3c3,), mem={**opts(0), F + 0x40: u32(*STUB[:8])},
                 abs={eif: u32(a(F + 0x40)), unloaded: u32(a(F + 0x100))}),
            dict(args=(0xa5a5a5a5,), mem={**opts(1)}, abs={unloaded: u32(a(F + 0x100))}),
            dict(args=(0x12345678,), mem={**opts(1)}, abs={unloaded: u32(a(F + 0x100))}, noreturn=True),
        ] if eif and unloaded else None,
        # p_lld_cca -> {+0 callback}: called as cb(0, 1) when set.
        "r_lld_cca_con_evt_end_handle": [
            dict(args=(), mem={F: u32(cb)}, abs={p_cca: u32(a(F))}) for cb in (0, STUB[1])
        ] if p_cca else None,
        # r_ble_log_filter_callback(id): level = id >> 29 must be below the
        # limit, module = (id >> 16) & 31 must be in the mask, and bit
        # (id >> 21) of that module's type mask decides.
        "r_ble_log_filter_callback": [
            dict(args=(i,), mem=log_cfg(4, 0x0000_0024, [0] * 2 + [0x0000_0100] + [0] * 3),
                 abs={log_env: u32(a(F + 0x300))})
            for i in ((1 << 29) | (2 << 16) | (8 << 21),    # passes every test -> 1
                      (1 << 29) | (2 << 16) | (9 << 21),    # type bit clear -> 0
                      (1 << 29) | (3 << 16),                 # module not in mask -> 0
                      (5 << 29) | (2 << 16) | (8 << 21))     # level too high -> 0
        ] if log_env else None,
        "r_assert_param": [
            dict(args=(3, 4, a(F + 0x20), 115), mem={F + 0x20: b"file.c\0"}, noreturn=True),
            dict(args=(0xffffffff, 0, a(F + 0x20), 9), mem={F + 0x20: b"x.c\0"}, noreturn=True),
        ],
        "llc_ll_enc_req_pdu_send": [
            dict(args=(0, 0x1234, a(F), a(F + 0x10), a(F + 0x20)),
                 mem={F: bytes(range(1, 9)), F + 0x10: bytes(range(11, 19)), F + 0x20: bytes(range(21, 25))}),
            dict(args=(1, 0xabcd, a(F), a(F + 0x10), a(F + 0x20)),
                 mem={F: bytes(range(30, 38)), F + 0x10: bytes(range(40, 48)), F + 0x20: bytes(range(50, 54))}),
        ],
        "r_ble_log_simple_output": [
            dict(args=(4, a(F), 2, 0x12345678),
                 mem={F: b"\x11\x22\x33\x44", F + 0x40: u32(fl, STUB[0])},
                 abs={log_env: u32(a(F + 0x40))})
            for fl in (0, 1, 2)
        ] if log_env else None,
        "r_ble_log_async_select_dump_buffers": [
            dict(args=(mask,),
                 mem={F: u32(0, 0, 0, a(F + 0x20)),
                      F + 0x20: u32(a(F + 0x40), a(F + 0x80), a(F + 0xc0)),
                      F + 0x40 + 24: bytes([0x03]), F + 0x80 + 24: bytes([0x01]), F + 0xc0 + 24: bytes([0x02])},
                 abs={log_async: u32(a(F))})
            for mask in (0, 1, 5, 7)
        ] if log_async else None,
        "r_llc_cleanup": [
            dict(args=(0, 0x13),
                 mem={F: u32(0, 0) + bytes(32) + u32(0)},
                 abs={llc_env: u32(a(F))}),
            dict(args=(1, 0x22),
                 mem={F: u32(a(F + 0x60), a(F + 0x80)) + bytes(32) + u32(a(F + 0xa0)),
                      F + 0xa0: u32(a(F + 0xb0)), F + 0xb0: u32(0)},
                 abs={llc_env + 4: u32(a(F))}),
        ] if llc_env else None,
        "r_h4tl_init": [
            dict(args=(0, a(F)), mem={F + 8: u32(STUB[0])}),
            dict(args=(1, a(F)), mem={F + 8: u32(STUB[1])}),
        ],
        "rw_pre_main": [
            dict(args=(), mem={**opts(0), F + 0x40: u32(*STUB[:8])},
                 abs={eif: u32(a(F + 0x40)), sdk_opts + 8: bytes([1, 1])}),
            dict(args=(), mem={**opts(0)},
                 abs={eif: u32(0), sdk_opts + 8: bytes([0, 0]), log_lvl: u32(1)}),
            dict(args=(), mem={**opts(0)},
                 abs={eif: u32(0), sdk_opts + 8: bytes([0, 0]), log_lvl: u32(0)}),
            dict(args=(), mem={**opts(1)},
                 abs={eif: u32(0), sdk_opts + 8: bytes([0, 0])}),
            dict(args=(), mem={**opts(2)},
                 abs={eif: u32(0), sdk_opts + 8: bytes([0, 0])}),
        ] if eif and sdk_opts and log_lvl else None,
        "r_lld_con_activity_act_offset_compute": [
            dict(args=(0, 10, 16, a(F), a(F + 4)),
                 mem={F: u32(400), F + 4: u32(500)},
                 abs={lld_con_env: u32(0)}),
            dict(args=(0, 10, 16, a(F), a(F + 4)),
                 mem={F: u32(50), F + 4: u32(200),
                      F + 0x40 + 72: u32(1000), F + 0x40 + 100: u32(24),
                      F + 0x40 + 110: pack("<H", 500), F + 0x40 + 124: pack("<HH", 40000, 10)},
                 abs={lld_con_env: u32(a(F + 0x40))}),
            dict(args=(0, 10, 0, a(F), a(F + 4)),
                 mem={F: u32(400), F + 4: u32(500)},
                 abs={lld_con_env: u32(0)}),
            dict(args=(0, 10, 16, a(F), a(F + 4)),
                 mem={F: u32(400), F + 4: u32(200),
                      F + 0x40 + 72: u32(1001), F + 0x40 + 100: u32(24),
                      F + 0x40 + 110: pack("<H", 10), F + 0x40 + 124: pack("<HH", 10, 0)},
                 abs={lld_con_env: u32(a(F + 0x40))}),
        ] if lld_con_env else None,
        "r_co_util_unpack": [
            dict(args=(a(F), a(F + 0x80), a(F + 0x100), 32, a(F + 0x120)),
                 mem={F + 0x80: bytes(range(1, 33)), F + 0x100: pack("<H", 64),
                      F + 0x120: b"<BGnBHNHDL\0"}),
            dict(args=(a(F), a(F + 0x80), a(F + 0x100), 32, a(F + 0x120)),
                 mem={F + 0x80: bytes(range(0x10, 0x30)), F + 0x100: pack("<H", 64),
                      F + 0x120: b">GHDL2\0", RET: u32(3)}),
            dict(args=(0, 0, a(F + 0x100), 32, a(F + 0x120)),
                 mem={F + 0x100: pack("<H", 64), F + 0x120: b"BHDL\0"}),
            dict(args=(0, 0, a(F + 0x100), 1, a(F + 0x120)),
                 mem={F + 0x100: pack("<H", 64), F + 0x120: b"BHDL\0"}),
            dict(args=(a(F), a(F + 0x80), a(F + 0x100), 0, a(F + 0x120)),
                 mem={F + 0x100: pack("<H", 64), F + 0x120: b"B\0"}),
            dict(args=(a(F), a(F + 0x80), a(F + 0x100), 8, a(F + 0x120)),
                 mem={F + 0x100: pack("<H", 0), F + 0x120: b"B\0"}),
            dict(args=(a(F), a(F + 0x80), a(F + 0x100), 1, a(F + 0x120)),
                 mem={F + 0x100: pack("<H", 64), F + 0x120: b"H\0"}),
            dict(args=(a(F), a(F + 0x80), a(F + 0x100), 8, a(F + 0x120)),
                 mem={F + 0x100: pack("<H", 1), F + 0x120: b"H\0"}),
            dict(args=(a(F), a(F + 0x80), a(F + 0x100), 2, a(F + 0x120)),
                 mem={F + 0x100: pack("<H", 64), F + 0x120: b"D\0"}),
            dict(args=(a(F), a(F + 0x80), a(F + 0x100), 8, a(F + 0x120)),
                 mem={F + 0x100: pack("<H", 2), F + 0x120: b"D\0"}),
        ],
        "r_llc_hci_con_upd_info_send": [
            dict(args=(0, 0, a(F + 0x80)),
                 mem={F + 14: pack("<HHH", 10, 2, 100), F + 66: pack("<H", 1), F + 69: bytes([0xff]),
                      F + 0x80 + 12: pack("<HH", 3, 200), F + 0x80 + 40: pack("<H", 20),
                      F + 0x80 + 45: bytes([1, 0]),
                      F + 0x100: u32(0, STUB[1]),
                      F + 0x200 + 4: u32(0x1234), F + 0x200 + 16: u32(0x5678),
                      RET: u32(a(F + 0x200))},
                 abs={llc_env: u32(a(F)), coex_hooks: u32(a(F + 0x100))}),
            dict(args=(0, 0, a(F + 0x80)),
                 mem={F + 14: pack("<HHH", 20, 2, 100),
                      F + 0x80 + 12: pack("<HH", 4, 100), F + 0x80 + 40: pack("<H", 20),
                      F + 0x80 + 45: bytes([0, 1]),
                      RET: u32(a(F + 0x200))},
                 abs={llc_env: u32(a(F)), coex_hooks: u32(0)}),
            dict(args=(0, 0, a(F + 0x80)),
                 mem={F + 14: pack("<HHH", 20, 2, 100),
                      F + 0x80 + 12: pack("<HH", 2, 100), F + 0x80 + 40: pack("<H", 20),
                      RET: u32(a(F + 0x200))},
                 abs={llc_env: u32(a(F)), coex_hooks: u32(0)}),
            dict(args=(0, 0x12, a(F + 0x80)),
                 mem={F + 0x80 + 45: bytes([1, 0]), F + 0x100: u32(0, 0),
                      RET: u32(a(F + 0x200))},
                 abs={llc_env: u32(a(F)), coex_hooks: u32(a(F + 0x100))}),
        ] if llc_env and coex_hooks else None,
        "rwip_aes_encrypt_sync": [
            dict(args=(a(F), a(F + 0x20), 16, a(F + 0x40)),
                 mem={F: bytes(range(1, 17)), F + 0x20: bytes(range(0x10, 0x20)),
                      RET: u32(a(F + 0x80)), F + 0x80: bytes(range(0x80, 0x90))},
                 aes_polls=2),
            dict(args=(a(F), a(F + 0x20), 8, a(F + 0x40)),
                 mem={F: bytes(range(0x21, 0x31)), F + 0x20: bytes(range(0x30, 0x38)),
                      RET: u32(a(F + 0x80)), F + 0x80: bytes(range(0x90, 0xa0))},
                 aes_polls=0),
        ],
        "r_lld_sync_process_pkt_rx": [
            dict(args=(0,),
                 mem={F + 82: pack("<H", 100), F + 99: bytes([0])},
                 abs={lld_sync_env: u32(a(F))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_lld_sync_process_pkt_rx_pkt_check": 7}),
            dict(args=(0,),
                 mem={F + 82: pack("<H", 100), F + 99: bytes([1])},
                 abs={lld_sync_env: u32(a(F))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_lld_sync_process_pkt_rx_pkt_check": 9}),
            dict(args=(0,),
                 mem={F + 82: pack("<H", 2000), F + 99: bytes([0])},
                 abs={lld_sync_env: u32(a(F))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [5, 0]}),
            dict(args=(0,),
                 mem={},
                 abs={lld_sync_env: u32(a(F))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": 0}),
        ] if lld_sync_env else None,
        "llm_util_check_adv_report_list_by_hash": [
            dict(args=(0x2222,),
                 mem={F: u32(a(F + 0x40), a(F + 0x50)),
                      F + 0x40: u32(a(F + 0x50), 0x1111),
                      F + 0x50: u32(0, 0x2222)},
                 ret_by_cb={"r_llm_le_scan_duplicate_opt_get": a(F)}),
            dict(args=(0x3333,),
                 mem={F: u32(0, 0), F + 10: pack("<H", 5)},
                 ret_by_cb={"r_llm_le_scan_duplicate_opt_get": a(F),
                            "r_co_list_size": 2, "r_ke_malloc": a(F + 0x60)}),
            dict(args=(0x3333,),
                 mem={F: u32(0, 0), F + 10: pack("<H", 5)},
                 ret_by_cb={"r_llm_le_scan_duplicate_opt_get": a(F),
                            "r_co_list_size": 2, "r_ke_malloc": 0}),
            dict(args=(0x4444,),
                 mem={F: u32(0, 0), F + 10: pack("<H", 2)},
                 ret_by_cb={"r_llm_le_scan_duplicate_opt_get": a(F),
                            "r_co_list_size": 2}),
            dict(args=(0x4444,),
                 mem={F: u32(0, a(F + 0x60)), F + 10: pack("<H", 2)},
                 ret_by_cb={"r_llm_le_scan_duplicate_opt_get": a(F),
                            "r_co_list_size": 2, "r_co_list_extract": 1}),
            dict(args=(0x4444,),
                 mem={F: u32(0, a(F + 0x60)), F + 10: pack("<H", 2)},
                 ret_by_cb={"r_llm_le_scan_duplicate_opt_get": a(F),
                            "r_co_list_size": 2, "r_co_list_extract": 0}),
        ],
        "r_ble_log_async_output": [
            # flags bit 1 clear -> early return
            dict(args=(8, a(F + 0x140), 0, 0, 0),
                 mem={F: bytes([0]), F + 0x20 + 12: u32(a(F + 0x40)),
                      F + 0x40: u32(a(F + 0x60), a(F + 0x60), a(F + 0x60)),
                      F + 0x60 + 24: bytes([0])},
                 abs={log_env: u32(a(F)), log_async: u32(a(F + 0x20))}),
            # negative selector -> sign extend + index > 2 -> r_assert_param
            dict(args=(8, a(F + 0x140), 0, 0, 0),
                 mem={F: bytes([0x80]), F + 0x20 + 12: u32(a(F + 0x40)),
                      F + 0x40: u32(a(F + 0x60), a(F + 0x60), a(F + 0x60))},
                 abs={log_env: u32(a(F)), log_async: u32(a(F + 0x20))}),
            # busy != 0 -> r_assert_param
            dict(args=(8, a(F + 0x140), 0, 0, 0),
                 mem={F: bytes([0]), F + 0x20 + 12: u32(a(F + 0x40)),
                      F + 0x40: u32(a(F + 0x60), a(F + 0x60), a(F + 0x60)),
                      F + 0x60 + 16: bytes([1]), F + 0x60 + 24: bytes([2])},
                 abs={log_env: u32(a(F)), log_async: u32(a(F + 0x20))}),
            # selector=2, write_pos >= read_pos, needed >= room, no_discard=1 -> clear_busy
            dict(args=(60, a(F + 0x140), 0, 0, 0),
                 mem={F: bytes([2]), F + 0x20: bytes([1]), F + 0x20 + 12: u32(a(F + 0x40)),
                      F + 0x40: u32(a(F + 0x60), a(F + 0x60), a(F + 0x60)),
                      F + 0x60: u32(10, 4, 64, 0, 0, a(F + 0x100), 2)},
                 abs={log_env: u32(a(F)), log_async: u32(a(F + 0x20))}),
            # discard loop with read_pos wrap + write_pos >= read_pos + has_extra & reset_write_pos=1
            dict(args=(8, a(F + 0x140), 4, a(F + 0x180), 1),
                 mem={F: bytes([0]), F + 0x20: bytes([0]), F + 0x20 + 12: u32(a(F + 0x40)),
                      F + 0x40: u32(a(F + 0x60), a(F + 0x60), a(F + 0x60)),
                      F + 0x60: u32(20, 24, 32, 0, 0, a(F + 0x100), 2)},
                 abs={log_env: u32(a(F)), log_async: u32(a(F + 0x20))},
                 ret_by_cb={"ble_log_async_length_get": [12],
                            "ble_log_async_addr_copy": [22, 30]}),
            # discard loop without wrap + write_pos < read_pos + has_extra & reset_write_pos=0
            dict(args=(8, a(F + 0x140), 4, a(F + 0x180), 0),
                 mem={F: bytes([0]), F + 0x20: bytes([0]), F + 0x20 + 12: u32(a(F + 0x40)),
                      F + 0x40: u32(a(F + 0x60), a(F + 0x60), a(F + 0x60)),
                      F + 0x60: u32(2, 6, 32, 0, 0, a(F + 0x100), 2)},
                 abs={log_env: u32(a(F)), log_async: u32(a(F + 0x20))},
                 ret_by_cb={"ble_log_async_length_get": [8, 8],
                            "ble_log_async_addr_copy": [4, 12, 16]}),
            # plenty of room, no extra
            dict(args=(8, a(F + 0x140), 0, 0, 0),
                 mem={F: bytes([0]), F + 0x20: bytes([0]), F + 0x20 + 12: u32(a(F + 0x40)),
                      F + 0x40: u32(a(F + 0x60), a(F + 0x60), a(F + 0x60)),
                      F + 0x60: u32(0, 0, 64, 0, 0, a(F + 0x100), 2)},
                 abs={log_env: u32(a(F)), log_async: u32(a(F + 0x20))},
                 ret_by_cb={"ble_log_async_addr_copy": [2, 10]}),
            # extra_size != 0 but extra == NULL
            dict(args=(8, a(F + 0x140), 4, 0, 1),
                 mem={F: bytes([0]), F + 0x20: bytes([0]), F + 0x20 + 12: u32(a(F + 0x40)),
                      F + 0x40: u32(a(F + 0x60), a(F + 0x60), a(F + 0x60)),
                      F + 0x60: u32(0, 0, 64, 0, 0, a(F + 0x100), 2)},
                 abs={log_env: u32(a(F)), log_async: u32(a(F + 0x20))},
                 ret_by_cb={"ble_log_async_addr_copy": [2, 10]}),
        ] if log_env and log_async else None,
        "ble_log_async_flush": [
            # all disabled/empty -> immediate return
            dict(args=(a(F),),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 4: u32(STUB[0]),
                      F + 0x50 + 12: u32(a(F + 0x60)),
                      F + 0x60: u32(a(F + 0x80), a(F + 0xa0), a(F + 0xc0)),
                      F + 0x80: u32(0, 0, 16, 0, 0, a(F + 0x100), 0),
                      F + 0xa0: u32(4, 4, 16, 0, 0, a(F + 0x120), 1),
                      F + 0xc0: u32(0, 0, 16, 0, 0, a(F + 0x140), 0)},
                 abs={log_async: u32(a(F + 0x50))}),
            # all 3 active: oldest selection, wrap-around emit, non-wrap emit, multi-record drain
            dict(args=(a(F),),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 4: u32(STUB[0]),
                      F + 0x50 + 12: u32(a(F + 0x60)),
                      F + 0x60: u32(a(F + 0x80), a(F + 0xa0), a(F + 0xc0)),
                      F + 0x80: u32(4, 12, 16, 0, 0, a(F + 0x100), 1),
                      F + 0xa0: u32(8, 0, 16, 0, 0, a(F + 0x120), 1),
                      F + 0xc0: u32(4, 0, 16, 0, 0, a(F + 0x140), 1),
                      F + 0x100: bytes(range(16)),
                      F + 0x120: bytes(range(16, 32)),
                      F + 0x140: bytes(range(32, 48))},
                 abs={log_async: u32(a(F + 0x50))},
                 ret_by_cb={"ble_log_async_timestamp_get": [300, 100, 200, 400],
                            "ble_log_async_length_get": [8, 4, 4, 4, 4, 4, 8, 4]}),
            # only ring 2 active with 2 records -> exercises selected = 2 loop-back
            dict(args=(a(F),),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 4: u32(STUB[0]),
                      F + 0x50 + 12: u32(a(F + 0x60)),
                      F + 0x60: u32(a(F + 0x80), a(F + 0xa0), a(F + 0xc0)),
                      F + 0x80: u32(0, 0, 16, 0, 0, a(F + 0x100), 0),
                      F + 0xa0: u32(0, 0, 16, 0, 0, a(F + 0x120), 0),
                      F + 0xc0: u32(8, 0, 16, 0, 0, a(F + 0x140), 1),
                      F + 0x140: bytes(range(16))},
                 abs={log_async: u32(a(F + 0x50))},
                 ret_by_cb={"ble_log_async_timestamp_get": [10, 20],
                            "ble_log_async_length_get": [4, 4, 4, 4]}),
        ] if log_async else None,
        "r_lld_scan_process_pkt_rx_hack": [
            # checked=0, tx bit15 set -> clears bit15 and returns
            dict(args=(0,),
                 mem={F: u32(a(F + 0x40)), F + 13: bytes([1]),
                      F + 0x200 + 126: pack("<H", 0x8001)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": 0,
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # state+54 > 1650 -> early r_lld_rxdesc_free + continue
            dict(args=(0,),
                 mem={F: u32(a(F + 0x40)), F + 13: bytes([1]),
                      F + 0x40 + 54: pack("<H", 2000),
                      F + 0x200 + 126: pack("<H", 0x0001)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # legacy adv accepted (type=0, env[23]=0, status=0)
            dict(args=(0,),
                 mem={F: u32(a(F + 0x40)), F + 13: bytes([1]),
                      F + 0x40 + 54: pack("<H", 100),
                      F + 0x1e0 + 24: bytes([1]),
                      F + 0x200 + 4: pack("<H", 0x0a00)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_sdk_config_get_opts_ext": a(F + 0x1e0)}),
            # ext adv accepted (type=7, aux_flag=1, aux_mode=1, limit=2 < len=10, opts[24]=1)
            dict(args=(0,),
                 mem={F: u32(a(F + 0x40)), F + 13: bytes([1]),
                      F + 0x40 + 54: pack("<H", 100),
                      F + 0x40 + 61: bytes([1, 1]), F + 0x40 + 84: bytes([5]),
                      F + 0x1e0 + 24: bytes([1]),
                      F + 0x200 + 4: pack("<H", 0x0a07),
                      F + 0x200 + 16: pack("<H", 2)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_sdk_config_get_opts_ext": a(F + 0x1e0)}),
            # ext adv rejected by opts[24]=0, aux_mode=0, MMIO 0x60031048 & 8, env[23]=1
            dict(args=(0,),
                 mem={F: u32(a(F + 0x40)), F + 13: bytes([1]), F + 23: bytes([1]),
                      F + 0x40 + 44: u32(7), F + 0x40 + 54: pack("<H", 100),
                      F + 0x40 + 61: bytes([1, 0]),
                      F + 0x1e0 + 24: bytes([0]),
                      F + 0x200 + 4: pack("<H", 0x0a07),
                      F + 0x200 + 16: pack("<H", 2)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100)),
                      0x60031048: u32(8)},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_sdk_config_get_opts_ext": a(F + 0x1e0)}),
            # legacy adv with env[23]=1 -> dynamic pti reset + status fail -> MMIO & 8
            dict(args=(0,),
                 mem={F: u32(a(F + 0x40)), F + 13: bytes([1]), F + 23: bytes([1]),
                      F + 0x40 + 54: pack("<H", 100),
                      F + 0x1e0 + 24: bytes([1]),
                      F + 0x200 + 2: pack("<H", 1), F + 0x200 + 4: pack("<H", 0x0a02)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100)),
                      0x60031048: u32(8)},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_sdk_config_get_opts_ext": a(F + 0x1e0)}),
            # type=9 (>8 reject), aux_flag=0, MMIO & 8 == 0
            dict(args=(0,),
                 mem={F: u32(a(F + 0x40)), F + 13: bytes([1]),
                      F + 0x40 + 54: pack("<H", 100),
                      F + 0x1e0 + 24: bytes([1]),
                      F + 0x200 + 4: pack("<H", 0x0a09)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_sdk_config_get_opts_ext": a(F + 0x1e0)}),
        ] if lld_scan_env and p_lld_env else None,
        "r_lld_adv_ext_pkt_prepare": [
            # all optional fields enabled, remaining > 254 - ext_len, mode=0
            dict(args=(0, 1, 2, 0, 1, 1, 1, 1, 1, 1, a(F + 0x100), 3, a(F + 0x104)),
                 mem={F + 44: b"ABCDEF", F + 104: u32(0x1234), F + 118: bytes([0x11, 0x22]),
                      F + 136: bytes([2]), F + 141: bytes([10]),
                      F + 0x100: pack("<H", 0x20), F + 0x104: pack("<H", 250),
                      F + 0x120 + 214: bytes([3])},
                 abs={lld_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # all optional fields off, remaining=255 -> forces aux_ptr=1 (ext_len=0 -> 1+3)
            dict(args=(0, 0, 0, 1, 0, 0, 0, 0, 0, 0, a(F + 0x100), 0, a(F + 0x104)),
                 mem={F + 0x100: pack("<H", 0x20), F + 0x104: pack("<H", 255)},
                 abs={lld_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # adv_addr=1, aux_ptr=0, remaining=250 -> forces aux_ptr=1 (ext_len!=0 -> +3); remaining < data_len
            dict(args=(0, 0, 0, 2, 1, 0, 0, 0, 0, 0, a(F + 0x100), 0, a(F + 0x104)),
                 mem={F + 0x100: pack("<H", 0x20), F + 0x104: pack("<H", 250)},
                 abs={lld_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # remaining=0, mode=0, ext_len=0
            dict(args=(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, a(F + 0x100), 0, a(F + 0x104)),
                 mem={F + 0x100: pack("<H", 0x20), F + 0x104: pack("<H", 0)},
                 abs={lld_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # remaining=10 (< 254 - ext_len), mode=4 (invalid -> r_assert_err)
            dict(args=(0, 0, 0, 4, 0, 0, 0, 0, 0, 0, a(F + 0x100), 0, a(F + 0x104)),
                 mem={F + 0x100: pack("<H", 0x20), F + 0x104: pack("<H", 10)},
                 abs={lld_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
        ] if lld_adv_env and p_lld_env else None,
        "r_lld_con_rx_hack": [
            # checked=0 -> immediate return 0
            dict(args=(0,),
                 mem={F + 132: pack("<H", 0x0004)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": 0}),
            # kind=2, status=0, length=0, stamp_hi & 0xf000 != 0 -> r_assert_err
            dict(args=(0,),
                 mem={F + 0x200 + 2: pack("<H", 0), F + 0x200 + 4: pack("<H", 0x0001),
                      F + 0x200 + 6: pack("<H", 0x8000), F + 0x200 + 10: pack("<H", 0x1000)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # kind=2, status=0, length=0, ticks <= 0x08000000, accept via delta <= 767
            dict(args=(0,),
                 mem={F + 80: u32(0x5566),
                      F + 0x200 + 2: pack("<H", 0), F + 0x200 + 4: pack("<H", 0x0001),
                      F + 0x200 + 6: pack("<H", 0x8000), F + 0x200 + 8: pack("<H", 0),
                      F + 0x200 + 10: pack("<H", 0), F + 0x200 + 12: pack("<H", 624)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_rwip_time_get": 0, "r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # kind=3, status=0, length=0, ticks > 0x08000000 (reverse), accept via negative delta
            dict(args=(0,),
                 mem={F + 0x200 + 2: pack("<H", 0), F + 0x200 + 4: pack("<H", 0x0001),
                      F + 0x200 + 6: pack("<H", 0xc000), F + 0x200 + 8: pack("<H", 10),
                      F + 0x200 + 10: pack("<H", 0), F + 0x200 + 12: pack("<H", 0)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_rwip_time_get": 0, "r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # kind=3, status=0, length=0, delta > 251, cache match via 2-desc loop (desc0 writes cache, desc1 matches)
            dict(args=(0,),
                 mem={F + 0x100 + 216: bytes([0]),
                      F + 0x200 + 2: pack("<H", 0), F + 0x200 + 4: pack("<H", 0x0205),
                      F + 0x200 + 6: pack("<H", 0x8000), F + 0x200 + 8: pack("<H", 0),
                      F + 0x200 + 10: pack("<H", 0), F + 0x200 + 12: pack("<H", 0),
                      # second call returns a(F+0x220) where length=0, header=0x0005, kind=3
                      F + 0x220 + 2: pack("<H", 0), F + 0x220 + 4: pack("<H", 0x0005),
                      F + 0x220 + 6: pack("<H", 0xc000), F + 0x220 + 8: pack("<H", 0),
                      F + 0x220 + 10: pack("<H", 0), F + 0x220 + 12: pack("<H", 0)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_rwip_time_get": 100, "r_lld_rxdesc_check_hack": [1, 1, 0],
                            "r_emi_get_mem_addr_by_offset": [
                                a(F + 0x200), a(F + 0x200), a(F + 0x200), a(F + 0x200), a(F + 0x200),
                                a(F + 0x220), a(F + 0x220), a(F + 0x220), a(F + 0x220), a(F + 0x220),
                                a(F + 0x220), a(F + 0x220), a(F + 0x220)]}),
            # kind=2, status=0, length=0, delta > 767, cache miss -> flags &= 0xf7ff + log_x2(0x20c3010c)
            dict(args=(0,),
                 mem={F + 132: pack("<H", 0x0800),
                      F + 0x200 + 2: pack("<H", 0), F + 0x200 + 4: pack("<H", 0x0005),
                      F + 0x200 + 6: pack("<H", 0x8000), F + 0x200 + 8: pack("<H", 0),
                      F + 0x200 + 10: pack("<H", 0), F + 0x200 + 12: pack("<H", 0)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_rwip_time_get": 100, "r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # status=1 (sync err), status=8 (crc/len err), status=0x10 (mic err), status=0x02 (other err)
            dict(args=(0,),
                 mem={F + 0x200 + 2: pack("<H", 1), F + 0x200 + 4: pack("<H", 0x0801),
                      F + 0x200 + 6: pack("<H", 0)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            dict(args=(0,),
                 mem={F + 0x200 + 2: pack("<H", 8), F + 0x200 + 4: pack("<H", 0x0801),
                      F + 0x200 + 6: pack("<H", 0)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            dict(args=(0,),
                 mem={F + 0x200 + 2: pack("<H", 0x10), F + 0x200 + 4: pack("<H", 0x0801),
                      F + 0x200 + 6: pack("<H", 0)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            dict(args=(0,),
                 mem={F + 0x200 + 2: pack("<H", 0x02), F + 0x200 + 4: pack("<H", 0x0801),
                      F + 0x200 + 6: pack("<H", 0)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # status=0, length=8 > 4, encrypted (flags & 0x20), llid=1, llcp_check=0 -> clears desc+18
            dict(args=(0,),
                 mem={F + 132: pack("<H", 0x0020),
                      F + 0x200 + 2: pack("<H", 0), F + 0x200 + 4: pack("<H", 0x0801),
                      F + 0x200 + 6: pack("<H", 0), F + 0x200 + 18: pack("<H", 0x1234)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_con_rx_llcp_check": 0}),
            # status=0, length=4, llid=1, llcp_check=1 -> keeps desc+18
            dict(args=(0,),
                 mem={F + 132: pack("<H", 0x0000),
                      F + 0x200 + 2: pack("<H", 0), F + 0x200 + 4: pack("<H", 0x0401),
                      F + 0x200 + 6: pack("<H", 0), F + 0x200 + 18: pack("<H", 0x1234)},
                 abs={lld_con_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_lld_rxdesc_check_hack": [1, 0],
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_con_rx_llcp_check": 1}),
        ] if lld_con_env and p_lld_env else None,
        "r_lld_scan_process_pkt_rx_adv_rep_hack": [
            # initial_state == 255 -> reset
            dict(args=(0, 7, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 110: bytes([255])},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # header & 0x10, env+109 & 4 == 0, status & 0x300 != 0 -> log_x2 + reset
            dict(args=(0, 7, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 109: bytes([0, 0]),
                      F + 0x200 + 2: pack("<H", 0x10), F + 0x200 + 16: pack("<H", 0x100)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # header & 0x10, env+109 = 0x10 (& 4 == 0, & 0x10 != 0), status = 0 -> log_x2 + reset
            dict(args=(0, 7, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 109: bytes([0x10, 0]),
                      F + 0x200 + 2: pack("<H", 0x10), F + 0x200 + 16: pack("<H", 0)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # env+109 == 21, header & 0x40 == 0, filter == 0 -> log_x1 + reset
            dict(args=(0, 7, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 109: bytes([21, 0, 0, 0]),
                      F + 0x200 + 2: pack("<H", 0x10)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # info+6 & 0x200, header & 0x40 == 0, filter == 1, env+103 == 0xc0 -> log_x1 + reset
            dict(args=(0, 7, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 103: bytes([0xc0]),
                      F + 0x40 + 109: bytes([0, 0, 0, 1]),
                      F + 0x1e0 + 6: pack("<H", 0x200),
                      F + 0x200 + 2: pack("<H", 0)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # state == 2, info+6 & 0x200, header & 0x50, info+8 != 255, data_length = 10 -> full msg send
            dict(args=(0, 7, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 13: bytes([2]),
                      F + 0x40 + 61: bytes([0]), F + 0x40 + 109: bytes([0, 2]),
                      F + 0x1e0 + 4: bytes([3, 10]), F + 0x1e0 + 6: pack("<H", 0x200),
                      F + 0x1e0 + 8: bytes([1]),
                      F + 0x200 + 2: pack("<H", 0xd0), F + 0x200 + 6: pack("<H", 0x42),
                      F + 0x200 + 14: pack("<H", 0x1234), F + 0x200 + 18: pack("<H", 0x20)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100)),
                      rwip_rf + 32: u32(STUB[0])},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_ke_msg_alloc": a(F + 0x280)}),
            # state == 0, info+6 == 0, info+8 == 255, data_length == 0 -> pti(env, 3) + msg send
            dict(args=(0, 7, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 61: bytes([0]),
                      F + 0x40 + 109: bytes([0, 0]),
                      F + 0x1e0 + 8: bytes([255]),
                      F + 0x200 + 2: pack("<H", 0)},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100)),
                      rwip_rf + 32: u32(STUB[0])},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_ke_msg_alloc": a(F + 0x280)}),
            # state == 1, env+61 == 1 -> skip msg alloc, finish
            dict(args=(0, 7, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 61: bytes([1]),
                      F + 0x40 + 109: bytes([0, 1]),
                      F + 0x1e0 + 8: bytes([255])},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # state == 1, env+61 == 0 -> hits else-if(state==0) false branch inside msg block
            dict(args=(0, 7, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 61: bytes([0]),
                      F + 0x40 + 109: bytes([0, 1]),
                      F + 0x1e0 + 8: bytes([255])},
                 abs={lld_scan_env: u32(a(F)), p_lld_env: u32(a(F + 0x100)),
                      rwip_rf + 32: u32(STUB[0])},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_ke_msg_alloc": a(F + 0x280)}),
        ] if lld_scan_env and p_lld_env and rwip_rf else None,
        "r_lld_scan_process_pkt_rx_aux_scan_rsp": [
            # pkt[0] == 0 -> empty
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x1e0: bytes([0, 0, 0, 0, 0, 10])},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # adva + mode=1 + bit11 clear -> env+110 = -1
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 21: bytes([1]),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x0100)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # adva + mode=3 + bit11 set -> skip_adva, no auxptr, no txpower
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 21: bytes([3]),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x0100),
                      F + 0x200 + 2: pack("<H", 0x0800)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # all flags (0x7f00), mode=0, bit9 set -> save_auxptr + sync_info + tx_power
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 21: bytes([0]),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x7f00),
                      F + 0x200 + 2: pack("<H", 0x0200)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # no adva, auxptr only, bit9 clear, calc_aux_rx=1 -> mode=1
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x1000)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_calc_aux_rx": 1}),
            # no adva, auxptr only, bit9 clear, calc_aux_rx=0 -> env+110=2
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x1000)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_calc_aux_rx": 0}),
        ] if lld_scan_env else None,
        "r_lld_scan_process_pkt_rx_aux_chain_ind": [
            # len > 1650 -> truncate & clear state
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 54: pack("<H", 1645),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10])},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # pkt[0] == 0 -> no_header
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x1e0: bytes([0, 0, 0, 0, 0, 10])},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # no ADI, env+109 & 8 == 0 -> reject
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 109: bytes([0]),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # no ADI, env+109 & 8 != 0 -> no_pointer
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 109: bytes([8]),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # ADI mismatch -> reject
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0x1234),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x0800),
                      F + 0x200: pack("<H", 0x5678)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # all flags (0x7f00), ADI match, bit9 set -> save_pointer + sync_info + tx_power
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0x1234),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x7f00),
                      F + 0x200: pack("<H", 0x1234) + pack("<H", 0x0200)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # ADI match + AuxPtr, bit9 clear, count=6 -> 7 > 6 -> schedule_failed
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x40 + 65: bytes([6]),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x1800)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # ADI match + AuxPtr, bit9 clear, count=0, calc_aux_rx=1 -> set_mode
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x1800)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_calc_aux_rx": 1}),
            # ADI match + AuxPtr, bit9 clear, count=0, calc_aux_rx=0 -> schedule_failed
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x1800)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_calc_aux_rx": 0}),
        ] if lld_scan_env else None,
        "r_lld_per_adv_ext_pkt_prepare": [
            # first=1, tx_power=1, chained=1 (rem=250), pti!=0, log_level=3, short_interval=1
            dict(args=(0, 0, 7, 0, 1, 0, a(F + 0x100), a(F + 0x104), a(F + 0x108)),
                 mem={F + 47: b"12345", F + 58: pack("<H", 0x100), F + 82: bytes([0]),
                      F + 85: bytes([1, 10, 5]),
                      F + 0x100: pack("<H", 0x10), F + 0x104: pack("<H", 0x40),
                      F + 0x108: pack("<H", 250),
                      F + 0x120 + 212: pack("<H", 20),
                      F + 0x280: bytes([0, 0, 0, 0, 2, 3])},
                 abs={lld_per_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120)),
                      log_lvl: u32(3)},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_co_ble_pkt_dur_in_us": 600,
                            "r_bt_rf_coex_st_param_get": a(F + 0x280)}),
            # first=0, tx_power=0, chained=1 (rem=255 -> budget_header=0 -> 1+3), pti=0, short_interval=0
            dict(args=(0, 1, 7, 1, 0, 0, a(F + 0x100), a(F + 0x104), a(F + 0x108)),
                 mem={F + 82: bytes([0]), F + 85: bytes([1, 10, 5]),
                      F + 0x100: pack("<H", 0x10), F + 0x104: pack("<H", 0x40),
                      F + 0x108: pack("<H", 255),
                      F + 0x120 + 212: pack("<H", 100)},
                 abs={lld_per_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120)),
                      log_lvl: u32(0)},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_co_ble_pkt_dur_in_us": 600,
                            "r_bt_rf_coex_st_param_get": 0}),
            # first=1, tx_power=0, chained=0, rem=10 (< 254-budget), pti!=0, log_level=0
            dict(args=(0, 0, 7, 2, 0, 0, a(F + 0x100), a(F + 0x104), a(F + 0x108)),
                 mem={F + 82: bytes([0]), F + 85: bytes([1, 10, 5]),
                      F + 0x100: pack("<H", 0x10), F + 0x104: pack("<H", 0x40),
                      F + 0x108: pack("<H", 10),
                      F + 0x120 + 212: pack("<H", 100),
                      F + 0x280: bytes([0, 0, 0, 0, 1, 2])},
                 abs={lld_per_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120)),
                      log_lvl: u32(0)},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_co_ble_pkt_dur_in_us": 200,
                            "r_bt_rf_coex_st_param_get": a(F + 0x280)}),
            # first=0, tx_power=1, chained=0, rem=0
            dict(args=(0, 1, 7, 0, 1, 0, a(F + 0x100), a(F + 0x104), a(F + 0x108)),
                 mem={F + 82: bytes([0]), F + 85: bytes([1, 10, 5]),
                      F + 0x100: pack("<H", 0x10), F + 0x104: pack("<H", 0x40),
                      F + 0x108: pack("<H", 0),
                      F + 0x120 + 212: pack("<H", 100)},
                 abs={lld_per_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120)),
                      log_lvl: u32(0)},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_co_ble_pkt_dur_in_us": 200,
                            "r_bt_rf_coex_st_param_get": 0}),
            # asserts: mode=4 (500), channel=0x40 (688), rate=8 (796), aux_high=0x20 (797), pdu=0x10 (294), pti[5]=0x10 (831)
            dict(args=(0, 1, 7, 4, 0, 0, a(F + 0x100), a(F + 0x104), a(F + 0x108)),
                 mem={F + 82: bytes([0])},
                 abs={lld_per_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            dict(args=(0, 1, 7, 0, 0, 0, a(F + 0x100), a(F + 0x104), a(F + 0x108)),
                 mem={F + 82: bytes([0]), F + 87: bytes([0x40])},
                 abs={lld_per_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            dict(args=(0, 1, 7, 0, 0, 0, a(F + 0x100), a(F + 0x104), a(F + 0x108)),
                 mem={F + 82: bytes([0]), F + 85: bytes([8])},
                 abs={lld_per_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            dict(args=(0, 1, 7, 0, 0, 0, a(F + 0x100), a(F + 0x104), a(F + 0x108)),
                 mem={F + 82: bytes([0]), F + 74: pack("<H", 0x2000)},
                 abs={lld_per_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            dict(args=(0, 1, 0x10, 0, 0, 0, a(F + 0x100), a(F + 0x104), a(F + 0x108)),
                 mem={F + 82: bytes([0])},
                 abs={lld_per_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            dict(args=(0, 1, 7, 0, 0, 0, a(F + 0x100), a(F + 0x104), a(F + 0x108)),
                 mem={F + 82: bytes([0]), F + 0x280: bytes([0, 0, 0, 0, 1, 0x10])},
                 abs={lld_per_adv_env: u32(a(F)), p_lld_env: u32(a(F + 0x120)),
                      log_lvl: u32(0)},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_bt_rf_coex_st_param_get": a(F + 0x280)}),
        ] if lld_per_adv_env and p_lld_env and log_lvl else None,
        "r_lld_scan_process_pkt_rx_aux_adv_ind": [
            # pkt[0] == 0 -> early return
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x1e0: bytes([0, 0, 0, 0, 0, 10])},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # flags=0x0100, pkt[1]=0, scan+111=0 -> clears 0x0100; no 0x0800 -> return
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x0100)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # flags=0x0100, pkt[1]=1, mode=1, bit11 clear -> scan+110=255
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 21: bytes([1]),
                      F + 0x1e0: bytes([1, 1, 0, 0, 0, 10]) + pack("<H", 0x0100)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # flags=0x0100, pkt[1]=1, mode=3, bit11 set -> check_filter true & bit11 set
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 21: bytes([3]),
                      F + 0x1e0: bytes([1, 1, 0, 0, 0, 10]) + pack("<H", 0x0100),
                      F + 0x200 + 2: pack("<H", 0x0800)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # flags=0x0200, mode=1, scan+111=255, MMIO 0x60031000=0x400, scan+109=4 -> clears 0x0200
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 21: bytes([1]),
                      F + 0x40 + 109: bytes([4, 0, 255]),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x0200)},
                 abs={lld_scan_env: u32(a(F)), 0x60031000: u32(0x400)},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # all flags (0x7f00), ADI match, bit9 set -> save aux_word, sync_pending=0 -> scan+118, tx_power
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0x1234),
                      F + 0x1e0: bytes([1, 1, 0, 0, 0, 10]) + pack("<H", 0x7f00),
                      F + 0x200: pack("<H", 0x1234) + pack("<H", 0x0200)},
                 abs={lld_scan_env: u32(a(F)), lld_scan_sync_env: u32(0)},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # ADI mismatch + AuxPtr (state==255 skips AuxPtr body)
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0x1234),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x1800),
                      F + 0x200: pack("<H", 0x5678)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # ADI match + AuxPtr, bit9 clear, calc_aux_rx=1 -> scan+62=1
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x1800)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_calc_aux_rx": 1}),
            # ADI match + AuxPtr, bit9 clear, calc_aux_rx=0 -> scan+110=2
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x1800)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_calc_aux_rx": 0}),
            # ADI match, no AuxPtr, scan+109 & 2 && scan+57 == 1 -> scan+61=2
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x40 + 57: bytes([1]), F + 0x40 + 109: bytes([2]),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x0800)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # ADI match, no AuxPtr, scan+109 == 0 -> scan+61=0
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x0800)},
                 abs={lld_scan_env: u32(a(F))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200)}),
            # SyncInfo accepted, unpack=0, msg+2==0 -> scan+118, ke_msg_free, log_x0
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x2800),
                      F + 0x280 + 2: pack("<H", 0), F + 0x280 + 6: pack("<H", 0x42)},
                 abs={lld_scan_env: u32(a(F)), lld_scan_sync_env: u32(a(F + 0x140))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_scan_sync_accept": 1,
                            "r_ke_msg_alloc": a(F + 0x280),
                            "r_lld_scan_sync_info_unpack": 0}),
            # SyncInfo accepted, unpack=1, phy=2, sdk_opts & 2, fine < 0 loop -> ke_msg_send, ke_free, log_x2
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x140: bytes([5, 0, 0, 7]) + b"SYNCAD",
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x2800),
                      F + 0x200 + 6: pack("<H", 0x8000), F + 0x200 + 8: pack("<H", 10),
                      F + 0x200 + 12: pack("<H", 624)},
                 abs={lld_scan_env: u32(a(F)), lld_scan_sync_env: u32(a(F + 0x140)),
                      sdk_opts + 60: bytes([2, 0]) + pack("<H", 10)},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_scan_sync_accept": 1,
                            "r_ke_msg_alloc": a(F + 0x280),
                            "r_lld_scan_sync_info_unpack": 1}),
            # SyncInfo accepted, unpack=1, clock_hi & 0xf000 != 0 -> assert 1000
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x2800),
                      F + 0x200 + 10: pack("<H", 0x1000)},
                 abs={lld_scan_env: u32(a(F)), lld_scan_sync_env: u32(a(F + 0x140))},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_scan_sync_accept": 1,
                            "r_ke_msg_alloc": a(F + 0x280),
                            "r_lld_scan_sync_info_unpack": 1}),
            # SyncInfo accepted, unpack=1, fine out of range -> assert 1811
            dict(args=(0, 0, 0, a(F + 0x1e0)),
                 mem={F: u32(a(F + 0x40)), F + 0x40 + 52: pack("<H", 0),
                      F + 0x1e0: bytes([1, 0, 0, 0, 0, 10]) + pack("<H", 0x2800),
                      F + 0x200 + 6: pack("<H", 0x8000), F + 0x200 + 12: pack("<H", 624)},
                 abs={lld_scan_env: u32(a(F)), lld_scan_sync_env: u32(a(F + 0x140)),
                      sdk_opts + 60: bytes([2, 0]) + pack("<H", 1000)},
                 ret_by_cb={"r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_scan_sync_accept": 1,
                            "r_ke_msg_alloc": a(F + 0x280),
                            "r_lld_scan_sync_info_unpack": 1}),
        ] if lld_scan_env and lld_scan_sync_env and sdk_opts else None,
        "ble_debug_controller_snap": [
            # 9 activities covering kind 0, 2 (S + llc + list), 3 (con=NULL), 4 (adv+per_adv), 8 (scan), 14, 1, 2 (M), 7 (default) + sync + buf_env + stats
            dict(args=(),
                 mem={F + 13: bytes([9]),
                      # 0x400 CS table at F + 0x200 (stride 90): kinds 0, 2, 3, 4, 8, 14, 1, 2, 7
                      F + 0x200 + 0 * 90: pack("<H", 0),
                      F + 0x200 + 1 * 90: pack("<H", 2),
                      F + 0x200 + 2 * 90: pack("<H", 3),
                      F + 0x200 + 3 * 90: pack("<H", 4),
                      F + 0x200 + 4 * 90: pack("<H", 8),
                      F + 0x200 + 5 * 90: pack("<H", 14),
                      F + 0x200 + 6 * 90: pack("<H", 28),
                      F + 0x200 + 7 * 90: pack("<H", 2),
                      F + 0x200 + 8 * 90: pack("<H", 16),
                      # con_env[1] at F + 0x580 (flags=1 'S', list -> F+0x5f0 -> 0); con_env[7] at F + 0x600 (flags=0 'M')
                      F + 0x580 + 36: u32(1, a(F + 0x5f0)), F + 0x580 + 132: pack("<H", 1),
                      # llc_env[1] at F + 0x680
                      F + 0x680 + 40: u32(a(F + 0x5f0)),
                      # adv_env[3] at F + 0x700 (n=2 txdescs), per_adv_env[3] at F + 0x7a0
                      F + 0x700 + 146: bytes([2]),
                      # scan_env at F + 0x820 (env+13 = 4 matches i=4)
                      F + 0x820 + 13: bytes([4]),
                      # sync_env[1] at F + 0x860
                      # rxdesc 0x1000 at F + 0x900: desc0 status=0x8000, desc1 status=0
                      F + 0x900: pack("<H", 0x8000),
                      # buf_env at F + 0xa00
                      F + 0xa00: u32(a(F + 0x5f0), 0, 0, 0, 0, 0, 0, 0),
                      # stats at F + 0xa80: i=1 non-zero, i=2 con_env=0, i=3 all-zero -> skip
                      F + 0xa80 + 4: bytes([1])},
                 abs={p_lld_env: u32(a(F + 0x100)),
                      lld_con_env: u32(0, a(F + 0x580), 0, a(F + 0x580), 0, 0, 0, a(F + 0x600), 0),
                      llc_env: u32(0, a(F + 0x680), 0, 0, 0, 0, 0, 0, 0),
                      lld_adv_env: u32(0, 0, 0, a(F + 0x700), 0, 0, 0, 0, 0),
                      lld_per_adv_env: u32(0, 0, 0, a(F + 0x7a0), 0, 0, 0, 0, 0),
                      lld_scan_env: u32(a(F + 0x820)),
                      lld_sync_env: u32(0, a(F + 0x860), 0, 0, 0, 0, 0, 0, 0),
                      p_buf_env: u32(a(F + 0xa00)),
                      g_event_empty: bytes([0, 1, 0, 0, 0, 0, 0, 0, 0]),
                      ke_env: u32(a(F + 0x5f0), 0, 0, 0, 0, 0),
                      sch_arb_env: u32(a(F + 0x5f0), 0, 1, 0),
                      hci_tl_env: u32(a(F + 0x5f0), 0, 0)},
                 ret_by_cb={"r_sdk_config_get_opts": a(F),
                            "r_rwip_time_get": 1000,
                            "r_emi_get_mem_addr_by_offset": a(F + 0x200),
                            "r_lld_con_cntl_pkt_info_get": a(F + 0xa80)}),
            # activity_count=0, p_buf_env=0 -> skips loops, buf_env NULL, printed_header=0
            dict(args=(),
                 mem={F + 13: bytes([0])},
                 abs={p_lld_env: u32(a(F + 0x100)), p_buf_env: u32(0)},
                 ret_by_cb={"r_sdk_config_get_opts": a(F),
                            "r_rwip_time_get": 1000,
                            "r_emi_get_mem_addr_by_offset": a(F + 0x900),
                            "r_lld_con_cntl_pkt_info_get": a(F + 0xa80)}),
            # rxdesc hi & 0xf000 != 0 -> r_assert_err(0, "", 1000)
            dict(args=(),
                 mem={F + 13: bytes([0]), F + 0x900 + 10: pack("<H", 0x1000)},
                 abs={p_lld_env: u32(a(F + 0x100))},
                 ret_by_cb={"r_sdk_config_get_opts": a(F),
                            "r_rwip_time_get": 1000,
                            "r_emi_get_mem_addr_by_offset": a(F + 0x900)}),
        ] if p_lld_env and lld_con_env and llc_env and lld_adv_env and lld_per_adv_env and lld_scan_env and lld_sync_env and p_buf_env and g_event_empty and ke_env and sch_arb_env and hci_tl_env else None,
        "r_bigHexInversion256": [
            # P = 17, input = 2 (even -> halve(&u), odd/even x)
            dict(args=(a(F), a(F + 0x40)),
                 mem={F + 32: pack("<H", 2), F + 36: u32(1, 0)},
                 abs={big_hex_p256: b"\x00" * 32 + pack("<H", 17) + b"\x00\x00" + u32(1, 0)}),
            # P = 17, input = 3 (odd -> compare/subtract both directions, specialModP256)
            dict(args=(a(F), a(F + 0x40)),
                 mem={F + 32: pack("<H", 3), F + 36: u32(1, 0)},
                 abs={big_hex_p256: b"\x00" * 32 + pack("<H", 17) + b"\x00\x00" + u32(1, 0)}),
            # P = 3, input = 1 (v=3-1=2 even while y=-1 odd -> hits r_AddPdiv2_256(&y))
            dict(args=(a(F), a(F + 0x40)),
                 mem={F + 32: pack("<H", 1), F + 36: u32(1, 0)},
                 abs={big_hex_p256: b"\x00" * 32 + pack("<H", 3) + b"\x00\x00" + u32(1, 0)}),
            # P = 0x10003 (2 limbs), input = 0x10002 -> multi-limb compare_limbs & halve
            dict(args=(a(F), a(F + 0x40)),
                 mem={F + 30: pack("<HH", 1, 2), F + 36: u32(2, 0)},
                 abs={big_hex_p256: b"\x00" * 30 + pack("<HH", 1, 3) + b"\x00\x00" + u32(2, 0)}),
            # P = 17, input = 5 and 7 (hits v even with y odd -> r_AddPdiv2_256(&y))
            dict(args=(a(F), a(F + 0x40)),
                 mem={F + 32: pack("<H", 5), F + 36: u32(1, 0)},
                 abs={big_hex_p256: b"\x00" * 32 + pack("<H", 17) + b"\x00\x00" + u32(1, 0)}),
            dict(args=(a(F), a(F + 0x40)),
                 mem={F + 32: pack("<H", 7), F + 36: u32(1, 0)},
                 abs={big_hex_p256: b"\x00" * 32 + pack("<H", 17) + b"\x00\x00" + u32(1, 0)}),
            # P = 19, input = 4 (u=4->2, x=(1+19)/2=10 even -> hits halve(&x))
            dict(args=(a(F), a(F + 0x40)),
                 mem={F + 32: pack("<H", 4), F + 36: u32(1, 0)},
                 abs={big_hex_p256: b"\x00" * 32 + pack("<H", 19) + b"\x00\x00" + u32(1, 0)}),
            # u.length = 0, P = 17 (length == 1, y=0 < P -> fast path via compare_limbs < 0)
            dict(args=(a(F), a(F + 0x40)),
                 mem={F + 36: u32(0, 0)},
                 abs={big_hex_p256: b"\x00" * 32 + pack("<H", 17) + b"\x00\x00" + u32(1, 0)}),
            # u.length = 0, P = 0x10003 (y.length=1 < modulus_length=2 -> fast path directly)
            dict(args=(a(F), a(F + 0x40)),
                 mem={F + 36: u32(0, 0)},
                 abs={big_hex_p256: b"\x00" * 30 + pack("<HH", 1, 3) + b"\x00\x00" + u32(2, 0)}),
            # u.length = 0, P = 0 (length == 1, y == P -> compare_limbs == 0 -> specialModP256)
            dict(args=(a(F), a(F + 0x40)),
                 mem={F + 36: u32(0, 0)},
                 abs={big_hex_p256: b"\x00" * 34 + b"\x00\x00" + u32(1, 0)}),
        ] if big_hex_p256 else None,
        "r_rwip_reset": [
            dict(args=(),
                 mem={F + 32: bytes([1]), F + 0x40 + 8: u32(STUB[0])},
                 abs={hli_funcs: u32(a(F + 0x40)), rwip_rst_state: bytes([2]),
                      rwip_rf: u32(STUB[1])},
                 ret_by_cb={"r_sdk_config_get_opts_ext": a(F)}),
            dict(args=(),
                 mem={F + 32: bytes([0]), F + 0x40 + 8: u32(0)},
                 abs={hli_funcs: u32(a(F + 0x40)), rwip_rst_state: bytes([0]),
                      rwip_rf: u32(0)},
                 ret_by_cb={"r_sdk_config_get_opts_ext": a(F)}),
        ] if hli_funcs and rwip_rst_state and rwip_rf else None,
        "r_rwip_init": [
            dict(args=(),
                 mem={F + 23: bytes([0]), F + 32: bytes([1]),
                      F + 0x40 + 8: u32(STUB[0], STUB[1]),
                      F + 0x80: u32(a(F + 0x100), 0x40, a(F + 0x140), 0x40,
                                    a(F + 0x180), 0x40, a(F + 0x1c0), 0x40)},
                 abs={hli_funcs: u32(a(F + 0x40)), btdm_env_p: u32(a(F + 0x80))},
                 ret_by_cb={"r_sdk_config_get_opts_ext": a(F),
                            "r_sdk_config_get_opts": a(F)}),
            dict(args=(),
                 mem={F + 23: bytes([1]), F + 32: bytes([0]),
                      F + 0x40 + 8: u32(0, 0),
                      F + 0x80: u32(a(F + 0x100), 0x40, a(F + 0x140), 0x40,
                                    a(F + 0x180), 0x40, 0, 0)},
                 abs={hli_funcs: u32(a(F + 0x40)), btdm_env_p: u32(a(F + 0x80))},
                 ret_by_cb={"r_sdk_config_get_opts_ext": a(F),
                            "r_sdk_config_get_opts": a(F)}),
            dict(args=(),
                 mem={F + 23: bytes([2]), F + 32: bytes([0]),
                      F + 0x40 + 8: u32(0, 0),
                      F + 0x80: u32(a(F + 0x100), 0x40, a(F + 0x140), 0x40,
                                    a(F + 0x180), 0x40, 0, 0)},
                 abs={hli_funcs: u32(a(F + 0x40)), btdm_env_p: u32(a(F + 0x80))},
                 ret_by_cb={"r_sdk_config_get_opts_ext": a(F),
                            "r_sdk_config_get_opts": a(F)}),
        ] if hli_funcs and btdm_env_p else None,
        "r_sch_arb_insert": [
            # 1-3. Assert guards: duration < 625, duration > 400000, phase >= 625
            _arb_case(_arb_elt(dur=100)),
            _arb_case(_arb_elt(dur=500000)),
            _arb_case(_arb_elt(phase=700)),
            # 4. Past start, mode=0 -> reject (status=1)
            _arb_case(_arb_elt(clk=50, phase=100, flags=0), now=(100, 0)),
            # 5. start == now.clock && phase < now.phase, mode=1 -> bump clock+1, empty list -> push_front + prog_timer
            # now=(100,0)+pdelay(2)+1000us -> clock=103, phase=375
            _arb_case(_arb_elt(clk=103, phase=100, flags=1 << 14), now=(100, 0)),
            # 6. Past start, mode=1, phase >= now.phase -> elt->clock = now.clock (no +1)
            _arb_case(_arb_elt(clk=50, phase=400, flags=1 << 14), now=(100, 0)),
            # 7. mode=2, deadline exceeded (forward <= CLOCK_HALF)
            _arb_case(_arb_elt(clk=200, deadline=201, dur=2500, flags=2 << 14), now=(100, 0)),
            # 8. mode=2, deadline exceeded (forward > CLOCK_HALF, wrapped past deadline)
            _arb_case(_arb_elt(clk=200, deadline=150, dur=1250, flags=2 << 14), now=(100, 0)),
            # 9. cur == elt -> r_assert_err(750)
            _arb_case(_arb_elt(clk=200, flags=0), active_off=F),
            # 10. conflict == 0 on active -> break, push_front + prog_timer
            _arb_case(_arb_elt(clk=200, flags=0), active_off=F + 0x40,
                      extra={F + 0x40: _arb_elt(clk=210, prio=3)}, conflicts=[0]),
            # 11. conflict == 5 on active, then conflict == 5 on w1, then conflict == 0 on w2 -> prev=w1, insert_after
            _arb_case(_arb_elt(clk=200, flags=2 << 14, deadline=500), active_off=F + 0x40,
                      wait_offs=(F + 0x60, F + 0x80),
                      extra={F + 0x40: _arb_elt(clk=190, prio=3),
                             F + 0x60: _arb_elt(nxt=a(F + 0x80), clk=195, prio=3),
                             F + 0x80: _arb_elt(nxt=0, clk=220, prio=3)},
                      conflicts=[5, 5, 0]),
            # 12. Displace 2 waiting elements (conflict=2 then conflict=1 -> break) -> extract_sublist + push_back_sublist + elt_cancel
            _arb_case(_arb_elt(clk=200, flags=0, prio=10), wait_offs=(F + 0x60, F + 0x80),
                      extra={F + 0x60: _arb_elt(nxt=a(F + 0x80), clk=200, prio=2),
                             F + 0x80: _arb_elt(nxt=0, clk=202, prio=2)},
                      conflicts=[2, 1]),
            # 13. Reschedule (mode=2): first bump with phase < end_phase%625, second with phase >= end_phase%625, then deadline exceeded!
            _arb_case(_arb_elt(clk=200, phase=100, deadline=205, dur=1250, flags=2 << 14, prio=1),
                      wait_offs=(F + 0x60, F + 0x80),
                      extra={F + 0x60: _arb_elt(nxt=a(F + 0x80), clk=200, phase=200, dur=700, prio=10),
                             F + 0x80: _arb_elt(nxt=0, clk=202, phase=0, dur=625, prio=10)},
                      conflicts=[2, 2]),
            # 13b. Reschedule (mode=2) pushes elt->clock past elt->deadline (forward > CLOCK_HALF in loop!)
            _arb_case(_arb_elt(clk=200, phase=100, deadline=202, dur=1250, flags=2 << 14, prio=1),
                      wait_offs=(F + 0x60,),
                      extra={F + 0x60: _arb_elt(nxt=0, clk=200, phase=200, dur=2500, prio=10)},
                      conflicts=[2]),
            # 14. Reschedule (mode=1) succeeds after displacing 1 node then hitting higher-prio node (resets displaced/first/last)
            _arb_case(_arb_elt(clk=200, phase=500, flags=1 << 14, prio=5),
                      wait_offs=(F + 0x60, F + 0x80),
                      extra={F + 0x60: _arb_elt(nxt=a(F + 0x80), clk=200, phase=0, dur=625, prio=2),
                             F + 0x80: _arb_elt(nxt=0, clk=202, phase=100, dur=700, prio=10)},
                      conflicts=[2, 2]),
            # 15-19. mode=0 else branch: prio>=incoming, cur!=active, conflict==2 (reject), conflict==3 (break), conflict==4 (continue to waiting)
            _arb_case(_arb_elt(clk=200, flags=0, prio=2), active_off=F + 0x40,
                      extra={F + 0x40: _arb_elt(clk=200, prio=5)}, conflicts=[3]),
            _arb_case(_arb_elt(clk=200, flags=0, prio=10), wait_offs=(F + 0x60,),
                      extra={F + 0x60: _arb_elt(clk=200, prio=10)}, conflicts=[3]),
            _arb_case(_arb_elt(clk=200, flags=0, prio=10), active_off=F + 0x40,
                      extra={F + 0x40: _arb_elt(clk=200, prio=2)}, conflicts=[2]),
            _arb_case(_arb_elt(clk=200, flags=0, prio=10), active_off=F + 0x40,
                      extra={F + 0x40: _arb_elt(clk=200, prio=2)}, conflicts=[3]),
            _arb_case(_arb_elt(clk=200, flags=0, prio=10), active_off=F + 0x40,
                      wait_offs=(F + 0x60,),
                      extra={F + 0x40: _arb_elt(clk=200, prio=2),
                             F + 0x60: _arb_elt(clk=220, prio=2)}, conflicts=[4, 0]),
        ] if sch_arb_env and osi_funcs and prog_delay else None,
        "r_sch_plan_offset_req": [
            # 1. duration == 0 -> assert_err(204)
            _plan_case(0, 0, req=_plan_req(dur=0)),
            # 2. mode=0, period=0 -> return 1; clock wrap (previous_msb=1, msb=0)
            _plan_case(0, 0, req=_plan_req(dur=4, period=0), msb_prev=1, now_low=0),
            # 3. mode=0, alt=1 (uses alt_dur), empty list -> stores candidate & max_calc, returns 0
            _plan_case(0, 1, req=_plan_req(dur=4, alt_dur=6, period=16), now_low=1 << 27),
            # 4. mode=1, fixed_request, empty list -> returns 0 (skips mode==0 store)
            _plan_case(1, 0, fixed=_plan_fixed(period=16, dur=4, off=2)),
            # 5. mode=1, fixed_request candidate >= period with non-empty list -> returns 3
            _plan_case(1, 0, fixed=_plan_fixed(period=16, dur=4, off=20),
                       elts=[(F + 0x80, _plan_elt())]),
            # 6. Skip elements: other_period==0, other_dur==0, same handle, non-multiple periods
            _plan_case(0, 0, req=_plan_req(dur=4, hdl=1, period=12),
                       elts=[(F + 0x80, _plan_elt(nxt=a(F + 0xa0), period=0, dur=4, hdl=2)),
                             (F + 0xa0, _plan_elt(nxt=a(F + 0xc0), period=12, dur=0, hdl=2)),
                             (F + 0xc0, _plan_elt(nxt=a(F + 0xe0), period=12, dur=4, hdl=1)),
                             (F + 0xe0, _plan_elt(nxt=0, period=10, dur=4, hdl=2))]),
            # 7. cycle < other_duration + duration -> return 3
            _plan_case(0, 0, req=_plan_req(dur=10, period=16),
                       elts=[(F + 0x80, _plan_elt(period=16, dur=10))]),
            # 8. mode=1 overlap (start < other_start, end >= other_start) -> g_conflict_elt, return 3
            _plan_case(1, 0, fixed=_plan_fixed(period=16, dur=4, off=1),
                       elts=[(F + 0x80, _plan_elt(period=16, off=3, dur=4))]),
            # 9. mode=0 overlap with start == other_start -> bumps candidate, parity=1 odd alignment, succeeds
            _plan_case(0, 0, req=_plan_req(dur=4, parity=1, period=16),
                       elts=[(F + 0x80, _plan_elt(period=16, off=1, dur=4))]),
            # 10. mode=0 start < other_start, no overlap (end < other_start), then next elt wraps other_end >= cycle && % >= start!
            _plan_case(0, 0, req=_plan_req(dur=2, parity=0, period=16),
                       elts=[(F + 0x80, _plan_elt(nxt=a(F + 0xa0), period=16, off=6, dur=2, hdl=2)),
                             (F + 0xa0, _plan_elt(nxt=0, period=16, off=14, dur=4, hdl=3))]),
            # 11. mode=0 start > other_start, other_end < start, end >= cycle && end % cycle >= other_start -> overlap!
            _plan_case(1, 0, fixed=_plan_fixed(period=16, dur=5, off=13),
                       elts=[(F + 0x80, _plan_elt(period=16, off=1, dur=3))]),
            # 12. mode=0 start > other_start, other_end < start, end >= cycle && end % cycle < other_start -> no overlap
            _plan_case(1, 0, fixed=_plan_fixed(period=16, dur=4, off=13),
                       elts=[(F + 0x80, _plan_elt(period=16, off=4, dur=3))]),
            # 13. mode=0 candidate bumped past period in while loop -> returns 3 (both loop exit and post-loop check)
            _plan_case(0, 0, req=_plan_req(dur=4, parity=0, period=8),
                       elts=[(F + 0x80, _plan_elt(nxt=a(F + 0xa0), period=8, off=0, dur=4, hdl=2)),
                             (F + 0xa0, _plan_elt(nxt=0, period=8, off=4, dur=4, hdl=3))]),
            # 14. mode=1 candidate >= period with empty list -> post-loop candidate >= period return 3
            _plan_case(1, 0, fixed=_plan_fixed(period=16, dur=4, off=16)),
            # 15. mode=0 alt=1 with element using alt_dur (offset 16) + other_period < period (cycle = other_period)
            _plan_case(0, 1, req=_plan_req(dur=2, alt_dur=4, parity=0, period=16),
                       elts=[(F + 0x80, _plan_elt(period=8, off=0, dur=2, alt_dur=4, hdl=2))]),
            # 16. next <= candidate loop runs multiple iterations (other_limit % cycle < candidate)
            _plan_case(0, 0, req=_plan_req(dur=4, parity=0, period=24),
                       elts=[(F + 0x80, _plan_elt(nxt=a(F + 0xa0), period=8, off=0, dur=4, hdl=2)),
                             (F + 0xa0, _plan_elt(nxt=0, period=24, off=4, dur=4, hdl=3))]),
            # 17. period < other_period (+0xdc) + parity=0 with odd next -> ++next (+0x1ac..+0x1ae)
            _plan_case(0, 0, req=_plan_req(dur=2, parity=0, period=8),
                       elts=[(F + 0x80, _plan_elt(period=16, off=0, dur=3, hdl=2))]),
            # 18. mode=1 overlap on start >= other_start && other_end >= start -> g_conflict_elt (+0x1be)
            _plan_case(1, 0, fixed=_plan_fixed(period=16, dur=3, off=3),
                       elts=[(F + 0x80, _plan_elt(period=16, off=1, dur=4, hdl=2))]),
            # 19. mode=1 overlap on other_end >= cycle && other_end % cycle >= start -> g_conflict_elt
            _plan_case(1, 0, fixed=_plan_fixed(period=16, dur=2, off=1),
                       elts=[(F + 0x80, _plan_elt(period=16, off=14, dur=4, hdl=2))]),
            # 20. mode=2 overlap -> records conflict and continues
            _plan_case(2, 0, req=_plan_req(dur=4, parity=0, period=16),
                       elts=[(F + 0x80, _plan_elt(period=16, off=0, dur=4, hdl=2))]),
        ] if sch_plan_env and g_time_msb and g_conflict_elt else None,
        "r_llc_loc_dl_upd_proc_continue": [
            # 1. state=0, phy28=3 (coded), phy29=3 (coded), coex_en=0 (time<CODED_MIN & time>CODED_MIN)
            _dl_case(0, 0, 0, phy28=3, phy29=3, p_t10=0x0500, p_t14=0x0c00, coex_en=0),
            # 2. state=0, phy28=3, phy29=1, coex_en=[1, 1] (limit > CODED_MIN, time > limit)
            _dl_case(0, 0, 0, phy28=3, phy29=1, p_t10=0x0d00, coex_en=[1, 1], coex_t2=0x0b00),
            # 2b. state=0, phy28=3, phy29=1, coex_en=[1, 1], coex_t2 < CODED_MIN (+0x1d8)
            _dl_case(0, 0, 0, phy28=3, phy29=1, p_t10=0x0aa0, coex_en=[1, 1], coex_t2=0x0500),
            # 2c. state=0, phy28=3, phy29=1, coex_en=[1, 0] (+0x1f4..+0x1fa)
            _dl_case(0, 0, 0, phy28=3, phy29=1, p_t10=0x0d00, coex_en=[1, 0]),
            # 3. state=0, phy28=1, phy29=3, coex_en=[1, 0] (second check false -> limit=CODED_MIN)
            _dl_case(0, 0, 0, phy28=1, phy29=3, p_t14=0x0d00, coex_en=[1, 0]),
            # 4. state=0, phy28=1, phy29=3, coex_en=[1, 1], coex_t0 < CODED_MIN (max16 picks CODED_MIN)
            _dl_case(0, 0, 0, phy28=1, phy29=3, p_t14=0x0a00, coex_en=[1, 1], coex_t0=0x0500),
            # 5. state=0, uncoded, f66=0x80, link_id < opts13, f49=0x08 -> skip_cap=1
            _dl_case(0, 0, 0, phy28=1, phy29=1, f66=0x80, f49=0x08, p_t10=0x0c00, p_t14=0x0c00, opts13=4),
            # 6. state=0, uncoded, f66=0x80, link_id >= opts13 -> cap applied (both > UNCODED_MAX)
            _dl_case(0, 0, 0, phy28=1, phy29=1, f66=0x80, f49=0x08, p_t10=0x0c00, p_t14=0x0c00, opts13=0),
            # 7. state=0, uncoded, f66=0x80, f49=0 -> cap applied (both < UNCODED_MAX)
            _dl_case(0, 0, 0, phy28=1, phy29=1, f66=0x80, f49=0x00, p_t10=0x0400, p_t14=0x0400, opts13=4),
            # 8. state=0, uncoded, f66=0 -> cap applied
            _dl_case(0, 0, 0, phy28=1, phy29=1, f66=0x00, p_t10=0x0c00, p_t14=0x0400),
            # 9. state=1, status != 0 -> break, p_flg16=0
            _dl_case(0, 1, 1, p_flg16=0),
            # 10. state=1, status == 0, coded phy28=3 & phy29=3, values unchanged -> break, p_flg16=1
            _dl_case(0, 0, 1, phy28=3, phy29=3, p_oct8=27, p_oct12=27, p_t10=0x0500, p_t14=0x0500,
                     e_oct8=27, e_oct12=27, e_t10=0x0a90, e_t14=0x0a90, p_flg16=1),
            # 11. state=1, status == 0, uncoded, values changed, lld_con_data_len_update == 0 -> store & hci_dl_upd_info_send
            _dl_case(0, 0, 1, phy28=1, phy29=1, p_oct8=251, p_oct12=251, p_t10=0x0848, p_t14=0x0848,
                     e_oct8=27, e_oct12=27, e_t10=0x0148, e_t14=0x0148, lld_ret=0, p_flg16=1),
            # 12. state=1, status == 0, only oct8 differs, lld_con_data_len_update != 0
            _dl_case(0, 0, 1, phy28=1, phy29=1, p_oct8=251, p_oct12=27, p_t10=0x0148, p_t14=0x0148,
                     e_oct8=27, e_oct12=27, e_t10=0x0148, e_t14=0x0148, lld_ret=1, p_flg16=0),
            # 13. state=1, status == 0, only time_14 differs
            _dl_case(0, 0, 1, phy28=1, phy29=1, p_oct8=27, p_oct12=27, p_t10=0x0148, p_t14=0x0848,
                     e_oct8=27, e_oct12=27, e_t10=0x0148, e_t14=0x0148, lld_ret=1),
            # 14. state=1, status == 0, only time_10 differs
            _dl_case(0, 0, 1, phy28=1, phy29=1, p_oct8=27, p_oct12=27, p_t10=0x0848, p_t14=0x0148,
                     e_oct8=27, e_oct12=27, e_t10=0x0148, e_t14=0x0148, lld_ret=1),
            # 15. default state=2 -> log + r_assert_param(356)
            _dl_case(0, 0, 2),
        ] if llc_env and coex_cfg_p else None,
        "r_llc_loc_phy_upd_proc_continue_hack": [
            # 1-2. status != 0 -> reset_tx_length -> finish (host_req=1 & mask=0)
            _phy_case(0, 0, 1, 0, m1=1, host_req=1),
            _phy_case(0, 0, 1, 0, m1=0, m2=0, host_req=0),
            # 3. state mismatch -> log + assert_warn(161)
            _phy_case(0, 1, 0, 2),
            # 4-8. case 0: already on preferred PHY (tx!=3; tx==3 opt==0; tx==3 opt==prev; tx==3 opt==2 ok; tx==3 opt==1 fail)
            _phy_case(0, 0, 0, 0, tx_phy=1, rx_phy=1, tx_pref=1, rx_pref=1, host_req=1),
            _phy_case(0, 0, 0, 0, tx_phy=3, rx_phy=3, tx_pref=4, rx_pref=4, proc_opt=0, env_opt=1),
            _phy_case(0, 0, 0, 0, tx_phy=3, rx_phy=3, tx_pref=4, rx_pref=4, proc_opt=2, env_opt=2),
            _phy_case(0, 0, 0, 0, tx_phy=3, rx_phy=3, tx_pref=4, rx_pref=4, proc_opt=2, env_opt=1, phys_upd=0),
            _phy_case(0, 0, 0, 0, tx_phy=3, rx_phy=3, tx_pref=4, rx_pref=4, proc_opt=1, env_opt=2, phys_upd=1),
            # 9-13. case 0: send phy_req (master -> st2; slave coded opt2/opt1; slave uncoded 1M/2M)
            _phy_case(0, 0, 0, 0, flags=1, tx_phy=1, rx_phy=1, tx_pref=2, rx_pref=1),
            _phy_case(0, 0, 0, 0, flags=0, tx_phy=1, rx_phy=1, tx_pref=4, rx_pref=2, proc_opt=2),
            _phy_case(0, 0, 0, 0, flags=0, tx_phy=1, rx_phy=1, tx_pref=4, rx_pref=1, proc_opt=1),
            _phy_case(0, 0, 0, 0, flags=0, tx_phy=2, rx_phy=1, tx_pref=1, rx_pref=1),
            _phy_case(0, 0, 0, 0, flags=0, tx_phy=1, rx_phy=2, tx_pref=2, rx_pref=1),
            # 14-20. case 2 & case 1: select_phy_mask all branches, symmetric match/mismatch, phys_upd ok/fail, zero prefs
            _phy_case(0, 2, 0, 2, tx_phy=1, rx_phy=1, tx_pref=0, rx_pref=0),
            _phy_case(0, 1, 0, 1, tx_phy=1, rx_phy=1, tx_pref=2, rx_pref=2, sym_req=1, phys_upd=0),
            _phy_case(0, 1, 0, 1, tx_phy=1, rx_phy=1, tx_pref=2, rx_pref=4, sym_req=1, phys_upd=0),
            _phy_case(0, 1, 0, 1, tx_phy=2, rx_phy=2, tx_pref=1, rx_pref=1, sym_req=0, phys_upd=1, host_req=1),
            _phy_case(0, 1, 0, 1, tx_phy=1, rx_phy=1, tx_pref=4, rx_pref=4, proc_opt=2, phys_upd=0),
            _phy_case(0, 1, 0, 1, tx_phy=1, rx_phy=1, tx_pref=4, rx_pref=1, proc_opt=1, phys_upd=0),
            _phy_case(0, 1, 0, 1, tx_phy=1, rx_phy=2, tx_pref=1, rx_pref=4, phys_upd=0),
            # 20b. case 1: sym_req=1 with m1==0 and m2==0 (+0x2d4, +0x2e0)
            _phy_case(0, 1, 0, 1, tx_phy=1, rx_phy=1, tx_pref=0, rx_pref=0, sym_req=1),
            # 21-24. case 3: masks==0 -> reset_tx_length; masks!=0 phys_upd ok (opt2 & opt1, m2==0 & m1==0); phys_upd fail -> assert_param(425)
            _phy_case(0, 3, 0, 3, m1=0, m2=0),
            _phy_case(0, 3, 0, 3, m1=4, m2=4, proc_opt=2, phys_upd=0),
            _phy_case(0, 3, 0, 3, tx_phy=3, rx_phy=1, m1=0, m2=4, proc_opt=1, phys_upd=0),
            _phy_case(0, 3, 0, 3, tx_phy=1, rx_phy=2, m1=2, m2=0, phys_upd=1),
            # 25-27. case 4: master (flags&1), slave (!(flags&1)), zero masks
            _phy_case(0, 4, 0, 4, flags=1, m1=2, m2=4, host_req=1),
            _phy_case(0, 4, 0, 4, flags=0, m1=2, m2=4, host_req=0),
            _phy_case(0, 4, 0, 4, flags=0, m1=0, m2=0),
            # 28. default state=5 -> assert_param(465)
            _phy_case(0, 5, 0, 5),
        ] if llc_env and phy_v2m and phy_m2v and phy_2r else None,
        "f_hci_le_set_ext_adv_data_cmd_handler": [
            # 1-5. Early rejections: ver==1, hdl not found (0x42), op>4, frag>1, len>251
            _ead_case(ver=1),
            _ead_case(hdl=9, match_hdl=1),
            _ead_case(op=5),
            _ead_case(frag=2),
            _ead_case(dlen=252),
            # 6-11. Legacy props&0x10 (op!=3; len>31), op==4 (state==1; prev==0; len!=0), op<3 && len==0, (props&0x12)==2
            _ead_case(props=0x10, op=1, dlen=8),
            _ead_case(props=0x10, op=3, dlen=32),
            _ead_case(props=0x00, op=4, state=1, prev_buf=0x10, dlen=0),
            _ead_case(props=0x00, op=4, state=2, prev_buf=0, dlen=0),
            _ead_case(props=0x00, op=4, state=2, prev_buf=0x10, dlen=4),
            _ead_case(props=0x00, op=1, dlen=0),
            _ead_case(props=0x02, op=3, dlen=8),
            # 12-16. state!=1 checks: op<3 -> 0x0c; connectable con_len_err!=0; (props&0x1c)==0x10 && len>31; state==1 con_len_err!=0 -> 0x45
            _ead_case(state=2, op=1, dlen=8),
            _ead_case(state=2, op=3, props=0x01, dlen=8, con_len_err=1),
            _ead_case(state=1, op=3, props=0x01, dlen=8, con_len_err=1),
            # 17-18. capacity exceeded: with pend_buf!=0 (free) and pend_buf==0
            _ead_case(state=1, op=3, dlen=10, used=250, cap=251, pend_buf=0x20),
            _ead_case(state=1, op=3, dlen=10, used=250, cap=251, pend_buf=0),
            # 19-21. op=1/3 alloc: free existing pend_buf, alloc fail (->7), empty_complete (op=3, len=0)
            _ead_case(state=1, op=1, dlen=8, pend_buf=0x20, alloc_ret=0),
            _ead_case(state=1, op=1, dlen=8, pend_buf=0x20, alloc_ret=0x100),
            _ead_case(state=1, op=3, dlen=0, prev_buf=0x30),
            # 22-26. op=2/3 complete: state==2 (update_hack), state==1 (free prev_buf & no prev_buf), coex hooks (NULL, fn NULL, phy<=2, phy>2 coded500=1 & 0)
            _ead_case(state=2, op=3, dlen=8, has_hooks=True, hook_fn=False),
            _ead_case(state=2, op=3, dlen=8, has_hooks=True, hook_fn=True, phy21=1, phy23=2),
            _ead_case(state=1, op=2, dlen=8, pend_buf=0x100, prev_buf=0x30, has_hooks=True, hook_fn=True, phy21=3, phy23=3, coded500=1),
            _ead_case(state=1, op=2, dlen=8, pend_buf=0x100, prev_buf=0, has_hooks=True, hook_fn=True, phy21=3, phy23=3, coded500=0),
            # 27. op==0 (intermediate fragment, neither op==1/3 nor op==2/3 nor op==4)
            _ead_case(state=1, op=0, dlen=8, pend_buf=0x100),
            # 28. op==4 valid (state==2, prev_buf!=0, len==0) -> r_lld_adv_adv_data_update_hack(id, 0, 0)
            _ead_case(state=2, op=4, dlen=0, prev_buf=0x30),
            # 29-30. state==2 legacy props=0x10 dlen=8 (+0x14e..+0x150), state==1 connectable con_len_err=0 (+0x1d6)
            _ead_case(state=2, op=3, props=0x10, dlen=8),
            _ead_case(state=1, op=3, props=0x01, dlen=8, con_len_err=0),
        ] if p_llm_env and coex_hooks else None,
        "f_hci_le_set_ext_adv_en_cmd_handler": [
            # 1-5. ver==1, en==0 pending!=0 (->2), en==2 (invalid), en==1 num==0 (invalid), en==0 num==0 (stop all: s0=2 stop=0 coex, s1=2 stop=1, s2=0)
            _eae_case(ver=1),
            _eae_case(en=0, pending=1),
            _eae_case(en=2),
            _eae_case(en=1, num=0),
            _eae_case(en=0, num=0, s0=2, s1=2, s2=0, adv_stop=[0, 1], has_hooks=True, hook_fn=True),
            _eae_case(en=0, num=0, s0=2, s1=0, s2=0, adv_stop=0, has_hooks=True, hook_fn=False),
            # 6-9. Validation loop: handle>239, hdl not found (255->66), adv_frag!=0, scan_frag!=0
            _eae_case(en=1, num=1, hdls=(240,)),
            _eae_case(en=1, num=1, hdl_ret=255),
            _eae_case(en=1, num=1, adv_frag=1),
            _eae_case(en=1, num=1, scan_frag=1),
            # 10-16. en==1 checks: scannable no scan_rsp (->12), connectable con_len_err, directed dev_connected (->11), high-duty dur==0 & dur>128, own_addr&1 null bdaddr
            _eae_case(en=1, props=0x02, scan_len=0),
            _eae_case(en=1, props=0x01, con_len_err=1),
            _eae_case(en=1, props=0x05, dev_conn=1),
            _eae_case(en=1, props=0x09, durs=(0,)),
            _eae_case(en=1, props=0x09, durs=(129,)),
            _eae_case(en=1, props=0x09, durs=(10,), own_addr=1, bd_cmp=1),
            # 17-19. en==0 checks: opts14&2==0 && s0!=2 (->12), opts14&2!=0 && s0!=2 (skip), en==0 s0==2 stop=0 (another active -> no coex, and none active -> coex), stop=1
            _eae_case(en=0, s0=1, opts14=0),
            _eae_case(en=0, s0=1, opts14=2),
            _eae_case(en=0, s0=2, s1=2, adv_stop=0, has_hooks=True),
            _eae_case(en=0, s0=2, s1=0, adv_stop=0, has_hooks=True),
            _eae_case(en=0, s0=2, s1=0, adv_stop=1),
            # 20. needed > free_count -> status=7
            _eae_case(en=1, num=2, hdls=(1, 2), hdl_ret=[0, 0], props=0x01, s0=1, s1=1, s2=1),
            # 21-24. en==1 restart (s0==2): non-conn, conn conn_id==255 free_get fail (assert 1635), conn entry[conn_id]==0 free_get ok, conn entry[conn_id]!=0
            _eae_case(en=1, s0=2, props=0x00),
            _eae_case(en=1, s0=2, props=0x01, s2=0, conn_id=255, free_get=1),
            _eae_case(en=1, s0=2, props=0x01, s2=0, conn_id=2, free_get=0),
            _eae_case(en=1, s0=2, props=0x01, s2=4, s1=0, conn_id=2),
            # 25-27. en==1 start (s0==1): adv_start fail (assert 1775), legacy connectable (props=0x11) free_get ok & fail (assert 1763), directed (props=0x05)
            _eae_case(en=1, s0=1, props=0x00, adv_start=1),
            _eae_case(en=1, s0=1, props=0x11, s2=0, free_get=0, has_hooks=True),
            _eae_case(en=1, s0=1, props=0x11, s2=0, free_get=1),
            _eae_case(en=1, s0=1, props=0x05, s2=0, free_get=0),
            # 28-31. en==1 periodic adv (props=0x00, per_id=1): per[64]!=11, per[64]==11 plan_req!=0, per[64]==11 per_start!=0, per[64]==11 per_start==0 (full success + coex!)
            _eae_case(en=1, s0=1, s1=0, props=0x00, per_id=1),
            _eae_case(en=1, s0=1, s1=11, props=0x00, per_id=1, plan_req=1),
            _eae_case(en=1, s0=1, s1=11, props=0x00, per_id=1, plan_req=0, per_start=1, has_hooks=True),
            _eae_case(en=1, s0=1, s1=11, props=0x00, per_id=1, plan_req=0, per_start=0, has_hooks=True),
        ] if p_llm_env and coex_hooks and sdk_opts else None,
        "btdm_controller_init": [
            # 1-7. Early errors: already init (-1), bad magic0/magic1 (log>2 & log==0), bad c44_b2/c44_b3, c52>256, c30>15, ext30==0, h4tl fail
            _bci_case(init_sem=0x1111),
            _bci_case(lvl=3, magic0=0),
            _bci_case(lvl=0, magic1=0),
            _bci_case(lvl=1, c44_b2=0),
            _bci_case(lvl=0, c44_b3=3),
            _bci_case(lvl=1, c52=257),
            _bci_case(lvl=1, c30=16),
            _bci_case(lvl=1, ext30=0),
            _bci_case(lvl=0, ext30=0),
            _bci_case(c23=0, h4tl_ret=1),
            # 8-12. env init failures: alloc116==0 (retail reads NULL in cleanup loop -> trap), lld/llm/buf/flash/hci fail
            dict(_bci_case(alloc116=0), noreturn=True),
            _bci_case(lld_i=0),
            _bci_case(llm_i=0),
            _bci_case(buf_i=0),
            _bci_case(priv9=1, fl_i=0),
            _bci_case(priv9=1, fl_i=1, hci_i=0),
            # 13-17. heap alloc failures (p0==0, p8==0, p16==0, p24==0 with hli=1, opts23==1 p36==0)
            _bci_case(alloc120=[0, a(F + 0x340), a(F + 0x340)]),
            _bci_case(alloc120=[a(F + 0x340), 0, a(F + 0x340)]),
            _bci_case(alloc120=[a(F + 0x340), a(F + 0x340), 0]),
            _bci_case(priv10=1, priv11=20, alloc120=[a(F + 0x340), a(F + 0x340), a(F + 0x340), 0]),
            _bci_case(priv10=1, opts23=1, alloc120=[a(F + 0x340), a(F + 0x340), a(F + 0x340), a(F + 0x340), 0]),
            # 18-22. sem/queue/task failures: sem1==0 (-5), q==0 (-6), sem2==0 (-7), sem3==0 (-8), task!=1 (-9)
            _bci_case(sem36=[0]),
            _bci_case(q76=0),
            _bci_case(sem36=[0x1111, 0]),
            _bci_case(sem36=[0x1111, 0x2222, 0]),
            _bci_case(task100=0),
            # 23-24. Full success paths: c48<=1 clamped to 2, c23=0 h4tl ok, hli=1 (extra<6144), ext24=1, ext35=1, opts23=1, log_lvl=3; plus opts23=2, hli=0, log_lvl=0
            _bci_case(c48=1, c23=0, h4tl_ret=0, priv9=1, priv10=1, priv11=2, ext24=1, ext35=1, opts23=1, lvl=3),
            _bci_case(c48=4, priv10=1, priv11=20, opts23=2, lvl=0),
        ] if g_rw_init_sem and g_rw_schd_queue and g_waking_sem and g_rw_task_hdl and btdm_env_p and osi_funcs and log_lvl and sdk_opts else None,
        "f_lld_adv_rep_ind_handler_hack": [
            # 1-2. Anonymous (adv_type==255) + flow_control_check rejects (dlen>0 & dlen==0)
            _ari_case(adv_type=255, fc_chk=1, dlen=8),
            _ari_case(adv_type=255, fc_chk=1, dlen=0),
            # 3-4. Bad primary_phy (rate25=1 -> phy=2 -> assert_err 1931), flow_control_update rejects
            _ari_case(rate25=1),
            _ari_case(fc_upd=1),
            # 5-8. RPA resolution + resolving list flags (0x8b: 1|2|8|0x80), resolved=1 & 0, r0=1 & 0, adv_type=1 r9=0x40
            _ari_case(props=4, r19=1, r0=0, r1=1, ral=0x0c60, rflags=0x8b, rpa_res=1, adv_type=1, r9=0x40, tgt_type=1, r15=0x40),
            _ari_case(props=4, r19=1, r0=0, r1=1, ral=0, rpa_res=1),
            _ari_case(props=4, r19=1, r0=1, r1=1, ral=0x0c60, rflags=0x8b, rpa_res=0, adv_type=1, r9=0x40, tgt_type=1, r15=0x00),
            _ari_case(props=0, ral=0x0c60, rflags=0x80, adv_type=1, r9=0x00),
            _ari_case(props=0, ral=0x0c60, rflags=0x00),
            # 9-11. Directed adv target_type==254: r1=0 tgt_type=1 r15=0x40 (act1<=1 -> release; act1=2 legacy directed event!) & r15=0xc0
            _ari_case(props=4, r1=0, tgt_type=1, r15=0x40, act1=1),
            _ari_case(props=4, r1=0, tgt_type=1, r15=0x40, act1=2, env215=1),
            _ari_case(props=4, r1=0, tgt_type=1, r15=0xc0, env215=1, dlen=10),
            # 12-19. Duplicate filtering (env212&1): previous=1 (not dup), previous=2 (dup -> release), primary_phy=3 (shift=4),
            #        mesh check (props&16, status=0 len>4 mesh=1 & 0, status=0 len<=4, status=1), dup=0 status=2 (remove with r18=1 & 0), dup=1 status=1
            _ari_case(env212=1 | (1 << 2)),
            _ari_case(env212=1 | (2 << 2)),
            _ari_case(rate25=2, env212=1 | (1 << 4)),
            _ari_case(env212=1, env215=2, cfg8=1, props=16),
            _ari_case(env212=1, env215=2, cfg8=1, props=0, status=0, dlen=8, mesh_chk=1),
            _ari_case(env212=1, env215=2, cfg8=1, props=0, status=0, dlen=8, mesh_chk=0, dup_chk=1, status_unused=None) if False else
            _ari_case(env212=1, env215=2, cfg8=1, props=0, status=0, dlen=8, mesh_chk=0, dup_chk=1),
            _ari_case(env212=1, env215=2, cfg8=1, props=0, status=0, dlen=4, r18=1, dup_chk=0),
            _ari_case(env212=1, env215=2, cfg8=1, props=0, status=1, dlen=8, r18=1, dup_chk=0),
            _ari_case(env212=1, env215=2, cfg8=0, props=0, status=2, dlen=8, r18=1, dup_chk=0),
            _ari_case(env212=1, env215=2, cfg8=0, props=0, status=2, dlen=8, r18=0, dup_chk=0),
            # 20-22. Extended adv multi-chunk (>229B -> 2 chunks!), status invalid (>=4 -> assert_param 2109), r18=1
            _ari_case(env215=2, dlen=240, status=0, r18=1),
            _ari_case(env215=2, dlen=10, status=4),
        ] if p_llm_env and adv_prop2type and rate2phy else None,
        "f_hci_le_set_ext_scan_rsp_data_cmd_handler": [
            # 1-5. ver==1, hdl not found (66), op>3, frag>1, len>251
            _esr_case(ver=1),
            _esr_case(hdl=9, match_hdl=1),
            _esr_case(op=4),
            _esr_case(frag=2),
            _esr_case(dlen=252),
            # 6-10. legacy props&16 (op!=3; len>31), non-legacy op!=3 && len==0, !scannable && len!=0
            _esr_case(props=0x12, op=1, dlen=8),
            _esr_case(props=0x12, op=3, dlen=32),
            _esr_case(props=0x02, op=1, dlen=0),
            _esr_case(props=0x00, op=3, dlen=8),
            # 11-14. state!=1: op!=3 (->12), scannable && len==0 && !legacy (->12), (props&18)==18 dlen=8 (valid)
            _esr_case(state=2, op=1, dlen=8, props=0x02),
            _esr_case(state=2, op=3, dlen=0, props=0x02),
            _esr_case(state=2, op=3, dlen=8, props=0x12),
            # 15-16. capacity exceeded: pend_buf!=0 (free) & pend_buf==0
            _esr_case(state=1, op=3, dlen=10, pend_len=250, cap=251, pend_buf=0x20),
            _esr_case(state=1, op=3, dlen=10, pend_len=250, cap=251, pend_buf=0),
            # 17-20. op=1/3 alloc: free existing pend_buf, alloc fail (->7), empty_complete (op=3 len=0 props=0x12), op=0 intermediate
            _esr_case(state=1, op=1, dlen=8, pend_buf=0x20, alloc_ret=0),
            _esr_case(state=1, op=1, dlen=8, pend_buf=0x20, alloc_ret=0x100),
            _esr_case(state=1, op=3, dlen=0, props=0x12, act_buf=0x30),
            _esr_case(state=1, op=0, dlen=8, pend_buf=0x100),
            # 21-24. op=2/3 complete: state==2 (update), state==1 (act_buf!=0 & ==0), coex hooks (fn NULL, phy<=2, phy>2 coded500=1 & 0)
            _esr_case(state=2, op=3, dlen=8, has_hooks=True, hook_fn=False),
            _esr_case(state=2, op=3, dlen=8, has_hooks=True, hook_fn=True, phy21=1, phy23=2),
            _esr_case(state=1, op=2, dlen=8, pend_buf=0x100, act_buf=0x30, has_hooks=True, hook_fn=True, phy21=3, phy23=3, coded500=1),
            _esr_case(state=1, op=2, dlen=8, pend_buf=0x100, act_buf=0, has_hooks=True, hook_fn=True, phy21=3, phy23=3, coded500=0),
        ] if p_llm_env and coex_hooks else None,
        "lld_init_end_ind_handler": [
            # 1-2. id >= opts13 (assert 685), state != 5 (assert 930)
            _iei_case(cid=3, opts13=3),
            _iei_case(state=0),
            # 3-5. request == NULL (cancel cmp), conn == 0 (with hooks, env215=2 & env215=1, evt_mask=1 & 0)
            _iei_case(has_req=False, evt_mask=0),
            _iei_case(conn=0, has_hooks=True, h0=True, env215=2, evt_mask=1),
            _iei_case(conn=0, has_hooks=True, h0=False, env215=1, evt_mask=0),
            _iei_case(conn=0, has_hooks=True, h0=True, env215=1, evt_mask=0),
            # 6-10. conn == 1: env34=0 (timer) & 1, phy_min<2 & >=2, phy_max<min & >=min, env216=1 & 0,
            #       opts21=1 (slots<old & >=old), opts21=2 (sd_ret=0 & 1), dev<=11 & flag&2 (wl_rem),
            #       hooks (h0/h1), evt_mask=1 (req1&2 / addr_type&2 both ways) & evt_mask=0 (addr_type&2 both ways)
            _iei_case(conn=1, env34=0, phy_min=1, phy_max=1, env216=1, opts21=1, dur_min=5000, dev_ret=0, dev_flag=2, has_hooks=True, h0=True, h1=True, evt_mask=1, req1=2, addr_type=3),
            _iei_case(conn=1, env34=1, phy_min=10, phy_max=20, env216=0, opts21=1, dur_min=100, dev_ret=0, dev_flag=0, has_hooks=True, h0=False, h1=False, evt_mask=1, req1=0, addr_type=0),
            _iei_case(conn=1, env34=1, phy_min=4, phy_max=2, env216=0, opts21=2, sd_ret=0, dev_ret=12, evt_mask=0, addr_type=2),
            _iei_case(conn=1, env34=1, phy_min=4, phy_max=6, env216=0, opts21=2, sd_ret=1, dev_ret=12, evt_mask=0, addr_type=1),
        ] if p_llm_env and coex_hooks and sdk_opts else None,
        "r_lld_adv_pkt_rx_connect_ind":
            _ci_cases(False) if p_lld_env and con_interval_min else None,
        "r_lld_adv_pkt_rx_connect_ind_hack":
            _ci_cases(True) if p_lld_env and con_interval_min else None,
        "r_lld_init_process_pkt_rx": [
            _ipr_case(table_null=True),
            _ipr_case(env_null=True),
            _ipr_case(ready=False, state=2),
            _ipr_case(ready=False, state=1, env_busy=0),
            _ipr_case(ready=False, state=1, env_busy=1),
            _ipr_case(ready=False, state=0),
            _ipr_case(status=1),
            _ipr_case(table_busy=1),
            _ipr_case(pdu=0, state=0),
            _ipr_case(pdu=0, state=1),
            _ipr_case(pdu=8, ext_enabled=0),
            _ipr_case(pdu=7, flags=0x40),
            _ipr_case(pdu=7, flags=0),
            _ipr_case(pdu=8),
            _ipr_case(pdu=6),
        ] if lld_init_env and p_lld_env else None,
        "r_lld_init_process_pkt_rx_adv_ind_or_direct_ind": [
            _iad_case(header=0x2202),
            _iad_case(clock_hi=0x1012),
            _iad_case(),
        ] if lld_init_env and p_lld_env else None,
        "r_lld_init_sched": [
            # Active initiation: preserve a higher old priority, then replace a
            # lower one. Exercise both PHY/duration encodings in exchange memory.
            _is_case(state=1, old_priority=9, phy=1, duration=100),
            _is_case(state=1, old_priority=1, phy=2, duration=0x4000),
            # Defensive invariants beyond the firmware domain: PHY values are
            # 1..3 and field76 is six bits. The assertion callback is modelled
            # as returning so the trailing stores remain observable, just as
            # for the other controller fixtures.
            _is_case(state=1, phy=4),
            _is_case(state=1, field76=0xc0),
            # A failed active insertion falls through to slice scheduling and
            # performs a second insertion.
            _is_case(state=1, remaining=10, arb=[1, 0]),
            # Existing slice, expired slice with fixed anchor, and expired slice
            # whose anchor is recomputed from the interval.
            _is_case(reference=100, remaining=2, slice_limit=4000),
            _is_case(now=100, reference=80, remaining=5, reset_remaining=6,
                     keep_priority=1, slice_start=0x2340, slice_limit=4000),
            _is_case(now=100, reference=80, remaining=5, reset_remaining=6,
                     slice_start=0xffffffff),
            # Remaining time is a 15-bit value; insertion must succeed.
            _is_case(now=100, reference=100, remaining=0x8001),
            _is_case(arb=1),
        ] if lld_init_env and rwip_priority and init_max_aux_dur and sdk_opts and sch_slice_params else None,
        "r_lld_scan_process_pkt_rx_ext_adv_ind": [
            # 0. Defensive: an AUX reception already pending (state 61 != 0).
            # The only in-archive caller dispatches here for state 0 alone;
            # retail returns before touching any state.
            _xa_case(active=1, flags=0x1900),
            # 1. Empty extended header (legacy-style EXT_ADV_IND, mode 0).
            _xa_case(flags=0, s111=0x21),
            # 2. Non-connectable non-scannable primary with AdvA, ADI and an
            # AuxPtr to 2M; the AUX scan is scheduled (kind 1). TxAdd set.
            _xa_case(flags=0x1900, header=0x0047, aux_phy=1, calc_ret=1),
            # 3. Same PDU, the AUX window cannot be computed: state 110 = 255.
            _xa_case(flags=0x1900, header=0x0087, aux_phy=2, calc_ret=0),
            # 4. AuxPtr with a reserved PHY (3) from the peer: rejected.
            _xa_case(flags=0x1800, aux_phy=3, rx=5),
            # 5. Reserved PHY 7 (all three bits of the field set).
            _xa_case(flags=0x1000, aux_phy=7, rx=0, scan=0),
            # 6. Descriptor status bit 9: AuxPtr is kept, AUX kind 2.
            _xa_case(flags=0x1900, rx_status=0x0211, aux_phy=0),
            # 7. Connectable (mode 1) with AdvA, TargetA, TxPower, s59 = 0:
            # both addresses dropped, TX power read.
            _xa_case(mode=1, flags=0x4300, header=0x00c7, tx_power=0x08),
            # 8. Scannable (mode 2), s59 != 0, AdvA + ADI + AuxPtr + TxPower.
            _xa_case(mode=2, s59=1, flags=0x5900, aux_phy=0, scan=2, rx=7),
            # 9. Mode 0, s59 != 0 with AuxPtr: AdvA and TargetA dropped, TxPower
            # not read (scanner follows the AUX).
            _xa_case(s59=1, flags=0x5b00, aux_phy=1),
            # 10. Mode 0, s59 != 0, no AuxPtr: AdvA copied, TargetA recorded with
            # RxAdd, CTEInfo and SyncInfo skipped, TxPower read. The 255 left
            # in state 111 is cleared by the 44-byte memset of 88..131 before
            # the no-AuxPtr test reads it (retail +0x50, +0x296), so 110 = 0.
            _xa_case(s59=2, flags=0x6700, header=0x00c7, s111=255, tx_power=0x7f),
            # 11. Mode 0, s59 = 0, AdvA + TargetA, no AuxPtr, no TxPower.
            _xa_case(flags=0x0300, header=0x0007, s111=4),
            # 12. Mode 0, s59 = 0, TargetA only + TxPower, with AuxPtr (s59=0
            # still reads TX power).
            _xa_case(flags=0x5200, header=0x0087, aux_phy=2, tx_power=0xe2),
            # 13. Mode 1 with AuxPtr and TxPower, s59 != 0: TX power skipped.
            _xa_case(mode=1, s59=1, flags=0x4800 | 0x1000, aux_phy=0),
        ] if lld_scan_env else None,
        "r_lld_scan_sched": [
            # Not in the active scan state: tail call to the scheduler retry.
            _ss_case(state=0),
            # Successful insertion, 1M, raised priority, short window, a
            # filter index and continuous mode with truncation enabled. The
            # window sits one below a 625 us slot boundary of window + 624 +
            # aux; env+54 is odd and the priority flags are even; the
            # exchange record is 2, so env+56 differs from env+57.
            _ss_case(slot=2, priority=2, phy=0, window=0x2131, env54=1499,
                     b111=3, mode=3, b57=1, pflags=0x0a),
            # 1M window exactly on the slot boundary.
            _ss_case(window=0x2132, mode=1),
            # Coded S8, priority kept, long window, no filter, continuous
            # mode without truncation, index 0 and a clock near rollover.
            _ss_case(index=0, slot=2, priority=9, phy=2, window=0x5070,
                     b111=255, mode=3, b57=0, clock=0x0ffffff0, fine=624),
            # 2M and S2 successes in the other modes.
            _ss_case(phy=1, window=0x3fff, mode=1, env54=1650),
            _ss_case(phy=3, window=0x4000, mode=2, env54=0, field84=63),
            # Long coded window just past a slot boundary of window + 624.
            _ss_case(phy=2, window=0x5303, mode=2),
            # Long 2M window with an even slot count, so bit 0 of the
            # long-window field comes only from the quotient.
            _ss_case(phy=1, window=0x6000, mode=1),
            # Insertion rejected: non-continuous mode falls back to the retry.
            _ss_case(arb=1, mode=1),
            # Rejected continuous scan: truncation report and state reset.
            _ss_case(arb=1, mode=3),
            # Defensive invariants beyond the firmware domain. The rate is a
            # two-bit field, env+54 never exceeds 1650 and env+84 is a
            # six-bit channel field; a rejected continuous scan requires the
            # truncation option. Retail asserts at lines 447, 1728, 1589 and
            # 2432; each case stops at that assertion.
            _ss_case(phy=4),
            _ss_case(env54=1651),
            _ss_case(field84=64),
            _ss_case(arb=1, mode=3, opts24=0),
        ] if lld_scan_env and rwip_priority and scan_max_aux_dur and sdk_opts else None,
        "r_lld_con_tx_prog_new_packet_hack": [
            # 0. Both descriptors of the ring already programmed: nothing to do.
            _ctp_case(programmed=2, control=(0x210, 12)),
            # 1. No pending LLCP PDU and no data buffer.
            _ctp_case(),
            # 2. LLCP PDU (LL_FEATURE_RSP, not an instant opcode) with MIC
            #    expansion (flags 0x40: length + 4); other descriptor still
            #    owned by software, so its MD bit is set.
            _ctp_case(opcode=5, control=(0x210, 12), flags=0x0040),
            # 3. opcode 2 (LL_TERMINATE_IND) deferred behind ready data when
            #    sdk option 66 is set: the data buffer goes first (head buffer
            #    fully sent, advance to the next), then the PDU fills slot 1,
            #    the ring start, and is recorded in lld_con_cntl_pkt_info.
            _ctp_case(opcode=2, control=(0x220, 2), flags=0x0010, opts66=1,
                      data=((0x400, 0x1000 | 20, 1), (0x440, 0x2000 | 30, None)),
                      start=1, other_status=0x8000),
            # 4. opcode 2 without ready data; the slot is not the ring start.
            _ctp_case(opcode=2, control=(0x220, 2), start=1, opts66=1),
            # 5. opcode 2 with ready data but option 66 clear: PDU first.
            _ctp_case(opcode=2, control=(0x220, 2), flags=0x0010,
                      data=((0x400, 0x1000 | 20, None),), remaining=20),
            # 6. LL_CONNECTION_UPDATE_IND (opcode 0): instant at payload + 10
            #    matches env+68 and lies in the future window: rewritten.
            _ctp_case(opcode=0, control=(0x300, 12),
                      em={0x300: b"\x00", 0x30a: pack("<H", 0x0102)}),
            # 7. LL_CHANNEL_MAP_IND (opcode 1): instant at payload + 6 matches
            #    but the recomputed instant is not ahead of it (window 0x8000).
            _ctp_case(opcode=1, control=(0x320, 8), expected=0x8130,
                      em={0x320: b"\x01", 0x326: pack("<H", 0x8130)}),
            # 8. LL_PHY_UPDATE_IND (opcode 24): instant at payload + 3 differs;
            #    log level 1 prints the diagnostic, then clears the LLCP info.
            _ctp_case(opcode=24, control=(0x340, 5), log_level=1,
                      em={0x340: b"\x18", 0x343: pack("<H", 0x0777)}),
            # 9. opcode 0, instant matches but the PDU opcode byte does not.
            _ctp_case(opcode=0, control=(0x360, 12),
                      em={0x360: b"\x07", 0x36a: pack("<H", 0x0102)}),
            # 10. Data only: head buffer fully sent, advance to a 40-byte
            #     LLID-1 fragment: 27 bytes now (MD=1 since 13 remain), then
            #     13 bytes with MD from flags bit 0 (no further buffer).
            _ctp_case(opcode=3, flags=0x0011, limit=27,
                      data=((0x400, 0x2000 | 8, 1), (0x480, 0x1000 | 40, None))),
            # 11. Data only, 5 bytes left of an LLID-2 buffer, MD disabled
            #     (flags 0x2000): no MD on either descriptor.
            _ctp_case(opcode=3, flags=0x2010, remaining=5, limit=27,
                      data=((0x4c0, 0x2000 | 8, None),)),
            # 12. Data buffer present but nothing left and no successor.
            _ctp_case(opcode=3, flags=0x0010, data=((0x400, 0x2000 | 8, None),)),
            # 13. Remaining data but data flow disabled (flags bit 4 clear).
            _ctp_case(opcode=3, flags=0x0001, remaining=9,
                      data=((0x400, 0x2000 | 9, None),)),
            # 14. Data flow enabled without a buffer.
            _ctp_case(opcode=3, flags=0x0010, remaining=9),
            # 15. Link 3, producer 1 programs descriptor 28 with one
            #     descriptor already programmed.
            _ctp_case(link=3, opcode=5, control=(0x230, 9), producer=1, programmed=1,
                      x2_ret=0x77),
            # 16. LLCP PDU while data flow is enabled without a data buffer.
            _ctp_case(opcode=5, control=(0x210, 12), flags=0x0010),
            # 17-19. Instant window boundaries. updated = env124 + env126 + 9
            #     + env114 = 0x12f; the PDU is rewritten when
            #     (updated + 1 - instant) mod 2^16 <= 0x7ffe.
            #     17: opcode 1 on link 2, difference 0x7ffe (rewritten).
            _ctp_case(link=2, opcode=1, control=(0x320, 8), expected=0x8132,
                      em={0x320: b"\x01", 0x326: pack("<H", 0x8132)}),
            #     18: opcode 24, difference 0x7fff (kept).
            _ctp_case(opcode=24, control=(0x340, 5), expected=0x8131,
                      em={0x340: b"\x18", 0x343: pack("<H", 0x8131)}),
            #     19: opcode 0, difference 0 (instant already one ahead).
            _ctp_case(opcode=0, control=(0x300, 12), expected=0x0130,
                      em={0x300: b"\x00", 0x30a: pack("<H", 0x0130)}),
            # 20. Data only with odd buffer lengths, producer 1 while nothing
            #     is programmed yet: 27 of a 41-byte LLID-1 fragment, then 14.
            _ctp_case(opcode=3, flags=0x0010, limit=27, producer=1,
                      data=((0x400, 0x2000 | 9, 1), (0x480, 0x1000 | 41, None))),
        ] if lld_con_env and sdk_opts and log_lvl else None,
        "r_lld_init_process_pkt_tx": [
            _ipt_case(active=0),
            _ipt_case(tx_status=0),
            _ipt_case(end_type=1),
            _ipt_case(rx_offset=0),
            _ipt_case(rx_offset=0x0c60, env50=0, rx_flags=0),
            _ipt_case(rx_offset=0x0c60, env50=2, rx_flags=8),
            _ipt_case(rx_offset=0x0c60, env50=2, rx_flags=0x88,
                      first=3, second=3),
        ] if lld_init_env and rate2phy else None,
        "r_lld_init_process_pkt_tx_cal_con_timestamp": [
            _itc_case(option=1, env89=0),
            _itc_case(option=1, env89=1, rate=2),
            _itc_case(option=0, base=100, period=10, offset=2, delay=1),
            _itc_case(option=0, base=100, period=10, offset=2, delay=20),
            # Defensive invariant beyond the firmware domain. Retail asserts
            # at lld_init.c:148, then RV32 REMU defines divisor-zero as the
            # dividend; the assertion callback is modelled as returning.
            _itc_case(option=0, period=0),
        ] if lld_init_env and rate2phy and sdk_opts else None,
        "r_lld_scan_try_sched_hack": [
            # 0-3. Window left in the current slice: plain 1M passive scan;
            # coded active scan keeping its priority, random address, filter
            # policy, sync scan active, channel 10 with the RF bypass bit set,
            # a remaining window above the 14-bit field and the duration cap;
            # channel 11 without the bypass bit, sync scan idle; no sync env.
            _tsh_case(),
            _tsh_case(index=1, keep=1, mode=3, env20=2, filter=1, filter_id=3,
                      sync=1, channel=10, rf_reg=8, window=0x5000, limit=0x9000),
            _tsh_case(mode=2, env20=2, filter=0, channel=11, rf_reg=1, sync=0,
                      cs=3, window=3),
            _tsh_case(mode=0, env20=1, filter=1, channel=31, cs=0, elapsed2=1),
            # 4-6. Coexistence phase end pending: ahead of now (delay added),
            # behind now by one half-slot and by several (both clamp to 0).
            _tsh_case(anchor=1, phase=(0x0100000 + 100, 0x0100000 + 200)),
            _tsh_case(anchor=1, phase=(0x0100000 - 4, 0x0100000 - 1)),
            _tsh_case(anchor=1, phase=(0x0100000 - 4, 0x0100000 - 10)),
            # 7-11. Slice consumed: forced restart point; recomputed start with
            # no phase delay (elapsed >= window); with a phase delay where the
            # elapsed time alone is still within the window, and where it is not;
            # a forced start with a one-slot window (clamped to two).
            _tsh_case(window=8, forced=0x0f234560),
            _tsh_case(window=8, interval=100, cfg_window=40, keep=1),
            _tsh_case(window=30, anchor=1, phase=(0x0100000 + 60, 0x0100000 + 80),
                      stop_num=3, remainder=7),
            _tsh_case(window=6, anchor=1, phase=(0x0100000 + 60, 0x0100000 + 80),
                      stop_num=1, remainder=11, cfg_window=20),
            _tsh_case(window=8, forced=0x0f234560, cfg_window=1),
            # 12-14. Scan end clock: reached (ends the scan), not reached, and
            # a clock wrapping past the 28-bit boundary that is reached.
            _tsh_case(end_clock=0x0100000 - 2),
            _tsh_case(end_clock=0x0200000),
            _tsh_case(now=0x0ffffff0, end_clock=0x0fffff00),
            # 15-17. End-clock limits: the last valid clock value, and an end
            # exactly at and one past the half-range ahead of the next clock.
            _tsh_case(end_clock=0x0fffffff),
            _tsh_case(end_clock=(0x0100000 - 0x07fffffe) & 0x0fffffff),
            _tsh_case(end_clock=(0x0100000 - 0x07ffffff) & 0x0fffffff),
            # 18-22. A phase delay that leaves window in the slice, with an odd
            # clock; a phase end exactly at and one past the half-range
            # ahead; a slice consumed exactly; a remaining window at the first
            # value above the 14-bit control-structure field.
            _tsh_case(now=0x0100001, window=500, anchor=1,
                      phase=(0x0100001 + 100, 0x0100001 + 200)),
            _tsh_case(window=500, anchor=1,
                      phase=(0x0100000 + 0x08000000, 0x0100000 + 40)),
            _tsh_case(window=500, anchor=1,
                      phase=(0x0100000 + 0x08000001, 0x0100000 + 40)),
            _tsh_case(elapsed2=19, window=10),
            _tsh_case(window=0x4000 + 10, limit=0xffff),
            # 23-24. A forced two-slot window (no clamp needed); a priority
            # increment with bit 0 set.
            _tsh_case(window=8, forced=0x0f234560, cfg_window=2),
            _tsh_case(prio_step=0x37),
            # 25-28. Defensive invariants beyond the firmware domain: a mode
            # above the two-bit field (assert 399), a filter policy above one
            # bit (assert 750), a channel above five bits (assert 166) and a
            # scheduler insertion failure (log, then assert 1029). Retail and C
            # stop at the assertion.
            _tsh_case(mode=4),
            _tsh_case(filter=2),
            _tsh_case(channel=32),
            _tsh_case(arb=1),
        ] if lld_scan_env and lld_scan_sync_env and sch_slice_params and rwip_priority and scan_anchor else None,
        "r_lld_scan_frm_eof_isr": [
            # Defensive invariants: the ISR runs only for an allocated scan
            # activity. Retail tail-calls r_assert_param at line 0x9f7.
            _sfe_case(env_null=True),
            _sfe_case(scan_null=True),
            # Event already stopping (state 2): drain the RX descriptors of the
            # activity's slot, then end the scan.
            _sfe_case(state=2, slot=3, rx=(0x51, 0x52, 0)),
            _sfe_case(state=2, index=2),
            # RX truncation flag (EM bit 10) during an AUX chain: assertion
            # enabled (opts_ext[24] == 0, line 0x9cb) and bypassed.
            _sfe_case(trunc=1, phase=3, opts24=0),
            _sfe_case(trunc=1, phase=3, status=2, s67=1, slot=5),
            _sfe_case(trunc=1, phase=1, status=2),
            # Truncation must reset the RX status itself: a stale status 1
            # with a pending continuation would otherwise survive.
            _sfe_case(trunc=1, phase=1, status=1, s67=1),
            # After packet processing: aborted chain (status 2) in phase 3,
            # assertion enabled (line 0x9e0) and bypassed.
            _sfe_case(status=2, phase=3, opts24=0),
            _sfe_case(status=2, phase=3, index=0, slot=0),
            # Status 1 ends the chain only without a pending continuation.
            _sfe_case(status=1, s67=0, phase=1),
            _sfe_case(status=1, s67=1, phase=2),
            _sfe_case(status=0, s67=0, phase=2),
            _sfe_case(status=1, s67=1, phase=1),
            _sfe_case(status=0, phase=0, index=3),
        ] if lld_scan_env else None,
        "r_lld_scan_sync_accept": [
            # Periodic advertiser list filter (sync mode 1).
            # 0-1. activity not synchronising; RX status lacks the list match.
            _ssa_case(mode=1, sync_flag=0),
            _ssa_case(mode=1, scan_index=1, status=0),
            # 2. Defensive invariant beyond the firmware domain: the list
            # pointer register holds an EM offset below 0x10000; retail
            # asserts (lld_scan.o +0x8c..+0xa2) when the upper half is set.
            _ssa_case(mode=1, list_ptr=0x00010c18),
            # 3. Walk down from entry 3: entry 2 invalid, entry 1 valid and
            # matching; SID 4 is set in entry 1's mask.
            _ssa_case(mode=1, atype=1, sid=4, pal=((1, 0x8001),),
                      masks=[0x0001, 0x0010] + [0] * 10),
            # 4. Same match, SID bit clear in the mask.
            _ssa_case(mode=1, sid=5, pal=((1, 0x8001),),
                      masks=[0xffff, 0x0010] + [0xffff] * 10),
            # 5. Last match was entry 0: wrap to entry 11, valid but the
            # address bit is clear.
            _ssa_case(mode=1, list_ptr=0xc00, pal=((11, 0x8000),)),
            # 6. No valid entry: the walk returns to its start (entry 5).
            _ssa_case(mode=1, list_ptr=0xc28),
            # 7. Match on entry 11 after wrapping, SID 15.
            _ssa_case(mode=1, list_ptr=0xc00, sid=15, pal=((11, 0x8001),),
                      masks=[0] * 11 + [0x8000]),
            # 8. Entry 1 matches with a stale previous address in the sync
            # entry, so all six copied bytes are visible.
            _ssa_case(mode=1, atype=1, sid=4, pal=((1, 0x8001),),
                      sync_addr=bytes.fromhex("0f0e0d0c0b0a"),
                      masks=[0x0001, 0x0010] + [0] * 10),
            # 9. Entry 2 is invalid but still carries its address-match bit;
            # only the valid bit selects an entry, so the walk continues to 1.
            _ssa_case(mode=1, atype=1, sid=4, pal=((2, 0x0001), (1, 0x8001)),
                      masks=[0x0001, 0x0010] + [0] * 10),
            # Direct address filter (sync mode 0), privacy off.
            _ssa_case(atype=1, sync_type=0),
            _ssa_case(atype=0, sync_type=0,
                      sync_addr=bytes.fromhex("a1b2c3d4e5c7")),
            _ssa_case(atype=1, sync_type=1, sid=3, sync_sid=3),
            _ssa_case(atype=0, sync_type=0, sid=7, sync_sid=3),
            # Privacy on: no resolving-list entry falls back to the direct
            # comparison.
            _ssa_case(privacy=1, rl_ptr=0, scan_index=1),
            # Resolved identity (entry 2 at EM 0xc60 + 104): type mismatch,
            # identity mismatch, SID mismatch, and the full match that stores
            # the received RPA with type 1.
            _ssa_case(privacy=1, rl_ptr=0xcc8, rl_type=1, sync_type=0,
                      sync_addr=IDENT),
            _ssa_case(privacy=1, rl_ptr=0xcc8, rl_type=0, sync_type=0,
                      sync_addr=bytes.fromhex("112233445567")),
            _ssa_case(privacy=1, rl_ptr=0xcc8, rl_type=1, sync_type=1, sid=9,
                      sync_sid=3, sync_addr=IDENT),
            _ssa_case(privacy=1, rl_ptr=0xcc8, rl_type=1, sync_type=1, sid=3,
                      sync_sid=3, sync_addr=IDENT, atype=0),
            # Resolving-list entry 1 (EM 0xc94).
            _ssa_case(privacy=1, rl_ptr=0xc94, rl_type=1, sync_type=1,
                      sync_addr=bytes([0x91] * 6), sid=3),
        ] if lld_scan_env and lld_scan_sync_env and p_lld_env else None,
    }
    # r_lld_con_evt_time_update(link_id): lld_con.o. lld_con_env[link] points at
    # the connection environment: +16/+92 event duration (half-us), +100
    # interval (half-slots), +116 peer max-latency slot cap, +118/+120 stored
    # min/max event slots, +122 peer SCA drift, +132 flags (bit 0 slave role),
    # +136/+138 max TX/RX time in us (coded rates force >= 2704), +142 activity
    # index, +147/+148 RX/TX rate (0 1M, 1 2M, 2 S8, 3 S2). g_max_evt_env +0 mode,
    # +1 override slots; fixed_tx_time[rate] u16; rwip_prog_delay u8;
    # sdk_cfg_priv_opts +50 margin u16, +59 max-eff-time hook flag; p_lld_env
    # +212 local drift. r_sdk_config_get_opts returns a config whose +21
    # selects the plan mode; r_llm_plan_elt_get(link) returns a plan element
    # (+12 min slots, +16 max slots) or NULL. Exchange memory records are 90
    # bytes per link at r_emi_get_mem_addr_by_offset(0x400) (+0x142 li s3,90).
    g_max_evt = sym("g_max_evt_env")
    fixed_tx = sym("fixed_tx_time")
    def _cet_case(link=1, tx_rate=0, rx_rate=0, tx_time=328, rx_time=328,
                  hook=0, mode=0, override=0, interval=80, delay=3,
                  slave=0, peer_sca=50, local_sca=20, cap=0, margin=0x2c,
                  plan=0, limits=None, ev_min=2, ev_max=6, activity=3,
                  duration92=0x13579, fixed=(80, 44, 376, 376)):
        con = bytearray((0x5a ^ i) & 0xff for i in range(0x100))
        con[16:20] = u32(0x0eadbeef)
        con[92:96] = u32(duration92)
        con[100:104] = u32(interval)
        con[116:118] = pack("<H", cap)
        con[118:120] = pack("<H", ev_min)
        con[120:122] = pack("<H", ev_max)
        con[122:124] = pack("<H", peer_sca)
        flags = (0xa5f0 | slave) & ~(0 if slave else 1)
        con[132:134] = pack("<H", flags)
        con[136:138] = pack("<H", tx_time)
        con[138:140] = pack("<H", rx_time)
        con[142] = activity
        con[147], con[148] = rx_rate, tx_rate
        env = bytearray((0x33 + i) & 0xff for i in range(0x100))
        env[212:214] = pack("<H", local_sca)
        cfg = bytearray(b"\x77" * 0x40)
        cfg[21] = plan
        em = bytearray((0xc3 + 7 * i) & 0xff for i in range(0x200))
        mem = {F: bytes(con), F + 0x200: bytes(env), F + 0x300: bytes(cfg),
               F + 0x400: bytes(em)}
        if limits is not None:
            mem[F + 0x340] = b"\x99" * 12 + u32(*limits)
        table = [a(F + 0x100 + 4 * i) for i in range(6)]
        table[link] = a(F)
        return dict(
            args=(link,), mem=mem,
            abs={lld_con_env: u32(*table), p_lld_env: u32(a(F + 0x200)),
                 g_max_evt: bytes([mode, override]),
                 fixed_tx: pack("<4H", *fixed), prog_delay: bytes([delay]),
                 sdk_opts + 50: pack("<H", margin), sdk_opts + 59: bytes([hook])},
            ret_by_cb={"r_sdk_config_get_opts": a(F + 0x300),
                       "r_llm_plan_elt_get": a(F + 0x340) if limits is not None else 0,
                       "r_emi_get_mem_addr_by_offset": a(F + 0x400),
                       "r_sch_slice_per_add": 0x1234})
    fx["r_lld_con_evt_time_update"] = [
        # Plan mode 0 (exchange record gets the budget twice). Legacy 1M with
        # the default 27-byte times; reserve from fixed_tx_time[0].
        _cet_case(),
        # Coded TX (S8) raises a short TX time to 2704; coded RX (S2) keeps a
        # longer one; the max-eff-time hook runs; 2M/1M fixed times.
        _cet_case(tx_rate=2, rx_rate=3, tx_time=1000, rx_time=17040,
                  hook=1, interval=1600, link=0),
        _cet_case(tx_rate=3, rx_rate=2, tx_time=2704, rx_time=2000,
                  interval=1600, link=4),
        _cet_case(tx_rate=1, rx_rate=1, tx_time=1064, rx_time=2120, interval=400),
        # Event mode 1 and 2: reserve from the summed times; mode 2 override
        # used (nonzero, below the budget), zero, and at/above the budget.
        _cet_case(mode=1, tx_time=2120, rx_time=2120, interval=400),
        _cet_case(mode=2, override=5, tx_time=2120, rx_time=2120, interval=400),
        _cet_case(mode=2, override=0, interval=400),
        _cet_case(mode=2, override=197, interval=400),
        _cet_case(mode=2, override=196, interval=400),
        # Reserve at and above the budget: nothing deducted.
        _cet_case(interval=8, tx_time=2120, rx_time=2120),
        _cet_case(mode=1, interval=6, delay=0),
        # Slave role: drift window deduction, cap absent, below and above.
        _cet_case(slave=1, interval=1600, peer_sca=500, local_sca=20),
        _cet_case(slave=1, interval=1600, cap=40),
        _cet_case(slave=1, interval=1600, cap=0x7fff, peer_sca=0, local_sca=0),
        # Plan mode 1. The stored +92 duration is rewritten from the times at
        # +0x150 before it is clamped, so slots follow the event times. No
        # plan element: short event inside the budget; long coded event; a
        # budget below the event (budget-derived duration wins).
        _cet_case(plan=1, interval=400),
        _cet_case(plan=1, interval=400, tx_rate=2, rx_rate=2,
                  tx_time=17040, rx_time=17040),
        _cet_case(plan=1, interval=40, tx_rate=2, rx_rate=2,
                  tx_time=17040, rx_time=17040),
        # Plan element: max below the slots (raised to the slots) and min
        # below them; max and min both above them; max between.
        _cet_case(plan=1, interval=400, tx_rate=2, rx_rate=2, tx_time=17040,
                  rx_time=17040, limits=(4, 30)),
        _cet_case(plan=1, interval=400, tx_rate=2, rx_rate=2, tx_time=17040,
                  rx_time=17040, limits=(60, 300)),
        _cet_case(plan=1, interval=400, tx_rate=2, rx_rate=2, tx_time=17040,
                  rx_time=17040, limits=(20, 70)),
        _cet_case(plan=1, interval=400, limits=(1, 3)),
        # Short interval: the budget (17 slots) is below the plan minimum, so
        # the budget-derived slot count is chosen.
        _cet_case(plan=1, interval=40, tx_rate=2, rx_rate=2, tx_time=17040,
                  rx_time=17040, limits=(20, 70)),
        # Plan mode 2: stored min/max event slots against the interval bound
        # and the reserve, each way.
        _cet_case(plan=2, interval=400, ev_min=2, ev_max=6),
        _cet_case(plan=2, interval=400, ev_min=2, ev_max=0x7fff,
                  tx_rate=2, rx_rate=2, tx_time=17040, rx_time=17040),
        _cet_case(plan=2, interval=40, ev_min=30, ev_max=0x7fff,
                  tx_time=2120, rx_time=2120),
        # Rounding boundaries. Coded floors on one direction only (TX coded,
        # RX 1M and the reverse) with times below 2704 on S2.
        _cet_case(tx_rate=3, rx_rate=0, tx_time=1000, rx_time=2000, interval=400),
        _cet_case(tx_rate=0, rx_rate=3, tx_time=1000, rx_time=1000, interval=400),
        # Mode 0 reserve: fixed + max + 149 = 938 (2x = 1876, three slots
        # -> two reserved) and 937 (1874 -> one), with TX and RX rates
        # distinct so the fixed_tx_time index is the TX rate's; then the same
        # boundary through fixed_tx_time[1] (2M TX).
        _cet_case(tx_rate=0, rx_rate=1, tx_time=709, rx_time=328, interval=400),
        _cet_case(tx_rate=0, rx_rate=1, tx_time=708, rx_time=328, interval=400),
        _cet_case(tx_rate=1, rx_rate=0, tx_time=745, rx_time=328, interval=400),
        _cet_case(tx_rate=1, rx_rate=0, tx_time=744, rx_time=328, interval=400),
        # Mode 1 reserve: total + 774 = 1875 and 1874.
        _cet_case(mode=1, tx_time=328, rx_time=623, interval=400),
        _cet_case(mode=1, tx_time=328, rx_time=622, interval=400),
        # Drift window on a 2 s interval (3200 half-slots): combined drift
        # 929 and 617 put the window at the 625 us boundaries; master role
        # with the same drift (flag bit 0 clear, neighbouring bits set).
        _cet_case(slave=1, interval=3200, peer_sca=500, local_sca=429),
        _cet_case(slave=1, interval=3200, peer_sca=500, local_sca=117),
        _cet_case(slave=0, interval=3200, peer_sca=500, local_sca=429),
        # Plan mode 1: event duration/2 = 33749 us, one below 54 slots.
        _cet_case(plan=1, interval=400, tx_rate=2, rx_rate=2, tx_time=17040,
                  rx_time=16537),
        # Plan mode 2 with an even interval bound (delay 2).
        _cet_case(plan=2, interval=40, delay=2, ev_min=1, ev_max=0x7fff),
    ] if lld_con_env and p_lld_env and g_max_evt and fixed_tx and prog_delay and sdk_opts else None
    # lld_adv_end_ind_handler_hack(msgid, ind, dest, src): llm_adv.o.
    # ind (lld_adv_end_ind): +0 activity, +1 status, +2..+8 connection
    # parameters, +9 local RPA, +15 peer RPA, +21 peer address, +27,
    # +28..+51 timing words, +52, +53 connected, +54 PHY, +55 peer address
    # type, +56 completed events. p_llm_env: +8 activity table (68-byte
    # entries: +0 advertising parameters, +4..+9, +40/+42/+50/+52, +62
    # connection activity, +64 state, +65 address type), +45 + 10 * i device
    # list flags, +156 llc start block, +198, +214 pending stop count, +215
    # stop mode, +216 connection-move option. Advertising parameters: +0
    # handle, +2 properties, +7..+25 copied into the 40-byte restart block
    # at sp+24 (retail memset li a2,40 at +0x108). Event buffers are separate
    # 0x30-byte regions returned in r_ke_msg_alloc call order (sizes 32, 20,
    # 6 and 8 at +0x6ae, +0x87a, +0x774 and +0x30e).
    def _aei_case(adv=1, conn=2, state=0, conn_state=0, status=0, connected=1,
                  props=0x0013, env214=1, env215=0, env216=0, peer_type=0,
                  dev_conn=0, start_ret=0, free_ret=0, free_id=0,
                  opts21=0, dur=(6000, 2000), sd=(1, 0x1234, 0x0567),
                  priv68=0, dev_idx=12, dev_flag=0, evt_mask=1,
                  hooks="both", adv11=0x03, adv_ptr=True):
        ind = bytearray((0x30 + i) & 0xff for i in range(64))
        ind[0], ind[1] = adv, status
        ind[2:9] = bytes([0x18, 0x00, 0x03, 0x00, 0xf4, 0x01, 0x05])
        ind[9:15] = bytes.fromhex("c1c2c3c4c5c6")
        ind[15:21] = bytes.fromhex("d1d2d3d4d5d6")
        ind[21:27] = bytes.fromhex("a1a2a3a4a5a6")
        ind[28:52] = pack("<IIIIII", 0x0a0b0c0d, 0x00180027, 0x01f50005,
                          0x55667788, 0x00350004, 0x99aabbcc)
        ind[53], ind[55] = connected, peer_type
        ind[54], ind[56], ind[52], ind[27] = 2, 7, 0x3c, 0x4d
        env = bytearray((0x80 + i) & 0xff for i in range(256))
        env[8:12] = u32(a(F + 0x140))
        for i in range(12):
            env[45 + 10 * i] = 0
        if dev_idx <= 11:
            env[45 + 10 * dev_idx] = dev_flag
        env[198], env[214], env[215], env[216] = 0x5b, env214, env215, env216
        table = bytearray()
        for i in range(3):
            e = bytearray((0x10 * i + 0x41 + j) & 0xff for j in range(68))
            e[0:4] = u32(a(F + 0x240) if adv_ptr else 0)
            e[62], e[64] = 0x77, 0
            table += e
        table[68 * adv + 62] = conn
        table[68 * adv + 64] = state
        if conn < 3:
            table[68 * conn + 64] = conn_state
        params = bytearray((0xe0 + i) & 0xff for i in range(32))
        params[0] = 0x2a
        params[2:4] = pack("<H", props)
        params[11] = adv11
        hk = bytearray(8)
        if hooks in ("both", "state"):
            hk[0:4] = u32(STUB[0])
        if hooks in ("both", "params"):
            hk[4:8] = u32(STUB[1])
        opts = bytearray(32)
        opts[21] = opts21
        priv = bytearray(72)
        priv[68] = priv68
        mem = {F: bytes(ind), F + 0x40: bytes(env), F + 0x140: bytes(table),
               F + 0x240: bytes(params), F + 0x260: bytes(hk),
               F + 0x270: bytes(opts)}
        for k in range(4):
            mem[F + 0x2a0 + 0x30 * k] = bytes([0xee]) * 0x30
        ab = {p_llm_env: u32(a(F + 0x40)),
              coex_hooks: u32(a(F + 0x260) if hooks else 0),
              sdk_opts: bytes(priv)}
        rcb = {"r_llm_is_dev_connected": dev_conn,
               "r_lld_adv_start_eco": start_ret,
               "r_llm_activity_free_get": free_ret,
               "r_sdk_config_get_opts": a(F + 0x270),
               "r_lld_con_evt_duration_min_get": list(dur),
               "r_lld_con_evt_sd_evt_time_get": sd[0],
               "r_llm_dev_list_search": dev_idx,
               "r_llm_le_evt_mask_check": evt_mask,
               "r_ke_msg_alloc": [a(F + 0x2a0 + 0x30 * k) for k in range(4)]}
        writes = {"r_llm_activity_free_get": [((0, bytes([free_id])),)],
                  "r_lld_con_evt_sd_evt_time_get":
                      [((1, pack("<H", sd[1])), (2, pack("<H", sd[2])))]}
        return dict(args=(0x0c03, a(F), 0x0c00, 0x0c01), mem=mem, abs=ab,
                    ret_by_cb=rcb, cb_writes=writes,
                    cb_effects={"memcpy": "copy", "memset": "fill"})
    fx["lld_adv_end_ind_handler_hack"] = [
        # 0-3. Stopping (state 3): host stop in mode 1; mode 0 with two and
        # with one stop pending (the last sends 0x2039); mode 2 then reports
        # the termination with the 8-byte event.
        _aei_case(state=3, env215=1, status=0x3c),
        _aei_case(state=3, env214=2, props=0x0010),
        _aei_case(state=3, env214=1, evt_mask=0),
        _aei_case(state=3, env214=1, env215=2, status=0x3f, props=0x0012),
        # 4. Defensive invariant beyond the firmware domain: a stop with no
        # stop pending reaches retail's assertion at line 0xadd.
        _aei_case(state=3, env214=0),
        # 5-8. Not connected: advertising timeout (60) sends the failed
        # connection event in both event formats; limit reached (67);
        # another status leaves the activity state alone.
        _aei_case(state=2, connected=0, status=60, evt_mask=1, conn=2, conn_state=4),
        _aei_case(state=2, connected=0, status=60, evt_mask=0, props=0x0010, env215=2),
        _aei_case(state=2, connected=0, status=67, props=0x0013, conn=0),
        _aei_case(state=2, connected=0, status=0, env215=2),
        # 9-12. Peer already connected: restart undirected advertising with
        # both coexistence types and hook layouts.
        _aei_case(state=2, dev_conn=1, props=0x0013, peer_type=1),
        _aei_case(state=2, dev_conn=1, props=0x0011, hooks="params"),
        _aei_case(state=2, dev_conn=1, props=0x0003, hooks=None, env215=2, status=5),
        _aei_case(state=2, dev_conn=1, props=0x0010, hooks="state"),
        # 13-14. Beyond the firmware domain: a directed or high-duty set
        # (properties bits 2-3) cannot reach the restart path (assert
        # 0xafc), and a scheduler refusal of the restart asserts at 0xb2b.
        _aei_case(state=2, dev_conn=1, props=0x0015),
        _aei_case(state=2, dev_conn=1, start_ret=1),
        # 15-22. New connection.
        _aei_case(state=2, conn_state=0, free_id=0, opts21=1, dur=(6000, 2000),
                  priv68=1, dev_idx=3, dev_flag=2, peer_type=0, evt_mask=1,
                  adv11=0x02),
        _aei_case(state=2, conn_state=0, free_id=0, opts21=1, dur=(2000, 9000),
                  env216=1, dev_idx=3, dev_flag=1, peer_type=3, evt_mask=1,
                  adv11=0x01, hooks="state"),
        _aei_case(state=2, conn_state=4, opts21=2, sd=(0, 0x1234, 0x0567),
                  dev_idx=11, dev_flag=2, peer_type=2, evt_mask=0, env215=2),
        _aei_case(state=2, conn_state=4, opts21=2, sd=(1, 0x1234, 0x0567),
                  dev_idx=12, peer_type=1, evt_mask=0, hooks="params"),
        _aei_case(state=2, conn_state=4, opts21=0, hooks=None, props=0x0012),
        # 20-21. Legacy (properties bit 4 clear) restart and connection
        # report coexistence type 2 to the state hook.
        _aei_case(state=2, dev_conn=1, props=0x0003),
        _aei_case(state=2, conn_state=4, props=0x0003, opts21=1,
                  dur=(3126, 3124)),
        # 22. Minimum-duration boundary: (6250 >> 1) / 625 == 5 equals the
        # stored 5 and is kept; (6248 >> 1) / 625 == 4 falls back to 5.
        _aei_case(state=2, conn_state=4, opts21=1, dur=(6250, 6248)),
        _aei_case(state=2, conn_state=4, opts21=1, dur=(7500, 8750),
                  peer_type=1, evt_mask=0),
        # Beyond the firmware domain: no reserved connection activity
        # (line 0xbc9), free-activity search failure (assert_param 0xb5a),
        # and a connection activity whose state the LLC start left wrong
        # (assert_param 0xb61).
        _aei_case(state=2, conn=255),
        _aei_case(state=2, conn_state=0, free_ret=1, free_id=0),
        _aei_case(state=2, conn_state=5),
    ] if p_llm_env and coex_hooks and sdk_opts else None

    # f_lld_per_adv_rep_ind_handler(msgid, ind, dest, src), llm_scan.o.
    # Indication: +0 sync activity id, +1 rate (co_rate_to_phy index), +2 SID,
    # +4 interval (1.25 ms units), +6 report slot, +8 event counter, +10 clock
    # accuracy, +11 TX power, +12 raw RSSI, +13 data status, +14 data length,
    # +16 RX buffer handle, +20 RX buffer, +24 data offset, +25 ACAD length,
    # +26 ACAD offset. p_llm_env: +8 the 68-byte activity table, +45 + 10 * i
    # the device-list flags (bit 2 periodic advertiser list), +200 the signed
    # RSSI correction (tenths of dB). Activity: +0 pending create-sync
    # message (body at -12), +4 advertiser address, +12 scheduling plan,
    # +16 interval, +20 phase, +41 ACAD type to forward, +42 recipient task,
    # +64 state (14 sync establishing, 15 synced), +65 address type.
    # .LANCHOR0 byte 0 is the activity id whose sync is being cancelled.
    per_anchor = sym("w59_llm_scan_LANCHOR0") or sym("llm_sync_cancel_cc_act_id")

    def _par_case(state=15, sid_id=1, anchor=0xff, rate=1, sid=0x0b,
                  interval=0x50, slot=7, evt_count=0x1234, sca=3, txpwr=0xf6,
                  rssi=0xb5, status=0, dlen=0, doff=3, handle=0x0102,
                  acad=b"", acad_off=0x20, hooks=None, dev=12, dev_flag=4,
                  corr=-25, act_interval=0x50, phase=0, recipient=255,
                  fwd_type=0, addr_type=1, rem_clears=False, tail=b"", flag12=0):
        ind = bytearray(32)
        ind[0], ind[1], ind[2] = sid_id, rate, sid
        ind[4:10] = pack("<HHH", interval, slot, evt_count)
        ind[10], ind[11], ind[12], ind[13], ind[14] = sca, txpwr, rssi, status, dlen
        ind[16:18] = pack("<H", handle)
        ind[20:24] = u32(a(F + 0x400))
        ind[24], ind[25], ind[26] = doff, len(acad), acad_off
        env = bytearray(256)
        env[8:12] = u32(a(F + 0x200))
        for i in range(12):
            env[45 + 10 * i] = 0xfb          # every flag but the list bit
        env[165] = flag12                    # one past the 12-entry list
        if dev <= 11:
            env[45 + 10 * dev] = 0xf8 | dev_flag
        env[200:202] = pack("<h", corr)
        table = bytearray((0x77 + i) & 0xff for i in range(68 * 3))
        act = bytearray((0x31 + 3 * i) & 0xff for i in range(68))
        act[0:4] = u32(a(F + 0x340) + 12)
        act[4:10] = bytes([0xc1, 0xc2, 0xc3, 0xc4, 0xc5, 0xc6])
        act[16:24] = u32(act_interval, phase)
        act[41] = fwd_type
        act[42:44] = pack("<H", recipient)
        act[64], act[65] = state, addr_type
        table[68 * sid_id:68 * sid_id + 68] = act
        rx = bytearray((0x5a ^ i) & 0xff for i in range(0x200))
        rx[acad_off:acad_off + len(acad)] = acad
        # Bytes just past the ACAD length: never parsed by retail.
        rx[acad_off + len(acad):acad_off + len(acad) + len(tail)] = tail
        hk = bytearray(16)
        if hooks:
            hk[0:4] = u32(STUB[0])
        mem = {F: bytes(ind), F + 0x40: bytes(env), F + 0x200: bytes(table),
               F + 0x300: bytes(hk), F + 0x340: bytes(range(0x40)),
               F + 0x400: bytes(rx), F + 0x600: bytes([0xee] * 0x40),
               F + 0x640: bytes([0xdd] * 0x200), F + 0x840: bytes([0xcc] * 0x80)}
        ab = {p_llm_env: u32(a(F + 0x40)),
              coex_hooks: u32(a(F + 0x300) if hooks is not None else 0),
              rate2phy: bytes([1, 2, 4, 4]), per_anchor: bytes([anchor])}
        allocs = ([a(F + 0x600)] if state == 14 else []) + [a(F + 0x640), a(F + 0x740),
                                                            a(F + 0x840), a(F + 0x880)]
        rcb = {"r_llm_dev_list_search": dev, "r_ke_msg_alloc": allocs}
        case = dict(args=(0x0c06, a(F), 0x3e, 0x0c), mem=mem, abs=ab, ret_by_cb=rcb,
                    cb_effects={"memcpy": "copy"})
        if rem_clears:
            # r_sch_plan_rem(act + 12) clears the plan's interval word (+4).
            case["cb_writes"] = {"r_sch_plan_rem": [((0, bytes(act[12:16]) + u32(0)),)]}
        return case

    # ACAD fields: [length, AD type, data...]. 0x28 is the channel map
    # update indication (five map bytes, two instant bytes).
    chm = bytes([8, 0x28, 0xff, 0xf0, 0x0f, 0xa5, 0x1e, 0x34, 0x12])
    chm2 = bytes([8, 0x28, 0x01, 0x02, 0x03, 0x04, 0x05, 0x99, 0x88])
    fwd = bytes([4, 0x2b, 0x61, 0x62, 0x63])
    other = bytes([3, 0x2c, 0x71, 0x72])
    fx["f_lld_per_adv_rep_ind_handler"] = [
        # Establishing (state 14): a cancel for this activity is in progress.
        _par_case(state=14, anchor=1, dlen=5),
        # Establishing, no coex hooks, advertiser not in the device list: the
        # sync is reported, then the first (empty) report follows.
        _par_case(state=14, hooks=None, dev=12, dlen=0),
        # Hooks with a callback; listed periodic advertiser (removed with the
        # SID mask); fragmented payload over 247 bytes.
        _par_case(state=14, hooks=True, dev=3, dev_flag=4, sid=0x0d, rate=2,
                  interval=0x51, slot=0x21, dlen=250, doff=5, status=2),
        # Hooks block without a callback; listed device without the bit.
        _par_case(state=14, hooks=False, dev=5, dev_flag=0, rate=3, dlen=31),
        # Synced: report slot beyond the interval, no rescheduling.
        _par_case(dlen=12, slot=0x60, act_interval=0x50, phase=9),
        # Report slot is the expected next one: (phase + 1) % interval.
        _par_case(dlen=12, slot=10, act_interval=0x50, phase=9),
        # Report slot moved: plan removed and re-inserted with the new phase.
        _par_case(dlen=12, slot=0x13, act_interval=0x50, phase=0x4f, corr=37),
        # Exactly 247 bytes stays one report and keeps the indication status
        # (2, truncated), where a longer report would say 1 (more data).
        _par_case(dlen=247, doff=0, status=2, corr=0),
        # ACAD: channel map update, a second map (ignored), a field for the
        # recipient task, a field of another type, and one overrunning the end.
        _par_case(acad=chm + chm2 + fwd + other + bytes([9, 0x2b, 1]),
                  recipient=0x0d02, fwd_type=0x2b),
        # ACAD without a channel map and no recipient.
        _par_case(acad=fwd + other, recipient=255, fwd_type=0x2b),
        # Recipient set but type mismatch.
        _par_case(acad=other + fwd, recipient=0x0d02, fwd_type=0x2c, dlen=0),
        # Neither establishing nor synced: only the RX buffer is released,
        # here for an ACAD-only buffer.
        _par_case(state=3, acad=other),
        _par_case(state=3),
        # Boundaries: the last device-list entry (11) with only bit 0 set,
        # "not found" (12) for activity 2 with the list bit set in the byte past
        # the table, a 248-byte report (247 + 1),
        # a report slot equal to the interval, and a large RSSI correction.
        _par_case(state=14, dev=11, dev_flag=1, sid_id=2, hooks=True),
        _par_case(state=14, dev=12, sid_id=2, sid=0x0f, flag12=0xff),
        _par_case(dlen=248, doff=0, status=0, corr=105),
        _par_case(dlen=4, slot=0x50, act_interval=0x50, phase=3, corr=-105),
        # ACAD ending exactly at its length with a channel-map field just
        # past it (must not be parsed), a channel map after another field,
        # and a final field whose length overruns the end by one byte.
        _par_case(acad=fwd + other, tail=chm, recipient=255),
        _par_case(acad=other + chm + bytes([4, 0x2b, 1, 2]),
                  recipient=0x0d02, fwd_type=0x2b),
        # Defensive invariants beyond the firmware domain: a zero sync
        # interval (SyncInfo intervals are at least 6 units). Retail asserts
        # at llm_scan.c:148; the assertion callback is modelled as returning.
        _par_case(state=14, interval=0, dlen=0),
        _par_case(act_interval=0, dlen=1),
        # The rescheduling path re-reads the interval from the plan after
        # r_sch_plan_rem (+0x310..+0x31c) and asserts again at +0x320 if it
        # is zero. The real callee only unlinks the plan, so this case makes
        # the stub clear the word: beyond the firmware domain, kept only to
        # compare retail's handling of the third assertion.
        _par_case(dlen=12, slot=0x13, act_interval=0x50, phase=0x4f, rem_clears=True),
    ] if p_llm_env and coex_hooks and rate2phy and per_anchor else None
    return fx


FIXTURED = {"r_lld_con_evt_time_update", "r_co_list_size", "r_co_list_find", "r_co_list_pool_init", "r_ke_queue_extract",
            "r_ke_queue_insert", "r_dump_data", "r_assert_err", "r_assert_param",
            "ke_msg_find_by_id", "ble_log_async_length_get", "r_h4tl_read_payl",
            "r_h4tl_read_next_out_of_sync", "r_h4tl_read_hdr", "r_h4tl_read_start", "r_h4tl_start",
            "r_h4tl_stop", "r_llm_adv_flow_control_event_check_hack", "rw_stop", "r_platform_reset",
            "r_lld_cca_con_evt_end_handle", "r_ble_log_filter_callback",
            "r_rwip_time_get", "rwip_time_get_us",
            "llc_ll_enc_req_pdu_send", "r_ble_log_simple_output",
            "r_ble_log_async_select_dump_buffers", "r_llc_cleanup",
            "r_h4tl_init", "rw_pre_main",
            "r_lld_con_activity_act_offset_compute",
            "r_co_util_unpack", "r_llc_hci_con_upd_info_send",
            "rwip_aes_encrypt_sync",
            "r_lld_sync_process_pkt_rx",
            "llm_util_check_adv_report_list_by_hash",
            "r_ble_log_async_output", "ble_log_async_flush",
            "r_lld_scan_process_pkt_rx_hack",
            "r_lld_adv_ext_pkt_prepare", "r_lld_con_rx_hack",
            "r_lld_scan_process_pkt_rx_adv_rep_hack",
            "r_lld_scan_process_pkt_rx_aux_scan_rsp",
            "r_lld_scan_process_pkt_rx_aux_chain_ind",
            "r_lld_per_adv_ext_pkt_prepare",
            "r_lld_scan_process_pkt_rx_aux_adv_ind",
            "ble_debug_controller_snap",
            "r_bigHexInversion256",
            "r_rwip_reset", "r_rwip_init",
            "r_sch_arb_insert",
            "r_sch_plan_offset_req",
            "r_llc_loc_dl_upd_proc_continue",
            "r_llc_loc_phy_upd_proc_continue_hack",
            "f_hci_le_set_ext_adv_data_cmd_handler",
            "f_hci_le_set_ext_adv_en_cmd_handler",
            "btdm_controller_init",
            "f_lld_adv_rep_ind_handler_hack",
            "f_hci_le_set_ext_scan_rsp_data_cmd_handler",
            "lld_init_end_ind_handler",
            "r_lld_adv_pkt_rx_connect_ind",
            "r_lld_adv_pkt_rx_connect_ind_hack",
            "r_lld_init_process_pkt_rx",
            "r_lld_init_process_pkt_rx_adv_ind_or_direct_ind",
            "r_lld_init_sched",
            "r_lld_init_process_pkt_tx",
            "r_lld_init_process_pkt_tx_cal_con_timestamp",
            "r_lld_scan_try_sched_hack",
            "r_lld_scan_sched",
            "r_lld_scan_process_pkt_rx_ext_adv_ind",
            "r_lld_scan_frm_eof_isr",
            "r_lld_scan_sync_accept",
            "r_lld_con_tx_prog_new_packet_hack",
            "lld_adv_end_ind_handler_hack",
            "f_lld_per_adv_rep_ind_handler"}

# Intra-member helpers kept live in rest.o (not stubbed) so iterative/inlined
# callers execute the real helper in both retail and candidate images.
KEEP_REAL = {
    "f_hci_le_set_ext_adv_data_cmd_handler": {"r_llm_adv_hdl_to_id"},
    "f_hci_le_set_ext_scan_rsp_data_cmd_handler": {"r_llm_adv_hdl_to_id"},
    "r_bigHexInversion256": {
        "r_AddPdiv2_256",
        "r_Add2SelfBigHex256",
        "r_AddBigHex256",
        "r_AddP256",
        "r_SubtractBigHex256",
        "r_SubtractFromSelfBigHex256",
        "r_SubtractFromSelfBigHexSign256",
        "r_specialModP256",
    },
    "r_rwip_init": {"r_rwip_wlcoex_set"},
    "r_rwip_reset": {"r_rwip_wlcoex_set"},
}

# Mathematically dead retail instructions (compiler failed to eliminate after prior filter).
UNREACHABLE_INSNS = {
    # lld_scan.o +0x1d8..+0x200: with m = byte +59, assert 399 tests
    # (m << 2) & ~12 and assert 400 tests m & ~3. Both are nonzero exactly
    # when m >= 4, and the first assertion aborts, so the line-400 call
    # block at +0x202..+0x214 cannot execute.
    "r_lld_scan_try_sched_hack": {0x202, 0x206, 0x20a, 0x20e, 0x210, 0x214},
    # Prior reject check guarantees type <= 8 and ((296 >> type) & 1) == 0 before +0x2e8,
    # so the redundant assert_err(0, ..., 668) block at +0x2f4..+0x306 cannot execute.
    "r_lld_scan_process_pkt_rx_hack": {0x2f4, 0x2f8, 0x2fc, 0x300, 0x302, 0x306},
    # Caller-saved register reloads immediately after aborting r_assert_err(0, ..., 500).
    "r_lld_adv_ext_pkt_prepare": {0x258, 0x25a, 0x25c},
    # Caller-saved register reloads immediately after aborting r_assert_err(0, ..., 500/688).
    "r_lld_per_adv_ext_pkt_prepare": {0x1aa, 0x248},
    # Mathematically dead checks in r_sch_plan_offset_req:
    # +0x182: end < other_start after start >= other_start && cycle >= dur+other_dur.
    # +0x1ea: other_start == start after other_end < start (requires other_dur == 0, skipped earlier).
    # +0x1be: t4==1 at loop exit requires entering the loop with head!=NULL then finding head==NULL.
    "r_sch_plan_offset_req": {0x182, 0x1be, 0x1ea},
    # Mathematically dead log block: (props & 0x1c) == 0x10 && len > 31 cannot execute
    # because the earlier `if (props & 0x10) { if (op != 3 || len > 31) goto complete; }`
    # already rejected every case with (props & 0x10) && len > 31.
    "f_hci_le_set_ext_adv_data_cmd_handler": {0x154, 0x156, 0x158, 0x15c, 0x160, 0x162, 0x166},
    # Mathematically dead cleanup of env[36] in btdm_controller_init: env is memset to 0,
    # env[36] is only assigned at line 314, and the only subsequent jump to fail_env is
    # `if (env[36] == NULL) goto fail_env`, so env[36] is always 0 on every fail_env path.
    "btdm_controller_init": {0x296, 0x29a, 0x29c, 0x29e, 0x2a2},
    # Mathematically dead op==4 branch in f_hci_le_set_ext_scan_rsp_data_cmd_handler:
    # the earlier `if (op > 3 || cmd[2] > 1) goto complete;` already rejected op == 4.
    "f_hci_le_set_ext_scan_rsp_data_cmd_handler": {0x2ee, 0x2f0, 0x2f2, 0x2f4, 0x2f8, 0x2fc},
}

# Bodies whose result is a two-word struct: a0 and a1 are both compared. Now only an
# override: verify_btdm_flash.py compares a1 whenever ret_width.pair_return() finds a
# two-register type in catalog.py or the ledger's C (both of these are rwip_time_t there).
PAIR_RETURN = {"r_rwip_time_get", "rwip_time_get_us"}

# Void bodies whose in-archive callers ignore a0 (return register holds dead scratch).
# r_lld_scan_process_pkt_rx_aux_adv_ind: only in-archive caller is
# r_lld_scan_process_pkt_rx_ext_adv (tail call at lld_scan.o+0x150), whose caller
# r_lld_scan_process_pkt_rx_hack immediately overwrites a0 at .L562 (`mv a0, s3`).
# Both bodies also sit in ROM table slots ([261] aux_adv_ind, ext_adv); ROM-side
# callers cannot be audited from the archive.
# r_llc_llcp_state_set: all 12 in-archive callers (llc.o, llc_disconnect.o,
# llc_encrypt.o) either immediately overwrite a0 or tail-call from void functions.
VOID_RETURN = {"r_lld_scan_process_pkt_rx_aux_adv_ind", "r_llc_llcp_state_set"}

# MMIO pages some fixtured bodies write; mapped and compared in both images.
MMIO_PAGES = (0x1000d000,)


def cases_for(fn, helper_syms):
    if fn not in FIXTURED:
        return None
    return _fixtures(helper_syms)[fn]
