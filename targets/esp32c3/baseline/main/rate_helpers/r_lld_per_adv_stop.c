/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t lld_per_adv_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_lld_per_adv_stop(void *arg)
{
    typedef void (*critical_fn)(void);
    typedef void (*remove_fn)(void *, uint32_t);
    typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*send_fn)(void *);
    typedef void (*cleanup_fn)(uint32_t);
    typedef uintptr_t (*map_fn)(uint32_t);

    uint32_t index = (uint32_t)(uintptr_t)arg;
    uint8_t *env;
    uint32_t result = 12;

    ((critical_fn)r_osi_funcs_p[20 / 4])();

    uintptr_t slot = (uintptr_t)lld_per_adv_env + (index << 2);
    memcpy(&env, (const void *)slot, sizeof env);

    if (env != NULL) {
        uint8_t state = env[83];
        result = 0;

        if (state == 0) {
            ((remove_fn)r_ip_funcs_p[1720 / 4])(env, 0);

            uint8_t *msg =
                ((alloc_fn)r_modules_funcs_p[200 / 4])(520, 0, 255, 2);
            msg[0] = (uint8_t)index;
            msg[1] = 0;

            ((send_fn)r_modules_funcs_p[224 / 4])(msg);
            ((cleanup_fn)r_ip_funcs_p[716 / 4])(index);
        } else if (state == 1) {
            uint32_t event_index = env[82];
            uintptr_t base = ((map_fn)r_plf_funcs_p[188 / 4])(1024);

            *(volatile uint16_t *)(base + 32u + 90u * event_index) = 1;

            volatile uint32_t *reg =
                (volatile uint32_t *)(uintptr_t)0x60031000u;
            uint32_t value = *reg;
            *reg = (value & 0xfdffffffu) | 0x02000000u;

            env[83] = 2;
        }
    }

    ((critical_fn)r_osi_funcs_p[24 / 4])();
    return result;
}
