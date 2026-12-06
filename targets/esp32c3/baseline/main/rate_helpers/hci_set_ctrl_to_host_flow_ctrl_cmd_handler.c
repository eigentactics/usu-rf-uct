/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*set_flow_control_fn)(uint32_t);
typedef void (*send_completion_fn)(uint32_t, uint32_t);

uint32_t hci_set_ctrl_to_host_flow_ctrl_cmd_handler(uint32_t params,
                                                  uint32_t opcode)
{
    uint32_t mode = *(const uint8_t *)(uintptr_t)params;
    uint32_t status = 0x12u;

    if (mode <= 3u) {
        set_flow_control_fn set_flow_control =
            (set_flow_control_fn)r_ip_funcs_p[176u / 4u];
        status = set_flow_control(mode & 1u);
    }

    send_completion_fn send_completion =
        (send_completion_fn)r_ip_funcs_p[1208u / 4u];
    send_completion(opcode, status);

    return 0;
}
