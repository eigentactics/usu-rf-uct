/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*report_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*end_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*remove_fn)(void *, uint32_t);
typedef uint32_t (*insert_fn)(void *);

static inline uint32_t load_word(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline void store_word(void *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

static inline uint32_t report_line(uint32_t line)
{
    return ((report_fn)r_plf_funcs_p[2])(0, "lld_adv.c", line);
}

uint32_t r_lld_adv_frm_skip_isr(uint32_t activity, uint32_t timestamp)
{
    uintptr_t slot = (uintptr_t)lld_adv_env + (activity << 2);
    volatile uint8_t *env =
        (volatile uint8_t *)(uintptr_t)load_word((const void *)slot);

    if (env == 0)
        return report_line(0xbe6);

    uint8_t state = env[137];
    if (state != 1 && state != 2)
        (void)report_line(0xb9b);

    if (env[137] == 2)
        return ((end_fn)r_ip_funcs_p[104])(activity, 1, 0);

    remove_fn remove_event = (remove_fn)r_ip_funcs_p[430];
    uint32_t result;
    uint32_t failure_line;

    if (env[149] != 0 && load_word((const void *)(env + 56)) == timestamp) {
        void *event = (void *)(env + 52);
        remove_event(event, 1);

        uint32_t elapsed =
            (timestamp - load_word((const void *)(env + 96))) & 0x0fffffffU;
        uint32_t threshold = load_word((const void *)(env + 100)) << 1;
        if (elapsed >= threshold) {
            uint8_t priority = env[74];
            uint8_t increment = rwip_priority[17];
            store_word((void *)(env + 96), timestamp);
            env[74] = (uint8_t)(priority + increment);
        }

        result = ((insert_fn)r_ip_funcs_p[428])(event);
        failure_line = 0xbb8;
    } else {
        void *event = (void *)env;
        remove_event(event, 1);

        if ((*(const volatile alias_u16 *)(env + 116) & 8U) != 0) {
            uint8_t priority = env[22];
            env[22] = (uint8_t)(priority + rwip_priority[15]);
        } else {
            uint32_t elapsed =
                (timestamp - load_word((const void *)(env + 92))) & 0x0fffffffU;
            uint32_t threshold = load_word((const void *)(env + 100)) << 1;
            if (elapsed >= threshold) {
                uint8_t priority = env[22];
                env[22] = (uint8_t)(priority + rwip_priority[13]);
                store_word((void *)(env + 92),
                           load_word((const void *)(env + 4)));
            }
        }

        result = ((insert_fn)r_ip_funcs_p[428])(event);
        if (result != 0 && env[149] != 0)
            return result;

        failure_line = 0xbda;
    }

    if (result == 0) {
        env[137] = 0;
        return result;
    }

    if (load_word((const void *)(env + 88)) == UINT32_MAX)
        return report_line(failure_line);

    return ((end_fn)r_ip_funcs_p[104])(env[135], 1, 60);
}
