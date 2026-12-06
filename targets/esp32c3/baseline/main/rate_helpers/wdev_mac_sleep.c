/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/hal_mac.h"
#include "pp/wdev.h"

extern int wdev_is_data_in_rxlist(void);
extern void wdev_mac_special_reg_store(void);
extern void wdev_mac_reg_store(void *);
extern void hal_disable_mac(void);

/* The original caller saves the raw RV32 a0 value despite the void prototype. */
extern uint32_t hal_disable_mac_a0(void) __asm__("hal_disable_mac");

typedef uint32_t alias_u32 __attribute__((__may_alias__));

void wdev_mac_sleep(void)
{
    volatile struct wdev_mac_sleep *const sleep = &wDevMacSleep;
    volatile uint32_t *const rx_control = &WIFI_MAC_REG32(WIFI_MAC_RX_CTRL_REG);
    const uint32_t rx_enable = WIFI_MAC_RX_CTRL_ENABLE;

    /* Test the pointer as a plain word, as retail's block layout implies. */
    if (*(volatile alias_u32 *)&sleep->reg_buf == 0)
        return;

    *rx_control = *rx_control & ~rx_enable;

    int pending = wdev_is_data_in_rxlist();
    sleep->rx_pending = (uint8_t)pending;
    if (pending != 0) {
        *rx_control = *rx_control | rx_enable;
        return;
    }

    sleep->sleeping = 1;
    wdev_mac_special_reg_store();
    sleep->mac_state = hal_disable_mac_a0();
    wdev_mac_reg_store(sleep->reg_buf);
    sleep->rx_head = *(const volatile alias_u32 *)(const void *)&wDevCtrl.rx_head;
    g_osi_funcs_p->_wifi_rtc_enable_iso();
}
