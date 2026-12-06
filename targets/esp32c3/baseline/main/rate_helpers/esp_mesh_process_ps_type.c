/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_init_ps_type;

extern int32_t esp_wifi_set_ps(uint32_t ps_type);
extern int32_t esp_mesh_get_network_duty_cycle(int32_t *duty,
                                               int32_t *duration,
                                               int32_t *type,
                                               int32_t *rule);
extern int32_t esp_mesh_set_network_duty_cycle(int32_t duty,
                                               int32_t duration,
                                               int32_t rule);
extern int32_t esp_mesh_get_active_duty_cycle(int32_t *duty, int32_t *type);
extern int32_t esp_mesh_set_active_duty_cycle(int32_t duty, int32_t type);

uint32_t esp_mesh_process_ps_type(uint32_t mesh_ps_type, uint32_t wifi_ps_type)
{
    struct {
        int32_t network_duty;
        int32_t active_duty;
        int32_t duty_type;
        int32_t network_duration;
        int32_t network_rule;
    } state = {0};

    if (g_mesh_init_ps_type == 0 || mesh_ps_type == 0)
        return 0;

    if (mesh_ps_type == 1) {
        if (wifi_ps_type != 0)
            (void)esp_wifi_set_ps(0);

        (void)esp_mesh_get_network_duty_cycle(&state.network_duty,
                                              &state.network_duration,
                                              &state.duty_type,
                                              &state.network_rule);
        if ((state.duty_type & 0x80) == 0 && state.network_duration < 0)
            (void)esp_mesh_set_network_duty_cycle(state.network_duty,
                                                  state.network_duration,
                                                  state.network_rule);
    } else {
        (void)esp_wifi_set_ps(wifi_ps_type);
        (void)esp_mesh_get_active_duty_cycle(&state.active_duty,
                                             &state.duty_type);
        if ((state.duty_type & 0x80) != 0) {
            state.duty_type &= ~INT32_C(0x80);
            (void)esp_mesh_set_active_duty_cycle(state.active_duty,
                                                 state.duty_type);
        }
    }

    return 0;
}
