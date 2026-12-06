/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t lld_test_env[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*test_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*test_insert_fn)(void *);

static uint32_t test_assert_at(uint32_t line)
{
    return ((test_assert_fn)r_plf_funcs_p[2])(0, "lld_test.c", line);
}

uint32_t r_lld_test_evt_canceled_cbk(void *event)
{
    uint32_t current_event;
    memcpy(&current_event, lld_test_env, sizeof current_event);

    if (current_event != (uintptr_t)event)
        (void)test_assert_at(446);

    if (event == NULL)
        return test_assert_at(466);

    uint8_t *bytes = event;
    if (bytes[42] != 0)
        (void)test_assert_at(453);

    bytes[22] = (uint8_t)(bytes[22] + rwip_priority[13]);

    uint32_t result = ((test_insert_fn)r_ip_funcs_p[428])(event);
    if (result != 0)
        return test_assert_at(461);

    return result;
}
