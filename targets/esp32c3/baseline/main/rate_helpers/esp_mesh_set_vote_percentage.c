/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_cfg_vote_percent;
extern int __lesf2(float, float);
extern int __gtsf2(float, float);

uint32_t esp_mesh_set_vote_percentage(void *arg0, void *arg1,
                                      uint32_t arg2, uint32_t arg3)
{
    union {
        uint32_t bits;
        float value;
    } vote = { .bits = (uint32_t)(uintptr_t)arg0 };

    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (__lesf2(vote.value, 0.0f) <= 0 ||
        __gtsf2(vote.value, 1.0f) > 0)
        return UINT32_C(0x4008);

    g_mesh_cfg_vote_percent = vote.bits;
    return 0;
}
