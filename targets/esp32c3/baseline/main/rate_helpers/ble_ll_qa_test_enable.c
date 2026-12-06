/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t ble_ll_qa_test_enable(void *arg)
{
    typedef uint8_t *(*qa_test_fn)(void *);

    qa_test_fn get_flag = (qa_test_fn)r_ip_funcs_p[581];
    uint8_t enabled = (uint8_t)((uintptr_t)arg & 1u);
    uint8_t *flag = get_flag(arg);

    *(volatile uint8_t *)flag = enabled;
    return (uint32_t)(uintptr_t)flag;
}
