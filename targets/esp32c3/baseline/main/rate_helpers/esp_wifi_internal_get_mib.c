/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "pp/lmac.h"

int esp_wifi_internal_get_mib(void *mib)
{
    if (mib == NULL)
        return 258;

    memcpy(mib, &lmacConfMib, sizeof lmacConfMib);
    return 0;
}
