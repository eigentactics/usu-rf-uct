/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Word-sized declarations for the RV32 register ABI. Some calls leave
 * their a0 value in place for the subsequent descriptor-release call. */
extern volatile uintptr_t lld_scan_env;
extern volatile uintptr_t p_lld_env;

extern uint32_t r_lld_rxdesc_check_hack(uint32_t index);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uintptr_t r_ble_log_internal_x3(uint32_t tag, uint32_t time,
                                      uint32_t status, uint32_t detail);
extern uintptr_t r_ble_log_internal_hex(uint32_t tag, uint32_t length,
                                       uintptr_t data);
extern void r_lld_rxdesc_free(uintptr_t incoming_a0);
extern uintptr_t r_sdk_config_get_opts_ext(void);
extern uintptr_t r_lld_continue_scan_rx_isr_end_process(uint32_t scan);
extern uintptr_t r_lld_ext_scan_dynamic_pti_reset(uintptr_t scan_state);

extern void r_lld_scan_process_pkt_rx_legacy_adv(uint32_t scan, uint32_t type,
                                                uint32_t index, void *report);
extern void r_lld_scan_process_pkt_rx_ext_adv(uint32_t scan, uint32_t type,
                                             uint32_t index, void *report);
extern void r_lld_scan_process_pkt_rx_adv_rep_hack(uint32_t scan, uint32_t type,
                                                  uint32_t index, void *report);

static inline uint32_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint32_t load16(uintptr_t addr)
{
    return *(const volatile uint16_t *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile uint32_t *)addr;
}

static inline uint32_t rx_halfword(uint32_t offset)
{
    return load16(r_emi_get_mem_addr_by_offset(0x1000u) + offset);
}

uintptr_t r_lld_scan_process_pkt_rx_hack(uint32_t scan)
{
    uintptr_t env = lld_scan_env;
    uintptr_t state = load32(env + (scan << 2));
    uint32_t tx_offset = 14u * ((9u * load8(env + 13u)) & 0xffu);

    for (;;) {
        uint32_t checked = r_lld_rxdesc_check_hack(load8(state + 56u));
        uintptr_t a0;

        if (checked == 0) {
            a0 = r_emi_get_mem_addr_by_offset(0x1400u) + tx_offset;
            if ((load16(a0) & 0x8000u) != 0) {
                uintptr_t src = r_emi_get_mem_addr_by_offset(0x1400u);
                uint32_t value = load16(src + tx_offset);
                a0 = r_emi_get_mem_addr_by_offset(0x1400u);
                *(volatile uint16_t *)(a0 + tx_offset) =
                    (uint16_t)(value & 0x7fffu);
            }
            return a0;
        }

        uint32_t index = load8(p_lld_env + 216u);
        uint32_t desc = 20u * index;
        uint32_t data_offset = rx_halfword(desc + 18u);
        uint32_t status = rx_halfword(desc + 2u);
        uint32_t detail = (rx_halfword(desc + 6u) >> 8) & 63u;
        uint32_t flags = rx_halfword(desc + 6u) >> 14;
        uint32_t initial_type = rx_halfword(desc + 4u) & 15u;
        uint32_t time_hi = rx_halfword(desc + 10u);
        uint32_t time_lo = rx_halfword(desc + 8u);
        uint32_t fine = rx_halfword(desc + 12u) & 1023u;
        uint32_t ticks = (time_hi << 16) | time_lo;
        uint32_t time = (uint32_t)(((uint64_t)ticks * 625u +
                                   (uint16_t)(624u - fine)) >> 1);

        if (initial_type > 6u && load8(state + 61u) != 0) {
            if (load8(state + 62u) == 1u)
                detail = load8(state + 84u);
            else
                detail = load32(state + 44u) & 63u;
        }

        uintptr_t header_addr =
            r_emi_get_mem_addr_by_offset(0x1000u) + desc + 4u;
        uint32_t scan_index = load8(state + 56u);
        uint32_t header = load16(header_addr);

        a0 = r_ble_log_internal_x3(
            0x20a10004u, time, (header << 16) | status,
            scan_index | (index << 8) | (detail << 16) |
            (((flags << 4) | flags) << 24));

        if (load16(state + 54u) > 1650u) {
            r_lld_rxdesc_free(a0);
            continue;
        }

        uint32_t type = rx_halfword(desc + 4u) & 15u;
        uint32_t eligible;
        uint32_t reject;

        if (type <= 6u) {
            eligible = load8(lld_scan_env + 23u);
            if (eligible != 0)
                (void)r_lld_ext_scan_dynamic_pti_reset(state);
            else
                eligible = checked;
        } else {
            uint32_t limit = rx_halfword(desc + 16u) & 63u;
            uint32_t length = rx_halfword(desc + 4u) >> 8;
            eligible = limit < length;
        }
        reject = type <= 8u ? ((296u >> type) & 1u) : checked;

        a0 = r_sdk_config_get_opts_ext();
        if (load8(a0 + 24u) == 0 && type > 6u)
            reject = checked;

        if ((status & 0x602du) == 0 && eligible != 0 && reject == 0) {
            struct {
                uint32_t first;
                uint32_t second;
                uint16_t tail;
            } report;

            /* The filters above make the original assertion unreachable:
             * type > 8 or a set bit in 296 always makes reject nonzero. */
            *(volatile uint16_t *)&report.tail = 0;
            *(volatile uint8_t *)&report.tail = 0xffu;
            *(volatile uint8_t *)(state + 67u) = 1;
            *(volatile uint32_t *)&report.first = 0;
            *(volatile uint32_t *)&report.second = 0;

            if (type <= 6u)
                r_lld_scan_process_pkt_rx_legacy_adv(scan, type, index, &report);
            else
                r_lld_scan_process_pkt_rx_ext_adv(scan, type, index, &report);

            r_lld_scan_process_pkt_rx_adv_rep_hack(scan, type, index, &report);
            uint32_t length = rx_halfword(desc + 4u) >> 8;
            uintptr_t data = r_emi_get_mem_addr_by_offset(data_offset);
            a0 = r_ble_log_internal_hex(0x20a1013cu, length, data);
        } else if ((load32(0x60031048u) & 8u) != 0) {
            a0 = r_lld_continue_scan_rx_isr_end_process(scan);
            if (load8(lld_scan_env + 23u) != 0)
                a0 = r_lld_ext_scan_dynamic_pti_reset(state);
        }

        r_lld_rxdesc_free(a0);
    }
}
