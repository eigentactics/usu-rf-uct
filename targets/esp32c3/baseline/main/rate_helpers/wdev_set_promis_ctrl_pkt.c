/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

/*
 * The original reads this word through the object-local .LANCHOR12.
 * To link this replacement, expose that same word under the name below
 * from wdev.o. A separate definition would not share the original state.
 */
extern uint32_t g_wdev_last_desc_reset;

/*
 * The published prototype has two parameters, but the original call
 * also sets a2. Use a separate C name for the three-register call.
 */
extern void call_hal_sniffer_rx_set_promis(uint32_t, uint32_t, uint32_t)
    __asm__("hal_sniffer_rx_set_promis");

void wdev_set_promis_ctrl_pkt(uint32_t enable)
{
    const volatile struct wdev_ctrl *ctrl = &wDevCtrl;
    uint32_t control = 0;
    uint32_t ctrl_filter = 0;

    if (enable != 0 && ctrl->promis != 0 &&
        (ctrl->promis_filter & WDEV_PROMIS_FILTER_CTRL) != 0) {
        control = 1;
        /* wdev_set_promis_ctrl_filter() stores the control-frame filter
           (WIFI_PROMIS_CTRL_FILTER_MASK_*) in this word. */
        ctrl_filter = *(const volatile uint32_t *)&g_wdev_last_desc_reset;
    }

    call_hal_sniffer_rx_set_promis(1, control, ctrl_filter);

    /* Match the original's a0 on return, despite the void prototype. */
#ifndef __riscv

#else /* __riscv */
    __asm__ volatile ("li a0, 0" ::: "a0");
#endif /* __riscv */
}
