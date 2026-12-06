/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int ieee80211_ioctl(void *);
extern int wifi_mesh_ps_duty_ext_get_process(void *);

int esp_mesh_ps_get_ext_duty(void *out)
{
    typedef void *(*zalloc_fn)(size_t);
    typedef int (*process_fn)(void *);

    if (out == NULL)
        return 258;

    zalloc_fn zalloc = (zalloc_fn)g_osi_funcs_p[372 / 4];
    uint8_t *req = zalloc(24);
    if (req == NULL)
        return 257;

    req[0] = 79;
    *(uint16_t *)(req + 8) = 0;
    req[10] = 0;
    *(void **)(req + 12) = out;
    *(process_fn *)(req + 4) = wifi_mesh_ps_duty_ext_get_process;

    return ieee80211_ioctl(req);
}
