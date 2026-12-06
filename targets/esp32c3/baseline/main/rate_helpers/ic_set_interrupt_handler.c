/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

#include "net80211/osi_funcs.h"
#include "core/wifi_menuconfig.h"

extern uint32_t hal_init(void);
extern void wDev_ProcessFiq(void);

static int32_t wifi_interrupt_cpu(void)
{
    return g_wifi_menuconfig.wifi_task_core_id;
}

void ic_set_interrupt_handler(void)
{
    (void)hal_init();

    g_osi_funcs_p->_set_intr(wifi_interrupt_cpu(), 2, 1, 1);
    g_osi_funcs_p->_set_intr(wifi_interrupt_cpu(), 0, 1, 1);
    g_osi_funcs_p->_set_isr(1, (void *)wDev_ProcessFiq, NULL);
    g_osi_funcs_p->_ints_on(2);
}
