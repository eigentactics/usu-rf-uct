/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *psni_info;
extern void *g_config_data;
extern void **g_osi_funcs_p;
extern uint8_t lock_type[8];
extern uint32_t sc_set_mask_status(uint32_t, uint32_t);

typedef void (*osi_free_fn)(void *);

uint32_t TOUCH_v2_free_glob(void)
{
    void *info = psni_info;
    if (info != NULL) {
        ((osi_free_fn)g_osi_funcs_p[44])(info);
        psni_info = NULL;
    }

    unsigned char *config = g_config_data;
    if (config != NULL) {
        /* Keep the three external calls rather than expanding them inline. */
        void *(*volatile clear)(void *, int, size_t) = memset;

        clear(config + 0xA8B, 0, 33);
        clear(config + 0xA4A, 0, 65);
        clear(config + 0xAAC, 0, 65);

        ((osi_free_fn)g_osi_funcs_p[44])(config);
        g_config_data = NULL;
    }

    /* Two little-endian 32-bit values of 2. */
    lock_type[0] = 2;
    lock_type[1] = 0;
    lock_type[2] = 0;
    lock_type[3] = 0;
    lock_type[4] = 2;
    lock_type[5] = 0;
    lock_type[6] = 0;
    lock_type[7] = 0;

    return sc_set_mask_status(255u, 0u);
}
