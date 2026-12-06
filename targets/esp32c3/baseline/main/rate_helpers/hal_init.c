/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

#include "net80211/osi_funcs.h"
#include "pp/hal_mac.h"

extern void mac_txrx_init(void);
extern int hal_mac_rx_set_policy(uint32_t, uint32_t, uint32_t, uint32_t);
extern void mac_rxbuf_init(void);
extern void mac_last_rxbuf_init(void);
extern void hal_mac_rate_autoack_init(void);
extern void hal_mac_disable_low_rate(void);
extern void hal_crypto_init(void);
extern void hal_attenna_init(void);
extern void hal_timer_update_by_rtc(uint32_t, uint32_t);
extern void hal_coex_pti_init(void);
extern void hal_set_rx_active_pti(uint32_t);
extern void hal_set_rx_ack_pti(uint32_t);
extern void hal_set_wifi_default_pti(uint32_t);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

void hal_init(void)
{
    MMIO32(0x60033d14u) |= 2u;
    while ((MMIO32(0x60033d14u) & 1u) == 0u) {
    }

    MMIO32(WIFI_MAC_INT_ENA_REG) = 0u;
    MMIO32(WIFI_MAC_INT_CLR_REG) = UINT32_MAX;

    mac_txrx_init();

    for (uint32_t i = 0; i < 4u; ++i) {
        volatile uint32_t *reg =
            (volatile uint32_t *)(uintptr_t)(0x600330d8u + 4u * i);
        *reg |= 5u;
        *reg &= 0xfffff6ffu;
        (void)hal_mac_rx_set_policy(i, 0u, 0u, 0u);
    }

    mac_rxbuf_init();
    mac_last_rxbuf_init();
    hal_mac_rate_autoack_init();
    hal_mac_disable_low_rate();
    hal_crypto_init();
    hal_attenna_init();

    MMIO32(WIFI_MAC_INT_ENA_REG) = 0x19a879e0u;
    MMIO32(0x60033c6cu) |= 0x10000000u;
    MMIO32(0x6003309cu) = (MMIO32(0x6003309cu) & 0xffffff00u) | 1u;
    MMIO32(0x6003309cu) = (MMIO32(0x6003309cu) & 0xffff00ffu) | 0x200u;
    MMIO32(0x6003309cu) |= 0x00100000u;

    uint32_t rtc_cal = g_osi_funcs_p->_slowclk_cal_get();
    hal_timer_update_by_rtc(1u, rtc_cal);
    hal_coex_pti_init();

    uint8_t pti[2] = {0u, 0u};
    (void)g_osi_funcs_p->_coex_pti_get(3u, &pti[0]);
    (void)g_osi_funcs_p->_coex_pti_get(15u, &pti[1]);

    hal_set_rx_active_pti(0u);
    hal_set_rx_ack_pti(pti[0]);
    hal_set_wifi_default_pti(pti[1]);
}
