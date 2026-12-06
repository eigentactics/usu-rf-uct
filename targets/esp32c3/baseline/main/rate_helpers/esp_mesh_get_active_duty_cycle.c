/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int ieee80211_ioctl(void *);
extern int wifi_mesh_ps_duty_cycle_get_process(void *);

struct mesh_duty_ioctl_cmd {
    uint8_t opcode;
    uint8_t reserved_1_3[3];
    int (*process)(void *);
    uint16_t field_8;
    uint8_t field_10;
    uint8_t reserved_11;
    uint32_t field_12;
    uint32_t reserved_16;
    void *arg;
};

int esp_mesh_get_active_duty_cycle(uint32_t *first, uint32_t *second)
{
    if (first == NULL && second == NULL)
        return 0;

    uint32_t result[4] = {0};
    void *(*zalloc)(size_t) = (void *(*)(size_t))g_osi_funcs_p[372 / 4];
    struct mesh_duty_ioctl_cmd *cmd = zalloc(24);
    if (cmd == NULL)
        return 257;

    cmd->opcode = 77;
    cmd->process = wifi_mesh_ps_duty_cycle_get_process;
    cmd->field_8 = 0;
    cmd->field_10 = 0;
    cmd->field_12 = 0;
    cmd->arg = result;

    int status = ieee80211_ioctl(cmd);
    if (status != 0)
        return status;

    const unsigned char *bytes = (const unsigned char *)result;
    if (first != NULL)
        *first = bytes[1];
    if (second != NULL)
        *second = bytes[0];

    return 0;
}
