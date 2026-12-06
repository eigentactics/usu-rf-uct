/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_rwip_time_get(void);

uint32_t r_lld_per_adv_coex_env_reset(void *env)
{
    if (env == 0)
        return 0;

    uint32_t time = r_rwip_time_get();
    *(uint32_t *)((unsigned char *)env + 92) = time;
    return time;
}
