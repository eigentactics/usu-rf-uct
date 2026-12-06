/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct llm_env_layout {
    unsigned char reserved[8];
    unsigned char *activities;
};

extern struct llm_env_layout *volatile p_llm_env;
extern void r_sch_plan_rem(void *element);

/* Model the tail call's outgoing a0 as a word-sized return value. */
extern uint32_t r_ble_log_internal_x1(const void *site, uint32_t value);

uint32_t r_llm_activity_free_set(uint32_t activity_id)
{
    const uint32_t offset = activity_id * UINT32_C(68);
    const uint32_t reg_addr =
        (UINT32_C(0x1800c4cb) + activity_id) << 2;

    *(volatile uint32_t *)(uintptr_t)reg_addr = 0;

    unsigned char *activity = p_llm_env->activities + offset;
    *(volatile unsigned char *)(activity + 64) = 0;
    r_sch_plan_rem(activity + 12);

    /* Reload the environment and activity state after the scheduler call. */
    activity = p_llm_env->activities + offset;
    const uint32_t state = *(volatile unsigned char *)(activity + 64);

    return r_ble_log_internal_x1(
        (const void *)(uintptr_t)UINT32_C(0x404e0176),
        (state << 8) | activity_id);
}
