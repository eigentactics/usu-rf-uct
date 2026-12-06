/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((weak)) int map_wifi_config_sae_pwe_to_supp(uint32_t sae_pwe)
{
    static const int8_t mapping[4] = {2, 0, 1, 2};

    if (sae_pwe > 3u)
        return -1;

    return mapping[sae_pwe];
}
