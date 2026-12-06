/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t g_rw_init_sem[];

extern void btdm_controller_disable(void);
extern uint32_t btdm_controller_deinit_internal(void);

uint32_t btdm_controller_deinit(void)
{
    typedef const uint8_t *(*get_state_fn)(void);
    typedef void (*post_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef int32_t (*sem_take_fn)(void *, uint32_t);

    const uint8_t *state = ((get_state_fn)r_plf_funcs_p[14])();

    if (state[12] != 0)
        btdm_controller_disable();

    ((post_fn)r_plf_funcs_p[10])(8, 0, 0, 1);

    void **osi = r_osi_funcs_p;
    void *sem;
    memcpy(&sem, g_rw_init_sem, sizeof sem);
    (void)((sem_take_fn)osi[13])(sem, 10000);

    return btdm_controller_deinit_internal();
}
