/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_plan_env[];

static uint32_t load_le32(const void *address)
{
    const unsigned char *p = address;
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static uint32_t load_le16(const void *address)
{
    const unsigned char *p = address;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static void store_le32(void *address, uint32_t value)
{
    unsigned char *p = address;
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
    p[2] = (unsigned char)(value >> 16);
    p[3] = (unsigned char)(value >> 24);
}

uint32_t r_sch_plan_interval_req(void *request)
{
    unsigned char *req = request;
    uint32_t upper = load_le32(req + 4);
    uint32_t lower = load_le32(req);
    uint32_t result = (uint32_t)(uintptr_t)request;

    store_le32(req + 20, upper);
    if (lower >= upper)
        return result;

    uint32_t link = load_le32(sch_plan_env);
    uint32_t min_interval = UINT32_MAX;
    uint8_t count = 0;

    while (link != 0) {
        const unsigned char *node = (const unsigned char *)(uintptr_t)link;
        if (load_le16(node + 20) != load_le16(req + 16)) {
            uint32_t interval = load_le32(node + 4);
            count = (uint8_t)(count + 1u);
            if (interval < min_interval)
                min_interval = interval;
        }
        link = load_le32(node);
    }

    uint32_t candidate = UINT32_MAX;
    if (count == 0) {
        uint32_t step = req[18];
        if (step != 0)
            candidate = (upper / step) * step;
    } else if (upper >= min_interval) {
        /* RV32 DIVU returns UINT32_MAX for a zero divisor. */
        uint32_t quotient = min_interval != 0 ? upper / min_interval : UINT32_MAX;
        candidate = quotient * min_interval;
    } else {
        uint32_t trial = upper;
        for (;;) {
            /* RV32 REMU returns the dividend for a zero divisor. */
            uint32_t remainder = trial != 0 ? min_interval % trial : min_interval;
            if (remainder == 0) {
                candidate = trial;
                break;
            }
            trial -= 2u;
            if (trial < lower)
                break;
        }
    }

    if (candidate >= lower && candidate <= upper)
        store_le32(req + 20, candidate);

    return result;
}
