# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 39+ (libpp.a remaining members: lmac.o, ...).

Retail lmac.o has a file-local offchan_in_progress, while libnet80211.a
(wl_offchan.o) exports a global function of the same name. The C names the
lmac.o one lmac_offchan_in_progress, and the fixture renames the retail local to
match (see verify.py), so stubs and targets here use the C name.
"""

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 8

CALLBACKS = (
    'wifi_log',
    'wifi_assert',
    '__ctzsi2',
    'RC_SetBasicRate',
    'esf_buf_recycle',
    'ets_delay_us',
    'ftm_get_resp_session_for_peer',
    'hal_mac_clr_txq_state',
    'hal_mac_get_txq_pmd',
    'hal_mac_get_txq_state',
    'hal_mac_is_txq_valid',
    'hal_mac_set_txq_invalid',
    'hal_mac_tx_config_edca',
    'hal_mac_tx_config_timeout',
    'hal_mac_tx_get_blockack',
    'hal_mac_tx_is_cbw40',
    'hal_mac_tx_set_cca',
    'hal_mac_tx_set_ppdu',
    'hal_mac_txq_disable',
    'hal_mac_txq_enable',
    'hal_random',
    'dbg_cnt_lmac_drop',
    'lmacDisableTransmit',
    'lmacDiscardAgedMSDU',
    'lmacDiscardFrameExchangeSequence',
    'lmacDiscardMSDU',
    'lmacEndFrameExchangeSequence',
    'lmacEndRetryAMPDUFail',
    'lmacInitAc',
    'lmacIsIdle',
    'lmacIsLongFrame',
    'lmacMSDUAged',
    'lmacProcessAckTimeout',
    'lmacProcessCollision',
    'lmacProcessCtsTimeout',
    'lmacProcessLongRetryFail',
    'lmacProcessShortRetryFail',
    'lmacProcessTxError',
    'lmacProcessTxRtsError',
    'lmacProcessTxSuccess',
    'lmacProcessTxopQComplete',
    'lmacProcessTxseckiderr',
    'lmacRecycleMPDU',
    'lmacReleaseTxopQueue',
    'lmacRequestTxopQueue',
    'lmacRetryTxFrame',
    'lmacSetTxFrame',
    'lmacStopTransmit',
    'lmacTxDone',
    'lmacTxFrame',
    'lmac_record_txtime',
    'lmac_offchan_in_progress',
    'ppCalFrameTimes',
    'ppCalTxopDur',
    'ppDequeueTxQ',
    'ppDirectRecycleAmpdu',
    'ppEnqueueRxq',
    'ppEnqueueTxDone',
    'ppFillAMPDUBar',
    'ppProcTxCallback',
    'ppProcTxDone',
    'ppProcessLifeTime',
    'ppProcessTxQ',
    'ppReSendBar',
    'ppRecordBarRRC',
    'ppRecycleAmpdu',
    'ppRegressAmpdu',
    'ppResortTxAMPDU',
    'ppTxqUpdateBitmap',
    'pp_post',
    'rcAttach',
    'rcGetRate',
    'rcReachRetryLimit',
    'rcUpdateTxDone',
    'trc_isTxAmpduOperational',
    'wDev_ftm_record_t1t4',
    'wDev_ftm_set_t1t4',
    'wifi_gpio_debug',
)

RET_SLOT_BASE = 0x400980
RET_MAP = {name: RET_SLOT_BASE + 4 * i for i, name in enumerate(CALLBACKS)}
ADDR_MAP = {name: CALLBACK_BASE + STUB_STRIDE * i for i, name in enumerate(CALLBACKS)}

ARITY = {
    'RC_SetBasicRate': 0,
    'esf_buf_recycle': 1,
    'ets_delay_us': 1,
    'ftm_get_resp_session_for_peer': 1,
    'hal_mac_clr_txq_state': 1,
    'hal_mac_get_txq_pmd': 1,
    'hal_mac_get_txq_state': 1,
    'hal_mac_is_txq_valid': 1,
    'hal_mac_set_txq_invalid': 1,
    'hal_mac_tx_config_edca': 1,
    'hal_mac_tx_config_timeout': 3,
    'hal_mac_tx_get_blockack': 2,
    'hal_mac_tx_is_cbw40': 0,
    'hal_mac_tx_set_cca': 2,
    'hal_mac_tx_set_ppdu': 1,
    'hal_mac_txq_disable': 1,
    'hal_mac_txq_enable': 2,
    'hal_random': 0,
    'dbg_cnt_lmac_drop': 1,
    'lmacDisableTransmit': 1,
    'lmacDiscardAgedMSDU': 3,
    'lmacDiscardFrameExchangeSequence': 1,
    'lmacDiscardMSDU': 4,
    'lmacEndFrameExchangeSequence': 3,
    'lmacEndRetryAMPDUFail': 2,
    'lmacInitAc': 5,
    'lmacIsIdle': 1,
    'lmacIsLongFrame': 1,
    'lmacMSDUAged': 1,
    'lmacProcessAckTimeout': 2,
    'lmacProcessCollision': 1,
    'lmacProcessCtsTimeout': 2,
    'lmacProcessLongRetryFail': 3,
    'lmacProcessShortRetryFail': 4,
    'lmacProcessTxError': 3,
    'lmacProcessTxRtsError': 3,
    'lmacProcessTxSuccess': 2,
    'lmacProcessTxopQComplete': 2,
    'lmacProcessTxseckiderr': 1,
    'lmacRecycleMPDU': 3,
    'lmacReleaseTxopQueue': 1,
    'lmacRequestTxopQueue': 1,
    'lmacRetryTxFrame': 2,
    'lmacSetTxFrame': 2,
    'lmacStopTransmit': 1,
    'lmacTxDone': 2,
    'lmacTxFrame': 2,
    'lmac_record_txtime': 1,
    'lmac_offchan_in_progress': 0,
    'ppCalFrameTimes': 1,
    'ppCalTxopDur': 2,
    'ppDequeueTxQ': 1,
    'ppDirectRecycleAmpdu': 1,
    'ppEnqueueRxq': 1,
    'ppEnqueueTxDone': 2,
    'ppFillAMPDUBar': 4,
    'ppProcTxCallback': 2,
    'ppProcTxDone': 1,
    'ppProcessLifeTime': 2,
    'ppProcessTxQ': 1,
    'ppReSendBar': 2,
    'ppRecordBarRRC': 2,
    'ppRecycleAmpdu': 2,
    'ppRegressAmpdu': 2,
    'ppResortTxAMPDU': 1,
    'ppTxqUpdateBitmap': 5,
    'pp_post': 2,
    'rcAttach': 0,
    'rcGetRate': 2,
    'rcReachRetryLimit': 1,
    'rcUpdateTxDone': 2,
    'trc_isTxAmpduOperational': 1,
    'wDev_ftm_record_t1t4': 2,
    'wDev_ftm_set_t1t4': 1,
    'wifi_gpio_debug': 2,
}


def stub_asm(selected):
    lines = ['.section .wave39_callbacks,"ax"']
    for name in CALLBACKS:
        lines.append(".balign 8")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f".Lstub_{name}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


# Targets whose wDev_ftm_record_t1t4 call is recorded with all seven argument
# registers (peer, token, t1 lo/hi, t4 lo/hi, rssi). Other wave39 targets keep
# the two-argument record from ARITY, so their streams are unchanged.
FTM_T1T4_FULL_TARGETS = frozenset({'lmac_record_txtime'})


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def observe(machine, callback, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)

    if callback == "__ctzsi2":
        v = a0 & 0xFFFFFFFF
        cpu.reg_write(rv.UC_RISCV_REG_A0, 32 if v == 0 else (v & -v).bit_length() - 1)
        return
    if callback == "wifi_log":
        machine.band_calls.append(("wifi_log", a0, a1, a2))
        return
    if callback == "wifi_assert":
        machine.band_calls.append(("wifi_assert", a0, a3))
        return
    if callback == "ppProcessLifeTime":
        # a2 points at the caller's lifetime (msdu_lifetime[].lifetime << 10); record its value.
        machine.band_calls.append(("ppProcessLifeTime", a0, a1, _u32(cpu, a2)))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return
    if callback == "hal_mac_tx_get_blockack":
        # Also record the TID byte the caller stores in the result before the call.
        tid = cpu.mem_read(a1, 1)[0] if a1 else None
        machine.band_calls.append(("hal_mac_tx_get_blockack", a0, tid))
        if a1:
            v = _u32(cpu, RET_MAP[callback])
            cpu.mem_write(a1, v.to_bytes(4, "little") + (v ^ 0x12345678).to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return
    if callback == "hal_mac_get_txq_pmd":
        machine.band_calls.append(("hal_mac_get_txq_pmd", a0))
        v = _u32(cpu, RET_MAP[callback])
        if a1:
            cpu.mem_write(a1, v.to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        return
    if callback == "ppDequeueTxQ":
        machine.band_calls.append(("ppDequeueTxQ", a0))
        v = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        if v:
            cpu.mem_write(RET_MAP[callback], (0).to_bytes(4, "little"))
        return

    if callback == "wDev_ftm_record_t1t4" and getattr(machine, "name", None) in FTM_T1T4_FULL_TARGETS:
        machine.band_calls.append((callback, a0, a1, a2, a3, cpu.reg_read(rv.UC_RISCV_REG_A4),
                                   cpu.reg_read(rv.UC_RISCV_REG_A5), cpu.reg_read(rv.UC_RISCV_REG_A6)))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return
    if callback == "RC_SetBasicRate" and getattr(machine, "name", None) == "lmacInit":
        # lmacInit only (pp-round4): record the two register arguments lmacInit loads
        # (a0 = 351, a1 = 1) before the call. Retail RC_SetBasicRate ignores them
        # (li a0, 0; ret), so this checks the call ABI the body preserves; every other
        # caller keeps the zero-argument record below.
        machine.band_calls.append((callback, a0, a1))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return
    n = ARITY.get(callback, 4)
    regs = [a0, a1, a2, a3, cpu.reg_read(rv.UC_RISCV_REG_A4)][:n]
    machine.band_calls.append((callback, *regs))
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
