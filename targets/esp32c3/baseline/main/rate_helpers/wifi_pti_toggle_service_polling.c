/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern uint32_t wifi_pti_toggle_polling_pti_period;
extern uint32_t force_w_on;
extern uint32_t timer0_wifi_pti_low;
extern uint32_t timer0_wifi_pti_high;
extern uint32_t force_coex_timer0_wifi_pti_v2(uint32_t);

__attribute__((naked))
uint32_t wifi_pti_toggle_service_polling(void)
{
    static uint32_t polling_cnt
        __asm__("wifi_pti_toggle_service_polling_cnt")
        __attribute__((used));

    /* The early return leaves a0 unchanged; the other paths return
       whatever the external call leaves in a0. */
    __asm__(
        "lla a5, wifi_pti_toggle_service_polling_cnt\n"
        "lw a4, 0(a5)\n"
        "lla a3, wifi_pti_toggle_polling_pti_period\n"
        "lw a3, 0(a3)\n"
        "addi a4, a4, 1\n"
        "sw a4, 0(a5)\n"
        "bltu a4, a3, 3f\n"

        "addi sp, sp, -16\n"
        "sw s0, 8(sp)\n"
        "sw ra, 12(sp)\n"
        "lla s0, force_w_on\n"
        "sw zero, 0(a5)\n"
        "lw a5, 0(s0)\n"
        "beqz a5, 1f\n"

        "lla a5, timer0_wifi_pti_low\n"
        "lw a0, 0(a5)\n"
        "call force_coex_timer0_wifi_pti_v2\n"
        "sw zero, 0(s0)\n"
        "j 2f\n"

        "1:\n"
        "lla a5, timer0_wifi_pti_high\n"
        "lw a0, 0(a5)\n"
        "call force_coex_timer0_wifi_pti_v2\n"
        "li a5, 1\n"
        "sw a5, 0(s0)\n"

        "2:\n"
        "lw ra, 12(sp)\n"
        "lw s0, 8(sp)\n"
        "addi sp, sp, 16\n"
        "3:\n"
        "ret\n"
    );
}
