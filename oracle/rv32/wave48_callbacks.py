# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 48 callback stubs for libespnow.a (espnow.o, manatick.o — 51 functions)."""
from unicorn import riscv_const as rv

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = [
    "esp_now_add_peer", "esp_now_deinit", "esp_now_del_peer", "esp_now_fetch_peer",
    "esp_now_get_peer", "esp_now_get_peer_num", "esp_now_get_user_oui", "esp_now_get_version",
    "esp_now_init", "esp_now_is_peer_exist", "esp_now_mod_peer", "esp_now_register_recv_cb",
    "esp_now_register_send_cb", "esp_now_remain_on_channel", "esp_now_send",
    "esp_now_set_peer_rate_config", "esp_now_set_pmk", "esp_now_set_user_oui",
    "esp_now_set_wake_window", "esp_now_switch_channel_tx", "esp_now_unregister_recv_cb",
    "esp_now_unregister_send_cb", "mt_add_peer", "mt_clear_lmk", "mt_copy_peer",
    "mt_deinit", "mt_del_peer", "mt_fetch_peer", "mt_get_key_idx.constprop.0",
    "mt_get_lmk", "mt_get_peer", "mt_get_peer_info", "mt_get_peer_num",
    "mt_get_user_oui", "mt_get_version", "mt_init", "mt_is_peer_exist",
    "mt_mod_peer", "mt_recv_cb", "mt_register_recv_cb", "mt_register_send_cb",
    "mt_send", "mt_send_cb", "mt_set_lmk", "mt_set_peer_rate_config",
    "mt_set_pmk", "mt_set_user_oui", "mt_set_wake_window", "mt_unregister_recv_cb",
    "mt_unregister_send_cb", "wifi_sta_restore_default_mac_wrapper",
    # External calls
    "chm_get_band_from_chan", "chm_get_current_channel",
    "esp_wifi_internal_configure_wake_window", "esp_wifi_internal_offchan_cancel",
    "esp_wifi_ipc_internal", "esp_wifi_sta_pmf_enabled", "ic_del_key", "ic_set_key",
    "ieee80211_espnow_get_init_flag", "ieee80211_espnow_set_init_flag",
    "ieee80211_get_tx_info_from_eb", "ieee80211_ioctl", "ieee80211_mt_key_clear_mask",
    "ieee80211_mt_key_is_mask", "ieee80211_mt_key_is_mask_zero", "ieee80211_mt_key_set_mask",
    "ieee80211_regdomain_check_channel", "ieee80211_send_action_vendor_spec",
    "pp_register_tx_cb", "pp_unregister_tx_cb",
    "register_ieee80211_action_vendor_get_key_cb", "register_ieee80211_action_vendor_spec_cb",
    "unregister_ieee80211_action_vendor_get_key_cb", "unregister_ieee80211_action_vendor_spec_cb",
    "wifi_ap_pmf_enabled", "wifi_init_completed", "wifi_log", "wifi_roc_process", "wifi_action_tx_process", "wifi_sta_restore_default_mac",
] + [f"osi_slot_{i*4}" for i in range(128)] + [f"mt_fp_{i*4}" for i in range(16)]

ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

ARITY = {
    "chm_get_current_channel": 0,
    "esp_wifi_sta_pmf_enabled": 0,
    "ieee80211_espnow_get_init_flag": 0,
    "mt_deinit": 0,
    "mt_init": 0,
    "mt_unregister_recv_cb": 0,
    "mt_unregister_send_cb": 0,
    "unregister_ieee80211_action_vendor_get_key_cb": 0,
    "unregister_ieee80211_action_vendor_spec_cb": 0,
    "wifi_ap_pmf_enabled": 0,
    "wifi_init_completed": 0,
    "wifi_sta_restore_default_mac": 0,
    "wifi_sta_restore_default_mac_wrapper": 0,
    "chm_get_band_from_chan": 1,
    # mt_deinit+0x4 li a0,1 before esp_wifi_internal_offchan_cancel (+0x14), and
    # li a0,0 / li a0,1 before ieee80211_mt_key_is_mask_zero (+0x12a, +0x178).
    "esp_wifi_internal_offchan_cancel": 1,
    "ieee80211_mt_key_is_mask_zero": 1,
    "esp_wifi_internal_configure_wake_window": 2,
    "ieee80211_espnow_set_init_flag": 1,
    "ieee80211_get_tx_info_from_eb": 2,
    "ieee80211_ioctl": 1,
    "ieee80211_mt_key_clear_mask": 2,
    "ieee80211_mt_key_is_mask": 2,
    "ieee80211_mt_key_set_mask": 2,
    "mt_add_peer": 1,
    "mt_clear_lmk": 1,
    "mt_del_peer": 1,
    "mt_get_peer_num": 1,
    "mt_get_user_oui": 1,
    "mt_get_version": 1,
    "mt_is_peer_exist": 1,
    "mt_mod_peer": 1,
    "mt_register_recv_cb": 1,
    "mt_register_send_cb": 1,
    "mt_set_pmk": 1,
    "mt_set_user_oui": 1,
    "mt_set_wake_window": 1,
    "osi_slot_72": 0,
    "osi_slot_76": 0,
    "osi_slot_84": 1,
    "osi_slot_88": 1,
    "osi_slot_176": 1,
    "osi_slot_340": 0,
    "osi_slot_360": 1,
    "osi_slot_372": 1,
    "pp_unregister_tx_cb": 1,
    "register_ieee80211_action_vendor_get_key_cb": 1,
    "register_ieee80211_action_vendor_spec_cb": 1,
    "esp_wifi_ipc_internal": 2,
    "ieee80211_regdomain_check_channel": 2,
    "mt_copy_peer": 2,
    "mt_fetch_peer": 2,
    "mt_get_peer": 2,
    "mt_get_peer_info": 2,
    "mt_set_lmk": 3,
    "mt_set_peer_rate_config": 2,
    "pp_register_tx_cb": 3,
    "ic_del_key": 3,
    "mt_send": 3,
    "ieee80211_send_action_vendor_spec": 6,
    "ic_set_key": 9,
    "mt_fp_16": 4,
    "mt_fp_20": 4,
}


# A return-slot value for _wifi_malloc/_wifi_zalloc (osi +360/+372) meaning "the
# next N allocations succeed, then each one fails": alloc_then_fail(N). No other
# case stores a value with this top half (they use 0, 1 or arena addresses).
ALLOC_SEQ_TAG = 0xa55a0000


def alloc_then_fail(successes):
    return ALLOC_SEQ_TAG | successes


# A return-slot value for the mt_fetch_peer stub meaning "the next N fetches
# return ESP_OK, then the list is exhausted": fetch_then_end(N).
FETCH_SEQ_TAG = 0xa55b0000


def fetch_then_end(found):
    return FETCH_SEQ_TAG | found


# A return-slot value meaning "answer call k with bit k of the word at arena + CALLBITS_OFF"
# (bit 31 for every call from the 32nd on): call_bits(). The low half counts the calls made.
# For a callee one body calls more than once whose answers must differ between calls
# (mt_get_key_idx's two ieee80211_mt_key_is_mask calls per index). evidence/c3-snowball-02.
CALLBITS_TAG = 0xa55c0000
CALLBITS_OFF = 0x3fa0


def call_bits():
    return CALLBITS_TAG


# A return-slot value for the mt_get_peer stub meaning "found (ESP_OK), and the
# esp_now_peer_info_t at a1 (36 bytes) holds the peer at a0 with ifidx = the low byte":
# peer_found(ifidx). The real mt_get_peer copies the listed peer's record; esp_now_set_peer_rate_config
# reads its ifidx (+24). evidence/c3-snowball-02.
PEERFILL_TAG = 0xa55d0000


def peer_found(ifidx):
    return PEERFILL_TAG | (ifidx & 0xff)


def stub_asm(selected):
    lines = ['.section .wave48_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w48_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def observe(machine, callback, arena, cpu, rv_mod):
    if callback in ("wifi_log", "osi_slot_332"):
        machine.band_calls.append((callback,))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
    n = ARITY.get(callback, 2)
    regs = [a0, a1, a2, a3, a4, a5][:n]
    if n > 6:
        # a6, a7, then the caller's outgoing stack words at 0(sp), 4(sp), ...
        sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
        regs += [cpu.reg_read(rv.UC_RISCV_REG_A6), cpu.reg_read(rv.UC_RISCV_REG_A7)][:n - 6]
        regs += [_u32(cpu, sp + 4 * i) for i in range(n - 8)]
    regs = ["SP" if 0x700000 <= r <= 0x900000 else r for r in regs]
    machine.band_calls.append((callback, *regs))
    if callback in ("mt_fp_16", "mt_fp_20") and 0x700000 <= a1 <= 0x900000:
        # wpa_crypto_funcs[4]/[5] (aes encrypt/decrypt as called by mt_set_lmk
        # and mt_copy_peer): (key, iv, data, len) with the IV on the stack.
        machine.band_calls.append((callback + ":iv", bytes(cpu.mem_read(a1, 16))))
    txinfo = getattr(machine, "_w48_txinfo", None)
    if txinfo is not None and a0 == txinfo:
        # mt_send_cb hands the user callback the wifi_tx_info_t (28 bytes) that
        # ieee80211_get_tx_info_from_eb filled on its stack: record what it sees.
        machine._w48_txinfo = None
        machine.band_calls.append((callback + ":tx_info", bytes(cpu.mem_read(a0, 28))))
    if callback == "ieee80211_ioctl" and a0 >= arena:
        # Record the queued command and the request it points to (36 bytes
        # covers wifi_roc_req_t; wifi_action_tx_req_t's header is 48), with
        # stack addresses normalized like the argument registers.
        cmd = bytearray(cpu.mem_read(a0, 24))
        req = int.from_bytes(cmd[20:24], "little")
        if 0x700000 <= req <= 0x900000:
            cmd[20:24] = b"SP\0\0"
        body = bytes(cpu.mem_read(req, 36 if 0x700000 <= req <= 0x900000 else 48)) if req else b""
        machine.band_calls.append(("ieee80211_ioctl_payload", bytes(cmd), body))
    if callback in ("osi_slot_360", "osi_slot_372"):
        base = _u32(cpu, RET_MAP[callback])
        if base >> 16 == ALLOC_SEQ_TAG >> 16:
            # Opt-in per case (alloc_then_fail): the low half counts the
            # allocations that still succeed; once it reaches 0 every further
            # call returns NULL. The decremented count stays in the return slot.
            left = base & 0xffff
            if left == 0:
                cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
                return
            cpu.mem_write(RET_MAP[callback], (base - 1).to_bytes(4, "little"))
            base = 1
        if base == 0:
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        else:
            bump = getattr(machine, "_w48_bump", 0)
            addr = arena + 0x3900 + bump
            step = max(32, min(0x180, ((a0 + 15) & ~15)))
            if addr + step > arena + 0x3d00:
                addr = arena + 0x3900
                bump = 0
            machine._w48_bump = bump + step
            cpu.mem_write(addr, b"\x00" * step)
            cpu.reg_write(rv.UC_RISCV_REG_A0, addr)
        return
    if callback == "chm_get_current_channel":
        cpu.reg_write(rv.UC_RISCV_REG_A0, arena + 0x2010)
        return
    if callback == "ieee80211_get_tx_info_from_eb":
        if 0x700000 <= a1 <= 0x900000:
            # void (eb, wifi_tx_info_t *info): fill all 28 bytes of the caller's
            # stack copy with a pattern derived from eb, as the real getter does.
            # data_len (+0x10) is one byte: +0x11..+0x13 are padding the getter
            # leaves as the caller initialised them.
            fill = bytes(((a0 >> 3) + i * 29) & 0xff for i in range(28))
            cpu.mem_write(a1, fill[:0x11])
            cpu.mem_write(a1 + 0x14, fill[0x14:])
            machine._w48_txinfo = a1
        cpu.reg_write(rv.UC_RISCV_REG_A0, arena + 0x2200)
        return
    if callback == "mt_fetch_peer" and _u32(cpu, RET_MAP[callback]) >> 16 == FETCH_SEQ_TAG >> 16:
        # Opt-in per case (fetch_then_end): ESP_OK while the low half counts
        # down, then ESP_ERR_ESPNOW_NOT_FOUND (0x3069) for every later call.
        left = _u32(cpu, RET_MAP[callback]) & 0xffff
        if left:
            cpu.mem_write(RET_MAP[callback], (FETCH_SEQ_TAG | (left - 1)).to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0 if left else 0x3069)
        return
    if callback in RET_MAP and _u32(cpu, RET_MAP[callback]) >> 16 == CALLBITS_TAG >> 16:
        # Opt-in per case (call_bits): call k answers bit k of the CALLBITS word.
        slot = _u32(cpu, RET_MAP[callback])
        k = min(slot & 0xffff, 31)
        cpu.mem_write(RET_MAP[callback], (slot + 1 if slot & 0xffff < 0xffff else slot).to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, (_u32(cpu, arena + CALLBITS_OFF) >> k) & 1)
        return
    if callback == "mt_get_peer" and _u32(cpu, RET_MAP[callback]) >> 16 == PEERFILL_TAG >> 16:
        # Opt-in per case (peer_found): fill the caller's esp_now_peer_info_t.
        a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
        info = bytearray(36)
        info[0:6] = bytes(cpu.mem_read(a0, 6)) if a0 else bytes(6)
        info[24:28] = (_u32(cpu, RET_MAP[callback]) & 0xff).to_bytes(4, "little")
        cpu.mem_write(a1, bytes(info))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))

# Results the real callees return (tools/stub_retsets.py over the pinned retail archives,
# libespnow stub audit, evidence/c3-snowball-08/libespnow-stubs): exact sets (no load, entry or
# indirect marker) of callees whose result the caller reads. targets._w48_stub_domain labels a case
# beyond domain when a body calls one of these with a result outside its set (a slot holding one
# of the sequence-model tags above is the model's, not a result, and is not checked).
STUB_RETURNS = {
    "chm_get_band_from_chan": frozenset({0x1}),
    "ieee80211_mt_key_is_mask": frozenset({0x0, 0x1}),
    "ieee80211_mt_key_is_mask_zero": frozenset({0x0, 0x1}),
    "ieee80211_send_action_vendor_spec": frozenset({0x0, 0x101, 0x3002, 0x3004, 0x3012}),
    "mt_add_peer": frozenset({0x0, 0x3066, 0x3067, 0x3068, 0x306b}),
    "mt_deinit": frozenset({0x0}),
    "mt_fetch_peer": frozenset({0x0, 0x3066, 0x3069}),
    "mt_get_peer_num": frozenset({0x0, 0x3066}),
    "mt_get_user_oui": frozenset({0x0, 0x3066}),
    "mt_get_version": frozenset({0x0, 0x3066}),
    "mt_init": frozenset({0x0, 0x306a}),
    "mt_is_peer_exist": frozenset({0x0, 0x1}),
    "mt_register_recv_cb": frozenset({0x0, 0x306a}),
    "mt_register_send_cb": frozenset({0x0, 0x306a}),
    "mt_send": frozenset({0x0, 0x101, 0x3002, 0x3004, 0x3012, 0x3066, 0x3067, 0x3069, 0x306a, 0x306c, 0x306d}),
    "mt_set_lmk": frozenset({0x0, 0x3068}),
    "mt_set_pmk": frozenset({0x0, 0x3066}),
    "mt_set_user_oui": frozenset({0x0}),
    "mt_set_wake_window": frozenset({0x0}),
    "pp_unregister_tx_cb": frozenset({0x0, 0x1}),
    "register_ieee80211_action_vendor_get_key_cb": frozenset({0x0, 0xffffffff}),
    "register_ieee80211_action_vendor_spec_cb": frozenset({0x0, 0xffffffff}),
    "wifi_init_completed": frozenset({0x0, 0x1}),
    "wifi_sta_restore_default_mac": frozenset({0x0, 0x3005}),
    # Audit A-1222-full (evidence/c3-snowball-08/audit-a1222-full/libespnow/README.md):
    # esp_wifi_ipc_internal(&{the +0xfa wrapper}, 1), esp_now_init's only call:
    # 0x3001 (wifi_init_completed 0, +0x22), 0x101 (24-byte _wifi_malloc fails, +0x3a), else the
    # tail-called ieee80211_ioctl: wifi_api_lock's 0x101/0x3001, init state 0x3001, stop in
    # progress 0x3014, pp_post failure 0x3012, an aborted semaphore wait 0, or the handler's result
    # (wifi_ipc_process -> the wrapped function's result, its STUB_RETURNS set above: 0, 0x3005).
    # 0x102 needs a NULL argument
    # or function, which the call excludes.
    "esp_wifi_ipc_internal": frozenset({0x0, 0x101, 0x3001, 0x3005, 0x3012, 0x3014}),
    # mt_get_peer: 0x3066 (NULL address or out pointer, +0xc/+0x10), 0x3069 (no list match,
    # +0x6a), 0 (match; mt_copy_peer's result is not returned).
    "mt_get_peer": frozenset({0x0, 0x3066, 0x3069}),
    # pp_register_tx_cb -> ppRegisterTxCallback: 1 when the slot's bit is already set in
    # pTxRx+852 or +956, else 0.
    "pp_register_tx_cb": frozenset({0x0, 0x1}),
    # The default wpa_crypto_funcs table's aes_128_encrypt (+16) / aes_128_decrypt (+20):
    # aes_128_cbc_encrypt / aes_128_cbc_decrypt return 0 or -1 (crypto_mbedtls.c and aes-cbc.c).
    "mt_fp_16": frozenset({0x0, 0xffffffff}),
    "mt_fp_20": frozenset({0x0, 0xffffffff}),
}
# Narrower result sets for one (caller, callee) pair: codes the call's own arguments exclude
# (2026-12-18 ruling, rule 1). esp_now_set_peer_rate_config passes mt_get_peer a peer address it
# tested non-NULL (+0xd6) and a _wifi_malloc result it tested non-NULL (+0x198): no 0x3066.
CALL_RETURNS = {
    ("esp_now_set_peer_rate_config", "mt_get_peer"): frozenset({0x0, 0x3069}),
}
MODEL_TAGS = frozenset({ALLOC_SEQ_TAG >> 16, FETCH_SEQ_TAG >> 16, CALLBITS_TAG >> 16, PEERFILL_TAG >> 16})
