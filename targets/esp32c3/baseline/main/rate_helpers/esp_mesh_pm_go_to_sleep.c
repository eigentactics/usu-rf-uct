/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void pm_tx_null_data_done_process(uint32_t, void *, void *);

uint32_t esp_mesh_pm_go_to_sleep(uint32_t mode, void *first, void *second)
{
    if (mode != 0) {
        *(volatile unsigned char *)first = 1;
        *(volatile unsigned char *)second = 0;
    } else {
        *(volatile unsigned char *)second = 1;
        *(volatile unsigned char *)first = 0;
    }

    pm_tx_null_data_done_process(1, 0, 0);
    return 0;
}
