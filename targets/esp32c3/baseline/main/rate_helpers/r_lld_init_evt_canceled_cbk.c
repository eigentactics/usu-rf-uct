/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t rwip_priority[];

typedef uint16_t __attribute__((__may_alias__)) event_u16;
typedef uint32_t __attribute__((__may_alias__)) event_u32;

typedef uint32_t (*clock_fn)(void);
typedef uint32_t (*schedule_fn)(void *);
typedef uint32_t (*restart_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*assert_param_fn)(uint32_t, uint32_t, const char *,
                                    uint32_t);

uint32_t r_lld_init_evt_canceled_cbk(void *event)
{
    static const char source[] = "lld_init.c";
    volatile uint8_t *evt = event;

    if (evt == 0)
        return ((assert_fn)r_plf_funcs_p[8 / 4])(0, source, 1521);

    uint32_t state = evt[49];
    if (state != 0) {
        uint32_t id = evt[81];
        return ((assert_param_fn)r_plf_funcs_p[12 / 4])(
            state, id, source, 1516);
    }

    uint32_t now = ((clock_fn)r_ip_funcs_p[612 / 4])();
    volatile event_u32 *timestamp = (volatile event_u32 *)(evt + 40);
    uint32_t previous = *timestamp;
    uint32_t interval = *(const volatile event_u16 *)(evt + 44);
    uint32_t elapsed = (now - previous) & UINT32_C(0x0fffffff);

    if (elapsed >= interval * 2u) {
        uint32_t increment = rwip_priority[7];
        if ((uint32_t)evt[22] + increment > UINT8_MAX)
            (void)((assert_fn)r_plf_funcs_p[8 / 4])(0, source, 1491);

        uint32_t priority = evt[22];
        *timestamp = now;
        evt[22] = (uint8_t)(priority + increment);
    }

    uint8_t restart = evt[61];
    void **ip = r_ip_funcs_p;
    if (restart == 1) {
        evt[61] = 0;
        uint32_t id = evt[81];
        return ((restart_fn)ip[1164 / 4])(id, now, 1);
    }

    if (((schedule_fn)ip[1712 / 4])(event) == 0)
        return 0;

    return ((assert_fn)r_plf_funcs_p[8 / 4])(0, source, 1503);
}
