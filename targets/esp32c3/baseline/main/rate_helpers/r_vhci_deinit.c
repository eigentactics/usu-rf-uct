/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *vhci_env_p;
extern void **r_osi_funcs_p;

uint32_t r_vhci_deinit(void)
{
    const unsigned char *env = vhci_env_p;
    void **osi = r_osi_funcs_p;
    void *handle;

    for (size_t i = 0; i < sizeof handle; ++i)
        ((unsigned char *)&handle)[i] = env[4 + i];

    ((void (*)(void *))osi[10])(handle);

    /* Preserve the external call and use its actual return value. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    void *result = clear(vhci_env_p, 0, 12);
    vhci_env_p = NULL;

    return (uint32_t)(uintptr_t)result;
}
