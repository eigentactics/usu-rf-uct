/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef const uint8_t *(*config_fn)(void);
typedef uint32_t (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*eof_fn)(uint8_t, void *, uint32_t);
typedef uint32_t (*index_fn)(uint8_t);

uint32_t r_lld_sync_frm_cbk(void *frame, uint32_t index, uint32_t event)
{
    static const char source[] = "lld_sync.c";
    const uint8_t *config = ((config_fn)r_plf_funcs_p[56 / 4])();

    if (index >= config[13])
        (void)((report_fn)r_plf_funcs_p[12 / 4])(index, event, source, 1177);

    switch (event) {
    case 0:
    case 1:
        return ((eof_fn)r_ip_funcs_p[332 / 4])((uint8_t)index, frame, event);
    case 2:
        return ((index_fn)r_ip_funcs_p[336 / 4])((uint8_t)index);
    case 4:
        return ((index_fn)r_ip_funcs_p[340 / 4])((uint8_t)index);
    default:
        return ((report_fn)r_plf_funcs_p[12 / 4])(index, event, source, 1199);
    }
}
