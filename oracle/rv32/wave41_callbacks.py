# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 41 (libpp.a / pp.o)."""

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 4

CALLBACKS = (
    'GetAccess',
    'RC_GetAckTime',
    'RC_GetBlockAckTime',
    'RC_GetCtsTime',
    '__clzsi2',
    '__ctzsi2',
    'chm_get_current_band',
    'config_get_wifi_task_stack_size',
    'config_is_cache_tx_buf_enabled',
    'dbg_lmac_init',
    'esf_buf_alloc',
    'esf_buf_recycle',
    'esf_buf_setdown',
    'esf_buf_setup',
    'getle32',
    'ic_get_key',
    'ic_get_ptk_alg',
    'ic_interface_enabled',
    'ic_obtain_key',
    'is_fragmented_pkt',
    'is_lmac_idle',
    'lmacAdjustTimestamp',
    'lmacDiscardAgedMSDU',
    'lmacGetTxFrame',
    'lmacIsIdle',
    'lmacMSDUAged',
    'lmacProcessCollisions_task',
    'lmacProcessTxComplete',
    'lmacProcessTxTimeout',
    'lmacRecycleMPDU',
    'lmacReleaseTxopQueue',
    'lmacRequestTxopQueue',
    'lmacTxFrame',
    'pm_allow_tx',
    'pm_coex_reconnect_policy',
    'pm_get_null_max_tx_time',
    'pm_is_waked',
    'pm_on_beacon_rx',
    'pm_on_data_rx',
    'pm_on_data_tx',
    'pm_on_data_tx_done',
    'pm_on_tbtt',
    'pm_on_tsf_timer',
    'pm_set_beacon_duration',
    'pm_sleep_for',
    'ppAMPDU2Normal',
    'ppAssembleAMPDU',
    'ppAssembleMicHdr',
    'ppCalFrameTimes',
    'ppCalSubFrameLength',
    'ppCalTkipMic',
    'ppCalTxAMPDULength',
    'ppCheckIsConnTraffic',
    'ppCheckTxAMPDUlength',
    'ppClearRxFragment',
    'ppClearTxq',
    'ppDequeueRxq_Locked',
    'ppDequeueTxDone_Locked',
    'ppDequeueTxQ',
    'ppDirectRecycleAmpdu',
    'ppDisableQueue',
    'ppEmptyDelimiterLength',
    'ppEnableQueue',
    'ppEnqueueTxDone',
    'ppFillAMPDUBar',
    'ppGetTxframe',
    'ppInitTxq',
    'ppMapTxQueue',
    'ppMapWaitTxq',
    'ppPauseTxAMPDU',
    'ppPrepareBarFrame',
    'ppProcTxCallback',
    'ppProcTxDone',
    'ppProcTxSecFrame',
    'ppProcessRxPktHdr',
    'ppProcessTxQ',
    'ppProcessWaitingQueue',
    'ppReSendBar',
    'ppRecycleRxPkt',
    'ppRegisterTxCallback',
    'ppResortTxAMPDU',
    'ppResumeTxAMPDU',
    'ppRxFragmentProc',
    'ppRxPkt',
    'ppRxProtoProc',
    'ppSearchTxQueue',
    'ppSearchTxframe',
    'ppSelectNextQueue',
    'ppSubFromAMPDU',
    'ppTxFragmentProc',
    'ppTxProtoProc',
    'ppUnregisterTxCallback',
    'pp_coex_tx_release',
    'pp_coex_tx_request',
    'pp_deattach',
    'pp_default_event_handler',
    'pp_delete_task_manually',
    'pp_gettid',
    'pp_hdrsize',
    'pp_post',
    'pp_process_hmac_waiting_txq',
    'pp_timer_do_process',
    'ppTask',
    'putle32',
    'rcGetAmpduSched',
    'rcGetRate',
    'rcGetSched',
    'rcSetBarRate',
    'rcUpdateRxDone',
    'rcUpdateTxDoneAmpdu2',
    'rc_get_trc',
    'rc_get_trc_by_index',
    'roundup2',
    'trc_isTxAmpduOperational',
    'trc_onPPTxDone',
    'trc_tid_isTxAmpduOperational',
    'wDevCheckBlockError',
    'wDev_AppendRxBlocks',
    'wdevProcessRxSucDataAll',
    'wifi_gpio_debug',
    'wifi_log',
    'xswap',
    'osi_slot_0',
    'osi_slot_4',
    'osi_slot_8',
    'osi_slot_12',
    'osi_slot_40',
    'osi_slot_44',
    'osi_slot_48',
    'osi_slot_52',
    'osi_slot_56',
    'osi_slot_60',
    'osi_slot_64',
    'osi_slot_84',
    'osi_slot_88',
    'osi_slot_100',
    'osi_slot_104',
    'osi_slot_116',
    'osi_slot_120',
    'osi_slot_144',
    'osi_slot_152',
    'osi_slot_156',
    'osi_slot_160',
    'osi_slot_168',
    'osi_slot_176',
    'osi_slot_376',
    'osi_slot_380',
    'osi_slot_408',
    'osi_slot_412',
    'osi_slot_420',
    'osi_slot_424',
    'cb_net80211_tx',
    'cb_config',
    'cb_timer',
    'cb_tx_done',
    'cb_rx',
    'cb_promis_rx',
    'cb_mic_fail',
    'cb_tx_user',
    'cb_tx_cb',
)

RET_SLOT_BASE = 0x400980
RET_MAP = {name: RET_SLOT_BASE + 4 * i for i, name in enumerate(CALLBACKS)}
ADDR_MAP = {name: CALLBACK_BASE + STUB_STRIDE * i for i, name in enumerate(CALLBACKS)}

# ppCalTxAMPDULength: OR into RET_MAP["ppCheckTxAMPDUlength"] to also record
# TxRxCxt and the descriptor area at each length-check call.
CALTX_OBSERVE = 0x40000000

ARITY = {
    'GetAccess': 1,
    'RC_GetAckTime': 2,
    'RC_GetBlockAckTime': 2,
    'RC_GetCtsTime': 3,
    'chm_get_current_band': 0,
    'config_get_wifi_task_stack_size': 0,
    'config_is_cache_tx_buf_enabled': 0,
    'dbg_lmac_init': 0,
    'esf_buf_alloc': 3,
    'esf_buf_recycle': 1,
    'esf_buf_setdown': 0,
    'esf_buf_setup': 0,
    'ic_get_key': 3,
    'ic_get_ptk_alg': 1,
    'ic_interface_enabled': 1,
    'ic_obtain_key': 3,
    'is_fragmented_pkt': 1,
    'is_lmac_idle': 0,
    'lmacAdjustTimestamp': 1,
    # ppRecycleAmpdu and the retail callers pass access, frame, and flags.
    'lmacDiscardAgedMSDU': 3,
    'lmacGetTxFrame': 1,
    'lmacIsIdle': 1,
    'lmacMSDUAged': 1,
    'lmacProcessCollisions_task': 0,
    'lmacProcessTxComplete': 0,
    'lmacProcessTxTimeout': 0,
    'lmacRecycleMPDU': 1,
    'lmacReleaseTxopQueue': 1,
    'lmacRequestTxopQueue': 1,
    'lmacTxFrame': 2,
    'pm_allow_tx': 1,
    'pm_coex_reconnect_policy': 1,
    'pm_get_null_max_tx_time': 2,  # (pm bit, meta+24 word): only ppProcessLifeTime calls it
    'pm_is_waked': 0,
    'pm_on_beacon_rx': 4,
    'pm_on_data_rx': 2,
    'pm_on_data_tx': 1,
    'pm_on_data_tx_done': 3,  # (arg0, arg1, arg2): only ppProcTxDone calls it
    'pm_on_tbtt': 1,
    'pm_on_tsf_timer': 1,
    'pm_set_beacon_duration': 1,
    'pm_sleep_for': 2,
    'ppAMPDU2Normal': 1,
    'ppAssembleAMPDU': 3,
    'ppAssembleMicHdr': 2,
    'ppCalFrameTimes': 1,
    'ppCalSubFrameLength': 1,
    'ppClearRxFragment': 0,
    'ppClearTxq': 1,
    'ppDequeueRxq_Locked': 0,
    'ppDequeueTxDone_Locked': 0,
    'ppDequeueTxQ': 1,
    'ppDirectRecycleAmpdu': 1,
    'ppDisableQueue': 2,
    'ppEmptyDelimiterLength': 1,
    'ppEnableQueue': 2,
    'ppEnqueueTxDone': 1,
    'ppGetTxframe': 1,
    'ppInitTxq': 0,
    'ppMapWaitTxq': 1,
    'ppPauseTxAMPDU': 1,
    'ppPrepareBarFrame': 2,
    'ppProcTxCallback': 2,
    'ppProcTxDone': 1,
    'ppProcTxSecFrame': 1,
    'ppProcessRxPktHdr': 1,
    'ppProcessTxQ': 1,
    'ppProcessWaitingQueue': 0,
    'ppReSendBar': 2,
    'ppRecycleRxPkt': 1,
    'ppRegisterTxCallback': 3,
    'ppResortTxAMPDU': 1,
    'ppResumeTxAMPDU': 1,
    'ppRxPkt': 0,
    'ppSelectNextQueue': 1,
    'ppTxProtoProc': 1,
    'ppUnregisterTxCallback': 1,
    'pp_coex_tx_release': 1,
    'pp_coex_tx_request': 1,
    'pp_deattach': 0,
    'pp_default_event_handler': 2,
    'pp_delete_task_manually': 0,
    'pp_gettid': 1,
    'pp_hdrsize': 1,
    'pp_post': 2,
    'pp_process_hmac_waiting_txq': 1,
    'pp_timer_do_process': 0,
    # Retail ppCalTxAMPDULength passes the aggregate's txdesc in a1 (rcGetAmpduSched writes
    # its rate and rc_sched pointer there); recording a0 alone hid a C call that left a1 stale.
    'rcGetAmpduSched': 2,
    'rcGetRate': 1,
    'rcGetSched': 2,
    'rcSetBarRate': 2,
    'rcUpdateRxDone': 2,
    'rcUpdateTxDoneAmpdu2': 3,
    'rc_get_trc': 2,
    'rc_get_trc_by_index': 2,
    'trc_isTxAmpduOperational': 1,
    'trc_onPPTxDone': 2,
    'trc_tid_isTxAmpduOperational': 2,
    'wDevCheckBlockError': 1,
    'wDev_AppendRxBlocks': 3,
    'wdevProcessRxSucDataAll': 0,
    'wifi_gpio_debug': 2,
    'osi_slot_0': 0,
    'osi_slot_4': 0,
    'osi_slot_8': 0,
    'osi_slot_12': 0,
    'osi_slot_40': 1,
    'osi_slot_44': 2,
    'osi_slot_48': 1,
    'osi_slot_52': 2,
    'osi_slot_56': 1,
    'osi_slot_60': 2,
    'osi_slot_64': 1,
    'osi_slot_84': 1,
    'osi_slot_88': 2,
    'osi_slot_100': 3,
    'osi_slot_104': 2,
    'osi_slot_116': 3,
    'osi_slot_120': 1,
    'osi_slot_144': 6,
    'osi_slot_152': 1,
    'osi_slot_156': 1,
    'osi_slot_160': 1,
    'osi_slot_168': 1,
    'osi_slot_176': 1,
    'osi_slot_376': 1,
    'osi_slot_380': 1,
    'osi_slot_408': 1,
    'osi_slot_412': 1,
    'osi_slot_420': 1,
    'osi_slot_424': 1,
    'cb_rx': 3,
    'cb_mic_fail': 1,
    'getle32': 1,
    'putle32': 2,
    'xswap': 1,
    'ppMapTxQueue': 1,
    'ppRxProtoProc': 2,
    'ppRxFragmentProc': 1,
    'ppSubFromAMPDU': 2,
    'ppFillAMPDUBar': 4,
}


def stub_asm(selected):
    lines = ['.section .wave41_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f".globl {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f"w41_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


# ppResortTxAMPDU detail mode: only cases that store RESORT_FLAG at
# arena + RESORT_FLAG_OFF use it, so every other case keeps its observations.
RESORT_FLAG_OFF = 0x3FFC
RESORT_FLAG = 0x5EED5EED
RESORT_AGED_OFF = 124  # per-node lmacMSDUAged() result byte (unused by pp.o)


def _in_sp(v):
    return 0x700000 <= v <= 0x900000


def _try_u32(cpu, addr):
    try:
        return _u32(cpu, addr)
    except Exception:
        return None


def _resort_observe(machine, callback, cpu, rv, a0, a1, a2):
    """Callbacks of ppResortTxAMPDU that also expose what they would read.

    rcUpdateTxDoneAmpdu2 reads the 36-byte tx-done record behind a1;
    ppSubFromAMPDU follows each buffer's desc_last (+8) and unlinks the
    descriptor chain as well as the buffer chain (rate_helpers/ppSubFromAMPDU.c);
    lmacRecycleMPDU takes three arguments; lmacMSDUAged answers per node."""
    if callback == "rcUpdateTxDoneAmpdu2":
        try:
            rec = bytes(cpu.mem_read(a1, 36))
        except Exception:
            rec = None
        # The callee reads the record with word loads: keep its alignment.
        machine.band_calls.append((callback, a0, "SP" if _in_sp(a1) else a1, a1 & 3, rec, a2))
        return True
    if callback == "lmacRecycleMPDU":
        machine.band_calls.append((callback, a0, a1, a2))
        return True
    if callback == "lmacMSDUAged":
        try:
            v = cpu.mem_read(a0 + RESORT_AGED_OFF, 1)[0]
        except Exception:
            v = 0xEE
        machine.band_calls.append((callback, a0))
        cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        return True
    if callback == "ppSubFromAMPDU":
        dst = _try_u32(cpu, a0 + 8)
        src = _try_u32(cpu, a1 + 8)
        dst_next = _try_u32(cpu, dst + 8) if dst is not None else None
        src_next = _try_u32(cpu, src + 8) if src is not None else None
        machine.band_calls.append((
            callback, "SP" if _in_sp(a0) else a0, a1,
            "SP" if dst is not None and _in_sp(dst) else dst,
            dst_next, src_next))
        if dst_next is not None and src_next is not None:
            cpu.mem_write(dst + 8, src_next.to_bytes(4, "little"))
            cpu.mem_write(src + 8, (0).to_bytes(4, "little"))
        nxt = _try_u32(cpu, a1 + 40)
        if nxt is not None and _try_u32(cpu, a0 + 40) is not None:
            cpu.mem_write(a0 + 40, nxt.to_bytes(4, "little"))
            cpu.mem_write(a1 + 40, (0).to_bytes(4, "little"))
        return True
    return False


def observe(machine, callback, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)

    # ppCalTkipMic opts in with the same magic word: functional getle32/putle32/
    # xswap/ppAssembleMicHdr make the Michael MIC output depend on every input byte.
    if machine.name in ("ppTxFragmentProc", "ppCalTkipMic") and _u32(cpu, arena + TXFRAG_FLAG) == TXFRAG_MAGIC:
        if _txfrag_observe(machine, callback, arena, cpu, rv, a0, a1, a2, a3):
            return

    if callback == "__clzsi2":
        v = a0 & 0xFFFFFFFF
        cpu.reg_write(rv.UC_RISCV_REG_A0, 32 if v == 0 else (32 - v.bit_length()))
        return
    if callback == "__ctzsi2":
        v = a0 & 0xFFFFFFFF
        cpu.reg_write(rv.UC_RISCV_REG_A0, 32 if v == 0 else ((v & -v).bit_length() - 1))
        return
    if callback == "roundup2":
        mask = (a1 - 1) if a1 else 0
        cpu.reg_write(rv.UC_RISCV_REG_A0, (a0 + mask) & ~mask)
        return
    if callback == "wifi_log":
        machine.band_calls.append(("wifi_log", a0, a1, a2))
        if machine.name == "pp_default_event_handler":
            cpu.reg_write(rv.UC_RISCV_REG_SP, cpu.reg_read(rv.UC_RISCV_REG_SP) + 16)
            cpu.reg_write(rv.UC_RISCV_REG_RA, 0x2fff0)
        return
    if callback == "osi_slot_116":
        # queue_recv(queue, &evt, timeout): deliver evt from RET_MAP, then evt=15 (exit) on 2nd call
        machine.band_calls.append(("osi_slot_116", a0, a2))
        v = _u32(cpu, RET_MAP[callback])
        if v == 0xFFFFFFFD:
            if a1 >= 0x1000:
                cpu.mem_write(a1, (15).to_bytes(4, "little"))
            cpu.mem_write(RET_MAP[callback], (0).to_bytes(4, "little"))
            cpu.reg_write(rv.UC_RISCV_REG_A0, 1)
        elif v == 0xFFFFFFFE:
            if a1 >= 0x1000:
                cpu.mem_write(a1, (15).to_bytes(4, "little"))
            cpu.mem_write(RET_MAP[callback], (0xFFFFFFFF).to_bytes(4, "little"))
            cpu.reg_write(rv.UC_RISCV_REG_A0, 1)
        elif v == 0xFFFFFFFF:
            cpu.mem_write(RET_MAP[callback], (0xFFFFFFFE).to_bytes(4, "little"))
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        else:
            if a1 >= 0x1000:
                cpu.mem_write(a1, v.to_bytes(4, "little"))
            cpu.mem_write(RET_MAP[callback], (0xFFFFFFFE).to_bytes(4, "little"))
            cpu.reg_write(rv.UC_RISCV_REG_A0, 1)
        return
    if callback == "ppDisableQueue" and machine.name in ("ppCheckTxIdle", "ppSelectNextQueue"):
        machine.band_calls.append(("ppDisableQueue", a0, a1))
        m = _u32(cpu, arena + 0x2000) & ~(1 << (a0 & 31))
        cpu.mem_write(arena + 0x2000, m.to_bytes(4, "little"))
        m2 = _u32(cpu, arena + 0x2004 + (a1 & 7) * 4) & ~(1 << (a0 & 31))
        cpu.mem_write(arena + 0x2004 + (a1 & 7) * 4, m2.to_bytes(4, "little"))
        return
    if callback == "osi_slot_104" and machine.name == "pp_post":
        machine.band_calls.append((callback, a0, a1, a2))
        # Opt-in (PP_POST_WOKEN_UNTOUCHED in osi_slot_4's RET slot): like
        # xQueueSendFromISR when no task wakes, leave *task_woken alone.
        if a2 >= 0x1000 and _u32(cpu, RET_MAP["osi_slot_4"]) != PP_POST_WOKEN_UNTOUCHED:
            cpu.mem_write(a2, _u32(cpu, RET_MAP["osi_slot_4"]).to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return
    if callback == "pp_gettid" and machine.name == "ppRxFragmentProc":
        machine.band_calls.append((callback, a0))
        v = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, (1 if a0 == arena + 0x1300 else 0) if v else 0)
        return
    if (callback in ("ic_obtain_key", "ppCalTkipMic") and machine.name == "ppRxFragmentProc"
            and _u32(cpu, RET_MAP["ic_obtain_key"]) & 0x100):
        # Full-argument mode, selected by bit 8 of ic_obtain_key's RET slot (only the
        # r2pprx reassembly cases set it). ic_obtain_key(ifidx, alg, index, addr, key, size)
        # fills `size` key bytes; ppCalTkipMic(key, pkt, hdrlen, mic) records the key bytes
        # and writes the 8-byte MIC found at the address in its own RET slot.
        if callback == "ic_obtain_key":
            size = cpu.reg_read(rv.UC_RISCV_REG_A5)
            machine.band_calls.append((callback, a0, a1, a2, a3, size))
            key = cpu.reg_read(rv.UC_RISCV_REG_A4)
            if 0x700000 <= key <= 0x900000:
                cpu.mem_write(key, bytes((i * 29 + 7) & 0xFF for i in range(min(size, 64))))
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]) & 0xFF)
            return
        machine.band_calls.append((callback, bytes(cpu.mem_read(a0, 32)).hex(), a1, a2))
        src = _u32(cpu, RET_MAP[callback])
        if src and 0x700000 <= a3 <= 0x900000:
            cpu.mem_write(a3, bytes(cpu.mem_read(src, 8)))
        return
    if callback in ("pm_on_data_rx", "pm_on_beacon_rx") and machine.name == "ppRxProtoProc":
        # ppRxProtoProc only: record all four arguments (the shared ARITY keeps fewer;
        # other targets' observations are unchanged).
        machine.band_calls.append((callback, a0, a1, a2, a3))
        if callback in RET_MAP:
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return
    if callback == "osi_slot_144" and machine.name == "pp_create_task":
        machine.band_calls.append((callback, a0, a1 != 0, a2, a3, cpu.reg_read(rv.UC_RISCV_REG_A4), cpu.reg_read(rv.UC_RISCV_REG_A5)))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return
    if callback == "ppAssembleMicHdr":
        machine.band_calls.append((callback, a0, "SP" if 0x700000 <= a1 <= 0x900000 else a1))
        return
    if (callback == "pp_default_event_handler" and machine.name == "ppTask"
            and _u32(cpu, RET_MAP[callback]) == PPTASK_DEFAULT_HANGS):
        # Opt-in (PPTASK_DEFAULT_HANGS in the handler's RET slot): retail
        # pp_default_event_handler logs and spins in `j .`, and retail ppTask's
        # call to it is the last instruction of its body (noreturn). Record the
        # call, then end the run at this state: restore the entry register file
        # and return to the stop address, so the comparison is the arena and the
        # call trace up to the hang.
        machine.band_calls.append((callback, a0, a1, "hang"))
        regs = machine.entry_regs
        for i in range(1, 32):
            cpu.reg_write(rv.UC_RISCV_REG_X0 + i, regs[i])
        cpu.reg_write(rv.UC_RISCV_REG_A0, PPTASK_DEFAULT_HANGS)
        cpu.reg_write(rv.UC_RISCV_REG_A1, 0)
        return
    if callback == "osi_slot_120" and machine.name == "ppTask":
        machine.band_calls.append((callback, a0))
        v = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        if v:
            cpu.mem_write(RET_MAP[callback], (0).to_bytes(4, "little"))
        return
    if callback == "osi_slot_376" and machine.name == "pp_create_task":
        # _queue_create(queue_len, item_size): both arguments.
        machine.band_calls.append((callback, a0, a1))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return
    if callback in ("osi_slot_376", "osi_slot_380"):
        machine.band_calls.append((callback, a0))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return
    if callback == "ppGetTxframe" and machine.name == "ppSearchTxframe":
        machine.band_calls.append((callback, a0))
        v = _u32(cpu, RET_MAP[callback])
        if v == 1:
            # Return 0 on first call (a0==0), arena+0x1000 on second call (a0==1)
            cpu.reg_write(rv.UC_RISCV_REG_A0, (arena + 0x1000) if a0 == 1 else 0)
        else:
            cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        return
    if callback == "ppCheckTxAMPDUlength" and machine.name == "ppCalTxAMPDULength":
        machine.band_calls.append((callback, a0, a1, a2, a3, cpu.reg_read(rv.UC_RISCV_REG_A4)))
        v = _u32(cpu, RET_MAP[callback])
        if v & CALTX_OBSERVE:
            # Opt-in (only cases that set the flag): record TxRxCxt and the
            # descriptor area as the checker would see them at this call.
            v &= ~CALTX_OBSERVE
            machine.band_calls.append(("caltx_state",
                                       bytes(cpu.mem_read(arena + 0x2000, 0x3c0)).hex(),
                                       bytes(cpu.mem_read(arena + 0x1200, 0x20)).hex(),
                                       bytes(cpu.mem_read(arena + 0x1a00, 0x80)).hex()))
        if v == 1:
            cpu.reg_write(rv.UC_RISCV_REG_A0, 100 if a1 == 0 else 0)
        elif v == 2:
            # Set txrx[76] = 1 on 2nd call (a1 > 0), return 100 on 1st, 0 on 2nd
            if a1 > 0:
                cpu.mem_write(arena + 0x2000 + 76, b"\x01")
                cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
            else:
                cpu.reg_write(rv.UC_RISCV_REG_A0, 100)
        elif v == 3:
            if a1 > 0:
                cpu.mem_write(arena + 0x2000 + 76, b"\x01")
            cpu.reg_write(rv.UC_RISCV_REG_A0, 100)
        elif v == 4:
            cpu.mem_write(arena + 0x2000 + 76, b"\x01")
            cpu.reg_write(rv.UC_RISCV_REG_A0, 100 if a1 < 200 else 0)
        else:
            cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        return
    if machine.name == "ppResortTxAMPDU" and _u32(cpu, arena + RESORT_FLAG_OFF) == RESORT_FLAG:
        if _resort_observe(machine, callback, cpu, rv, a0, a1, a2):
            return
    if callback == "ppSubFromAMPDU" and machine.name == "ppResortTxAMPDU":
        machine.band_calls.append((callback, "SP" if 0x700000 <= a0 <= 0x900000 else a0, a1))
        if a0 >= 0x1000 and a1 >= 0x1000:
            nxt = _u32(cpu, a1 + 40)
            cpu.mem_write(a0 + 40, nxt.to_bytes(4, "little"))
            cpu.mem_write(a1 + 40, (0).to_bytes(4, "little"))
        return
    if callback in ("ppDequeueTxQ", "ppDequeueTxDone_Locked", "ppDequeueRxq_Locked"):
        machine.band_calls.append((callback, a0) if callback == "ppDequeueTxQ" else (callback,))
        v = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        if v:
            cpu.mem_write(RET_MAP[callback], (0).to_bytes(4, "little"))
        return

    if callback == "osi_slot_424" and machine.name == "pp_coex_tx_request":
        # _coex_pti_get(event, pti), pp_coex_tx_request only (pp-round4): record the
        # pointer too (the body passes txdesc + 32) and store a PTI byte through it, as
        # the coexist callee does. Other targets keep the one-argument record below.
        machine.band_calls.append((callback, a0, "SP" if 0x700000 <= a1 <= 0x900000 else a1))
        if arena <= a1 < arena + 0x4000:
            cpu.mem_write(a1, bytes([PTI_GET_BYTE]))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    n = ARITY.get(callback, 4)
    regs = [a0, a1, a2, a3, cpu.reg_read(rv.UC_RISCV_REG_A4), cpu.reg_read(rv.UC_RISCV_REG_A5)][:n]
    regs = ["SP" if 0x700000 <= r <= 0x900000 else r for r in regs]
    machine.band_calls.append((callback, *regs))
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))


# ppTxFragmentProc's fragmentation cases only (case_families/wave41.py) set
# TXFRAG_MAGIC at arena + TXFRAG_FLAG. With it set, the helpers the body
# leans on behave like the real ones, so the frame it builds (payload, IVs,
# TKIP MIC) is observable in memory; without it every case stays as before.
#   esf_buf_alloc   returns successive buffers from the table at
#                   arena + TXFRAG_ALLOC (u32 index, then u32 entries; 0 = fail)
#   getle32/putle32 load/store a little-endian word
#   xswap           swaps the bytes of each 16-bit half (Michael's XSWAP)
#   ppAssembleMicHdr writes 16 header-derived bytes at a1, then fills the next
#                   u16 at arena + TXFRAG_STALE bytes with 0xc5 (stale stack)
#   ic_get_key      logs a4, a6 and the bytes behind a0..a3, copies 32 key
#                   bytes from arena + TXFRAG_KEY to a5, returns its RET slot
TXFRAG_FLAG = 0x3f00
# Opt-in RET-slot sentinels (see observe): pp_post's ISR send leaves the
# woken flag alone; ppTask's default handler hangs.
PP_POST_WOKEN_UNTOUCHED = 0x4E4B4F57
PPTASK_DEFAULT_HANGS = 0x474E4148
TXFRAG_MAGIC = 0x47415246
PTI_GET_BYTE = 0x0b  # what _coex_pti_get stores for pp_coex_tx_request (see observe)
TXFRAG_ALLOC = 0x3f04
TXFRAG_STALE = 0x3f2c
TXFRAG_KEY = 0x3f40


def _sp(r):
    return "SP" if 0x700000 <= r <= 0x900000 else r


def _txfrag_observe(machine, callback, arena, cpu, rv, a0, a1, a2, a3):
    a0_ret = rv.UC_RISCV_REG_A0
    if callback == "esf_buf_alloc":
        machine.band_calls.append((callback, a0, a1, a2))
        idx = _u32(cpu, arena + TXFRAG_ALLOC)
        buf = _u32(cpu, arena + TXFRAG_ALLOC + 4 + 4 * idx) if idx < 8 else 0
        cpu.mem_write(arena + TXFRAG_ALLOC, (idx + 1).to_bytes(4, "little"))
        cpu.reg_write(a0_ret, buf)
        return True
    if callback == "getle32":
        machine.band_calls.append((callback, _sp(a0)))
        cpu.reg_write(a0_ret, _u32(cpu, a0))
        return True
    if callback == "putle32":
        machine.band_calls.append((callback, _sp(a0), a1))
        cpu.mem_write(a0, (a1 & 0xFFFFFFFF).to_bytes(4, "little"))
        return True
    if callback == "xswap":
        machine.band_calls.append((callback, a0))
        cpu.reg_write(a0_ret, ((a0 & 0xFF00FF00) >> 8) | ((a0 & 0x00FF00FF) << 8))
        return True
    if callback == "ppAssembleMicHdr":
        machine.band_calls.append((callback, a0, _sp(a1)))
        hdr = bytes(cpu.mem_read(a0, 16))
        cpu.mem_write(a1, bytes(b ^ 0x5C for b in hdr))
        stale = int.from_bytes(cpu.mem_read(arena + TXFRAG_STALE, 2), "little")
        if stale:
            cpu.mem_write(a1 + 16, b"\xc5" * stale)
        return True
    if callback == "ic_get_key":
        a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
        a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
        a6 = cpu.reg_read(rv.UC_RISCV_REG_A6)
        machine.band_calls.append((callback, _sp(a0), _sp(a1), _sp(a2), _sp(a3), a4, _sp(a5), a6,
                                   bytes(cpu.mem_read(a0, 1)), bytes(cpu.mem_read(a1, 4)),
                                   bytes(cpu.mem_read(a2, 4)), bytes(cpu.mem_read(a3, 6))))
        cpu.mem_write(a5, bytes(cpu.mem_read(arena + TXFRAG_KEY, 32)))
        cpu.reg_write(a0_ret, _u32(cpu, RET_MAP[callback]))
        return True
    return False
