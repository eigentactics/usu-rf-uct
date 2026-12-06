/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_adv_test_init(uint32_t);
extern void interrupt_set_wrapper(uint32_t, uint32_t, uint32_t, uint32_t);
extern void t1_toggle_refresh_rw_v9(void *);
extern void interrupt_handler_set_wrapper(uint32_t, void (*)(void *), void *);
extern void t1_start_toggle(uint32_t);
extern uint32_t interrupt_on_wrapper(uint32_t);

uint32_t rw_le_v9_adv_service(uint32_t a0)
{
    rw_le_v9_adv_test_init(a0);
    interrupt_set_wrapper(0, 34, 4, 1);
    interrupt_handler_set_wrapper(4, t1_toggle_refresh_rw_v9, 0);
    t1_start_toggle(100);
    return interrupt_on_wrapper(4);
}
