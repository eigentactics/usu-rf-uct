# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 49 callback stubs and data layout for libsmartconfig.a (102 functions across 8 members)."""
import os
import re

from unicorn import riscv_const as rv

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = ['KISS_Deal_with', 'KISS_Deal_with_ht20', 'KISS_Find_channel', 'KISS_Find_channel_direct', 'KISS_Find_channel_end', 'KISS_Find_channel_trans', 'KISS_Free_Glob_Diret', 'KISS_Free_Glob_Trans', 'KISS_Free_guide_glob', 'KISS_Get_sequ_data', 'KISS_Init_Glob_Diret', 'KISS_Init_Glob_Trans', 'KISS_Init_guide_glob', 'TOUCH_Deal_with', 'TOUCH_Find_sync_ht20', 'TOUCH_Find_sync_ht20_end.constprop.0', 'TOUCH_Find_sync_ht40', 'TOUCH_Free_glob', 'TOUCH_Free_guide_glob', 'TOUCH_Init_glob', 'TOUCH_Init_guide_glob', 'TOUCH_v2_free_glob', 'TOUCH_v2_init_glob', 'esp_esptouch_set_timeout', 'esp_esptouch_set_timeout_local', 'esp_smartconfig_fast_mode', 'esp_smartconfig_fast_mode_local', 'esp_smartconfig_get_rvd_data', 'esp_smartconfig_get_type', 'esp_smartconfig_get_version', 'esp_smartconfig_internal_set_encrypt', 'esp_smartconfig_internal_start', 'esp_smartconfig_internal_stop', 'esp_smartconfig_set_type', 'esp_smartconfig_set_type_local', 'esp_smartconfig_start_local', 'esp_smartconfig_stop_local', 'get_delay_restart_flag', 'ht40_init', 'ht40_lock_channel', 'ht40_scanning_sync_frame', 'restart_delay_cb', 'restart_delay_cb_local', 'sc_PackCallback', 'sc_add_bss', 'sc_aes_crypt_init', 'sc_channel_timer_cb', 'sc_channel_timer_cb_local', 'sc_ciper_type_transfer', 'sc_cmp_bssid_crc', 'sc_data_frame', 'sc_dec_to_bin', 'sc_decode_data', 'sc_decode_data.part.0', 'sc_free_sniffer_glob', 'sc_get_apinfo', 'sc_get_apinfo_by_ssid', 'sc_get_data_index', 'sc_get_data_len', 'sc_get_data_score', 'sc_get_encode_len', 'sc_get_encrypt_type', 'sc_get_group_index', 'sc_get_key', 'sc_get_ssid_passwd', 'sc_get_status', 'sc_group_frame', 'sc_ht40_get_qos_auth_group_info', 'sc_ieee80211_aplist_process', 'sc_ieee80211_data_extract', 'sc_init_sniffer_glob', 'sc_is_invalid_pkg', 'sc_is_sync_frame', 'sc_listen_next_channel', 'sc_os_get_time_ms', 'sc_pack_handle', 'sc_pkg_cmp', 'sc_pkg_save', 'sc_recv_callback', 'sc_recv_callback_action', 'sc_recv_callback_broadcast', 'sc_recv_callback_ht40_ctrl', 'sc_recv_callback_wps', 'sc_recv_completed', 'sc_restart_switch_channel', 'sc_set_dst_chan', 'sc_set_key', 'sc_set_mask_status', 'sc_set_state', 'sc_smartconfig_restart', 'sc_smartconfig_restart_local', 'sc_sniffer_cb', 'sc_start_frame', 'sc_system_init_done', 'sc_time_elapsed_ms_since', 'sc_try_to_replace_same_pos', 'sc_try_to_sync_pos', 'sc_uptime_ms', 'sc_wifi_scan_done', 'sc_zero_ssid', 'set_delay_restart_flag', 'smartconfig_get_status', 'chm_get_band_from_chan', 'esp_crc8', 'esp_wifi_clear_ap_list', 'esp_wifi_disconnect', 'esp_wifi_get_mode', 'esp_wifi_ipc_internal', 'esp_wifi_promiscuous_scan_start', 'esp_wifi_scan_stop', 'esp_wifi_set_channel', 'esp_wifi_set_promiscuous', 'esp_wifi_set_promiscuous_filter', 'esp_wifi_set_promiscuous_rx_cb', 'putchar', 'puts', 'sc_printf', 'strcmp', 'osi_slot_0', 'osi_slot_4', 'osi_slot_8', 'osi_slot_12', 'osi_slot_16', 'osi_slot_20', 'osi_slot_24', 'osi_slot_28', 'osi_slot_32', 'osi_slot_36', 'osi_slot_40', 'osi_slot_44', 'osi_slot_48', 'osi_slot_52', 'osi_slot_56', 'osi_slot_60', 'osi_slot_64', 'osi_slot_68', 'osi_slot_72', 'osi_slot_76', 'osi_slot_80', 'osi_slot_84', 'osi_slot_88', 'osi_slot_92', 'osi_slot_96', 'osi_slot_100', 'osi_slot_104', 'osi_slot_108', 'osi_slot_112', 'osi_slot_116', 'osi_slot_120', 'osi_slot_124', 'osi_slot_128', 'osi_slot_132', 'osi_slot_136', 'osi_slot_140', 'osi_slot_144', 'osi_slot_148', 'osi_slot_152', 'osi_slot_156', 'osi_slot_160', 'osi_slot_164', 'osi_slot_168', 'osi_slot_172', 'osi_slot_176', 'osi_slot_180', 'osi_slot_184', 'osi_slot_188', 'osi_slot_192', 'osi_slot_196', 'osi_slot_200', 'osi_slot_204', 'osi_slot_208', 'osi_slot_212', 'osi_slot_216', 'osi_slot_220', 'osi_slot_224', 'osi_slot_228', 'osi_slot_232', 'osi_slot_236', 'osi_slot_240', 'osi_slot_244', 'osi_slot_248', 'osi_slot_252', 'osi_slot_256', 'osi_slot_260', 'osi_slot_264', 'osi_slot_268', 'osi_slot_272', 'osi_slot_276', 'osi_slot_280', 'osi_slot_284', 'osi_slot_288', 'osi_slot_292', 'osi_slot_296', 'osi_slot_300', 'osi_slot_304', 'osi_slot_308', 'osi_slot_312', 'osi_slot_316', 'osi_slot_320', 'osi_slot_324', 'osi_slot_328', 'osi_slot_332', 'osi_slot_336', 'osi_slot_340', 'osi_slot_344', 'osi_slot_348', 'osi_slot_352', 'osi_slot_356', 'osi_slot_360', 'osi_slot_364', 'osi_slot_368', 'osi_slot_372', 'osi_slot_376', 'osi_slot_380', 'osi_slot_384', 'osi_slot_388', 'osi_slot_392', 'osi_slot_396', 'osi_slot_400', 'osi_slot_404', 'osi_slot_408', 'osi_slot_412', 'osi_slot_416', 'osi_slot_420', 'osi_slot_424', 'osi_slot_428', 'osi_slot_432', 'osi_slot_436', 'osi_slot_440', 'osi_slot_444', 'osi_slot_448', 'osi_slot_452', 'osi_slot_456', 'osi_slot_460', 'osi_slot_464', 'osi_slot_468', 'osi_slot_472', 'osi_slot_476', 'osi_slot_480', 'osi_slot_484', 'osi_slot_488', 'osi_slot_492', 'osi_slot_496', 'osi_slot_500', 'osi_slot_504', 'osi_slot_508', 'sc_fp_0', 'sc_fp_4', 'sc_fp_8', 'sc_fp_12', 'sc_fp_16', 'sc_fp_20', 'sc_fp_24', 'sc_fp_28', 'sc_fp_32', 'sc_fp_36', 'sc_fp_40', 'sc_fp_44', 'sc_fp_48', 'sc_fp_52', 'sc_fp_56', 'sc_fp_60']
ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

LAYOUT = {'AK_Group_bssid': [['.data.AK_Group_bssid'], 8192, 6], 'CHANGE_CH_FREQ': [['.data.CHANGE_CH_FREQ'], 8200, 4], 'ET_Broadcast_bssid': [['.data.ET_Broadcast_bssid'], 8204, 6], 'ET_Multicast_bssid': [['.data.ET_Multicast_bssid'], 8212, 6], 'KissRes_ht20_timer': [['.bss.KissRes_ht20_timer'], 8220, 20], 'Restart_delay_timer': [['.bss.Restart_delay_timer'], 8240, 20], 'SC_TAG': [['.data.SC_TAG'], 8260, 4], 'SnifGlob': [['.bss.SnifGlob'], 8264, 32], 'TouchRestart_ht20_timer': [['.bss.TouchRestart_ht20_timer'], 8296, 20], 'TouchRestart_ht40_timer': [['.bss.TouchRestart_ht40_timer'], 8316, 20], 'TouchUdpTimer': [['.bss.TouchUdpTimer'], 8336, 20], 'br_addr': [['.data.br_addr'], 8356, 6], 'channel_timer': [['.bss.channel_timer'], 8364, 20], 'g_ET_TimeOut': [['.data.g_ET_TimeOut'], 8384, 4], 'g_SC_Select': [['.data.g_SC_Select'], 8388, 4], 'g_change_ap': [['.bss.g_change_ap'], 8392, 4], 'g_channel_timer_init': [['.bss.g_channel_timer_init'], 8396, 4], 'g_config_data': [['.bss.g_config_data'], 8400, 4], 'g_encrypt_enable': [['.bss.g_encrypt_enable'], 8404, 4], 'g_pwd_max_len': [['.data.g_pwd_max_len'], 8408, 4], 'g_sc_data': [['.bss.g_sc_data'], 8412, 4], 'g_sync_len_min': [['.data.g_sync_len_min'], 8416, 4], 'g_sync_min': [['.data.g_sync_min'], 8420, 4], 'g_touch_timeout': [['.data.g_touch_timeout'], 8424, 4], 'ht40_channel': [['.bss.ht40_channel'], 8428, 15], 'ht40_channel_filter': [['.bss.ht40_channel_filter'], 8444, 15], 'ht40_filter': [['.bss.ht40_filter'], 8460, 4], 'ht40_qos': [['.bss.ht40_qos'], 8464, 4], 'ht40_rssi_high': [['.bss.ht40_rssi_high'], 8468, 4], 'ht40_rssi_low': [['.bss.ht40_rssi_low'], 8472, 4], 'ht40_sc_frame_cnt': [['.bss.ht40_sc_frame_cnt'], 8476, 64], 'ht40_state': [['.bss.ht40_state'], 8540, 4], 'ht40_timestamp': [['.bss.ht40_timestamp'], 8544, 4], 'libsc_reversion_git': [['.data.libsc_reversion_git'], 8548, 4], 'lock_type': [['.bss.lock_type'], 8552, 8], 'mt_addr': [['.data.mt_addr'], 8560, 6], 'pAKGuideGlob': [['.bss.pAKGuideGlob'], 8568, 4], 'pAPListHead': [['.bss.pAPListHead'], 8572, 4], 'pAPListTral': [['.bss.pAPListTral'], 8576, 4], 'pAkDiret': [['.bss.pAkDiret'], 8580, 4], 'pAkTrans': [['.bss.pAkTrans'], 8584, 4], 'pCHListHead': [['.bss.pCHListHead'], 8588, 4], 'pCHListTral': [['.bss.pCHListTral'], 8592, 4], 'pETGuideGlob': [['.bss.pETGuideGlob'], 8596, 4], 'pTouchGlob': [['.bss.pTouchGlob'], 8600, 4], 'psni_info': [['.bss.psni_info'], 8604, 4], 'restart_ht20_timer': [['.bss.restart_ht20_timer'], 8608, 20], 'restart_ht40_timer': [['.bss.restart_ht40_timer'], 8628, 20], 'weixin_timer': [['.bss.weixin_timer'], 8648, 20], 'zero_mac': [['.bss.zero_mac'], 8668, 6], 'sc_aes_key': [['.bss.aes_key', '.bss.sc_aes_key', '.data.sc_aes_key'], 8676, 32], 'sc_enc_evt': [['.bss.enc_evt', '.bss.sc_enc_evt', '.data.sc_enc_evt'], 8708, 216], 'sc_restart_flag': [['.bss.restart_flag', '.bss.sc_restart_flag', '.data.sc_restart_flag'], 8924, 1], 'sc_v2_fixed_delta': [['.bss.fixed_delta.2', '.bss.sc_v2_fixed_delta', '.data.sc_v2_fixed_delta'], 8928, 4], 'sc_v2_lock_start': [['.bss.lock_start.0', '.bss.sc_v2_lock_start', '.data.sc_v2_lock_start'], 8932, 4], 'sc_v2_mask_data': [['.bss.mask_data', '.bss.sc_v2_mask_data', '.data.sc_v2_mask_data'], 8936, 1], 'sc_v2_mask_ssid': [['.bss.mask_ssid.1', '.bss.sc_v2_mask_ssid', '.data.sc_v2_mask_ssid'], 8940, 1], 'sc_sScanTime': [['.data.sScanTime', '.bss.sc_sScanTime', '.data.sc_sScanTime'], 8944, 1], 'sc_sScanTimeMax': [['.data.sScanTimeMax', '.bss.sc_sScanTimeMax', '.data.sc_sScanTimeMax'], 8948, 1], 'SC_EVENT': [[], 8952, 4], 'DATA_RSSI_BEAR': (['.rodata.DATA_RSSI_BEAR'], 8960, 16), 'RSSI_BEAR': (['.rodata.RSSI_BEAR'], 8976, 16), 'RSSI_MIN': (['.rodata.RSSI_MIN'], 8992, 16), 'SC_VERSION': (['.rodata.SC_VERSION'], 9008, 16), 'sc_fixed_offset': (['.rodata.sc_fixed_offset'], 9024, 16), 'sc_sync_frame': (['.rodata.sc_sync_frame'], 9040, 16)}

# Retail const objects the verifier links into arena slots (LAYOUT entries whose
# section is .rodata.*), with their pinned contents. Every case writes these bytes
# there: the fixture used to fill them with its generic byte pattern, which gave
# retail a sync-length table, ESP-Touch v2 offset table and RSSI tables that do not
# exist (the C keeps its own literal copies of some of them), so a case that matched
# a made-up table entry was outside the input domain. sc_sync_frame is 18 bytes
# (nine u16 lengths ending in 0); its slot spans the next two bytes.
RODATA = {
    "DATA_RSSI_BEAR": bytes.fromhex("12"),
    "RSSI_BEAR": bytes.fromhex("12"),
    "RSSI_MIN": bytes.fromhex("ab"),
    "SC_VERSION": bytes.fromhex("56332e302e3300"),
    "sc_fixed_offset": bytes.fromhex("24242c2c383834343834"),
    "sc_sync_frame": bytes.fromhex("180480008100820083008400850086000000"),
}

ARITY = {
    # Raised by the arity sweep (verifier-audit-02/arity): _event_post(base, id, data, size, ticks) (wifi_os_adapter.h);
    # sc_get_data_score / sc_try_to_sync_pos: the registers retail callers set and the callee reads.
    "osi_slot_180": 5,
    "sc_get_data_score": 6,
    "sc_try_to_sync_pos": 5,
    "TOUCH_Init_glob": 0,
    # void(void): retail sc_airkiss.o writes a1 (li a1,1 / lw a1) and a0 (li a0) on every
    # path before reading them, so incoming a0/a1 are dead (string_audit, KISS_Find_channel_direct).
    "KISS_Init_Glob_Diret": 0,
    # Callees whose later argument registers the default two-register record missed.
    # ht40_scanning_sync_frame(filter, rssi, length, channel) reads a0..a3; its only
    # caller is sc_recv_callback_ht40_ctrl (+0xbc). sc_pkg_cmp and sc_pkg_save read the
    # length in a4; their only callers are sc_recv_callback_ht40_ctrl and
    # sc_recv_callback_broadcast.
    "ht40_scanning_sync_frame": 4,
    "sc_pkg_cmp": 5,
    "sc_pkg_save": 5,
    "sc_data_frame": 1,
    "sc_group_frame": 1,
    "sc_start_frame": 1,
    "sc_get_data_index": 1,
    "sc_get_group_index": 1,
    "sc_recv_completed": 1,
    "sc_get_ssid_passwd": 1,
    "sc_dec_to_bin": 1,
    "esp_wifi_clear_ap_list": 0,
    "esp_wifi_disconnect": 0,
    "esp_wifi_scan_stop": 0,
    "sc_system_init_done": 0,
    "sc_uptime_ms": 0,
    "sc_add_bss": 1,
    "sc_smartconfig_restart": 1,
    "sc_channel_timer_cb": 1,
    # No argument register is read (retail sc_get_encode_len writes a0 before it reads it; the
    # seven frees load a0 from their global first; calleeargs_live.json lists none for any of
    # them): a recorded a0/a1 would be dead caller state, which the snowball 06 searches turned
    # into false divergences (sc_recv_completed, esp_smartconfig_stop_local).
    "sc_get_encode_len": 0,
    "KISS_Free_Glob_Trans": 0,
    "KISS_Free_Glob_Diret": 0,
    "KISS_Free_guide_glob": 0,
    "TOUCH_Free_glob": 0,
    "TOUCH_Free_guide_glob": 0,
    "TOUCH_v2_free_glob": 0,
    "sc_free_sniffer_glob": 0,
    "sc_get_apinfo": 1,
    "sc_zero_ssid": 1,
    "osi_slot_72": 0,
    "osi_slot_76": 0,
    "osi_slot_340": 0,
    "chm_get_band_from_chan": 1,
    "esp_wifi_get_mode": 1,
    "esp_wifi_set_promiscuous": 1,
    "esp_wifi_set_promiscuous_filter": 1,
    "esp_wifi_set_promiscuous_rx_cb": 1,
    "osi_slot_84": 1,
    "osi_slot_88": 1,
    "osi_slot_176": 1,
    "osi_slot_228": 1,
    "osi_slot_232": 1,
    "osi_slot_360": 1,
    "osi_slot_372": 1,
    "esp_crc8": 2,
    "esp_wifi_ipc_internal": 2,
    "esp_wifi_promiscuous_scan_start": 2,
    "esp_wifi_set_channel": 2,
    "osi_slot_224": 3,
    "osi_slot_220": 3,
}

# Opt-in per-target arity overrides (target name -> {callee: n}): only the listed
# target records a different number of argument registers for that callee; every
# other target's stream and observations are unchanged.
#  sc_ht40_get_qos_auth_group_info -> sc_os_get_time_ms: 0. sc_os_get_time_ms
#    (sc_esptouch_v2.o) reads neither a0 nor a1 before calling sc_uptime_ms, which
#    is arity 0 above, so the recorded values would be dead caller state.
#  TOUCH_Find_sync_ht20_end.constprop.0 -> osi_slot_180 (_event_group_wait_bits): 4.
#    Retail passes (SC_EVENT, 1, 0, 0, UINT32_MAX) at 0x37c..0x390; a2 (clear on
#    exit) and a3 (wait for all) decide the wait semantics.
#  TOUCH_Find_sync_ht20 -> osi_slot_180: 4. Retail passes (SC_EVENT, 1, 0, 0, -1) at
#    0x8e8..0x8fc (`li a4,-1`, `li a3,0`, `li a2,0`, `li a1,1`, then `jalr a5`).
#  TOUCH_Deal_with -> osi_slot_180 (_event_post): 5. Retail posts SC_EVENT_GOT_SSID_PSWD
#    as (SC_EVENT, 2, event, 116 or 216, portMAX_DELAY): `li a4,-1`, `li a3,116`
#    (or 216 for sc_enc_evt), `addi a2,sp,44` (or the sc_enc_evt address), `li a1,2`,
#    then `jalr s0` with s0 = g_osi_funcs_p[180/4], at 0x9d0..0xa08 (HT40) and from
#    0x1700 (HT20).
TARGET_ARITY = {
    "sc_ht40_get_qos_auth_group_info": {"sc_os_get_time_ms": 0},
    "TOUCH_Find_sync_ht20_end.constprop.0": {"osi_slot_180": 4},
    # KISS_Find_channel_end: retail sets a2 = 0 for the timer setfn (+0x2ae) and
    # a2 = a3 = 0 for the event wait (+0x36a/+0x36c); record them.
    "KISS_Find_channel_end": {"osi_slot_236": 3, "osi_slot_180": 4},
    "TOUCH_Find_sync_ht20": {"osi_slot_180": 4},
    "TOUCH_Deal_with": {"osi_slot_180": 5},
}

# Per-target return models (target name -> {callee: model}): only the listed target gets a
# computed return value instead of the constant RET_MAP slot. None remain: esp_crc8 is modelled for
# every wave49 target (observe, crc8_rom), retiring the sc_cmp_bssid_crc entry and TOUCH_Deal_with's
# CRC8_MODEL opt-in (C3 snowball 07, 2026-12-18). A CRC8_MODEL word left in a case's esp_crc8 slot is
# ignored.
# esp_crc8 is the C3 ROM's (esp32c3.rom.ld: esp_crc8 = 0x40000640; rev3 ROM ELF 0x4004a3ee:
# `li a5,0`, per byte `xor a5,a5,a4`, eight times `srli a5,a5,1` with `xori a5,a5,-116` when the
# low bit was set), i.e. CRC-8/MAXIM, reflected poly 0x8c, init 0, over a1 bytes at a0. The ROM
# loops over all of a1 (`add a1,a1,a0`, then `bne a0,a1`), so the length is not truncated to a byte
# (tools/test_wave49_crc8.py). The ESP-Touch phone apps compute the same CRC over each data byte and
# its index, the SSID and the BSSID, so whole frame sequences decode.
CRC8_MODEL = 0x38435243  # "CRC8" (retired opt-in marker; existing cases still carry it)


def _crc8_maxim(data):
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8C if crc & 1 else crc >> 1
    return crc


def crc8_rom(cpu, a0, a1):
    return _crc8_maxim(bytes(cpu.mem_read(a0, a1))) if a1 else 0


TARGET_RETURN_MODEL = {}

# Opt-in per-target buffer recording (target name -> {callee: (pointer register,
# length register, cap)}): the call record also carries the bytes the callee is given.
#  TOUCH_Deal_with -> osi_slot_180: the posted smartconfig_event_got_ssid_pswd_t
#    (a2, a3 bytes): SSID, password, bssid_set, BSSID, type and the phone's IP, which
#    the default record (SC_EVENT, 2) did not observe.
TARGET_CALL_BUFFER = {
    "TOUCH_Deal_with": {"osi_slot_180": (2, 3, 216)},
}


# Opt-in per-target input-buffer recording (target name -> {callee: max bytes}): for
# the listed target the call record also carries the a1 bytes at a0 (capped), the
# data the callee actually reads. Every other target's trace is unchanged.
#  KISS_Get_sequ_data -> esp_crc8: esp_crc8(buf, len) reads len bytes of the
#    on-stack crc_data block the body assembles at sp+24..sp+28 (retail stores at
#    0x142..0x15a, 0x264..0x27a, 0x2a0..0x2a8, 0x30e..0x31e, 0x37a..0x386, 0x3fc..0x410
#    and 0x42e..0x43e, then `addi a0,sp,24` with a1 = 2..5).
TARGET_CALL_BYTES = {
    "KISS_Get_sequ_data": {"esp_crc8": 8},
}

# Per-target real callees (target name -> callee names): for the listed target only, these
# libsmartconfig callees are linked as the retail bodies, not stubbed, in both images
# (verify.build: retail.o keeps their sections; the candidate gets the same retail sections from
# w49real.o), so the grade stays on the target's own body (C3 snowball 07, coordinator approval
# 2026-12-19).
#  sc_get_ssid_passwd -> sc_decode_data (+ .part.0, both in sc_esptouch_v2.o, sc_get_ssid_passwd its
#    only caller): pure over g_config_data's table and its arguments. It fills the caller's group
#    buffer that the CRC checks at +0x7ba, +0x966 and +0xe60 read; a stub that writes nothing leaves
#    that buffer zero, whose CRC-8 is 0, so those checks could never fail.
#  sc_recv_completed -> sc_decode_data.part.0 (sc_esptouch_v2.o): the same decoder fills the header
#    buffer (sp+40..45) the CRC check at +0x14c / +0x758 and the field writes at +0x262 / +0x862
#    read. The buffer starts as a 7-byte zero .rodata copy (+0x2a) that only the decoder ORs into,
#    so with a stub every header is zero, its CRC-8 is 0 and the band field is 0.
#  sc_recv_completed -> sc_cmp_bssid_crc (sc_ieee80211.o, KEEP_REAL_MEMBERS): its result is a
#    function of the scan list (pAPListHead), g_config_data's table, lock_type, g_change_ap and the
#    CRC argument; real, the node it returns is the one retail returns for that state (coordinator
#    2026-12-19). Its own stub callees (esp_wifi_set_channel, chm_get_band_from_chan, esp_crc8) are
#    checked against STUB_RETURNS as the target's (targets._w49_stub_domain).
#  sc_recv_callback_broadcast -> sc_data_frame, sc_get_data_index, sc_group_frame, sc_start_frame and
#    sc_get_group_index (sc_esptouch_v2.o, KEEP_REAL_MEMBERS; audit A-1222-full): each takes the body's
#    s1 = packet length - row offset (u16; +0x280, passed in a0 at +0x28a, +0x298, +0x58e, +0x59a,
#    +0x63c). The first three are pure functions of it; sc_start_frame also reads and writes the group
#    count g_config_data+0xa37 (and reads +0xa39), and sc_get_group_index calls it. Stubbed, a case could
#    pair a data index or frame kind with an s1 that never yields it (data index 0 or 9, which no s1
#    gives); real, every result is the one retail computes from the case's own packet and row.
KEEP_REAL = {
    "sc_get_ssid_passwd": frozenset({"sc_decode_data", "sc_decode_data.part.0"}),
    "sc_recv_completed": frozenset({"sc_decode_data.part.0", "sc_cmp_bssid_crc"}),
    "sc_recv_callback_broadcast": frozenset({"sc_data_frame", "sc_get_data_index", "sc_group_frame",
                                             "sc_start_frame", "sc_get_group_index"}),
}
# Sections of the target's own member that both images keep (w49real.o); () when every real callee
# comes from another member (KEEP_REAL_MEMBERS).
KEEP_REAL_SECTIONS = {
    "sc_get_ssid_passwd": (".text.sc_decode_data", ".text.sc_decode_data.part.0", ".bss.g_config_data"),
    "sc_recv_completed": (".text.sc_decode_data.part.0", ".bss.g_config_data"),
    "sc_recv_callback_broadcast": (),
}
# Real callees local to the member (a compiler clone) that the candidate names: global in w49real.o.
KEEP_REAL_GLOBALIZE = {
    "sc_recv_completed": ("sc_decode_data.part.0",),
}
# Real callees from another member (target -> {member: sections}); linked into both images.
KEEP_REAL_MEMBERS = {
    "sc_recv_completed": {"sc_ieee80211.o": (".text.sc_cmp_bssid_crc", ".rodata.sc_cmp_bssid_crc.str1.4")},
    # g_config_data's own section comes along: sc_start_frame addresses it through its member's anchor,
    # and the LAYOUT rule places it at the arena slot the body's g_config_data resolves to.
    "sc_recv_callback_broadcast": {"sc_esptouch_v2.o": (
        ".text.sc_data_frame", ".text.sc_get_data_index", ".text.sc_group_frame", ".text.sc_start_frame",
        ".text.sc_get_group_index", ".rodata.sc_start_frame.str1.4", ".bss.g_config_data")},
}


def stub_asm(selected):
    lines = ['.section .wave49_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w49_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


# The OSI allocator stubs (calloc/malloc/zalloc slots 360, 368, 372) hand out zeroed
# blocks from this arena window, bumping and wrapping within it. It used to start at
# +0x3900, where several case blocks place their AP nodes, so allocations overwrote
# case data. No wave49 case writes this window (test_wave49_domain.py).
ALLOC_BASE, ALLOC_END = 0x100, 0x580

# Opt-in per-allocation failure (C3 snowball 07; coordinator approval 2026-12-19): when the case's
# arena holds ALLOC_FAIL_MAGIC at ALLOC_FAIL_OFF, the next word is a mask and the allocation stubs
# (osi slots 360/368/372) fail the n-th allocation of the run (n from 0) when bit n is set, whatever
# their result slot says. Allocation failure is in domain per call (callee returns are real values,
# resource exhaustion included). Read once per run (verify.Machine.run), so code under test cannot
# change it. No case without the magic is affected (none of the 2243 wave49 cases holds it).
ALLOC_FAIL_OFF, ALLOC_FAIL_MAGIC = 0x2368, b"W49F"


# Stub results the real callees can return to libsmartconfig, from retail (tools/stub_retsets.py:
# reaching definitions of a0 at every exit over the pinned archives, following calls, tail calls
# and ieee80211_ioctl handler sets; our graded C agrees). 0x102 a callee returns only for a NULL
# pointer argument is excluded where libsmartconfig always passes a stack address. A case whose
# body calls one of these with a result outside its set is beyond domain (targets._w49_stub_domain).
_IOCTL = (0, 0xffffffff, 0x101, 0x102, 0x3001, 0x3012, 0x3014)
STUB_RETURNS = {
    "esp_wifi_scan_stop": _IOCTL + (0x3002, 0x3006),
    "esp_wifi_clear_ap_list": _IOCTL + (0x3002, 0x3005),
    "esp_wifi_disconnect": _IOCTL + (0x3002,),
    "esp_wifi_set_promiscuous": (0, 0x3001),
    "esp_wifi_set_promiscuous_filter": (0, 0x3001),
    "esp_wifi_set_promiscuous_rx_cb": (0, 0x3001),
    "esp_wifi_promiscuous_scan_start": _IOCTL + (0x3006,),
    "esp_wifi_set_channel": _IOCTL + (0x3002,),
    "esp_wifi_ipc_internal": (0, 0x101, 0x102, 0x3001, 0x3012, 0x3014, 0xffffffff),
    "esp_wifi_get_mode": (0, 0x3001),
}
# Modelled for every wave49 target (C3 snowball 07, coordinator approval 2026-12-18):
# esp_crc8 is the ROM CRC-8/MAXIM of its input; chm_get_band_from_chan returns 1 (the C3's is pure
# and ignores its argument); esp_wifi_get_mode stores the Wi-Fi mode at *a0 when it returns 0 —
# STA, or the case's opt-in mode (MODE_OFF/MODE_MAGIC, read once per run).
WIFI_MODES = (0, 1, 2, 3)  # wifi_mode_t NULL, STA, AP, APSTA
MODE_OFF, MODE_MAGIC = 0x2370, b"W49M"


def mode_snapshot(memory):
    if bytes(memory[MODE_OFF:MODE_OFF + 4]) != MODE_MAGIC:
        return 1
    return int.from_bytes(memory[MODE_OFF + 4:MODE_OFF + 8], "little")


def alloc_fail_snapshot(memory):
    if bytes(memory[ALLOC_FAIL_OFF:ALLOC_FAIL_OFF + 4]) != ALLOC_FAIL_MAGIC:
        return 0
    return int.from_bytes(memory[ALLOC_FAIL_OFF + 4:ALLOC_FAIL_OFF + 8], "little")


# Coordinator domain ruling (2026-11-29): g_osi_funcs_p == NULL and a NULL _log_write slot
# (+332) are outside every libsmartconfig body's domain. esp_wifi_init installs both, with a
# non-NULL log slot, before SmartConfig can run. Cases in that state still run and compare
# (they show the C's own NULL guards match retail) but are labelled beyond-domain, so their
# branch outcomes do not count (domain_label.py). The fixture keeps g_osi_funcs_p at
# arena+0x840 and its table at arena+0x2500.
OSI_PTR_OFF, OSI_TBL_OFF = 0x840, 0x2500
BEYOND_OSI = "NULL OSI adapter / log slot: esp_wifi_init installs both"


def adapter_cleared(memory, arena=0x400000):
    """True when a case's arena leaves g_osi_funcs_p NULL or its +332 log slot NULL."""
    word = lambda off: int.from_bytes(memory[off:off + 4], "little")
    ptr = word(OSI_PTR_OFF)
    return ptr == 0 or (ptr == arena + OSI_TBL_OFF and word(OSI_TBL_OFF + 332) == 0)


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


_LOG_SPEC = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?(hh|h|ll|l|z|j|t)?([diouxXcspfgeEG%])")
# Log sinks: index of the format argument (None: a0 is the whole text or a
# character). osi_slot_332 is _log_write(level, tag, format, ...).
_LOG_FORMAT_ARG = {"osi_slot_332": 2, "sc_printf": 0, "puts": None, "putchar": None}


def _strict_log(machine, callback, cpu):
    """C3_STRICT_LOGS: the call's text and decoded arguments, shaped like the
    shared wifi_log record so the strict-report tooling can read it."""
    regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
    sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
    fmt_arg = _LOG_FORMAT_ARG[callback]
    if fmt_arg is None:
        text = chr(regs[0] & 0xff) if callback == "putchar" else machine.c_string(regs[0], 512)
        return ("wifi_log", callback, 0, 0, text, ())
    fmt = machine.c_string(regs[fmt_arg], 512)
    slot = fmt_arg + 1

    def word():
        nonlocal slot
        value = regs[slot] if slot < 8 else int.from_bytes(cpu.mem_read(sp + 4 * (slot - 8), 4), "little")
        slot += 1
        return value

    values = []
    for match in _LOG_SPEC.finditer(fmt):
        length, conv = match.group(1) or "", match.group(2)
        if conv == "%":
            continue
        if length == "ll":
            slot += slot & 1
            low, high = word(), word()
            values.append(low | high << 32)
        elif conv == "s":
            values.append(machine.c_string(word()))
        else:
            values.append(word())
    level = regs[0] if callback == "osi_slot_332" else 0
    tag = machine.c_string(regs[1]) if callback == "osi_slot_332" else ""
    return ("wifi_log", callback, level, tag, fmt, tuple(values))


# Re-entrant application log hook (C3 snowball 07, coordinator approval 2026-12-19; opt-in): for
# these targets a case may carry `log_hook` (targets.sc_chain_cases, from a stored sc_chains case):
# {"ordinal": n, "writes": [[arena_off, hex], ...], "freed": [[lo_off, hi_off], ...]}. At the n-th
# _log_write (osi_slot_332) of the run, the hook's recorded effect is applied: the arena writes a
# real esp_smartconfig_internal_stop (and _start) made when an app vprintf hook ran them inline on
# the Wi-Fi task at that call (sc_pipeline.py records and strict replay re-derives them). The
# blocks those transitions freed and did not hand out again become fail-closed: any later access
# to them stops the run as a use after free (verify.Machine.run raises), never a normal outcome.
LOG_HOOK_TARGETS = frozenset({"sc_recv_callback_broadcast"})


def _log_hook(machine, cpu, arena):
    hook = getattr(machine, "_w49_hook", None)
    if not hook:
        return
    machine._w49_log_n += 1
    if machine._w49_log_n != hook["ordinal"]:
        return
    for off, data in hook["writes"]:
        cpu.mem_write(arena + int(off, 16) if isinstance(off, str) else arena + off, bytes.fromhex(data))
    from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_WRITE

    def freed(uc_, access, address, size, value, user_data):
        if getattr(machine, "_w49_uaf", None) is None:
            machine._w49_uaf = (address, uc_.reg_read(rv.UC_RISCV_REG_PC), "write" if access == UC_MEM_WRITE else "read")
        uc_.emu_stop()
        return True

    for lo, hi in hook["freed"]:
        machine._w49_uaf_hooks.append(cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, freed,
                                                   begin=arena + lo, end=arena + hi - 1))


def _fixture_alloc(machine, cpu, arena, slot, step):
    """One allocation from the fixture window for allocator slot `slot`: `step` zeroed bytes, or 0
    when the slot's result word is 0 or the case's ALLOC_FAIL mask fails this allocation (the run's
    n-th, counted over every allocation the run makes, modelled ones included)."""
    base = _u32(cpu, RET_MAP[slot])
    n = getattr(machine, "_w49_alloc_n", 0)
    machine._w49_alloc_n = n + 1
    if n < 32 and (getattr(machine, "_w49_alloc_fail", 0) >> n) & 1:
        base = 0
    if base == 0:
        return 0
    bump = getattr(machine, "_w49_bump", 0)
    addr = arena + ALLOC_BASE + bump
    if addr + step > arena + ALLOC_END:
        addr = arena + ALLOC_BASE
        bump = 0
    machine._w49_bump = bump + step
    cpu.mem_write(addr, b"\x00" * step)
    return addr


# Allocating init bodies as stubbed callees. The stubs used to do nothing, so a case that reached the
# call with the global NULL kept it NULL, which the real body never leaves on success. Each model
# follows its pinned body: when the global is already set it returns (the bodies' own log call on
# that path is not recorded); otherwise it makes one zeroed _wifi_calloc(size, 1) (OS adapter slot
# 368), stores the result in the global and, on success, writes the body's initial bytes. The block
# comes from the fixture allocator window at its full size (rounded to 16, past the window's usual
# 0x180 cap) and counts as one allocation of the run (the shared allocator counter and its
# ALLOC_FAIL mask). The models record no inner calls. Allocation-failure path not modelled: no new
# case fails these allocations.
#  TOUCH_Init_glob (sc_esptouch.o; callers TOUCH_Find_sync_ht20, _ht40, TOUCH_Find_sync_ht20_end
#    .constprop.0): pTouchGlob, 420 bytes, +118 = 0xff.
#  KISS_Init_Glob_Trans (sc_airkiss.o; caller KISS_Find_channel_end): pAkTrans, 216 bytes.
#  KISS_Init_Glob_Diret (sc_airkiss.o; caller KISS_Find_channel_direct): pAkDiret, 216 bytes.
#  KISS_Init_guide_glob (sc_airkiss.o; caller esp_smartconfig_start_local): pAKGuideGlob, 34 bytes.
# tools/test_wave49_touch_glob.py runs each pinned body in Unicorn against its model.
TOUCH_GLOB_SIZE, TOUCH_GLOB_INIT = 420, ((118, 0xff),)
INIT_MODELS = {
    "TOUCH_Init_glob": ("pTouchGlob", lambda: (TOUCH_GLOB_SIZE, TOUCH_GLOB_INIT)),
    "KISS_Init_Glob_Trans": ("pAkTrans", lambda: (216, ())),
    "KISS_Init_Glob_Diret": ("pAkDiret", lambda: (216, ())),
    "KISS_Init_guide_glob": ("pAKGuideGlob", lambda: (34, ())),
}


def _init_glob(machine, cpu, arena, callee):
    glob, shape = INIT_MODELS[callee]
    size, init = shape()
    slot = arena + LAYOUT[glob][1]
    if _u32(cpu, slot):
        return
    block = _fixture_alloc(machine, cpu, arena, "osi_slot_368", (size + 15) & ~15)
    cpu.mem_write(slot, block.to_bytes(4, "little"))
    if block:
        for off, value in init:
            cpu.mem_write(block + off, bytes([value]))


def _touch_init_glob(machine, cpu, arena):
    _init_glob(machine, cpu, arena, "TOUCH_Init_glob")


def observe(machine, callback, arena, cpu, rv_mod):
    if callback == "osi_slot_332":
        _log_hook(machine, cpu, arena)
    if callback in _LOG_FORMAT_ARG:
        # _log_write (osi_slot_332) is decoded by the shared strict hook in verify.py.
        if os.environ.get("C3_STRICT_LOGS") == "1" and callback != "osi_slot_332":
            machine.band_calls.append(_strict_log(machine, callback, cpu))
            machine.log_sites.append(cpu.reg_read(rv.UC_RISCV_REG_RA))
        else:
            machine.band_calls.append((callback,))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    if callback == "strcmp":
        s0 = bytes(cpu.mem_read(a0, 64)).split(b"\x00", 1)[0] if a0 >= 0x10000 else b""
        s1 = bytes(cpu.mem_read(a1, 64)).split(b"\x00", 1)[0] if a1 >= 0x10000 else b""
        res = 0 if s0 == s1 else (-1 if s0 < s1 else 1)
        cpu.reg_write(rv.UC_RISCV_REG_A0, res & 0xffffffff)
        return
    target = getattr(machine, "name", None)
    n = TARGET_ARITY.get(target, {}).get(callback, ARITY.get(callback, 2))
    regs = [a0, a1, a2, a3][:n]
    if n > 4:
        regs += [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(4, n)]
    buf = TARGET_CALL_BUFFER.get(target, {}).get(callback)
    if buf is not None:
        ptr, size = cpu.reg_read(rv.UC_RISCV_REG_A0 + buf[0]), cpu.reg_read(rv.UC_RISCV_REG_A0 + buf[1])
        data = bytes(cpu.mem_read(ptr, min(size, buf[2]))) if ptr >= 0x10000 else b""
    regs = ["SP" if 0x700000 <= r <= 0x900000 else r for r in regs]
    cap = TARGET_CALL_BYTES.get(target, {}).get(callback)
    if cap is not None:
        regs.append(bytes(cpu.mem_read(a0, min(a1, cap))) if a0 >= 0x10000 else b"")
    if buf is not None:
        regs.append(data)
    machine.band_calls.append((callback, *regs))
    if callback in ("osi_slot_360", "osi_slot_368", "osi_slot_372"):
        cpu.reg_write(rv.UC_RISCV_REG_A0, _fixture_alloc(machine, cpu, arena, callback, max(32, min(0x180, (a0 + 15) & ~15))))
        return
    if callback in INIT_MODELS:
        _init_glob(machine, cpu, arena, callback)
    if callback == "esp_crc8":
        cpu.reg_write(rv.UC_RISCV_REG_A0, crc8_rom(cpu, a0, a1))
        return
    if callback == "chm_get_band_from_chan":
        cpu.reg_write(rv.UC_RISCV_REG_A0, 1)
        return
    if callback == "esp_wifi_get_mode":
        ret = _u32(cpu, RET_MAP[callback])
        if ret == 0:
            cpu.mem_write(a0, getattr(machine, "_w49_mode", 1).to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, ret)
        return
    model = TARGET_RETURN_MODEL.get(getattr(machine, "name", None), {}).get(callback)
    if model is not None:
        cpu.reg_write(rv.UC_RISCV_REG_A0, model(cpu, a0, a1) & 0xffffffff)
        return
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
