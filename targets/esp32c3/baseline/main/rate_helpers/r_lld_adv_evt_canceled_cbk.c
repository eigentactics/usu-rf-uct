/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_priority[];
extern uint8_t g_adv_delay_dis[];
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*random_fn)(void);
typedef uint32_t (*insert_fn)(void *);
typedef uint32_t (*end_fn)(uint32_t, uint32_t, uint32_t);

static inline uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static inline void store_le32(unsigned char *p, uint32_t value)
{
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
    p[2] = (unsigned char)(value >> 16);
    p[3] = (unsigned char)(value >> 24);
}

uint32_t r_lld_adv_evt_canceled_cbk(void *event)
{
    unsigned char *p = event;
    const uint32_t clock_mask = UINT32_C(0x0fffffff);

    if (p == 0)
        return ((assert_fn)r_plf_funcs_p[2])(0, "lld_adv.c", 0xa42);

    if (p[137] != 0)
        (void)((assert_fn)r_plf_funcs_p[2])(0, "lld_adv.c", 0xa10);

    /* Bit 3 of the little-endian halfword at offset 116. */
    if ((p[116] & 8u) != 0) {
        p[22] = (unsigned char)(p[22] + rwip_priority[15]);
    } else {
        uint32_t time = load_le32(p + 4);
        uint32_t elapsed = (time - load_le32(p + 92)) & clock_mask;
        uint32_t threshold = load_le32(p + 100) << 1;

        if (elapsed >= threshold) {
            unsigned char priority =
                (unsigned char)(p[22] + rwip_priority[13]);

            store_le32(p + 92, time);
            p[22] = priority;

            uint32_t delay = (((random_fn)r_osi_funcs_p[34])() % 17u) * 2u;
            if (p[149] != 0) {
                if (delay == 0)
                    delay = 1;
                else if (delay == 32)
                    delay = 31;
            }

            if (g_adv_delay_dis[0] != 0)
                delay = 0;

            store_le32(p + 4, (load_le32(p + 4) + delay) & clock_mask);
        }
    }

    uint32_t result = ((insert_fn)r_ip_funcs_p[428])(event);
    if (result == 0 || p[149] != 0)
        return result;

    if (load_le32(p + 88) == UINT32_MAX)
        return ((assert_fn)r_plf_funcs_p[2])(0, "lld_adv.c", 0xa3b);

    return ((end_fn)r_ip_funcs_p[104])(p[135], 1, 60);
}
