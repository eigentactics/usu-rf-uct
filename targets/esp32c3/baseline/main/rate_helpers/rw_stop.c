/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *r_h4tl_eif_p;

typedef const uint8_t *(*config_fn)(void);
typedef void (*stop_fn)(void);
typedef uint32_t (*finish_fn)(void);

uint32_t rw_stop(void)
{
    const uint8_t *config = ((config_fn)r_plf_funcs_p[14])();

    if (config[23] == 0) {
        void **h4tl = (void **)r_h4tl_eif_p;
        ((stop_fn)h4tl[4])();
    } else {
        config = ((config_fn)r_plf_funcs_p[14])();
        if (config[23] == 1) {
            ((stop_fn)r_plf_funcs_p[50])();
        }
    }

    return ((finish_fn)r_plf_funcs_p[40])();
}
