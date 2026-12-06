/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_ps_duty_cycle_set_process(void *);
extern int ieee80211_ioctl(void *);

int esp_mesh_set_network_duty_cycle(uint8_t duty, uint32_t duration,
                                    uint8_t rule)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (rule == 1 || duty == 0 || duty > 100 || duration == 0)
        return 0x102;

    _Alignas(uint32_t) uint8_t payload[16] = {0};
    payload[2] = duty;
    payload[3] = (uint8_t)duration;
    payload[4] = (uint8_t)(duration >> 8);
    payload[5] = (uint8_t)(duration >> 16);
    payload[6] = (uint8_t)(duration >> 24);
    payload[15] = rule;

    typedef void *(*zalloc_fn)(size_t);
    zalloc_fn zalloc = (zalloc_fn)g_osi_funcs_p[372 / 4];
    uint8_t *command = zalloc(24);
    if (command == NULL)
        return 0x101;

    int (*process)(void *) = wifi_mesh_ps_duty_cycle_set_process;
    void *argument = payload;
    const uint16_t flags = 0x0100;
    const uint32_t zero = 0;

    command[0] = 76;
    memcpy(command + 4, &process, sizeof process);
    memcpy(command + 8, &flags, sizeof flags);
    command[10] = 1;
    memcpy(command + 12, &zero, sizeof zero);
    memcpy(command + 20, &argument, sizeof argument);

    return ieee80211_ioctl(command);
}
