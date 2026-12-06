/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void hal_sniffer_enable(void);
extern void hal_sniffer_disable(void);
extern void wdev_set_promis_misc_pkt(uint32_t);
extern void wdev_set_promis_ctrl_pkt(uint32_t);

void wdev_set_promis(uint32_t promis)
{
    uint32_t enabled = (promis != 0u);

    if (enabled)
        wifi_log(6u, 0x800u, 3u, "ic_enable_sniffer");
    else
        wifi_log(6u, 0x800u, 3u, "ic_disable_sniffer");
    wDevCtrl.promis = (uint8_t)enabled;

    if (enabled)
        hal_sniffer_enable();
    else
        hal_sniffer_disable();

    wdev_set_promis_misc_pkt(enabled);
    wdev_set_promis_ctrl_pkt(enabled);
}
