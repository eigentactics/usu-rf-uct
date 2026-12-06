/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *vhci_env_p;

uint32_t API_vhci_host_register_callback(uint32_t callback)
{
    unsigned char *env = vhci_env_p;

    if (!env)
        return UINT32_MAX;

    *(uint32_t *)(env + 8) = callback;
    return 0;
}
