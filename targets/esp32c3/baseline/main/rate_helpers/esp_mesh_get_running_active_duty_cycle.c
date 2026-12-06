/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **g_osi_funcs_p;
extern int wifi_mesh_ps_duty_cycle_get_process(void *);
extern int ieee80211_ioctl(void *);

uint8_t esp_mesh_get_running_active_duty_cycle(void)
{
    uint8_t duty_cycle = 0;
    void *(*zalloc)(size_t) =
        (void *(*)(size_t))g_osi_funcs_p[372 / 4];
    uint8_t *request = zalloc(24);

    if (request != NULL) {
        int (*process)(void *) = wifi_mesh_ps_duty_cycle_get_process;
        uint8_t *result = &duty_cycle;
        const uint16_t zero16 = 0;
        const uint32_t zero32 = 0;

        request[0] = 77;
        memcpy(request + 4, &process, sizeof process);
        memcpy(request + 8, &zero16, sizeof zero16);
        request[10] = 0;
        memcpy(request + 12, &result, sizeof result);
        memcpy(request + 20, &zero32, sizeof zero32);
        (void)ieee80211_ioctl(request);
    }

    return duty_cycle;
}
