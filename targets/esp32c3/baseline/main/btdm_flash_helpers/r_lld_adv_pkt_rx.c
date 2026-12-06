/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *volatile lld_adv_env[];
extern uint8_t *volatile p_lld_env;

extern uint32_t r_lld_rxdesc_check_hack(uint32_t);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uint32_t r_lld_adv_pkt_rx_connect_ind_hack(uint32_t);
extern void r_lld_adv_pkt_rx_send_scan_req_evt_hack(uint32_t);
extern void r_lld_rxdesc_free(void);

uint32_t r_lld_adv_pkt_rx(uint32_t activity)
{
    uint8_t *volatile *const adv_slot = &lld_adv_env[activity];
    uint32_t result = 0;

    while (r_lld_rxdesc_check_hack(activity) != 0) {
        const uint32_t index = ((const volatile uint8_t *)p_lld_env)[216];
        const uint32_t offset = index * 20u;

        uintptr_t base = r_emi_get_mem_addr_by_offset(0x1000u);
        const uint32_t status =
            *(const volatile uint16_t *)(base + offset + 2u);

        base = r_emi_get_mem_addr_by_offset(0x1000u);
        const uint32_t header =
            *(const volatile uint16_t *)(base + offset + 4u);

        r_ble_log_internal_x2(0x20a000e9u, (header << 16) | status,
                             (index << 8) | activity);

        if ((status & 0x603du) == 0) {
            base = r_emi_get_mem_addr_by_offset(0x1000u);
            const uint32_t type =
                *(const volatile uint16_t *)(base + offset + 4u) & 0x0fu;

            if (type == 5u) {
                result = r_lld_adv_pkt_rx_connect_ind_hack(activity);
            } else {
                const volatile uint8_t *adv = *adv_slot;
                if (adv[138] != 0 && type == 3u)
                    r_lld_adv_pkt_rx_send_scan_req_evt_hack(activity);
            }
        }

        r_lld_rxdesc_free();
    }

    return result;
}
