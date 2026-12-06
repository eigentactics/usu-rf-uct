/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_mesh_remain_nwk_duty[15];
extern void **g_osi_funcs_p;
extern void mesh_nwk_duty_clr_remaining(void);

uint32_t mesh_nwk_duty_set_remaining(void *arg)
{
    const uint8_t *src = arg;
    uint8_t *dst = esp_mesh_remain_nwk_duty;
    uint32_t remaining = (uint32_t)src[3]
                       | ((uint32_t)src[4] << 8)
                       | ((uint32_t)src[5] << 16)
                       | ((uint32_t)src[6] << 24);

    if (remaining == UINT32_MAX) {
        mesh_nwk_duty_clr_remaining();
        return 0;
    }

    dst[0] = 1;
    uint8_t duty = src[2];

    dst[2] = (uint8_t)remaining;
    dst[3] = (uint8_t)(remaining >> 8);
    dst[4] = (uint8_t)(remaining >> 16);
    dst[5] = (uint8_t)(remaining >> 24);

    uint8_t flags = src[15];
    dst[1] = duty;
    dst[6] = flags;

    /* Byte offset 264 is slot 66 on RV32 ILP32. */
    typedef int64_t (*get_time_fn)(void);
    get_time_fn get_time = (get_time_fn)g_osi_funcs_p[66];
    uint64_t now = (uint64_t)get_time();

    dst[8]  = (uint8_t)(now >> 8);
    dst[9]  = (uint8_t)(now >> 16);
    dst[7]  = (uint8_t)now;
    dst[11] = (uint8_t)(now >> 32);
    dst[12] = (uint8_t)(now >> 40);
    dst[10] = (uint8_t)(now >> 24);
    dst[13] = (uint8_t)(now >> 48);
    dst[14] = (uint8_t)(now >> 56);

    return 0;
}
