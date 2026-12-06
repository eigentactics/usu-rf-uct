/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef void (*plan_prepare_fn)(void *);
typedef uint32_t (*plan_request_fn)(uint32_t, uint32_t, void *, uint32_t);

static inline uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_sch_plan_req(void *request)
{
    ((plan_prepare_fn)r_ip_funcs_p[441])(request);

    uint32_t result =
        ((plan_request_fn)r_ip_funcs_p[443])(0, 1, request, 0);

    if (result != 0) {
        const unsigned char *p = request;
        if (load_le32(p + 8) < load_le32(p + 12))
            return ((plan_request_fn)r_ip_funcs_p[443])(0, 0, request, 0);
    }

    return result;
}
