# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 40 (libpp.a(wdev.o))."""

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 8

CALLBACKS = (
    'wifi_log',
    'wifi_assert',
    'wifi_gpio_debug',
    'pp_printf',
    'esf_buf_alloc',
    'esf_buf_recycle',
    'esp_pp_rom_version_get',
    'ets_backup_dma_copy',
    'ets_delay_us',
    'hal_ba_session_restore',
    'hal_ba_session_store',
    'hal_beacon_ie_crc_get',
    'hal_beacon_ie_crc_set',
    'hal_crypto_clr_key_entry',
    'hal_crypto_disable',
    'hal_crypto_enable',
    'hal_crypto_mgmt_rx_enabled',
    'hal_crypto_set_key_entry',
    'hal_disable_mac',
    'hal_enable_mac',
    'hal_get_tsf_time',
    'hal_mac_disable_low_rate',
    'hal_mac_enable_low_rate',
    'hal_mac_ftm_get_t3',
    'hal_mac_interrupt_clr_event',
    'hal_mac_interrupt_get_event',
    'hal_mac_is_dma_enable',
    'hal_mac_is_low_rate_enabled',
    'hal_mac_rx_get_last_dscr',
    'hal_mac_rx_is_dscr_reload',
    'hal_mac_rx_read_rxdscrnext',
    'hal_mac_rx_set_base',
    'hal_mac_rx_set_dscr_reload',
    'hal_mac_tsf_reset',
    'hal_mac_tsf_set_time',
    'hal_pwr_interrupt_clr_event',
    'hal_pwr_interrupt_get_event',
    'hal_sniffer_disable',
    'hal_sniffer_enable',
    'hal_sniffer_rx_set_promis',
    'hal_sniffer_set_promis_misc_pkt',
    'ic_interface_enabled',
    'lmacPostTxComplete',
    'lmacProcessAllTxTimeout',
    'lmacProcessCollisions',
    'lmacProcessRxSucData',
    'lmacRxDone',
    'pp_post',
    'rom_read_hw_noisefloor',
    'roundup2',
    'wDev_AppendRxBlocks',
    'wDev_DiscardFrame',
    'wDev_IndicateCtrlFrame',
    'wDev_IndicateFrame',
    'wDev_ProcessRxSucData',
    'wDev_RxSecError',
    'wDev_Rxbuf_Deinit',
    'wDev_SnifferRxAmpdu',
    'wDev_SnifferRxData',
    'wDev_ftm_record_t2t3',
    'wDev_record_ftm_data',
    'wDev_record_ftm_data_local',
    'wDev_remove_KeyEntry',
    'wdev_bank_load',
    'wdev_bank_store',
    'wdev_csi_len_align',
    'wdev_csi_rx_process',
    'wdev_data_init',
    'wdev_dump_rx_linked_list',
    'wdev_is_data_in_rxlist',
    'wdev_mac_reg_load',
    'wdev_mac_reg_store',
    'wdev_mac_special_reg_load',
    'wdev_mac_special_reg_store',
    'wdev_process_beacon_filter',
    'wdev_process_tbtt',
    'wdev_process_tsf_timer',
    'wdev_record_rx_linked_list',
    'wdev_set_promis_ctrl_pkt',
    'wdev_set_promis_misc_pkt',
    'wDev_ProcessFiq',
    'wdevProcessRxSucDataAll',
    'wDevCheckBlockError',
    'wdev_csi_hw_bug_check',
    'wdev_mac_sleep',
    'wdev_mac_wakeup',
    'wDev_ftm_set_t1t4',
    # OSI function pointer table slots used by wdev.o
    'osi_slot_4',
    'osi_slot_8',
    'osi_slot_40',
    'osi_slot_44',
    'osi_slot_176',
    'osi_slot_256',
    'osi_slot_260',
    'osi_slot_264',
    'osi_slot_344',
    'osi_slot_352',
    'osi_slot_356',
    'osi_slot_360',
    # Indirect callback pointers
    'cb_ftm_set_t1t4',
    'cb_ftm_record_t2t3',
    'cb_ftm_record_t1t4',
    'cb_csi_rx',
    'cb_sniffer_rx',
)

RET_SLOT_BASE = 0x400980
RET_MAP = {name: RET_SLOT_BASE + 4 * i for i, name in enumerate(CALLBACKS)}
ADDR_MAP = {name: CALLBACK_BASE + STUB_STRIDE * i for i, name in enumerate(CALLBACKS)}

ARITY = {
    'esf_buf_alloc': 3,
    'esf_buf_recycle': 1,
    'esp_pp_rom_version_get': 0,
    'ets_backup_dma_copy': 4,
    'ets_delay_us': 1,
    'hal_ba_session_restore': 1,
    'hal_ba_session_store': 1,
    'hal_beacon_ie_crc_get': 0,
    'hal_beacon_ie_crc_set': 1,
    'hal_crypto_clr_key_entry': 2,
    'hal_crypto_disable': 1,
    'hal_crypto_enable': 0,
    'hal_crypto_mgmt_rx_enabled': 0,
    'hal_crypto_set_key_entry': 1,
    'hal_disable_mac': 0,
    'hal_enable_mac': 0,
    'hal_get_tsf_time': 1,
    'hal_mac_disable_low_rate': 0,
    'hal_mac_enable_low_rate': 0,
    'hal_mac_ftm_get_t3': 0,
    'hal_mac_interrupt_clr_event': 1,
    'hal_mac_interrupt_get_event': 0,
    'hal_mac_is_dma_enable': 0,
    'hal_mac_is_low_rate_enabled': 0,
    'hal_mac_rx_get_last_dscr': 0,
    'hal_mac_rx_is_dscr_reload': 0,
    'hal_mac_rx_read_rxdscrnext': 0,
    'hal_mac_rx_set_base': 1,
    'hal_mac_rx_set_dscr_reload': 0,
    'hal_mac_tsf_reset': 1,
    'hal_mac_tsf_set_time': 3,
    'hal_pwr_interrupt_clr_event': 1,
    'hal_pwr_interrupt_get_event': 0,
    'hal_sniffer_disable': 0,
    'hal_sniffer_enable': 0,
    'hal_sniffer_rx_set_promis': 2,
    'hal_sniffer_set_promis_misc_pkt': 2,
    'ic_interface_enabled': 1,
    'lmacPostTxComplete': 0,
    'lmacProcessAllTxTimeout': 0,
    'lmacProcessCollisions': 0,
    'lmacProcessRxSucData': 0,
    'lmacRxDone': 1,
    'pp_post': 2,
    'pp_printf': 1,
    'rom_read_hw_noisefloor': 0,
    'roundup2': 2,
    'wDev_AppendRxBlocks': 4,
    'wDev_DiscardFrame': 2,
    'wDev_IndicateCtrlFrame': 4,
    'wDev_IndicateFrame': 5,
    'wDev_ProcessRxSucData': 2,
    'wDev_RxSecError': 1,
    'wDev_Rxbuf_Deinit': 0,
    'wDev_SnifferRxAmpdu': 3,
    'wDev_SnifferRxData': 4,
    'wDev_ftm_record_t2t3': 2,
    'wDev_record_ftm_data': 1,
    'wDev_record_ftm_data_local': 1,
    'wDev_remove_KeyEntry': 2,
    'wdev_bank_load': 3,
    'wdev_bank_store': 3,
    'wdev_csi_len_align': 1,
    'wdev_csi_rx_process': 6,
    'wdev_data_init': 0,
    'wdev_dump_rx_linked_list': 2,
    'wdev_is_data_in_rxlist': 0,
    'wdev_mac_reg_load': 1,
    'wdev_mac_reg_store': 1,
    'wdev_mac_special_reg_load': 0,
    'wdev_mac_special_reg_store': 0,
    'wdev_process_beacon_filter': 0,
    'wdev_process_tbtt': 1,
    'wdev_process_tsf_timer': 1,
    'wdev_record_rx_linked_list': 1,
    'wdev_set_promis_ctrl_pkt': 1,
    'wdev_set_promis_misc_pkt': 1,
    'osi_slot_4': 0,
    'wifi_gpio_debug': 2,
    'osi_slot_8': 2,
    'osi_slot_40': 1,
    'osi_slot_44': 2,
    'osi_slot_176': 1,
    'osi_slot_256': 0,
    'osi_slot_260': 0,
    'osi_slot_264': 1,
    'osi_slot_344': 1,
    'osi_slot_352': 1,
    'osi_slot_356': 1,
    'osi_slot_360': 1,
    'cb_ftm_set_t1t4': 1,
    'cb_ftm_record_t2t3': 2,
    'cb_ftm_record_t1t4': 2,
    'cb_csi_rx': 2,
    'cb_sniffer_rx': 2,
}


def stub_asm(selected):
    lines = ['.section .wave40_callbacks,"ax"']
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


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def observe(machine, callback, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)

    if callback == "memcpy":
        if a2:
            cpu.mem_write(a0, bytes(cpu.mem_read(a1, a2)))
        cpu.reg_write(rv.UC_RISCV_REG_A0, a0)
        return
    if callback == "memset":
        if a2:
            cpu.mem_write(a0, bytes([a1 & 0xFF]) * a2)
        cpu.reg_write(rv.UC_RISCV_REG_A0, a0)
        return
    if callback == "roundup2":
        mask = (a1 - 1) if a1 else 0
        cpu.reg_write(rv.UC_RISCV_REG_A0, (a0 + mask) & ~mask)
        return
    if callback == "wifi_log":
        machine.band_calls.append(("wifi_log", a0, a1, a2))
        return
    if callback == "wifi_assert":
        machine.band_calls.append(("wifi_assert", a0, a3))
        return
    if callback == "pp_printf":
        machine.band_calls.append(("pp_printf", a1))
        return
    if callback == "hal_get_tsf_time":
        machine.band_calls.append(("hal_get_tsf_time", a0))
        lo = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
        cpu.reg_write(rv.UC_RISCV_REG_A1, 0)
        return
    if machine.name == "wDev_Insert_KeyEntry" and callback == "hal_crypto_set_key_entry":
        # (index, key, cipher byte, entry): entry is a 9-byte stack record.
        machine.band_calls.append((callback, a0, a1, a2 & 0xFF, bytes(cpu.mem_read(a3, 9))))
        return
    if machine.name == "wDev_Insert_KeyEntry" and callback == "hal_crypto_enable":
        machine.band_calls.append((callback, a0 & 0xFF, a1 & 0xFF, a2 & 0xFF, a3 & 0xFF))
        return
    if callback == "hal_mac_ftm_get_t3":
        # uint64_t result in a0:a1; a fixed high word keeps a1 deterministic.
        machine.band_calls.append((callback,))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        cpu.reg_write(rv.UC_RISCV_REG_A1, 0)
        return
    if callback == "wDev_ftm_record_t2t3":
        # (frame + 10, token, t2 in a2:a3, t3 in a4:a5, rssi, 0): every argument word.
        machine.band_calls.append((callback, a0, a1, a2, a3, cpu.reg_read(rv.UC_RISCV_REG_A4),
                                   cpu.reg_read(rv.UC_RISCV_REG_A5), cpu.reg_read(rv.UC_RISCV_REG_A6),
                                   cpu.reg_read(rv.UC_RISCV_REG_A7)))
        return
    if callback in ("cb_ftm_record_t2t3", "cb_ftm_record_t1t4"):
        # ftm_record_{t2t3,t1t4}_cb(peer, token, t in a2:a3, t in a4:a5, rssi, a7): the
        # wDev_ftm_record_* trampolines must forward every argument register (fixtures/ftm-fix-01:
        # a two-argument C prototype reused a5 for the callback pointer and destroyed t3's high word).
        machine.band_calls.append((callback, *(cpu.reg_read(rv.UC_RISCV_REG_X10 + i) for i in range(8))))
        return
    if callback == "hal_mac_rx_is_dscr_reload":
        machine.band_calls.append(("hal_mac_rx_is_dscr_reload",))
        if getattr(machine, "read_seq", None) and RET_MAP[callback] in machine.read_seq:
            # A case's read_seq for the return slot (verify.py READ_SEQ_TARGETS bodies only): this
            # host-side read does not fire the emulator's read hook, so apply the sequence here.
            machine.read_seq_read(cpu, None, RET_MAP[callback], 4, 0, None)
        v = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        if v:
            cpu.mem_write(RET_MAP[callback], (0).to_bytes(4, "little"))
        return
    if callback in ("osi_slot_176", "osi_slot_344", "osi_slot_352", "osi_slot_356", "osi_slot_360"):
        if callback == "osi_slot_352":
            # wifi_osi_funcs_t._calloc_internal(size_t n, size_t size) (arity sweep, verifier-audit-02/arity).
            machine.band_calls.append((callback, a0, a1))
        else:
            machine.band_calls.append((callback, a0))
        v = _u32(cpu, RET_MAP[callback])
        if callback == "osi_slot_360" and v == 1:
            v = (arena + 0x1300) if a0 <= 8 else 0
        cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        return
    if callback in ("hal_mac_interrupt_get_event", "hal_pwr_interrupt_get_event"):
        machine.band_calls.append((callback,))
        v = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        if v:
            cpu.mem_write(RET_MAP[callback], (0).to_bytes(4, "little"))
        return

    if callback == "ic_interface_enabled" and _u32(cpu, RET_MAP[callback]) & 0x80000000:
        # Opt-in per-interface answer: a return word of 0x80000000 | mask returns
        # bit a0 of mask. Words without bit 31 keep the single shared answer.
        machine.band_calls.append((callback, a0))
        mask = _u32(cpu, RET_MAP[callback]) & 0x7FFFFFFF
        cpu.reg_write(rv.UC_RISCV_REG_A0, (mask >> a0) & 1 if a0 < 31 else 0)
        return

    n = ARITY.get(callback, 4)
    regs = [a0, a1, a2, a3, cpu.reg_read(rv.UC_RISCV_REG_A4), cpu.reg_read(rv.UC_RISCV_REG_A5)][:n]
    machine.band_calls.append((callback, *regs))
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
