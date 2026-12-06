/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t g_rw_init_sem[];

typedef const uint8_t *(*get_config_fn)(void);
typedef void (*post_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef int (*sem_take_fn)(void *, uint32_t);
typedef uint32_t __attribute__((__may_alias__)) alias_word;

uint32_t btdm_controller_enable(uint32_t mode)
{
    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[14])();

    if ((uint32_t)config[12] != mode)
        return UINT32_MAX;

    ((post_fn)r_plf_funcs_p[10])(9u, 0u, 0u, 1u);

    void **osi = r_osi_funcs_p;
    void *sem = (void *)(uintptr_t)*(const alias_word *)g_rw_init_sem;
    (void)((sem_take_fn)osi[13])(sem, UINT32_MAX);

    return 0u;
}
