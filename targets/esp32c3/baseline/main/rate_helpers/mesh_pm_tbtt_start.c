/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t mesh_w50_send_null_cnt_1;
extern void pm_send_nullfunc(uint32_t);
extern void esp_mesh_sync_interface_tsf(int32_t, uint32_t, uint32_t,
                                        uint32_t);

static uint32_t __attribute__((used, noinline))
mesh_pm_tbtt_start_impl(int32_t incoming_a0)
{
    uint32_t next = mesh_w50_send_null_cnt_1 + UINT32_C(1);

    if ((int32_t)next % 80 != 0) {
        mesh_w50_send_null_cnt_1 = next;
    } else {
        mesh_w50_send_null_cnt_1 = 0;
        pm_send_nullfunc(0);
        esp_mesh_sync_interface_tsf(incoming_a0 >> 10, 1, 0, 1);
    }

    return 0;
}

/* The original entry point reads a0 despite its void parameter list. */
__attribute__((naked))
uint32_t mesh_pm_tbtt_start(void)
{
    __asm__("tail mesh_pm_tbtt_start_impl");
}
