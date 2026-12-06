/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void interrupt_set_wrapper(uint32_t, uint32_t, uint32_t, uint32_t);
extern void cmd_polling_handler(void *);
extern void interrupt_handler_set_wrapper(uint32_t, void (*)(void *), void *);
extern void t0_start_toggle(uint32_t);
extern uint32_t interrupt_on_wrapper(uint32_t);

uint32_t cmd_polling_start(uint32_t interval)
{
    interrupt_set_wrapper(0, 32, 5, 1);
    interrupt_handler_set_wrapper(5, cmd_polling_handler, 0);
    t0_start_toggle(interval);
    return interrupt_on_wrapper(5);
}
