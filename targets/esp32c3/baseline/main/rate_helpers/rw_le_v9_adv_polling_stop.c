/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_adv_service_polling(void);
extern void cmd_polling_dettach(uint32_t, uint32_t, void (*)(void));
extern uint32_t rf_rw_v9_le_disable(void);

uint32_t rw_le_v9_adv_polling_stop(void)
{
    cmd_polling_dettach(0, 0, rw_le_v9_adv_service_polling);
    uint32_t result = rf_rw_v9_le_disable();

    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60031000u;
    *reg = *reg | UINT32_C(0x80000000);

    return result;
}
