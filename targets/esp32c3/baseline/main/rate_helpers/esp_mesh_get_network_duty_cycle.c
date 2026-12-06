/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int wifi_mesh_ps_duty_cycle_get_process(void *);
extern int ieee80211_ioctl(void *);

struct mesh_duty_cycle_cmd {
    uint8_t opcode;
    uint8_t reserved_1[3];
    int (*process)(void *);
    uint16_t field_8;
    uint8_t field_10;
    uint8_t reserved_11;
    uint32_t field_12;
    uint32_t reserved_16;
    void *result;
};

int esp_mesh_get_network_duty_cycle(uint32_t *out0, uint32_t *out1,
                                    uint32_t *out2, uint32_t *out3)
{
    if (!out0 && !out1 && !out2 && !out3)
        return 0;

    uint32_t result[4] = {0};
    void *(*zalloc)(size_t) = (void *(*)(size_t))g_osi_funcs_p[372 / 4];
    struct mesh_duty_cycle_cmd *cmd = zalloc(24);
    if (!cmd)
        return 257;

    cmd->opcode = 77;
    cmd->process = wifi_mesh_ps_duty_cycle_get_process;
    cmd->field_8 = 0;
    cmd->field_10 = 0;
    cmd->field_12 = 0;
    cmd->result = result;

    int status = ieee80211_ioctl(cmd);
    if (status != 0)
        return status;

    const unsigned char *bytes = (const unsigned char *)result;
    if (out0)
        *out0 = bytes[2];
    if (out1)
        *out1 = (result[1] << 8) | (uint32_t)bytes[3];
    if (out2)
        *out2 = bytes[0];
    if (out3)
        *out3 = bytes[15];

    return 0;
}
