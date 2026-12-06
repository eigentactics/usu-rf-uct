/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *psni_info;
extern void *g_config_data;
extern void **g_osi_funcs_p;
extern void *SC_TAG;
extern uint8_t lock_type[8];

extern uint32_t sc_smartconfig_restart(uint32_t);
extern uint32_t sc_set_mask_status(uint32_t, uint32_t);

typedef void *(*sc_alloc_fn)(size_t, size_t);
typedef void (*sc_free_fn)(void *);
typedef uint32_t (*sc_log_timestamp_fn)(void);
typedef void (*sc_log_write_fn)(int, const char *, const char *, ...);

uint32_t TOUCH_v2_init_glob(void)
{
    if (psni_info == NULL) {
        psni_info = ((sc_alloc_fn)g_osi_funcs_p[92])(16, 1);
        if (psni_info == NULL)
            goto allocation_failed;
    }

    if (g_config_data == NULL) {
        g_config_data = ((sc_alloc_fn)g_osi_funcs_p[92])(0xb08, 1);
        if (g_config_data == NULL) {
            ((sc_free_fn)g_osi_funcs_p[44])(psni_info);
            goto allocation_failed;
        }
    }

    lock_type[0] = 2;
    lock_type[1] = 0;
    lock_type[2] = 0;
    lock_type[3] = 0;
    lock_type[4] = 2;
    lock_type[5] = 0;
    lock_type[6] = 0;
    lock_type[7] = 0;
    return sc_set_mask_status(255, 0);

allocation_failed:
    {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            sc_log_write_fn log_write = (sc_log_write_fn)osi[83];
            if (log_write != NULL) {
                const char *tag = SC_TAG;
                uint32_t timestamp = ((sc_log_timestamp_fn)osi[85])();
                log_write(1, tag, "E (%d) %s: malloc err\n\n",
                          (int)timestamp, (const char *)SC_TAG);
            }
        }
    }
    return sc_smartconfig_restart(0);
}
