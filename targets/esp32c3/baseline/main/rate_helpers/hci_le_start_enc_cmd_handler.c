/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t f_hci_le_start_enc_cmd_handler(void *, uint32_t, uint32_t);

typedef const uint8_t *(*platform_call_t)(void *, uint32_t, uint32_t);
typedef void (*ip_call_t)(void *, uint32_t, uint32_t);

uint32_t hci_le_start_enc_cmd_handler(void *cmd, uint32_t arg1, uint32_t arg2)
{
    platform_call_t platform_call = (platform_call_t)r_plf_funcs_p[240 / 4];
    const uint8_t *platform = platform_call(cmd, arg1, arg2);

    if (platform[32] != 0)
        return f_hci_le_start_enc_cmd_handler(cmd, arg1, arg2);

    ip_call_t ip_call = (ip_call_t)r_ip_funcs_p[1588 / 4];
    ip_call(cmd, arg2, 12);
    return 0;
}
