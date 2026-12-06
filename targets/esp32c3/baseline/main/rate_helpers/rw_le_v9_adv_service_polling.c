/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_error_print(void);
extern uint32_t rw_le_v9_evt_refresh(uint32_t, uint32_t);

uint32_t rw_le_v9_adv_service_polling(void)
{
    rw_le_v9_error_print();
    return rw_le_v9_evt_refresh(0x3fcd0100u, 1u);
}
