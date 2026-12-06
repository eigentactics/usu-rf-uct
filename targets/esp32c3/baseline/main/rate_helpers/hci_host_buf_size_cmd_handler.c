/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t hci_host_buf_size_cmd_handler(uint32_t param_addr, uint32_t opcode)
{
    typedef uint32_t (*set_host_buffers_fn)(uint32_t, uint32_t);
    typedef void (*send_completion_fn)(uint32_t, uint32_t);

    const unsigned char *params = (const unsigned char *)(uintptr_t)param_addr;
    set_host_buffers_fn set_host_buffers =
        (set_host_buffers_fn)r_ip_funcs_p[172 / 4];

    uint32_t acl_count = (uint32_t)params[4] | ((uint32_t)params[5] << 8);
    uint32_t acl_length = (uint32_t)params[0] | ((uint32_t)params[1] << 8);
    uint32_t status = set_host_buffers(acl_length, acl_count);

    send_completion_fn send_completion =
        (send_completion_fn)r_ip_funcs_p[1208 / 4];
    send_completion(opcode, status);

    return 0;
}
