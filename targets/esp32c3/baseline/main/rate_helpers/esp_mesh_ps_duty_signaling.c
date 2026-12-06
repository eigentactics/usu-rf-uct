/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint32_t ieee80211_api_token;
extern int wifi_mesh_act_duty_signaling_process(void *);
extern int ieee80211_ioctl(void *);

struct mesh_duty_request {
    uint8_t command;
    uint8_t reserved_1[3];
    int (*process)(void *);
    uint16_t field_8;
    uint8_t duty;
    uint8_t reserved_11;
    uint32_t token;
    uint8_t reserved_16[8];
};

int esp_mesh_ps_duty_signaling(uint8_t duty)
{
    ++ieee80211_api_token;

    void *(*zalloc)(size_t) =
        (void *(*)(size_t))g_osi_funcs_p[372 / sizeof(void *)];
    struct mesh_duty_request *request = zalloc(24);
    if (request == NULL)
        return 257;

    request->command = 91;
    request->field_8 = 0;
    request->duty = (uint8_t)(duty + 1u);
    request->process = wifi_mesh_act_duty_signaling_process;
    request->token = ieee80211_api_token;

    return ieee80211_ioctl(request);
}
