/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t (*con_evt_func_cb)(void);

/* The null path leaves the incoming a0 unchanged. The callback path
   tail-jumps with a0 and the caller's return address intact. */
__attribute__((naked))
uint32_t ble_con_evt_status_update(void)
{
    __asm__(
        "lui a5, %hi(con_evt_func_cb)\n\t"
        "lw a5, %lo(con_evt_func_cb)(a5)\n\t"
        "beqz a5, 1f\n\t"
        "jr a5\n"
        "1:\n\t"
        "ret\n\t"
    );
}
