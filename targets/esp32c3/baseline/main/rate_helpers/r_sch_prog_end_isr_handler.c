/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_prog_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));

typedef uint32_t (*platform_get_fn)(uint32_t);
typedef uint32_t (*platform_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*platform_warn_fn)(uint32_t, uint32_t, const char *,
                                     uint32_t);
typedef uint32_t (*event_end_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*module_event_fn)(uint32_t);

uint32_t r_sch_prog_end_isr_handler(void)
{
    volatile uint8_t *const env = sch_prog_env;
    platform_get_fn get_base = (platform_get_fn)r_plf_funcs_p[188 / 4];
    uint32_t index = env[256];
    uint32_t offset = index << 4;
    uint32_t a0 = get_base(0);
    a0 += offset;

    uint32_t status = (*(const volatile uint16_t *)(uintptr_t)a0 >> 3) & 7u;
    volatile uint8_t *const entry = env + offset;

    if (env[258] == 0) {
        platform_assert_fn report = (platform_assert_fn)r_plf_funcs_p[8 / 4];
        a0 = report(0, "sch_prog.c", 198);
    }

    if (entry[12] == 0) {
        platform_warn_fn report = (platform_warn_fn)r_plf_funcs_p[12 / 4];
        a0 = report(status, index, "sch_prog.c", 201);
    }

    if (status >= 3 && status <= 5) {
        const volatile env_word_t *const words =
            (const volatile env_word_t *)entry;
        uint32_t callback = words[1];

        if (callback != 0) {
            uint32_t arg1 = words[2];
            uint32_t arg0 = words[0];
            a0 = ((event_end_fn)(uintptr_t)callback)(arg0, arg1, status == 4);
        } else {
            platform_assert_fn report =
                (platform_assert_fn)r_plf_funcs_p[8 / 4];
            a0 = report(0, "sch_prog.c", 227);
        }

        uint32_t count = env[258];
        uint32_t limit = env[257];
        entry[12] = 0;
        env[258] = (uint8_t)(count - 1u);

        while (index != limit) {
            index = (index + 1u) & 15u;
            if (env[(index << 4) + 12] != 0)
                break;
        }
        env[256] = (uint8_t)index;
    }

    if (env[258] == 0) {
        module_event_fn notify = (module_event_fn)r_modules_funcs_p[688 / 4];
        return notify(512);
    }

    return a0;
}
