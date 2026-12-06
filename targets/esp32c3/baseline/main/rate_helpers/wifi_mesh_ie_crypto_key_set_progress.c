/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern void mesh_set_ie_crypto_config(void *);

int wifi_mesh_ie_crypto_key_set_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    const unsigned char *request = arg;
    uint32_t key_addr = (uint32_t)request[12]
                      | ((uint32_t)request[13] << 8)
                      | ((uint32_t)request[14] << 16)
                      | ((uint32_t)request[15] << 24);
    if (key_addr == 0)
        return ESP_ERR_INVALID_ARG;

    _Alignas(uint32_t) unsigned char config[36];

    /* Keep both library calls even when compiler builtins are enabled. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    clear(config, 0, sizeof config);
    copy(config, (const void *)(uintptr_t)key_addr, request[10]);
    mesh_set_ie_crypto_config(config);
    return 0;
}
