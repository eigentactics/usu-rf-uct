/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_adv_test_init(uint32_t);
extern void rw_le_v9_adv_service_polling(void);
extern uint32_t cmd_polling_attach(uint32_t, uint32_t, void (*)(void),
                                   uint32_t);

uint32_t rw_le_v9_adv_polling(uint32_t a0)
{
    rw_le_v9_adv_test_init(a0);
    return cmd_polling_attach(0, 0, rw_le_v9_adv_service_polling, 0);
}
