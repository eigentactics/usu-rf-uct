/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include "net80211/wifi_defs.h"

extern int sta_rx_csa(void *, void *);

int wifi_mesh_switch_channel_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    const uint8_t *input = arg;
    _Alignas(4) uint8_t csa[5] = {0, 0, 0, input[8], input[9]};

    return sta_rx_csa(NULL, csa);
}
