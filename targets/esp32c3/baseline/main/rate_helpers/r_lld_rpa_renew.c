/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_rpa_renew_env[];
extern uint8_t rwip_priority[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t word32 __attribute__((__may_alias__));
typedef uint16_t word16 __attribute__((__may_alias__));

uint32_t r_lld_rpa_renew(uint32_t arg0, uint32_t arg1, uint32_t arg2,
                         uint32_t arg3, uint32_t arg4)
{
    /* The contents of the original .LC0 were not supplied. */
    static const char source_file[] = "lld.c";
    volatile word32 *const env_slot =
        (volatile word32 *)(void *)lld_rpa_renew_env;

    (void)arg0;
    (void)arg1;
    (void)arg2;
    (void)arg3;
    (void)arg4;

    if (*env_slot != 0) {
        return ((uint32_t (*)(uint32_t, uint32_t, const char *, uint32_t))
                r_plf_funcs_p[4])(0, 0, source_file, 1380);
    }

    uint32_t addr = ((uint32_t (*)(uint32_t, uint32_t))
                     r_modules_funcs_p[72])(48, 0);
    *env_slot = addr;
    if (addr == 0)
        return 0;

    volatile uint8_t *const env = (volatile uint8_t *)(uintptr_t)addr;
    void **const ip = r_ip_funcs_p;

    *(volatile word32 *)(env + 32) = (uint32_t)(uintptr_t)ip[166];
    uint32_t callback = (uint32_t)(uintptr_t)ip[167];
    env[23] = 0;
    *(volatile word32 *)(env + 28) = 0;
    *(volatile word32 *)(env + 24) = callback;
    env[22] = rwip_priority[20];

    uint32_t (*const get_time)(uint32_t) =
        (uint32_t (*)(uint32_t))ip[153];
    *(volatile word32 *)(env + 16) = 5000;
    *(volatile word16 *)(env + 20) = 0x60a1;

    uint32_t time = get_time(addr);
    void **const current_ip = r_ip_funcs_p;
    *(volatile word32 *)(env + 4) = time;
    *(volatile word32 *)(env + 8) = 0;

    if (((uint32_t (*)(uint32_t))current_ip[428])(addr) == 0)
        return 0;

    return ((uint32_t (*)(uint32_t, const char *, uint32_t))
            r_plf_funcs_p[2])(0, source_file, 1374);
}
