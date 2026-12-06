/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef int32_t (*sem_take_fn)(void *, uint32_t);

extern const unsigned char *r_sdk_config_get_opts(void);
extern void btdm_controller_disable(void);
extern void r_btdm_task_post_hack(uint32_t, uint32_t, uint32_t, uint32_t);
extern const void *r_osi_funcs_p;
extern void *g_rw_init_sem;
extern void btdm_controller_deinit_internal(void);
extern uintptr_t r_ble_log_internal_x0(const char *);

uintptr_t btdm_controller_deinit(void)
{
    const unsigned char *opts = r_sdk_config_get_opts();
    if (opts[12] != 0)
        btdm_controller_disable();

    r_btdm_task_post_hack(8, 0, 0, 1);

    const unsigned char *osi = r_osi_funcs_p;
    void *sem = g_rw_init_sem;
    sem_take_fn take;
    memcpy(&take, osi + 52, sizeof take);
    (void)take(sem, 10000);

    btdm_controller_deinit_internal();
    return r_ble_log_internal_x0((const char *)(uintptr_t)0x40c80250u);
}
