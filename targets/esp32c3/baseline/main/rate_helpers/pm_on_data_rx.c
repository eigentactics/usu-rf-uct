/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pm_sleep_for(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t pm_rx_data_process(uint32_t, uint32_t);

uint32_t pm_on_data_rx(uint32_t arg0, uint32_t arg1,
                       uint32_t arg2, uint32_t arg3)
{
    if (pm_sleep_for(arg0, arg1, arg2, arg3) == 0)
        return 0;

    uint32_t first_byte = *(const uint8_t *)(uintptr_t)arg2;
    return pm_rx_data_process(first_byte & 1u, (arg3 >> 5) & 1u);
}
