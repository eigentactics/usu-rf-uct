/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern void mesh_set_ie_crypto_config(void *);

int wifi_mesh_ie_crypto_funcs_set_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    const unsigned char *src = (const unsigned char *)arg + 12;
    const uint32_t value = (uint32_t)src[0]
                         | ((uint32_t)src[1] << 8)
                         | ((uint32_t)src[2] << 16)
                         | ((uint32_t)src[3] << 24);
    uint32_t config[9];

    /* Keep the external memset call rather than inlining the zeroing. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    clear(config, 0, 32);
    config[8] = value;
    mesh_set_ie_crypto_config(config);
    return 0;
}
