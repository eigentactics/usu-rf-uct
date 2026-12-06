/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/hal_mac.h"
#include "pp/wdev.h"

extern void wdev_mac_reg_load(void *);
extern void hal_enable_mac(void);
extern void wdev_mac_special_reg_load(void);

/* Preserve the a0 and a1 values at the original call site. */
extern void hal_enable_mac_with_regs(uint32_t, uint32_t)
    __asm__("hal_enable_mac");

typedef uint32_t alias_u32 __attribute__((__may_alias__));

__attribute__((__section__(".wifi0iram.11")))
void wdev_mac_wakeup(void)
{
    volatile struct wdev_mac_sleep *const sleep = &wDevMacSleep;
    volatile uint32_t *const reg_3c00 =
        (volatile uint32_t *)(uintptr_t)0x60033c00u;
    volatile uint32_t *const rx_ctrl = &WIFI_MAC_REG32(WIFI_MAC_RX_CTRL_REG);

    if (sleep->rx_pending != 0) {
        sleep->rx_pending = 0;
        return;
    }

    if (sleep->sleeping == 0)
        return;

    /* Read the pointer as a plain word, as retail's block layout implies. */
    uintptr_t saved = *(volatile alias_u32 *)&sleep->reg_buf;
    sleep->sleeping = 0;
    if (saved == 0)
        return;

    g_osi_funcs_p->_wifi_rtc_disable_iso();

    uint32_t reg_value = *reg_3c00;
    saved = *(volatile alias_u32 *)&sleep->reg_buf;
    *reg_3c00 = reg_value | UINT32_C(0xf0);

    *rx_ctrl &= ~WIFI_MAC_RX_CTRL_ENABLE;
    wdev_mac_reg_load((void *)saved);

    uint32_t rx_head = sleep->rx_head;
    uint32_t mac_state = sleep->mac_state;
    hal_enable_mac_with_regs(mac_state, rx_head);
    wdev_mac_special_reg_load();

    *rx_ctrl |= WIFI_MAC_RX_CTRL_ENABLE;
}
