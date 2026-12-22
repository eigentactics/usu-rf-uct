# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 27 (ieee80211_output.o)."""

CALLBACK_BASE = 0x2b000
STUB_STRIDE = 64

RET_SLOT_BASE = 0x400980
BEACON_LEN_TAG = 0x3f00  # arena offset; see ieee80211_beacon_construct below
MGMT_TIMER_TAG = 0x3f10  # arena offset; see osi_timer_arm_cb below (ieee80211_mgmt_output only)
MGMT_TIMER_MAGIC = 0x4D474F54
NULLDATA_FC_TAG = 0x3f30  # arena offset; see ieee80211_send_setup below (ieee80211_send_nulldata only)
NULLDATA_FC_MAGIC = 0x4E554C4C
ENCAP_HDR_TAG = 0x3f40  # arena offset; see ieee80211_crypto_encap below (ieee80211_encap_esfbuf only)
ENCAP_HDR_MAGIC = 0x48445231
# Arena offset of the A-MSDU model opt-in word (ieee80211_encap_amsdu only; see amsdu_helper_model).
# 0x3fb0 is free: verify.py's PROVIDEs use 0x3f20..0x3f60 (wep/tkip/ccmp/gcmp/sms4), 0x3f80 and 0x3f90,
# no family tag or case writes 0x3fa0..0x3fbf, and 0x3fc0 is wave50's string slot (review 54).
AMSDU_MODEL_TAG = 0x3fb0
# Arena offset of the osi_pti_cb no-write opt-in word (ieee80211_set_tx_pti; hook audit). Same free range.
PTI_NO_WRITE_TAG = 0x3fb4
PTI_NO_WRITE_MAGIC = 0x30495450
AMSDU_MODEL_MAGIC = 0x414D5344
AUTH_LEN_UNSET = 0x5EED0001  # wpa_cb_3 slot value: auth_construct's wpa_cb_2 stub leaves *len alone
RET_MAP = {
    "roundup2": RET_SLOT_BASE + 0,
    "ic_ebuf_alloc": RET_SLOT_BASE + 4,
    "ieee80211_getmgtframe": RET_SLOT_BASE + 8,
    "ieee80211_getbcnframe": RET_SLOT_BASE + 12,
    "ieee80211_get_cipher_mic_len": RET_SLOT_BASE + 16,
    "ieee80211_output_do": RET_SLOT_BASE + 20,
    "pp_post": RET_SLOT_BASE + 24,
    "chm_is_at_home_channel": RET_SLOT_BASE + 28,
    "chm_get_current_band": RET_SLOT_BASE + 32,
    "chm_get_band_from_chan": RET_SLOT_BASE + 36,
    "chm_get_current_channel": RET_SLOT_BASE + 40,
    "chm_get_home_channel": RET_SLOT_BASE + 44,
    "config_is_cache_tx_buf_enabled": RET_SLOT_BASE + 48,
    "esp_wifi_sta_prof_is_wpa_internal": RET_SLOT_BASE + 52,
    "ftm_is_initiator_supported": RET_SLOT_BASE + 56,
    "ftm_is_responder_supported": RET_SLOT_BASE + 60,
    "hostap_query_mac_in_list": RET_SLOT_BASE + 64,
    "ic_get_80211_tx_rate": RET_SLOT_BASE + 68,
    "ic_get_addr": RET_SLOT_BASE + 72,
    "ic_get_default_sched": RET_SLOT_BASE + 76,
    "ic_get_keep_alive_time": RET_SLOT_BASE + 80,
    "ic_get_trc": RET_SLOT_BASE + 84,
    "ic_tx_pkt": RET_SLOT_BASE + 88,
    "ieee80211_ampdu_enable": RET_SLOT_BASE + 92,
    "ieee80211_crypto_encap": RET_SLOT_BASE + 96,
    "ieee80211_is_bufferable_mmpdu": RET_SLOT_BASE + 100,
    "ieee80211_is_ht_cipher": RET_SLOT_BASE + 104,
    "ieee80211_pwrsave": RET_SLOT_BASE + 108,
    "offchan_in_progress": RET_SLOT_BASE + 112,
    "pm_is_sending_keep_alive": RET_SLOT_BASE + 116,
    "ppTxPkt": RET_SLOT_BASE + 120,
    "sta_get_owe_data": RET_SLOT_BASE + 124,
    "sta_is_bss_max_idle_enabled": RET_SLOT_BASE + 128,
    "sta_is_wpa3_enabled": RET_SLOT_BASE + 132,
    "cnx_node_search": RET_SLOT_BASE + 136,
    "create_new_bss_for_sa_query_failed_sta": RET_SLOT_BASE + 140,
    "add_mic_ie_bip": RET_SLOT_BASE + 144,
    "ieee80211_vnd_ie_size.part.0": RET_SLOT_BASE + 148,
    "ieee80211_add_countryie": RET_SLOT_BASE + 152,
    "ieee80211_add_htcap": RET_SLOT_BASE + 156,
    "ieee80211_add_htcap_vendor": RET_SLOT_BASE + 160,
    "ieee80211_add_htinfo": RET_SLOT_BASE + 164,
    "ieee80211_add_htinfo_vendor": RET_SLOT_BASE + 168,
    "ieee80211_add_ie_vendor_esp_manufacturer": RET_SLOT_BASE + 172,
    "ieee80211_add_csa": RET_SLOT_BASE + 176,
    "ieee80211_add_dsparams": RET_SLOT_BASE + 180,
    "ieee80211_add_rates": RET_SLOT_BASE + 184,
    "ieee80211_add_supportedchannels": RET_SLOT_BASE + 188,
    "ieee80211_add_xrates": RET_SLOT_BASE + 192,
    "wpa_cb_0": RET_SLOT_BASE + 196,
    "wpa_cb_1": RET_SLOT_BASE + 200,
    "wpa_cb_2": RET_SLOT_BASE + 204,
    "wpa_cb_3": RET_SLOT_BASE + 208,
    "osi_cb_0": RET_SLOT_BASE + 212,
    "osi_cb_1": RET_SLOT_BASE + 216,
    "mesh_cb_0": RET_SLOT_BASE + 220,
    "mesh_cb_1": RET_SLOT_BASE + 224,
    "netstack_free_cb": RET_SLOT_BASE + 228,
    "netstack_ref_cb": RET_SLOT_BASE + 232,
    "encap_amsdu_cb": RET_SLOT_BASE + 236,
    "ieee80211_is_tx_allowed": RET_SLOT_BASE + 240,
    "ieee80211_post_hmac_tx": RET_SLOT_BASE + 244,
    "ieee80211_alloc_tx_buf": RET_SLOT_BASE + 248,
    "ieee80211_wapi_alloc_tx_buf": RET_SLOT_BASE + 252,
    "is_wapi_alloc_tx_buf": RET_SLOT_BASE + 256,
    "ieee80211_get_robustmgtframe": RET_SLOT_BASE + 260,
    "ieee80211_vnd_ie_size": RET_SLOT_BASE + 264,
    "ieee80211_vnd_lora_ie_size": RET_SLOT_BASE + 268,
    "wifi_is_started": RET_SLOT_BASE + 272,
    "ieee80211_encap_esfbuf": RET_SLOT_BASE + 276,
    "ieee80211_alloc_deauth": RET_SLOT_BASE + 280,
    "ieee80211_alloc_proberesp": RET_SLOT_BASE + 284,
    "ieee80211_beacon_construct": RET_SLOT_BASE + 288,
    "ieee80211_assoc_req_construct": RET_SLOT_BASE + 292,
    "ieee80211_assoc_resp_construct": RET_SLOT_BASE + 296,
    "ieee80211_send_mgmt": RET_SLOT_BASE + 300,
    "ieee80211_send_setup": RET_SLOT_BASE + 304,
    "ieee80211_search_node": RET_SLOT_BASE + 308,
    "ieee80211_classify": RET_SLOT_BASE + 312,
    "get_wifi_internal_state": RET_SLOT_BASE + 316,
    "ieee80211_encap_null_data": RET_SLOT_BASE + 320,
    "ieee80211_encap_keep_alive_data": RET_SLOT_BASE + 324,
    "ieee80211_raw_frame_sanity_check": RET_SLOT_BASE + 328,
    "ieee80211_auth_construct": RET_SLOT_BASE + 332,
    "ieee80211_deauth_construct": RET_SLOT_BASE + 336,
    "ieee80211_disassoc_construct": RET_SLOT_BASE + 340,
    "ieee80211_mgmt_output": RET_SLOT_BASE + 344,
    "ieee80211_amsdu_send_check": RET_SLOT_BASE + 348,
    "ieee80211_amsdu_length_check": RET_SLOT_BASE + 352,
    "ieee80211_amsdu_encap_check": RET_SLOT_BASE + 356,
    "chm_get_chan_info": RET_SLOT_BASE + 360,
    "add_appie": RET_SLOT_BASE + 364,
    "ieee80211_add_assoc_req_ies": RET_SLOT_BASE + 368,
    "ieee80211_add_assoc_resp_ies": RET_SLOT_BASE + 372,
    "ieee80211_add_probe_req_ies": RET_SLOT_BASE + 376,
    "ieee80211_add_beacon_app_ies": RET_SLOT_BASE + 380,
    "ieee80211_add_probe_resp_app_ies": RET_SLOT_BASE + 384,
    "ieee80211_add_tie_param": RET_SLOT_BASE + 388,
    "ieee80211_add_bss_max_idle": RET_SLOT_BASE + 392,
    "ieee80211_add_dh_param": RET_SLOT_BASE + 396,
    "ieee80211_add_extcap": RET_SLOT_BASE + 400,
    "ieee80211_add_wme_param": RET_SLOT_BASE + 404,
    "ieee80211_vnd_ie_set": RET_SLOT_BASE + 408,
    "ieee80211_vnd_lora_ie_set": RET_SLOT_BASE + 412,
    "ieee80211_getcapinfo": RET_SLOT_BASE + 416,
    "mesh_cb_2": RET_SLOT_BASE + 420,
    "mesh_cb_3": RET_SLOT_BASE + 424,
    "mesh_cb_4": RET_SLOT_BASE + 428,
    "mesh_cb_5": RET_SLOT_BASE + 432,
    "mesh_cb_6": RET_SLOT_BASE + 436,
}

CALLBACKS = (
    # External functions
    "add_mic_ie_bip",
    "chm_get_band_from_chan",
    "chm_get_chan_info",
    "chm_get_current_band",
    "chm_get_current_channel",
    "chm_get_home_channel",
    "chm_is_at_home_channel",
    "clear_ic_key",
    "cnx_node_leave",
    "cnx_node_search",
    "config_is_cache_tx_buf_enabled",
    "create_new_bss_for_sa_query_failed_sta",
    "esp_wifi_sta_prof_is_wpa_internal",
    "ftm_is_initiator_supported",
    "ftm_is_responder_supported",
    "hostap_add_in_mac_list",
    "hostap_del_mac_info_from_list",
    "hostap_query_mac_in_list",
    "ic_clear_data_ifx_tx_queue",
    "ic_del_key_all",
    "ic_ebuf_alloc",
    "ic_ebuf_recycle_tx",
    "ic_get_80211_tx_rate",
    "ic_get_addr",
    "ic_get_default_sched",
    "ic_get_keep_alive_time",
    "ic_get_trc",
    "ic_register_net80211_tx_cb",
    "ic_trc_set_per_pkt_rate",
    "ic_tx_pkt",
    "ieee80211_add_countryie",
    "ieee80211_add_htcap",
    "ieee80211_add_htcap_vendor",
    "ieee80211_add_htinfo",
    "ieee80211_add_htinfo_vendor",
    "ieee80211_add_ie_vendor_esp_manufacturer",
    "ieee80211_ampdu_enable",
    "ieee80211_ampdu_request",
    "ieee80211_crypto_encap",
    "ieee80211_get_cipher_mic_len",
    "ieee80211_getbcnframe",
    "ieee80211_getmgtframe",
    "ieee80211_is_bufferable_mmpdu",
    "ieee80211_is_ht_cipher",
    "ieee80211_pwrsave",
    "ieee80211_sta_new_state",
    "ieee80211_sta_tx_disconnect_cb",
    "offchan_in_progress",
    "offchan_send_action_tx_status",
    "pm_is_sending_keep_alive",
    "ppTxPkt",
    "pp_post",
    "reset_cs_thres",
    "roundup2",
    "sta_get_owe_data",
    "sta_is_bss_max_idle_enabled",
    "sta_is_wpa3_enabled",
    "wifi_get_macaddr",
    "wifi_gpio_debug",
    "wifi_log",
    # Already-replaced same-member functions
    "ieee80211_add_csa",
    "ieee80211_add_dsparams",
    "ieee80211_add_rates",
    "ieee80211_add_supportedchannels",
    "ieee80211_add_xrates",
    # Same-member functions
    "add_appie",
    "ieee80211_vnd_ie_size",
    "ieee80211_vnd_ie_size.part.0",
    "ieee80211_vnd_lora_ie_size",
    "ieee80211_is_tx_allowed",
    "ieee80211_output_do",
    "ieee80211_output_process",
    "ieee80211_encap_amsdu",
    "ieee80211_recycle_cache_eb",
    "ieee80211_post_hmac_tx",
    "ieee80211_alloc_tx_buf",
    "ieee80211_wapi_alloc_tx_buf",
    "is_wapi_alloc_tx_buf",
    "ieee80211_set_tx_pti",
    "ieee80211_set_tx_desc",
    "ieee80211_align_eb",
    "ieee80211_amsdu_length_check",
    "ieee80211_amsdu_adjust_last_length",
    "ieee80211_get_robustmgtframe",
    "ieee80211_alloc_deauth",
    "ieee80211_alloc_proberesp",
    "ieee80211_beacon_construct",
    "ieee80211_assoc_req_construct",
    "ieee80211_assoc_resp_construct",
    "ieee80211_send_mgmt",
    "ieee80211_send_setup",
    "ieee80211_encap_esfbuf",
    "ieee80211_add_assoc_req_ies",
    "ieee80211_add_assoc_resp_ies",
    "ieee80211_add_probe_req_ies",
    "ieee80211_add_beacon_app_ies",
    "ieee80211_add_probe_resp_app_ies",
    "ieee80211_add_tie_param",
    "ieee80211_add_bss_max_idle",
    "ieee80211_add_dh_param",
    "wifi_is_started",
    "ieee80211_search_node",
    "ieee80211_classify",
    "get_wifi_internal_state",
    "ieee80211_encap_null_data",
    "ieee80211_encap_keep_alive_data",
    "ieee80211_raw_frame_sanity_check",
    "ieee80211_auth_construct",
    "ieee80211_deauth_construct",
    "ieee80211_disassoc_construct",
    "ieee80211_mgmt_output",
    "ieee80211_amsdu_send_check",
    "ieee80211_amsdu_encap_check",
    "ieee80211_amsdu_adjust_head",
    "ieee80211_setup_robust_mgmtframe",
    "ieee80211_output_pending_eb",
    "ieee80211_output_raw_process",
    "ieee80211_copy_eb_header",
    "ieee80211_vnd_ie_set",
    "ieee80211_vnd_lora_ie_set",
    "ieee80211_getcapinfo",
    "ieee80211_add_extcap",
    "ieee80211_add_wme_param",
    # Indirect function-pointer stubs
    "wpa_cb_0",
    "wpa_cb_1",
    "wpa_cb_2",
    "wpa_cb_3",
    "osi_cb_0",
    "osi_cb_1",
    "osi_lock_cb",
    "osi_unlock_cb",
    "osi_pti_cb",
    "osi_timer_arm_cb",
    "osi_timer_disarm_cb",
    "mesh_cb_0",
    "mesh_cb_1",
    "mesh_cb_2",
    "mesh_cb_3",
    "mesh_cb_4",
    "mesh_cb_5",
    "mesh_cb_6",
    "netstack_free_cb",
    "netstack_ref_cb",
    "encap_amsdu_cb",
)

CALLBACK_ADDRS = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
ADDR_TO_NAME = {addr: name for name, addr in CALLBACK_ADDRS.items()}


def stub_asm(selected=None):
    lines = [".section .wave27_callbacks, \"ax\"", ".option norelax"]
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if selected is None or name in selected:
            lines.append(f".global {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f"__w27_unused_{i}:")
        if name in RET_MAP:
            addr = RET_MAP[name]
            hi = (addr + 0x800) >> 12
            lo = addr - (hi << 12)
            lines.append(f"  lui t0, {hi:#x}")
            lines.append(f"  lw a0, {lo}(t0)")
        else:
            lines.append("  li a0, 0")
        lines.append("  ret")
    lines.extend([
        ".section .text.memmove, \"ax\"",
        ".global memmove",
        "memmove:",
        "  mv t0, a0",
        "  beqz a2, 3f",
        "  bltu a0, a1, 1f",
        "  add a3, a0, a2",
        "  add a4, a1, a2",
        "2:",
        "  addi a3, a3, -1",
        "  addi a4, a4, -1",
        "  lbu a5, 0(a4)",
        "  sb a5, 0(a3)",
        "  addi a2, a2, -1",
        "  bnez a2, 2b",
        "  mv a0, t0",
        "  ret",
        "1:",
        "  lbu a5, 0(a1)",
        "  sb a5, 0(a0)",
        "  addi a0, a0, 1",
        "  addi a1, a1, 1",
        "  addi a2, a2, -1",
        "  bnez a2, 1b",
        "3:",
        "  mv a0, t0",
        "  ret",
        ".section .text.__bswapsi2, \"ax\"",
        ".global __bswapsi2",
        "__bswapsi2:",
        "  srli t0, a0, 24",
        "  srli t1, a0, 8",
        "  li t2, 0xff00",
        "  and t1, t1, t2",
        "  or t0, t0, t1",
        "  and t1, a0, t2",
        "  slli t1, t1, 8",
        "  or t0, t0, t1",
        "  slli t1, a0, 24",
        "  or a0, t0, t1",
        "  ret",
    ])
    return "\n".join(lines) + "\n"


def amsdu_helper_model(name, a0, a1, rd32, rd8):
    """Return values of the three retail A-MSDU helpers (ieee80211_output.o) as functions of the
    case state, for ieee80211_encap_amsdu cases that opt in (AMSDU_MODEL_MAGIC at AMSDU_MODEL_TAG).

    Each follows the retail body's arithmetic on the eb fields it reads. The node that
    ieee80211_search_node returns is not in the case (encap_amsdu never reads it): the model posits
    the STA BSS node of evidence/c3-snowball-08/libnet80211/strength-out/AMSDU-CASES.md (flags
    0x2 and 0x80000 set, 0x800 clear, +151 (BE ACM) == 0, vap iface 0). The target's tid is preset
    to the value a real send_check would have written (0 for these frames); tid 15 raises.
    tools/test_amsdu_helper_model.py replays the models against the retail helpers. States the model does not cover
    raise, so a case cannot silently rest on a value the retail helper would not return.
    eb: +4 lldesc (buf at +4), +22 length, +44 txdesc (word 0 bit 14/15, word 1 tid nibble,
    word 4 bit 19 = interface)."""
    def buf(eb):
        return rd32(rd32(eb + 4) + 4)

    def ethertype(eb, offset=None):
        # ieee80211_classify reads +20 when txdesc word0 bit 15 is set, else +12;
        # ieee80211_amsdu_send_check always reads +12 (review 54).
        if offset is None:
            offset = 20 if rd32(rd32(eb + 44)) & 0x8000 else 12
        b = buf(eb) + offset
        return (rd8(b) << 8) | rd8(b + 1)

    def ifx(eb):
        return (rd32(rd32(eb + 44) + 16) >> 19) & 1

    def tid(eb):
        return rd32(rd32(eb + 44) + 4) & 15

    def length(eb):
        return rd32(eb + 20) >> 16

    if name == "ieee80211_amsdu_send_check":
        if rd32(rd32(a0 + 44)) & 0x4000 or length(a0) + 8 > 1550 or ethertype(a0, 12) == 0x888E:
            return 0
        if ifx(a0) != 0 or tid(a0) == 15:
            raise ValueError("amsdu model: send_check needs the STA interface and a set tid")
        return 1
    if name == "ieee80211_amsdu_length_check":
        return int(((((length(a0) + 8 + 3) & ~3) + a1) & 0xFFFF) < 1551)
    if name == "ieee80211_amsdu_encap_check":
        if ifx(a0) != ifx(a1):
            return 0
        if ifx(a1) != 0 or ethertype(a1) != 0 or rd8(buf(a1)) & 1:
            raise ValueError("amsdu model: encap_check covers STA unicast frames with ethertype 0")
        return int(tid(a0) == 0)  # ieee80211_classify returns tid 0 for them (posited node)
    raise ValueError(name)


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    if (machine.name == "ieee80211_encap_amsdu"
            and name in ("ieee80211_amsdu_send_check", "ieee80211_amsdu_length_check", "ieee80211_amsdu_encap_check")
            and int.from_bytes(cpu.mem_read(arena + AMSDU_MODEL_TAG, 4), "little") == AMSDU_MODEL_MAGIC):
        rd32 = lambda addr: int.from_bytes(cpu.mem_read(addr, 4), "little")
        rd8 = lambda addr: cpu.mem_read(addr, 1)[0]
        val = amsdu_helper_model(name, a0, a1, rd32, rd8)
        cpu.mem_write(RET_MAP[name], val.to_bytes(4, "little"))
        machine.band_calls.append((name, a0) if name == "ieee80211_amsdu_send_check" else (name, a0, a1))
        return
    if name == "wifi_log":
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "roundup2":
        val = ((a0 + a1 - 1) & ~(a1 - 1)) if a1 else a0
        cpu.mem_write(RET_MAP["roundup2"], (val & 0xffffffff).to_bytes(4, "little"))
        machine.band_calls.append((name, a0, a1))
    elif name == "ieee80211_getmgtframe":
        ret = int.from_bytes(cpu.mem_read(RET_MAP["ieee80211_getmgtframe"], 4), "little")
        if ret and a0 >= 0x1000:
            # Write frm pointer = ret_buf + 0x40 + a1 (hdrlen)
            cpu.mem_write(a0, (arena + 0x2a00 + a1).to_bytes(4, "little"))
        machine.band_calls.append((name, a1, a2))
    elif name == "ieee80211_getbcnframe":
        ret = int.from_bytes(cpu.mem_read(RET_MAP["ieee80211_getbcnframe"], 4), "little")
        if ret and a0 >= 0x1000:
            cpu.mem_write(a0, (arena + 0x2a00 + a1).to_bytes(4, "little"))
        if machine.name == "ieee80211_beacon_alloc":
            machine.beacon_alloc_len = a2
        machine.band_calls.append((name, a1, a2))
    elif name == "ieee80211_beacon_construct":
        if a0 >= 0x1000:
            body_len = 100
            if machine.name == "ieee80211_beacon_alloc":
                # Opt-in (ieee80211_beacon_alloc cases only): a word 0xB0D1xxxx at
                # BEACON_LEN_TAG makes the constructed body the requested length plus
                # the signed 16-bit delta xxxx, so cases reach len == body_len.
                tag = int.from_bytes(cpu.mem_read(arena + BEACON_LEN_TAG, 4), "little")
                if tag >> 16 == 0xB0D1:
                    delta = (tag & 0xffff) - (0x10000 if tag & 0x8000 else 0)
                    body_len = (getattr(machine, "beacon_alloc_len", 0) + delta) & 0xffff
            cpu.mem_write(a0 + 22, body_len.to_bytes(2, "little"))
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name == "wpa_cb_1":
        if machine.name in ("ieee80211_beacon_alloc", "ieee80211_alloc_proberesp", "ieee80211_beacon_construct") and a0 >= 0x1000:
            # ESP-IDF wpa_ap_get_wpa_ie(size_t *len) (value audit, hook-audit2): returns NULL without
            # writing *len, or the AP's WPA/RSN element with *len = its length (2 + element length).
            ie = int.from_bytes(cpu.mem_read(RET_MAP["wpa_cb_1"], 4), "little")
            if ie >= 0x1000:
                cpu.mem_write(a0, (2 + cpu.mem_read(ie + 1, 1)[0]).to_bytes(4, "little"))
            machine.band_calls.append((name,))
        else:
            machine.band_calls.append((name, a0, a1))
    elif name == "wpa_cb_2":
        if machine.name == "ieee80211_auth_construct" and a2 >= 0x1000:
            out_len = int.from_bytes(cpu.mem_read(RET_MAP["wpa_cb_3"], 4), "little")
            # AUTH_LEN_UNSET (opt-in, auth_construct only): the SAE builder fails without
            # writing *len, as ESP-IDF's wpa3_build_sae_msg can; other values are written.
            if out_len != AUTH_LEN_UNSET:
                cpu.mem_write(a2, out_len.to_bytes(4, "little"))
            machine.band_calls.append((name, a0, a1))
        else:
            machine.band_calls.append((name, a0, a1, a2))
    elif name == "wpa_cb_3":
        machine.band_calls.append((name, a0))
    elif name == "encap_amsdu_cb":
        val = int.from_bytes(cpu.mem_read(a0, 4), "little") if a0 >= 0x1000 else 0
        machine.band_calls.append((name, val))
    elif name == "mesh_cb_0":
        machine.band_calls.append((name,))
    elif name == "mesh_cb_1":
        machine.band_calls.append((name, a0))
    elif name in ("mesh_cb_2", "mesh_cb_3", "mesh_cb_4"):
        cpu.mem_write(RET_MAP[name], ((a0 + 4) & 0xffffffff).to_bytes(4, "little"))
        mac = bytes(cpu.mem_read(a1, 6)).hex() if a1 >= 0x1000 else ""
        machine.band_calls.append((name, a0, mac))
    elif name == "mesh_cb_5":
        cpu.mem_write(RET_MAP[name], ((a0 + 4) & 0xffffffff).to_bytes(4, "little"))
        mac = bytes(cpu.mem_read(a1, 6)).hex() if a1 >= 0x1000 else ""
        machine.band_calls.append((name, a0, mac, a2, a3))
    elif name == "mesh_cb_6":
        cpu.mem_write(RET_MAP[name], ((a1 + 4) & 0xffffffff).to_bytes(4, "little"))
        mac = bytes(cpu.mem_read(a2, 6)).hex() if a2 >= 0x1000 else ""
        machine.band_calls.append((name, a0, a1, mac))
    elif name in ("ieee80211_add_csa", "ieee80211_add_dh_param"):
        cpu.mem_write(RET_MAP[name], ((a0 + 4) & 0xffffffff).to_bytes(4, "little"))
        machine.band_calls.append((name, a0))
    elif name in ("ieee80211_add_rates", "ieee80211_add_xrates", "ieee80211_add_supportedchannels",
                  "ieee80211_add_dsparams", "ieee80211_add_countryie", "ieee80211_add_htcap",
                  "ieee80211_add_htinfo", "ieee80211_add_htcap_vendor", "ieee80211_add_htinfo_vendor",
                  "ieee80211_add_extcap", "ieee80211_add_wme_param", "ieee80211_add_bss_max_idle",
                  "ieee80211_add_tie_param", "ieee80211_add_assoc_req_ies", "ieee80211_add_assoc_resp_ies",
                  "ieee80211_add_probe_req_ies", "ieee80211_add_beacon_app_ies",
                  "ieee80211_add_probe_resp_app_ies", "add_appie",
                  "ieee80211_vnd_lora_ie_set", "ieee80211_vnd_ie_set"):
        cpu.mem_write(RET_MAP[name], ((a0 + 4) & 0xffffffff).to_bytes(4, "little"))
        machine.band_calls.append((name, a0, a1))
    elif name == "ieee80211_add_ie_vendor_esp_manufacturer":
        cpu.mem_write(RET_MAP[name], ((a0 + 4) & 0xffffffff).to_bytes(4, "little"))
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("reset_cs_thres", "ieee80211_is_ht_cipher", "sta_get_owe_data",
                  "sta_is_bss_max_idle_enabled", "sta_is_wpa3_enabled",
                  "ic_get_keep_alive_time", "esp_wifi_sta_prof_is_wpa_internal",
                  "ieee80211_output_pending_eb"):
        machine.band_calls.append((name,))
    elif name == "ieee80211_align_eb" and machine.name == "ieee80211_encap_esfbuf" and a0 >= 0x1000:
        # Only ieee80211_encap_esfbuf: do what retail ieee80211_align_eb does (move the descriptor's
        # buffer back over the 802.11 header and refresh its control word), so the LLC/SNAP bytes
        # written before the call are not overwritten by the header in the observed frame.
        rd = lambda addr: int.from_bytes(cpu.mem_read(addr, 4), "little")
        desc = rd(a0 + 4)
        if desc >= 0x1000:
            cpu.mem_write(desc + 4, ((rd(desc + 4) - a1) & 0xffffffff).to_bytes(4, "little"))
            hdr_len = int.from_bytes(cpu.mem_read(a0 + 20, 2), "little")
            length = (hdr_len + int.from_bytes(cpu.mem_read(a0 + 22, 2), "little")) & 0xfff
            ctrl = (rd(desc) | 0xc0000000) & ~0x20000000 & 0xffffffff
            cpu.mem_write(desc, ((ctrl & ~0x00fff000) | (length << 12)).to_bytes(4, "little"))
        machine.band_calls.append((name, a0, a1))
    elif name in ("ieee80211_ampdu_enable", "ieee80211_ampdu_request",
                  "ieee80211_output_raw_process", "ieee80211_copy_eb_header", "ieee80211_align_eb"):
        machine.band_calls.append((name, a0, a1))
    elif name == "ieee80211_getcapinfo":
        machine.band_calls.append((name, a0))
    elif name == "ieee80211_sta_new_state":
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("osi_timer_disarm_cb", "clear_ic_key", "ic_clear_data_ifx_tx_queue",
                  "cnx_node_leave", "create_new_bss_for_sa_query_failed_sta",
                  "ieee80211_is_bufferable_mmpdu", "add_mic_ie_bip", "chm_get_chan_info",
                  "ieee80211_amsdu_send_check", "is_wapi_alloc_tx_buf"):
        machine.band_calls.append((name, a0))
    elif name in ("osi_timer_arm_cb", "ieee80211_alloc_tx_buf"):
        if name == "osi_timer_arm_cb" and machine.name == "ieee80211_mgmt_output":
            # Opt-in (ieee80211_mgmt_output cases only): MGMT_TIMER_MAGIC at MGMT_TIMER_TAG,
            # then up to three (address, u32 value) pairs that the timer-arm call stores, so
            # a case can change memory the caller re-reads after the call (addr1, the BSS
            # node, the interface mode, the txdesc word). An address of 0 ends the list.
            rd = lambda addr: int.from_bytes(cpu.mem_read(addr, 4), "little")
            if rd(arena + MGMT_TIMER_TAG) == MGMT_TIMER_MAGIC:
                for k in range(3):
                    addr = rd(arena + MGMT_TIMER_TAG + 4 + 8 * k)
                    if addr < 0x1000:
                        break
                    cpu.mem_write(addr, rd(arena + MGMT_TIMER_TAG + 8 + 8 * k).to_bytes(4, "little"))
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "ieee80211_amsdu_encap_check":
        if machine.name == "ieee80211_encap_amsdu" and a1 >= 0x1000:
            sz = int.from_bytes(cpu.mem_read(a1 + 22, 2), "little")
            if sz == 44:
                cpu.mem_write(RET_MAP["ieee80211_amsdu_encap_check"], (0).to_bytes(4, "little"))
            elif sz in (50, 46):
                cpu.mem_write(RET_MAP["ieee80211_amsdu_encap_check"], (1).to_bytes(4, "little"))
        machine.band_calls.append((name, a0, a1))
    elif name == "ieee80211_crypto_encap" and machine.name == "ieee80211_encap_esfbuf":
        # Opt-in (ieee80211_encap_esfbuf cases only): ENCAP_HDR_MAGIC at ENCAP_HDR_TAG, then a
        # u32 security-header length H. When the stubbed call returns a key, prepend H bytes as
        # the retail cipher encap does (ccmp_encap: desc->buf -= header_len, eb->len +=
        # header_len), so the caller's mesh_extra (eb+22 after minus before) is H, not 0.
        rd = lambda addr: int.from_bytes(cpu.mem_read(addr, 4), "little")
        if (rd(arena + ENCAP_HDR_TAG) == ENCAP_HDR_MAGIC and a1 >= 0x1000
                and rd(RET_MAP["ieee80211_crypto_encap"]) != 0):
            hlen = rd(arena + ENCAP_HDR_TAG + 4) & 0xffff
            desc = rd(a1 + 4)
            if desc >= 0x1000:
                cpu.mem_write(desc + 4, ((rd(desc + 4) - hlen) & 0xffffffff).to_bytes(4, "little"))
            ln = int.from_bytes(cpu.mem_read(a1 + 22, 2), "little")
            cpu.mem_write(a1 + 22, ((ln + hlen) & 0xffff).to_bytes(2, "little"))
        machine.band_calls.append((name, a0, a1))
    elif name in ("ic_trc_set_per_pkt_rate", "ieee80211_wapi_alloc_tx_buf", "ieee80211_amsdu_length_check",
                  "ieee80211_amsdu_adjust_head", "ieee80211_setup_robust_mgmtframe",
                  "ieee80211_pwrsave", "hostap_del_mac_info_from_list", "offchan_send_action_tx_status",
                  "ic_del_key_all", "ieee80211_crypto_encap"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("offchan_in_progress", "ieee80211_sta_tx_disconnect_cb"):
        machine.band_calls.append((name,))
    elif name == "ieee80211_get_robustmgtframe":
        ret = int.from_bytes(cpu.mem_read(RET_MAP["ieee80211_get_robustmgtframe"], 4), "little")
        if ret and a0 >= 0x1000:
            cpu.mem_write(a0, (arena + 0x2a00 + a1).to_bytes(4, "little"))
        machine.band_calls.append((name, a1, a2, a3))
    elif name == "wifi_get_macaddr":
        if a1 >= 0x1000:
            cpu.mem_write(a1, bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, a0 & 0xff]))
        machine.band_calls.append((name, a0))
    elif name == "ieee80211_search_node":
        machine.band_calls.append((name, a0, a1))
    elif name == "ieee80211_send_setup":
        a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
        a6 = cpu.reg_read(rv.UC_RISCV_REG_A6)
        b4 = bytes(cpu.mem_read(a4, 6)).hex() if a4 >= 0x1000 else ""
        b5 = bytes(cpu.mem_read(a5, 6)).hex() if a5 >= 0x1000 else ""
        b6 = bytes(cpu.mem_read(a6, 6)).hex() if a6 >= 0x1000 else ""
        if machine.name == "ieee80211_send_nulldata" and a1 >= 0x1000:
            # Opt-in (ieee80211_send_nulldata cases only): NULLDATA_FC_MAGIC at NULLDATA_FC_TAG,
            # then two frame-control bytes that this send_setup stub writes to the frame
            # header (eb+4 -> desc, desc+4 -> buf), as the real ieee80211_send_setup does.
            rd = lambda addr: int.from_bytes(cpu.mem_read(addr, 4), "little")
            if rd(arena + NULLDATA_FC_TAG) == NULLDATA_FC_MAGIC:
                hdr = rd(rd(a1 + 4) + 4)
                if hdr >= 0x1000:
                    cpu.mem_write(hdr, bytes(cpu.mem_read(arena + NULLDATA_FC_TAG + 4, 2)))
        machine.band_calls.append((name, a0, a1, a2, a3, b4, b5, b6))
    elif name == "ieee80211_set_tx_desc":
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name in ("ieee80211_raw_frame_sanity_check",):
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("ieee80211_classify", "ic_get_trc", "ieee80211_alloc_proberesp", "ieee80211_set_tx_pti",
                  "ieee80211_is_tx_allowed", "hostap_query_mac_in_list", "hostap_add_in_mac_list",
                  "ieee80211_deauth_construct", "ieee80211_disassoc_construct", "ieee80211_auth_construct",
                  "ieee80211_assoc_req_construct", "ieee80211_assoc_resp_construct"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("ieee80211_encap_esfbuf", "ieee80211_alloc_deauth", "ieee80211_encap_null_data",
                  "ieee80211_mgmt_output"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("get_wifi_internal_state", "cnx_node_search", "ic_tx_pkt", "ic_get_addr",
                  "ic_get_80211_tx_rate", "chm_get_band_from_chan", "ieee80211_post_hmac_tx",
                  "ieee80211_encap_keep_alive_data", "netstack_ref_cb"):
        machine.band_calls.append((name, a0))
    elif name in ("config_is_cache_tx_buf_enabled", "ftm_is_initiator_supported",
                  "ftm_is_responder_supported", "pm_is_sending_keep_alive", "ic_get_default_sched"):
        machine.band_calls.append((name,))
    elif name == "ieee80211_get_cipher_mic_len":
        val = {0: 0, 1: 4, 2: 8, 3: 8, 4: 16, 5: 8, 6: 16}.get(a0, 8)
        cpu.mem_write(RET_MAP["ieee80211_get_cipher_mic_len"], val.to_bytes(4, "little"))
        machine.band_calls.append((name, a0))
    elif name == "osi_pti_cb":
        # PTI_NO_WRITE (opt-in, hook audit): model ESP-IDF's coex_pti_get_wrapper in the default
        # sdkconfig (no CONFIG_SW_COEXIST_ENABLE / CONFIG_EXTERNAL_COEX_ENABLE): it returns 0 and does
        # not write *pti. Without the tag the hook stores a pti, as coex_pti_get does with coexistence on.
        no_write = int.from_bytes(cpu.mem_read(arena + PTI_NO_WRITE_TAG, 4), "little") == PTI_NO_WRITE_MAGIC
        if a1 >= 0x1000 and not no_write:
            cpu.mem_write(a1, bytes([(a0 * 3 + 7) & 0xff]))
        machine.band_calls.append((name, a0))
    elif name in ("osi_lock_cb", "osi_unlock_cb", "netstack_free_cb", "ic_ebuf_recycle_tx",
                  "ieee80211_recycle_cache_eb", "ic_register_net80211_tx_cb",
                  "ieee80211_vnd_ie_size.part.0", "ieee80211_vnd_ie_size", "ieee80211_vnd_lora_ie_size",
                  "wpa_cb_0"):
        machine.band_calls.append((name, a0))
    elif name in ("wifi_gpio_debug", "pp_post", "ppTxPkt"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("ic_ebuf_alloc",):
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("ieee80211_output_do",):
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name in ("chm_is_at_home_channel", "chm_get_current_band", "chm_get_current_channel",
                  "chm_get_home_channel", "wifi_is_started"):
        machine.band_calls.append((name,))
    else:
        machine.band_calls.append((name, a0, a1, a2))
