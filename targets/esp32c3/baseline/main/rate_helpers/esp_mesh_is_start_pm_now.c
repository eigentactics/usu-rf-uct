/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint32_t mesh_w50_rx_bcn_count_0;

extern uint32_t pm_is_open(void);
extern uint32_t esp_mesh_get_running_active_duty_cycle(void);

uint32_t esp_mesh_is_start_pm_now(void)
{
    if (*(const unsigned char *)&g_mesh_is_root != 0)
        return 1;

    if (pm_is_open() != 0)
        return 1;

    if (esp_mesh_get_running_active_duty_cycle() == 100)
        return 0;

    uint32_t count = mesh_w50_rx_bcn_count_0 + 1u;

    /* The increment wraps at 32 bits, and the comparison is signed. */
    if (count > 24u && count < UINT32_C(0x80000000)) {
        mesh_w50_rx_bcn_count_0 = 0;
        return 1;
    }

    mesh_w50_rx_bcn_count_0 = count;
    return 0;
}
