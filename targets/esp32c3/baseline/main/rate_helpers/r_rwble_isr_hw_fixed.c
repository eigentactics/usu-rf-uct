/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t g_bt_plf_log_level[];

typedef uint32_t isr_word_t __attribute__((__may_alias__));
typedef void *(*isr_state_fn_t)(uint32_t);

__attribute__((section(".iram1.2")))
uint32_t r_rwble_isr_hw_fixed(uint32_t irq_status)
{
    isr_state_fn_t get_state = (isr_state_fn_t)r_ip_funcs_p[582];
    volatile isr_word_t *state = get_state(irq_status);

    if (irq_status == UINT32_C(0x00020000)) {
        state[17] += UINT32_C(1);
        return UINT32_C(0);
    }

    if (irq_status == UINT32_C(0x00400001)) {
        state[0] += UINT32_C(1);
        state[22] += UINT32_C(1);
        return UINT32_C(0);
    }

    *(volatile isr_word_t *)(void *)g_bt_plf_log_level = UINT32_C(3);
    return UINT32_MAX;
}
