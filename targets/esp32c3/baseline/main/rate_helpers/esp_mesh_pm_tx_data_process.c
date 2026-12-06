/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pm_check_state(void);
extern uint32_t pm_is_waked(void);

uint32_t esp_mesh_pm_tx_data_process(uint32_t address)
{
    uint8_t *const result = (uint8_t *)(uintptr_t)address;

    *result = (pm_check_state() != 0 && pm_is_waked() == 0);
    return 0;
}
